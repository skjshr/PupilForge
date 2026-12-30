"""Local asset boundaries and the geometry and shader input contracts."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import cv2 as cv
import numpy as np

from pupilforge import assets, shapes


class AssetsTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)/"scene"
        self.root.mkdir()

    def test_hard_edges_relative_indices_and_ignored_material_libraries(self):
        path = self.root/"角.obj"
        path.write_text("""mtllib ../missing.mtl
v 0 0 0
v 1 0 0
v 1 1 0
v 0 1 0
v 0 0 1
vn 0 0 1
vn 0 -1 0
usemtl ignored
f 1//1 2//1 3//1 4//1
f -5//-1 -4//-1 -1//-1  # front
""",encoding="utf-8-sig")
        spec = assets.obj(self.root,path.name)
        self.assertEqual(len(spec["vertices"]),7)
        _,faces = shapes.pack(spec)
        self.assertEqual(faces.shape,(3,24))
        np.testing.assert_array_equal(faces[:,9:12],[[0,0,1],[0,0,1],[0,-1,0]])

    def test_uv_seam_and_partial_face(self):
        path = self.root/"uv.obj"
        path.write_bytes(b"v 0 0 0\nv 1 0 0\nv 1 1 0\nv 0 1 0\nv 0 0 1\n"
                         b"vt 0 0\nvt 1 0\nvt 1 1\nvt 0 1\nvt .25 .75\n"
                         b"f 1/1 2/2 3/3 4/4\nf 1/-1 5/1 2/2\nf 1/2 4 5/4\n")
        mesh = assets.obj(self.root,path.name)
        a,b,c,d = mesh["triangles"]
        self.assertEqual(a[0],b[0])
        self.assertNotEqual(a[0],c[0])
        self.assertEqual(mesh["vertices"][a[0]],mesh["vertices"][c[0]])
        self.assertEqual(mesh["uv"][c[0]],[.25,.75])
        self.assertEqual([mesh["uv"][j] for j in d],[[0.,0.]]*3)
        self.assertNotIn("normals",mesh)

    def test_concave_polygon_no_normals(self):
        path = self.root/"shape.obj"
        path.write_bytes(b"v 0 0 0\nv 3 0 0\nv 3 3 0\nv 2 1 0\nv 0 3 0\nf 1 2 3 4 5\n")
        spec = assets.obj(self.root,path.name)
        self.assertNotIn("normals",spec)
        _,faces = shapes.pack(spec)
        signed = np.cross(faces[:,3:6],faces[:,6:9])[:,2]/2
        self.assertTrue((signed>0).all())
        self.assertAlmostEqual(float(signed.sum()),6.)

    def test_malformed_input(self):
        path = self.root/"thing.obj"
        for line in (b"f 0 2 3",b"f 1 2 -4",b"f 1 2 3//5",b"f 1/2 2 3",b"v nan 0 0",b"f 1 2",b""):
            with self.subTest(line=line), self.assertRaises(ValueError):
                path.write_bytes(b"v 0 0 0\nv 1 0 0\nv 0 1 0\n"+line)
                assets.obj(self.root,path.name)
        with self.assertRaises(ValueError):
            (self.root/"bad.png").write_bytes(b"not an image")
            assets.texture_atlas(self.root,["bad.png"])

    def test_host_root_and_path_confinement(self):
        other = self.root.parent/"outside.obj"
        other.write_bytes(b"v 0 0 0\nv 1 0 0\nv 0 1 0\nf 1 2 3")
        for name in ("../outside.obj",r"..\outside.obj",str(other),"http://example.com/main.obj",
                     "C:outside.obj","invalid.obj:stream.obj","",None):
            with self.subTest(name=name), self.assertRaises(ValueError):
                assets.obj(self.root,name)
        with self.assertRaises(ValueError):
            assets.obj(None,"model.obj")
        with self.assertRaises(ValueError):
            assets.texture_atlas(None,["color.jpg"])
        np.testing.assert_equal(assets.texture_atlas(None,[]),np.zeros(1,"f"))
        try:
            (self.root/"link.obj").symlink_to(other)
        except (OSError,NotImplementedError):
            return  # Creating a symlink requires extra privileges on some hosts.
        with self.assertRaises(ValueError):
            assets.obj(self.root,"link.obj")

    def test_linear_mip_chain_and_atlas_offsets(self):
        def png(name,bgr):
            ok,data = cv.imencode(".png",bgr)
            self.assertTrue(ok)
            (self.root/name).write_bytes(data.tobytes())
        a = np.zeros((2,2,3),np.uint8)
        a[0,0] = (128,0,255)
        png("赤.png",a)
        png("b.png",np.full((1,3,3),65535,np.uint16))
        atlas = assets.texture_atlas(self.root,["赤.png","b.png"])
        self.assertTrue(atlas.flags.c_contiguous)
        self.assertEqual(atlas.dtype,np.float32)
        np.testing.assert_equal(atlas[:8], [8,2,2,1,23,3,1,1])
        np.testing.assert_allclose(atlas[8:11],[1,0,.21586],atol=1e-5)
        np.testing.assert_allclose(atlas[20:23],atlas[8:11]/4)
        np.testing.assert_equal(atlas[23:],np.ones(12,"f"))
        with patch.object(assets,"_MAX_FLOATS",29):
            atlas = assets.texture_atlas(self.root,["赤.png","b.png"])
            np.testing.assert_equal(atlas[:8], [8,2,2,0,20,3,1,0])
        with patch.object(assets,"_MAX_FLOATS",28), self.assertRaises(ValueError):
            assets.texture_atlas(self.root,["赤.png","b.png"])
