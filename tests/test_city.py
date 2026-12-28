"""The native city never falls back to a photo, even without an accelerator."""
import os
import unittest
from unittest.mock import patch

import numpy as np

from pupilforge import cabin, city, highway, sedan, truck
from pupilforge.engine import Engine
from pupilforge.geometry import Mesh
from pupilforge.tasks import available


class CityTests(unittest.TestCase):
    def test_model_acceleration(self):
        for model in (cabin,city,highway,sedan,truck):
            with self.subTest(model=model.__name__):
                m=Mesh()
                model.build(m)
                for part in (m,*m.rotors.values()):
                    nodes,faces,materials=part.pack()
                    self.assertEqual(nodes[:,7].sum(),len(faces))
                    self.assertGreater(len(faces),0)
                    self.assertTrue(np.all(faces[:,18]<len(materials)))
                    bounds=nodes[1]
                    for v in (faces[:,:3],faces[:,:3]+faces[:,3:6],faces[:,:3]+faces[:,6:9]):
                        self.assertTrue(np.all((bounds[:3]<=v)&(v<=bounds[3:6])))

    def test_no_implicit_plate(self):
        with patch("pupilforge.scene.plate",side_effect=AssertionError("Unexpected plate read")):
            with self.assertRaisesRegex(ValueError,"HIP"):
                Engine("cpu",city="wet")
        tools=available(True,72)
        self.assertEqual(tools[-1]["inputSchema"]["properties"]["frames"]["maximum"],72)

    @unittest.skipUnless(os.getenv("PUPILFORGE_TEST_HIP")=="1","Requires RX 9070 XT and Windows ROCm")
    def test_plate_free_hip(self):
        with patch("pupilforge.scene.plate",side_effect=AssertionError("Unexpected plate read")), \
                patch("pupilforge.scene.environment",side_effect=AssertionError("Unexpected screen-space track")):
            for mode in ("clear","wet"):
                e=Engine("hip",city=mode)
                self.assertIsNone(e.source)
                a,b=(e.render(n,{}) for n in (9,72))
                self.assertEqual(a.shape,(640,360,3))
                self.assertGreater(np.abs(a.astype(float)-b).mean(),5)
                self.assertGreater(a.std(),10)
                with self.assertRaises(ValueError):
                    e.render(73,{})
                e.kernel.close()
                e.world.kernel.close()
