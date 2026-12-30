"""Rain must follow blade motion even when the renderer seeks in reverse."""
import unittest
import numpy as np

from pupilforge import rain


class WindshieldTests(unittest.TestCase):
    def test_slipstream_moves_big_drops_and_leaves_pinned_beads(self):
        # Both seeds are out of reach of either blade, above the sweep.
        seeds=np.array([[.05,1.03,r,.003,0,1,.11,.6]
                        for r in (.0026,.0004)],dtype='f')
        grid=rain.index(seeds)

        def big_and_small(t,speed,travel):
            _,b=rain.wind(grid,t,clock=.37,speed=speed,travel=travel)
            seeds=b[b[:,6]>0]
            return seeds[seeds[:,2].argsort()[::-1],1]

        stopped=big_and_small(1,0,0)
        cruising=big_and_small(1,25,25)
        braking=big_and_small(1.1,20,27.25)
        self.assertLess(stopped[0],seeds[0,1])
        self.assertLess(seeds[0,1],cruising[0])
        self.assertLess(cruising[0],braking[0])
        self.assertEqual(braking[1],seeds[1,1])
        np.testing.assert_array_equal(cruising,big_and_small(1,25,25))

    def test_thrown_water_reverses_with_blade_and_settles(self):
        def fresh(clock):
            spray=rain._spray(clock,24.93)
            self.assertTrue(np.all(np.isfinite(spray)))
            self.assertTrue(np.all(spray[:,6]<-1))
            self.assertLess(spray[:,3].max(),.008)
            # Shutter elongation distinguishes fast ejecta from settled beads.
            return spray[spray[:,3]>.003]
        outward=fresh(.40)
        inward=fresh(.98)
        self.assertGreater(outward[:,4].mean(),0)
        self.assertLess(inward[:,4].mean(),0)
        self.assertEqual(len(fresh(1.36)),0)
        np.testing.assert_array_equal(outward,fresh(.40))
