"""Switch windshields in a resident city without a GPU or video encoder."""
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

import numpy as np

# Keep the lazy optimizer import outside the temporary GPU module overlay.
# Python 3.10 resolves dotted mock targets through the parent package.
from pupilforge import search
from pupilforge.engine import Engine
from pupilforge.server import Session, response
from pupilforge.tasks import action


class GlassSwitchTests(unittest.TestCase):
    def setUp(self):
        def world(**kwargs):
            return SimpleNamespace(art_hash=b"signs",kernel=Mock(device="mock HIP"))
        gpu=SimpleNamespace(Kernel=Mock(device="mock HIP"))
        for fixture in (patch("pupilforge.metropolis.Motorway",world),
                        patch.dict(sys.modules,{"pupilforge.gpu":gpu})):
            fixture.start()
            self.addCleanup(fixture.stop)

    def test_switch_matches_fresh_engine_and_invalidates_only_on_change(self):
        for clear,wet in (("clear","wet"),("boulevard","boulevard-wet")):
            with self.subTest(clear=clear), Engine("hip",city=clear) as e, Engine("hip",city=wet) as fresh:
                world,revision=e.world,e.revision
                for cache in (e.inputs,e.bases,e.device_bases):
                    cache[1]=object()
                e._full_proof={1:object()}
                self.assertIs(e.set_glass("clear"),False)
                self.assertTrue(e.inputs and e.bases and e.device_bases and e._full_proof)
                self.assertIs(e.set_glass("wet"),True)
                self.assertIs(e.world,world)
                self.assertTrue(e.world.wet)
                self.assertFalse(e.inputs or e.bases or e.device_bases or e._full_proof)
                self.assertEqual((e.scene,e.revision),(fresh.scene,fresh.revision))
                self.assertNotEqual(e.revision,revision)
                self.assertIs(e.set_glass("clear"),True)
                self.assertFalse(e.world.wet)
                self.assertEqual(e.revision,revision)

    def test_compare_and_restore_configured_wet_view(self):
        with Engine("hip",city="boulevard-wet") as e:
            def render(*args):
                return np.full((4,3,3),20 if e.world.wet else 80,"u1")
            with patch.object(e,"render",render):
                before,held=action(e,"preview",dict(frames=[185],glass="clear",hold=True))
                after,pair=action(e,"preview",dict(frames=[185],compare=True))
            self.assertEqual(before["scene"],"city-boulevard")
            self.assertEqual(after["scene"],"city-boulevard-wet")
            self.assertEqual(after["baseline_scene"],before["scene"])
            self.assertEqual(after["baseline_revision"],before["revision"])
            np.testing.assert_array_equal(pair[:4],held)
            np.testing.assert_array_equal(pair[4:],20)

    def test_revision_is_checked_against_requested_export_mode(self):
        with Engine("hip",city="clear") as e, patch("pupilforge.tasks.encode") as encode:
            with patch.object(search,"optimize",side_effect=lambda engine:(engine.info(),None)):
                wet,_=action(e,"optimize",dict(glass="wet"))
            self.assertEqual(wet["scene"],"city-wet")
            args=dict(values={},revision=wet["revision"])
            # Omission means the configured clear view, even just after optimizing rain.
            with self.assertRaises(ValueError):
                action(e,"export",args,"out")
            encode.assert_not_called()
            self.assertEqual(e.scene,"city-wet")
            e.set_glass("clear")
            encode.side_effect=lambda engine,directory,values:engine.info()
            result,_=action(e,"export",dict(args,glass="wet"),"out")
            self.assertEqual(result["revision"],wet["revision"])

    def test_capabilities_and_rejections(self):
        request=dict(jsonrpc="2.0",id=1,method="tools/list")
        for backend,plate,city,enabled in (("hip",None,"wet",True),("hip",None,"boulevard",True),
                                          ("native",None,"boulevard",False),("cpu",None,None,False),
                                          ("hip","procedural",None,False)):
            with self.subTest(backend=backend,city=city), Engine(backend,plate,city) as e:
                session=Session(backend,plate,"out",city=city)
                tools=response(session,request)["result"]["tools"]
                for tool in tools:
                    props=tool["inputSchema"]["properties"]
                    self.assertNotIn("glass",props["values"]["properties"])
                    self.assertEqual("glass" in props,enabled)
                    if enabled:
                        self.assertCountEqual(props["glass"]["enum"],["clear","wet"])
                with self.assertRaises((ValueError,RuntimeError)):
                    e.set_glass("fog" if enabled else "wet")
