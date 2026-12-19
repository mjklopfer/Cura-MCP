import importlib.util
import math
from pathlib import Path
import sys
import types
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('render_snapshot',ROOT/'cura_plugin/CuraMcpBridge/render_snapshot.py')
render=importlib.util.module_from_spec(spec);spec.loader.exec_module(render)
LO,HI=[-20,3,-20],[20,43,20]


class RenderCameraTests(unittest.TestCase):
    def test_projection_clip_planes_and_scale(self):
        # Exercise the numeric matrix delivered to Qt, not a no-op mock.
        for projection in ['perspective', 'orthographic']:
            p=render.plan({'projection':projection},LO,HI)
            m=render.projection_rows(p)
            def project(x,y,z):
                v=[x,y,z,1]
                clip=[sum(a*b for a,b in zip(row,v)) for row in m]
                return [c/clip[3] for c in clip[:3]]
            self.assertAlmostEqual(project(0,0,-p['near_mm'])[2],-1)
            self.assertAlmostEqual(project(0,0,-p['far_mm'])[2],1)
            z=-p['distance_mm']
            half_y=(-z*math.tan(math.radians(p['effective_fov_y_deg'])/2)
                    if projection=='perspective' else p['effective_ortho_height_mm']/2)
            self.assertAlmostEqual(project(0,half_y,z)[1],1)
            self.assertAlmostEqual(project(half_y*p['width']/p['height'],0,z)[0],1)
            center=project(0,0,z)
            self.assertTrue(-1<center[2]<1)

    def test_orbit_target_distance_and_poles_have_a_valid_basis(self):
        for az in [-360,0,90,217,360]:
            for el in [-90,-35,0,45,90]:
                p=render.plan({'azimuth_deg':az,'elevation_deg':el,'roll_deg':42,'distance_mm':100,'target_mm':[2,3,4]},LO,HI)
                f=[(a-b)/100 for a,b in zip(p['target_mm'],p['camera_position_mm'])]
                self.assertAlmostEqual(sum(v*v for v in p['up_vector']),1)
                self.assertAlmostEqual(sum(a*b for a,b in zip(f,p['up_vector'])),0)
                self.assertAlmostEqual(math.dist(p['target_mm'],p['camera_position_mm']),100)
        p=render.plan({'azimuth_deg':90,'elevation_deg':0,'distance_mm':100,'target_mm':[0,0,0]},LO,HI)
        self.assertAlmostEqual(p['camera_position_mm'][0],100)

    def test_auto_fit_default_target_and_zoom_are_reproducible(self):
        request={'width':800,'height':600};p=render.plan(request,LO,HI)
        self.assertEqual(request,{'width':800,'height':600})
        self.assertEqual(p['target_mm'],[0,23,0])
        self.assertGreater(p['distance_mm'],40)
        zoomed=render.plan({**request,'zoom':2},LO,HI)
        self.assertEqual(zoomed['distance_mm'],p['distance_mm'])
        self.assertLess(zoomed['effective_fov_y_deg'],p['effective_fov_y_deg'])
        ortho=render.plan({'projection':'orthographic','ortho_height_mm':80,'zoom':2},LO,HI)
        self.assertEqual(ortho['effective_ortho_height_mm'],40)

    def test_exact_position_and_ambiguous_arguments(self):
        p=render.plan({'camera_position_mm':[0,123,0]},LO,HI)
        self.assertEqual(p['camera_position_mm'],[0,123,0])
        self.assertAlmostEqual(p['distance_mm'],100)
        for request in [{'camera_position_mm':[0,123,0],'azimuth_deg':0},
                        {'camera_position_mm':[0,23,0]},
                        {'projection':'orthographic','fov_y_deg':30},
                        {'ortho_height_mm':80}]:
            with self.assertRaises(ValueError):render.plan(request,LO,HI)

    def test_bad_dimensions_nonfinite_and_unknown_input_are_rejected(self):
        for request in [{'width':True},{'width':2049},{'height':0},{'distance_mm':0},
                        {'color_scheme':'uniform'},
                        {'representation':'sliced_toolpath','color_scheme':'extruder','extruder_colors':['red']},
                        {'representation':'sliced_toolpath','color_scheme':'uniform','uniform_color':'#abc'},
                        {'layer':2},{'representation':'sliced_toolpath','layer':2.5},
                        {'representation':'sliced_toolpath','minimum_layer':3,'layer':2},
                        {'zoom':float('nan')},{'target_mm':[0,float('inf'),0]},
                        {'target_mm':[0,0]},{'target_mm':[False,0,0]},
                        {'projection':'custom-script'},{'elevation_deg':91},{'file_path':'image.png'}]:
            with self.assertRaises(ValueError):render.plan(request,LO,HI)

    def test_render_uses_detached_camera_and_never_changes_live_scene(self):
        root=object();cameras=[];passes=[]
        class Vec:
            def __init__(self,x,y,z):self.x,self.y,self.z=x,y,z
        class Camera:
            def __init__(self,*args):self.args=args;cameras.append(self)
            def setPosition(self,x):self.position=x
            def lookAt(self,*args):self.look_at=args
            def setPerspective(self,x):self.perspective=x
            def setAutoAdjustViewPort(self,x):self.auto_adjust=x
            def setProjectionMatrix(self,x):self.matrix=x
        class Matrix:
            def __init__(self,values):self.values=values
            def setPerspective(self,*args):self.values=args
            def setOrtho(self,*args):self.values=args
        class Buffer:
            def __init__(self,data):self.data=data
            def open(self,mode):return True
        class Image:
            def isNull(self):return False
            def save(self,buffer,format):buffer.data.extend(b'png-fixture');return True
        class Pass:
            def __init__(self,w,h,**kwargs):self.root=kwargs['root'];passes.append(self)
            def setCamera(self,c):self.camera=c
            def getOutput(self):return Image()
        class Renderer:
            def setViewportSize(self,*args):pass
            def setWindowSize(self,*args):pass
            def addRenderPass(self,p):pass
            def beginRendering(self):pass
            def render(self):pass
        bounds=types.SimpleNamespace(points=[Vec(*LO),Vec(*HI)])
        snapshot=types.SimpleNamespace(nodeBounds=lambda n:bounds if n is root else None)
        modules={
            'PyQt6.QtCore':dict(QByteArray=bytearray,QBuffer=Buffer,QIODevice=types.SimpleNamespace(OpenModeFlag=types.SimpleNamespace(WriteOnly=1))),
            'UM.Math.Matrix':dict(Matrix=Matrix),'UM.Math.Vector':dict(Vector=Vec),
            'UM.Scene.Camera':dict(Camera=Camera),'UM.Qt.QtRenderer':dict(QtRenderer=Renderer),
            'cura.PreviewPass':dict(PreviewPass=Pass),'cura.Snapshot':dict(Snapshot=snapshot)}
        modules={k:types.SimpleNamespace(**v)for k,v in modules.items()}
        scene=types.SimpleNamespace(getRoot=lambda:root)
        app=types.SimpleNamespace(getController=lambda:types.SimpleNamespace(getScene=lambda:scene))
        with patch.dict(sys.modules,modules):result=render.render(app,{'projection':'orthographic','roll_deg':90})
        self.assertEqual(len(cameras[0].args),1)  # No parent means no live-scene insertion.
        self.assertFalse(cameras[0].auto_adjust)
        self.assertIs(passes[0].root,root)
        self.assertFalse(result['active_view_changed'])
        self.assertFalse(result['model_transforms_changed'])
        self.assertFalse(result['includes_generated_support'])
        self.assertEqual(result['representation'],'model_geometry')


if __name__=='__main__':unittest.main()
