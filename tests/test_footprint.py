"""Print-space checks for rounded footprints independent of the source raster."""
import io
import math
from pathlib import Path
import sys
import unittest
import xml.etree.ElementTree as ET
import zipfile

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from filaments import adapt_colors
from footprint import checked_radii, footprint
from geometry import build_meshes, export_3mf
from messages import UserError
from palette import detect, preview_data, settings_checked


COLOURS = ["#FF0000", "#00FF00", "#0000FF", "#000000"]


def parameters(w, h, radii, **options):
    return dict(dict(width=w, height=h, thickness=1.2, depth=.6, backColor=COLOURS[3],
                     autoPitch=False, pitch=.5, minArea=0, cornerRadii=radii,
                     cornersLinked=False), **options)


class FootprintTests(unittest.TestCase):
    def test_radius_limits_and_malformed_settings(self):
        for invalid in [[], [0,0,0], [1,2,3,False], [0,None,1,1], [1,2,3,-.001],
                        ["5"]*4, [math.inf]*4, [math.nan]*4]:
            with self.subTest(invalid=invalid), self.assertRaises(UserError):
                settings_checked(parameters(200,100,invalid))
        self.assertEqual(checked_radii([1e100]*4,200,100,True),[50]*4)
        self.assertEqual(checked_radii([90,10,90,10],100,100,False),[90,10,90,10])
        for w,h in [(100,100),(10.05,123),(2000,1.05)]:
            limited = checked_radii([900,4.27,5.6,344],w,h,False)
            for i,side in enumerate([w,h,w,h]):
                self.assertLessEqual(limited[i]+limited[(i+1)%4], side+1e-10)

    def test_zero_reuses_the_original_rectangular_conversion(self):
        image = Image.new("RGB",(20,20),"red")
        image.paste("blue",(0,0,12,17))
        for smooth in (False, True):
            settings = parameters(25,25,[0]*4,smooth=smooth)
            for key in ["cornerRadii","cornersLinked"]:
                del settings[key]
            plain,_ = preview_data(image,COLOURS,COLOURS,settings)
            zero,_ = preview_data(image,COLOURS,COLOURS,dict(settings,cornerRadii=[0]*4))
            self.assertEqual(plain[3:],zero[3:])
            self.assertIsNone(footprint(zero[2]))
            for model in (plain,zero):
                archive,_ = export_3mf(*model[:4])
                with zipfile.ZipFile(io.BytesIO(archive)) as z:
                    xml=z.read("3D/3dmodel.model")
                if model is plain:
                    original=xml
                else:
                    self.assertEqual(xml,original)

    def test_arc_geometry_on_single_pixel_and_maximum_radii(self):
        for width,height,radius in [(100,100,10),(100,100,50),(200,100,50),(2000,2000,1000),
                                    (3.125,7.8,.025),(12,18,0.0001)]:
            settings=parameters(width,height,[radius]*4,cornersLinked=True)
            result,_=preview_data(Image.new("RGB",(1,1),"red"),COLOURS,COLOURS,settings)
            area=width*height-(4-math.pi)*radius**2
            self.assertAlmostEqual(result[4]["totalVolume"],area*1.2,places=3)
            shape=footprint(result[2])
            meshes,(sx,sy,_,_)=build_meshes(result[0],result[1],width,height,1.2,.6,COLOURS[3],outline=shape)
            self.assertEqual(len(meshes),2)
            for colour,mesh,volume,_ in meshes:
                points=np.asarray(mesh.verts)*[sx,sy,1]
                np.testing.assert_allclose(np.ptp(points,axis=0),[width,height,.6],atol=1e-6)
                self.assertAlmostEqual(volume,area*.6,delta=max(.001,area*.00008))
                x,y=points[:,:2].T
                distance=np.hypot(np.maximum(abs(x-width/2)-(width/2-radius),0),
                                  np.maximum(abs(y-height/2)-(height/2-radius),0))
                self.assertLessEqual(distance.max(),radius+1e-6)
                if width==height==radius*2:
                    self.assertGreater(len(np.unique(points[:,:2],axis=0)),100)
                    self.assertTrue(np.allclose(distance[distance>1e-6],radius,atol=1e-6,rtol=0))

    def test_asymmetric_corner_and_transparent_thumbnail_both_orientations(self):
        image=Image.new("RGB",(30,20),"red")
        image.paste("blue",(0,0,3,3))
        image.paste("black",(12,5,21,14))
        settings=parameters(150,100,[85.25,0,0,0],pitch=1)
        allowed=detect(image,outline=footprint(settings))
        self.assertEqual(set(allowed),{"#FF0000","#000000"})
        self.assertEqual(set(adapt_colors(image,2,[],COLOURS,outline=footprint(settings))),set(allowed))
        result,_=preview_data(image,COLOURS,COLOURS,settings)
        with Image.open(io.BytesIO(result[3])) as thumb:
            self.assertEqual(thumb.mode,"RGBA")
            self.assertEqual(thumb.getpixel((0,0))[3],0)
            self.assertEqual(thumb.getpixel((0,thumb.height-1))[3],255)
        for orientation in ("up","down"):
            data,parts=export_3mf(result[0],result[1],dict(result[2],orientation=orientation),result[3])
            self.assertEqual(len(parts),2)
            with zipfile.ZipFile(io.BytesIO(data)) as archive:
                self.assertEqual(result[3],archive.read("Metadata/thumbnail.png"))
                root=ET.fromstring(archive.read("3D/3dmodel.model"))
            self.assertEqual(len(root.findall(".//{*}component")),2)
            for mesh in root.findall(".//{*}mesh"):
                vertices=np.array([[float(v.get(k)) for k in "xyz"] for v in mesh.findall(".//{*}vertex")])
                self.assertTrue(np.isfinite(vertices).all())
                x,y,z=vertices.T
                top=100-y if orientation=="up" else y
                delta=np.hypot(np.maximum(0,85.25-x),np.maximum(0,85.25-top))
                self.assertLessEqual(delta.max(),85.25+1e-6)
                self.assertTrue(np.all(np.isin(z,[0,.6,1.2])))
                triangles=np.array([[int(t.get(k)) for k in ("v1","v2","v3")] for t in mesh.findall(".//{*}triangle")])
                a,b,c=vertices[triangles].transpose(1,0,2)
                self.assertTrue((np.linalg.norm(np.cross(b-a,c-a),axis=1)>0).all())

    def test_interfaces_holes_depth_frame_and_smoothing(self):
        rng=np.random.default_rng(42)
        image=Image.fromarray(np.array([[255,0,0],[0,255,0],[0,0,255],[0,0,0]],'uint8')[rng.integers(0,4,(18,24))])
        for smooth in (False,True):
            for depth in (.2,.75,1.2):
                for frame in (0,1.2):
                    settings=parameters(30,18,[12,3,13.43,4.5],smooth=smooth,depth=depth,
                                        frameWidth=frame,frameColor=COLOURS[1],backColor=COLOURS[2])
                    p,_=preview_data(image,COLOURS,COLOURS,settings)
                    shape=footprint(p[2])
                    parts,_=build_meshes(p[0],p[1],30,18,1.2,depth,COLOURS[2],smooth=smooth,outline=shape)
                    self.assertEqual(len(parts),4)
                    self.assertAlmostEqual(sum(v for _,_,v,_ in parts),1.2*shape.area(),delta=.05)
                    self.assertEqual(sum(m[3] for m in parts),int(depth<1.2))

    def test_circle_with_frame_and_matching_backing(self):
        settings=parameters(100,100,[50]*4,frameWidth=3,frameColor=COLOURS[2],backColor=COLOURS[2])
        result,_=preview_data(Image.new('RGB',(16,16),'red'),COLOURS,COLOURS,settings)
        meshes,_=build_meshes(result[0],result[1],100,100,1.2,.6,COLOURS[2],outline=footprint(result[2]))
        self.assertEqual(len(meshes),2)
        totals={colour:volume for colour,_,volume,_ in meshes}
        self.assertAlmostEqual(totals[COLOURS[0]],math.pi*47**2*.6,delta=.45)
        self.assertAlmostEqual(totals[COLOURS[2]],math.pi*(2*50**2-47**2)*.6,delta=.5)

