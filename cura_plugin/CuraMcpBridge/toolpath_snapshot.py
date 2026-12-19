"""Read-only offscreen rendering of Cura's finished native slice layer data."""
import hashlib
import os

FEATURES = {1:'outer_wall', 2:'inner_wall', 3:'skin', 4:'support', 5:'adhesion',
            6:'infill', 7:'support_infill', 10:'support_interface', 11:'prime_tower'}


def rgba(color):
    return [int(color[i:i+2],16)/255 for i in (1,3,5)]+[1.0]


def color_context(payload, used_extruders):
    scheme = payload.get('color_scheme','feature_type')
    colors = payload.get('extruder_colors')
    if scheme == 'extruder' and colors is not None and any(i < 0 or i >= len(colors) for i in used_extruders):
        raise ValueError('extruder_colors must cover every deposited extruder index')
    return {'color_scheme':scheme,
        'color_source':'operator_supplied' if colors is not None else ('uniform_reference' if scheme=='uniform' else 'Cura_display'),
        'extruder_colors':colors if scheme=='extruder' else None,
        'uniform_color':payload.get('uniform_color','#B0B0B0') if scheme=='uniform' else None,
        'deposited_extruder_indices':sorted(used_extruders),
        'physical_filament_verified':False,
        'color_note':'Extruder indices are zero-based (0=printer position 1). Same-tool manual color changes are not inferred. Camera lighting, shading and white balance can change observed tones.'}


def layer_range(counts, minimum=None, maximum=None):
    """Return the exact contiguous index range, including its top layer."""
    keys = sorted(counts)
    if not keys:
        raise ValueError('No native layer data; open Preview and retry after it loads')
    lo = keys[0] if minimum is None else minimum
    hi = keys[-1] if maximum is None else maximum
    if lo not in counts or hi not in counts or lo > hi:
        raise ValueError('Requested layer range is not present in the finished slice')
    start = sum(counts[k] for k in keys if k < lo)
    end = sum(counts[k] for k in keys if k <= hi)
    return start, end, lo, hi


def prepare(app, payload):
    import copy
    import numpy
    from UM.Backend.Backend import BackendState
    from UM.Scene.Iterator.DepthFirstIterator import DepthFirstIterator
    from UM.View.GL.OpenGLContext import OpenGLContext
    from UM.View.GL.OpenGL import OpenGL

    scene = app.getController().getScene()
    plate = app.getMultiBuildPlateModel().activeBuildPlate
    gcode = getattr(scene, 'gcode_dict', {}).get(plate)
    if app.getBackend()._backend_state != BackendState.Done or not gcode:
        raise ValueError('A finished current slice is required; refusing a stale toolpath reference')
    if OpenGLContext.isLegacyOpenGL():
        raise ValueError('Sliced-toolpath rendering requires Cura modern OpenGL; use Preview screenshot on legacy graphics')
    digest = hashlib.sha256()
    for chunk in gcode:
        digest.update(chunk.encode('utf-8'))
    items, features, ranges = [], {}, []
    total_indices, total_vertices = 0, 0
    used_extruders = set()
    for node in DepthFirstIterator(scene.getRoot()):
        data = node.callDecoration('getLayerData')
        if data is None or not node.isVisible():
            continue
        node_plate = node.callDecoration('getBuildPlateNumber')
        if node_plate is not None and node_plate != plate:
            continue
        counts = data.getElementCounts()
        start, end, lo, hi = layer_range(counts, payload.get('minimum_layer'), payload.get('layer'))
        total_indices += end-start
        total_vertices += data.getVertexCount()
        if total_indices > 2000000 or total_vertices > 1000000:
            raise ValueError('Slice exceeds bounded offscreen toolpath size; use native Preview screenshot')
        # Never add shader attributes to the active layer data (SimulationPass does).
        mesh = copy.copy(data)
        mesh._attributes = dict(data._attributes)
        # Shallow copies can carry GPU buffers built for the GUI's old colors.
        # Invalidate only the detached copy, never the live layer data's cache.
        for key in (OpenGL.VertexBufferProperty,OpenGL.IndexBufferProperty):
            if hasattr(mesh,key):delattr(mesh,key)
        scheme = payload.get('color_scheme','feature_type')
        if scheme != 'feature_type':
            material = data.getAttribute('colors')
            values = material['value'].copy()
            if scheme == 'uniform':
                values[:]=rgba(payload.get('uniform_color','#B0B0B0'))
            elif 'extruder_colors' in payload:
                indices = data.getAttribute('extruders')['value']
                for index,color in enumerate(payload['extruder_colors']):
                    values[indices==index]=rgba(color)
            mesh._attributes['colors']={**material,'value':values}
        types = data.getAttribute('line_types')['value']
        previous = numpy.concatenate([numpy.asarray([8],dtype=numpy.float32), types])[:-1]
        mesh._attributes['prev_line_types'] = {
            'opengl_type':'float', 'value':previous, 'opengl_name':'a_prev_line_type'}
        items.append((node.getWorldTransformation(), mesh, start, end))
        ranges.append((lo,hi))
        for key in counts:
            if lo <= key <= hi:
                for polygon in data.getLayer(key).polygons:
                    values, numbers = numpy.unique(polygon.types, return_counts=True)
                    for value, count in zip(values,numbers):
                        name = FEATURES.get(int(value))
                        if name:
                            features[name] = features.get(name,0)+int(count)
                            used_extruders.add(int(polygon.extruder))
    if not items:
        raise ValueError('Native layer data is not loaded; switch to Preview, wait for layers, then retry')
    metadata = {'representation':'sliced_toolpath', 'source':'Cura native finished-slice layer data',
        'build_plate':plate, 'slice_sha256':digest.hexdigest(),
        'minimum_layer':min(r[0] for r in ranges), 'layer':max(r[1] for r in ranges),
        'feature_segment_counts':features, 'includes_toolpath':True,
        'includes_generated_support':any(features.get(k,0) for k in ('support','support_infill','support_interface')),
        'hidden_gui_feature_filters_ignored':True, 'travel_moves_included':False,
        'post_processing_applied':False,
        'note':'All deposited feature types through the selected layer, including support/interface, adhesion and tower where sliced. Native bead visualization, not a physical simulation. Colors follow the requested reference scheme, not physical filament verification. Slice hash precedes export post-processing; verify against the actual job. No printer motion or settings changed.'}
    metadata.update(color_context(payload,used_extruders))
    return items, metadata


def create_pass(view, camera, items, color_scheme='feature_type'):
    from UM.Math.Vector import Vector
    from UM.PluginRegistry import PluginRegistry
    from UM.View.RenderPass import RenderPass
    from UM.View.RenderBatch import RenderBatch
    from UM.View.GL.OpenGL import OpenGL

    class ToolpathPass(RenderPass):
        def __init__(self):
            super().__init__('mcp_toolpath_snapshot',view['width'],view['height'])
            folder = PluginRegistry.getInstance().getPluginPath('SimulationView')
            if not folder:
                raise ValueError('Cura SimulationView shader resources are unavailable')
            self.shader = OpenGL.getInstance().createShaderProgram(os.path.join(folder,'layers3d.shader'))
            if self.shader is None:
                raise ValueError('Cura native 3D toolpath shader could not compile')
            uniforms = {'u_active_extruder':0.0, 'u_layer_view_type':1 if color_scheme=='feature_type' else 0,
                'u_extruder_opacity':[[1.,1.,1.,1.]]*4,
                'u_show_travel_moves':False, 'u_show_helpers':True,
                'u_show_skin':True, 'u_show_infill':True, 'u_show_starts':False,
                'u_last_vertex':Vector(float('nan'),float('nan'),float('nan')),
                'u_next_vertex':Vector(float('nan'),float('nan'),float('nan')),
                'u_last_line_ratio':1.0}
            for metric in ('feedrate','thickness','line_width','flow_rate'):
                uniforms['u_min_'+metric]=0.0
                uniforms['u_max_'+metric]=1.0
            for key,value in uniforms.items():
                self.shader.setUniformValue(key,value)

        def render(self):
            self.bind()
            try:
                self._gl.glClearColor(0.,0.,0.,0.)
                self._gl.glClear(self._gl.GL_COLOR_BUFFER_BIT | self._gl.GL_DEPTH_BUFFER_BIT)
                for transform,mesh,start,end in items:
                    if end <= start:
                        continue
                    batch = RenderBatch(self.shader, type=RenderBatch.RenderType.Solid,
                        mode=RenderBatch.RenderMode.Lines,range=(start,end))
                    batch.addItem(transform,mesh)
                    batch.render(camera)
            finally:
                self.release()
    return ToolpathPass()
