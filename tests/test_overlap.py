"""Exercise the clear preview pipeline with small host-side camera layers."""
import threading
import unittest
from unittest.mock import Mock, patch

import numpy as np

from pupilforge import sensor
from pupilforge.engine import Engine
from pupilforge.metropolis import camera


class OverlapTests(unittest.TestCase):
    def setUp(self):
        self.engine=Engine("cpu")
        self.addCleanup(self.engine.close)
        self.engine.scene="city-clear"
        self.engine.backend="hip"
        self.engine.world=Mock(wet=False,render=self.trace)
        self.caller=threading.get_ident()
        self.traces=[]

    def trace(self,n,h,road,lens):
        self.assertEqual(threading.get_ident(),self.caller)
        self.assertEqual(h,1920)
        self.traces.append(n)
        rgb=np.full((128,72,3),.02*n*road,"f")
        rgb[12:32,21:52]*=3*lens
        return rgb,np.full(rgb.shape[:2],6,"f"),camera(n,128)

    def test_order_overlap_and_replay(self):
        e=self.engine
        frames=[8,3,8,12]
        options=dict(lens=1.1,road=.84)
        expected=np.hstack([e.render(n,options,1920)[4:40,6:34] for n in frames])
        self.traces.clear()
        develop=sensor.develop
        workers=set()

        def finish(*args):
            workers.add(threading.get_ident())
            return develop(*args)

        args=dict(frames=frames,values=options,crop=[6,4,28,36])
        with patch.object(sensor,"develop",finish):
            _,sheet=e.preview(**args)
        self.assertEqual(len(workers),1)
        self.assertNotIn(self.caller,workers)
        np.testing.assert_array_equal(sheet,expected)
        _,replay=e.preview(**args)
        np.testing.assert_array_equal(replay,expected)
        self.assertEqual(self.traces,[8,3,12])

    def test_failure_preserves_previous_sheet(self):
        e=self.engine
        frames=[3,5,8]
        _,old=e.preview(frames,quality="full",hold=True)
        with patch.object(sensor,"develop",side_effect=RuntimeError("sensor failed")):
            with self.assertRaisesRegex(RuntimeError,"sensor failed"):
                e.preview([5,7,10],quality="full",hold=True)
        self.traces.clear()
        _,pair=e.preview(frames,quality="full",compare=True)
        self.assertEqual(self.traces,[])
        np.testing.assert_array_equal(pair,np.vstack([old,old]))
