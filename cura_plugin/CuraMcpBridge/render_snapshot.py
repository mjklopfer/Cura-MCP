"""Offscreen model rendering with a detached virtual camera; no scene edits."""
import base64
import math
import re

FIELDS = {'width', 'height', 'projection', 'target_mm', 'camera_position_mm',
          'azimuth_deg', 'elevation_deg', 'roll_deg', 'distance_mm', 'zoom',
          'fov_y_deg', 'ortho_height_mm', 'representation', 'layer', 'minimum_layer',
          'color_scheme', 'extruder_colors', 'uniform_color'}


def number(value, label, low, high):
    if type(value) not in (int, float) or not math.isfinite(value) or not low <= value <= high:
        raise ValueError('%s must be a finite number in [%s, %s]' % (label, low, high))
    return float(value)


def vector(value, label):
    if not isinstance(value, (list, tuple)) or len(value) != 3:
        raise ValueError(label + ' must contain three finite Cura XYZ coordinates')
    return [number(v, label, -10000, 10000) for v in value]


def plan(payload, minimum, maximum):
    """Pure camera math, in Cura world axes: X horizontal, Y up, Z depth."""
    if not isinstance(payload, dict) or set(payload) - FIELDS:
        raise ValueError('Unexpected render snapshot fields')
    representation = payload.get('representation','model_geometry')
    if representation not in ('model_geometry','sliced_toolpath'):
        raise ValueError('Unsupported render representation')
    scheme = payload.get('color_scheme','feature_type')
    if scheme not in ('feature_type','extruder','uniform'):
        raise ValueError('Unsupported toolpath color scheme')
    if representation != 'sliced_toolpath' and {'color_scheme','extruder_colors','uniform_color'} & set(payload):
        raise ValueError('Color options require sliced_toolpath')
    if 'extruder_colors' in payload:
        colors = payload['extruder_colors']
        if scheme != 'extruder' or not isinstance(colors,list) or not 1 <= len(colors) <= 16 or any(not isinstance(c,str) or not re.fullmatch(r'#[0-9a-fA-F]{6}',c) for c in colors):
            raise ValueError('extruder_colors requires extruder scheme and 1-16 #RRGGBB colors')
    if 'uniform_color' in payload and (scheme != 'uniform' or not isinstance(payload['uniform_color'],str) or not re.fullmatch(r'#[0-9a-fA-F]{6}',payload['uniform_color'])):
        raise ValueError('uniform_color requires uniform scheme and #RRGGBB')
    for key in ('layer','minimum_layer'):
        if key in payload and (representation != 'sliced_toolpath' or type(payload[key]) is not int or not -1000 <= payload[key] <= 100000):
            raise ValueError(key+' requires a valid sliced_toolpath layer marker')
    if payload.get('minimum_layer',-1000)>payload.get('layer',100000):
        raise ValueError('minimum_layer cannot exceed layer')
    width, height = payload.get('width', 640), payload.get('height', 480)
    if any(type(v) is not int or not 64 <= v <= 2048 for v in (width, height)) or width*height > 4194304:
        raise ValueError('Render dimensions must be integers from 64 to 2048')
    projection = payload.get('projection', 'perspective')
    if projection not in ('perspective', 'orthographic'):
        raise ValueError('Unsupported render projection')
    if projection == 'perspective' and 'ortho_height_mm' in payload:
        raise ValueError('ortho_height_mm requires orthographic projection')
    if projection == 'orthographic' and 'fov_y_deg' in payload:
        raise ValueError('fov_y_deg requires perspective projection')
    center = [(a+b)/2 for a,b in zip(minimum, maximum)]
    target = vector(payload.get('target_mm', center), 'target_mm')
    # Fit around the requested target, not an implicit recenter/crop of the model.
    radius = max(math.dist(target, [x,y,z]) for x in (minimum[0],maximum[0])
                 for y in (minimum[1],maximum[1]) for z in (minimum[2],maximum[2]))
    if not math.isfinite(radius) or radius <= 0:
        raise ValueError('No nonzero renderable model bounds')
    zoom = number(payload.get('zoom', 1), 'zoom', .05, 20)
    fov = number(payload.get('fov_y_deg', 45), 'fov_y_deg', 5, 120)
    effective_fov = math.degrees(2*math.atan(math.tan(math.radians(fov)/2)/zoom))
    half_y = math.radians(fov)/2
    half_x = math.atan(math.tan(half_y)*width/height)
    fit_distance = 1.1*radius/math.sin(min(half_x,half_y))
    if 'camera_position_mm' in payload:
        if {'azimuth_deg','elevation_deg','distance_mm'} & set(payload):
            raise ValueError('Choose camera_position_mm or orbit angles/distance, not both')
        position = vector(payload['camera_position_mm'], 'camera_position_mm')
        offset = [a-b for a,b in zip(position,target)]
        distance = math.sqrt(sum(v*v for v in offset))
        number(distance, 'camera-to-target distance', .1, 20000)
        azimuth = math.atan2(offset[0],offset[2])
        elevation = math.asin(max(-1,min(1,offset[1]/distance)))
    else:
        azimuth = math.radians(number(payload.get('azimuth_deg', 45), 'azimuth_deg', -360, 360))
        elevation = math.radians(number(payload.get('elevation_deg', 30), 'elevation_deg', -90, 90))
        distance = number(payload.get('distance_mm', min(fit_distance,10000)), 'distance_mm', .1, 10000)
        position = [target[0]+distance*math.sin(azimuth)*math.cos(elevation),
                    target[1]+distance*math.sin(elevation),
                    target[2]+distance*math.cos(azimuth)*math.cos(elevation)]
    roll = math.radians(number(payload.get('roll_deg', 0), 'roll_deg', -360, 360))
    right = [math.cos(azimuth),0,-math.sin(azimuth)]
    up = [-math.sin(azimuth)*math.sin(elevation),math.cos(elevation),-math.cos(azimuth)*math.sin(elevation)]
    up = [a*math.cos(roll)+b*math.sin(roll) for a,b in zip(up,right)]
    # Keep pole views well-defined without changing the user's camera angle.
    ortho_height = number(payload.get('ortho_height_mm', 2.2*radius/max(min(width/height,1),.001)),
                          'ortho_height_mm', .1, 40000)/zoom
    return {'width':width,'height':height,'projection':projection,'target_mm':target,
            'camera_position_mm':position,'up_vector':up,'distance_mm':distance,
            'azimuth_deg':math.degrees(azimuth),'elevation_deg':math.degrees(elevation),
            'roll_deg':math.degrees(roll),'zoom':zoom,'effective_fov_y_deg':effective_fov,
            'effective_ortho_height_mm':ortho_height,'near_mm':.01,
            'far_mm':max(1000,distance+2*radius+100),'auto_fit_distance_mm':fit_distance}


def projection_rows(view):
    """Column-vector OpenGL projection as row-major data for Qt's QMatrix4x4.

    Uranium 5.14's projection helpers put depth translation in the last row;
    using them with an asymmetric clip range changes homogeneous W and can
    produce blank/tiny images. Build the explicit matrix without touching UM.
    """
    near, far = view['near_mm'], view['far_mm']
    aspect = view['width']/view['height']
    if view['projection'] == 'perspective':
        f = 1/math.tan(math.radians(view['effective_fov_y_deg'])/2)
        return [[f/aspect,0,0,0], [0,f,0,0],
                [0,0,-(far+near)/(far-near),-2*far*near/(far-near)],
                [0,0,-1,0]]
    half_y = view['effective_ortho_height_mm']/2
    return [[1/(half_y*aspect),0,0,0], [0,1/half_y,0,0],
            [0,0,-2/(far-near),-(far+near)/(far-near)], [0,0,0,1]]


def render(app, payload):
    """Called on Cura's main thread. Neither attaches a camera nor moves a model."""
    from PyQt6.QtCore import QByteArray, QBuffer, QIODevice
    from UM.Math.Matrix import Matrix
    from UM.Math.Vector import Vector
    from UM.Scene.Camera import Camera
    from UM.Qt.QtRenderer import QtRenderer
    from cura.PreviewPass import PreviewPass
    from cura.Snapshot import Snapshot

    root = app.getController().getScene().getRoot()
    bounds = Snapshot.nodeBounds(root)
    if bounds is None:
        raise ValueError('No renderable model for a camera snapshot')
    points = list(bounds.points)
    minimum = [float(min(getattr(p,key) for p in points)) for key in ('x','y','z')]
    maximum = [float(max(getattr(p,key) for p in points)) for key in ('x','y','z')]
    view = plan(payload, minimum, maximum)
    camera = Camera('mcp_offscreen_snapshot')  # No scene parent; never setActiveCamera.
    camera.setPosition(Vector(*view['camera_position_mm']))
    camera.lookAt(Vector(*view['target_mm']), Vector(*view['up_vector']))
    camera.setAutoAdjustViewPort(False)
    camera.setPerspective(view['projection'] == 'perspective')
    camera.setProjectionMatrix(Matrix(projection_rows(view)))
    renderer = QtRenderer()
    metadata = {}
    if payload.get('representation') == 'sliced_toolpath':
        from . import toolpath_snapshot
        items, metadata = toolpath_snapshot.prepare(app,payload)
        preview = toolpath_snapshot.create_pass(view,camera,items,payload.get('color_scheme','feature_type'))
    else:
        preview = PreviewPass(view['width'],view['height'],root=root)
        preview.setCamera(camera)
    renderer.setViewportSize(view['width'],view['height'])
    renderer.setWindowSize(view['width'],view['height'])
    renderer.addRenderPass(preview)
    renderer.beginRendering()
    renderer.render()
    image = preview.getOutput()
    if image is None or image.isNull():
        raise ValueError('Cura did not produce an offscreen render')
    data = QByteArray()
    buffer = QBuffer(data)
    if not buffer.open(QIODevice.OpenModeFlag.WriteOnly) or not image.save(buffer,'PNG'):
        raise ValueError('Unable to encode rendered snapshot')
    return {'image_png':base64.b64encode(bytes(data)).decode('ascii'),'view':view,
            'model_bounds_mm':{'minimum':minimum,'maximum':maximum},
            'coordinate_system':'Cura world XYZ in mm; Y up, origin at bed center on Y=0',
            'representation':'model_geometry','includes_generated_support':False,
            'includes_toolpath':False,'calibrated_to_physical_camera':False,
            'model_transforms_changed':False,'active_view_changed':False,
            'note':'Model render only. Default colors are Cura display colors. User-selected zoom/target may crop the model; no automatic image crop or lens-distortion correction.',
            **metadata}
