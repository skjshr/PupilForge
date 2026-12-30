"""Bounded boulevard motion probes. All variants advance together in RAM.

This is a bicycle and sprung-body approximation for animation. Forces are
per unit mass, axes follow the car, and a slipping axle cannot allocate its
whole friction budget to both braking and turning. No collisions, road
departures or driver safety conclusions are modelled.
"""
from functools import lru_cache
from math import atan

import numpy as np

from . import BOULEVARD_FRAMES
from .boulevard import RADIUS

DEFAULTS = dict(speed=24.93, brake=4.27, steer=1., grip=.79, paint=.48, roughness=1., offset=0.)
LIMITS = dict(speed=(18., 40.), brake=(0., 8.), steer=(0., 12.), grip=(.24, 1.2),
              paint=(.10, 1.2), roughness=(0., 3.), offset=(-3.45, 3.45))
# Axles on the estate mesh translated to the driver rig's longitudinal origin.
_FRONT, _REAR, _HALF_TRACK = 3.610-2.49, 2.49-.936, .748
_BASE = _FRONT+_REAR
_RATIO, _G, _CG_HEIGHT = 14.5, 9.81, .51
_SUBSTEPS = 4
_DT = 1./(24*_SUBSTEPS)


@lru_cache(maxsize=1)
def _inputs():
    # Local import keeps the renderer independent of the simulation at import.
    from .metropolis import ego, shot_time, steering_angle
    t0 = shot_time(1, True)
    times = t0 + np.arange((BOULEVARD_FRAMES-1)*_SUBSTEPS+1)*_DT
    # Preserve the driver's corrections, replacing the nominal rack centre
    # with the one corresponding to the mesh's actual wheelbase.
    trim = np.array([steering_angle(t, RADIUS) for t in times])/_RATIO-atan(2.71/RADIUS)
    # Average over a substep, including both ends of the pedal ramp. This
    # exactly recovers the existing speedometer trace below saturation.
    speeds = np.array([ego(t)[1] for t in np.append(times, times[-1]+_DT)])
    ramp = np.clip(-np.diff(speeds)/(_DT*DEFAULTS['brake']), 0., 1.)
    return ego(t0)[0], trim, ramp


def _paint(x, s):
    """Mean left/right tyre tread on paint, in deck coordinates (metres)."""
    # Match the centres, widths, dash phases and tighter approach markings
    # in metropolis.hip. Integrate across a 19 cm contact patch per tyre.
    # The normal in-lane case misses both dividers across the full batch.
    if np.abs(x).max()<1.725-.127-.095-_HALF_TRACK:
        return 0.
    coverage = 0.
    for u in (x-_HALF_TRACK, x+_HALF_TRACK):
        approach = (u<0.) & (s>=-62.1) & (s<17.9)
        width = np.where(approach, .127, .075)
        dash = np.where(approach, (s+62.1)%5.<2.5, (s+2.1)%10.<3.85)
        gap = np.abs(np.abs(u)-1.725)
        overlap = np.minimum(2.*width, np.maximum(.095+width-gap, 0.))
        edge = np.maximum(.189-np.abs(np.abs(u)-5.035), 0.)
        coverage += np.minimum(.19, overlap*dash + edge)
    return coverage/.38


def _deck(s, roughness):
    # Two low undulations and the deck joints from the material shader.
    # Smear the narrow impact over the tyre envelope and integration step.
    seam = (s-14.08+11.)%22.-11.
    return roughness*(.0046*np.sin(.54*s) + .0017*np.sin(1.83*s+.7)
                      - .009*np.exp(-(seam/.34)**2))


def _axle(request, lateral, weight, mu):
    # Combined-slip circle. Limit the resultant, preserving force direction
    # and the *unclipped* utilisation for diagnosing impossible manoeuvres.
    longitudinal = request*weight
    demand = np.hypot(longitudinal, lateral)/(mu*_G*weight)
    divisor = np.maximum(1., demand)
    return longitudinal/divisor, lateral/divisor, demand


def _batch(parameters):
    values = []
    for key, (low, high) in LIMITS.items():
        a = np.atleast_1d(parameters.get(key, DEFAULTS[key]))
        if (a.ndim!=1 or not 1<=a.size<=4096 or a.dtype.kind not in 'fiu'
                or not np.all((a>=low)&(a<=high))):
            raise ValueError(f'Expected {key} in [{low}, {high}] for 1 to 4096 runs')
        values.append(a.astype(float, copy=False))
    return np.broadcast_arrays(*values)


def simulate(**parameters):
    """Return float arrays [trial, frame-1] for scalar or parallel inputs.

    speed is entry m/s, brake is requested m/s², steer scales corrections
    about the curve, grip and paint are friction coefficients, offset is
    initial lateral shift (metres, right positive). All runs start at the
    same station. The road profile is anchored to station, not frame time.

    Angles are radians. steering, wheel and lane-relative yaw are right
    positive, pitch nose up, roll right side down. front and rear are
    compression in metres about static ride height. demand > 1 identifies
    friction saturation even if the actual lateral displacement is small.
    """
    if parameters.keys()-LIMITS.keys():
        raise ValueError('Unknown motion control')
    speed, brake, steer, grip, paint, roughness, target = _batch(parameters)
    station, trim, ramp = _inputs()
    out = {name:np.empty((speed.size, BOULEVARD_FRAMES)) for name in (
        'distance', 'speed', 'lateral', 'yaw', 'steering', 'wheel', 'pitch', 'lift',
        'roll', 'front', 'rear', 'slip', 'demand', 'on_paint', 'decel')}
    distance = np.full_like(speed, station)
    lateral = target
    # Linearised steady turn at entry. Lateral slip is not a camera yaw.
    corner = 110.
    rate = speed/RADIUS
    sideways = _REAR*rate-speed*speed*rate/corner
    yaw = -np.arctan(sideways/speed)
    zf = zr = vf = vr = roll_rate = np.zeros_like(speed)
    roll = -speed*rate*.0062
    old_f = _deck(distance+_FRONT, roughness)
    old_r = _deck(distance-_REAR, roughness)
    for i, correction in enumerate(trim):
        slip = np.arctan(sideways/speed)
        cross = speed*np.sin(yaw+slip)
        forward = speed*np.cos(yaw+slip)/(1.-lateral/RADIUS)
        # A driver steers back toward the chosen line. Never pin the car
        # to the lane or suppress the resulting loss of grip.
        feedback = (1.43*(target-lateral)-1.94*cross)*_BASE/(speed*speed)
        wheel = atan(_BASE/RADIUS)+steer*correction+.095*np.tanh(feedback/.095)
        # Resolve normal load under braking, then spend each axle's
        # remaining grip on the turn. Stiffness scales with static load.
        request = brake*ramp[i]
        load = (_REAR+_CG_HEIGHT*request/_G)/_BASE
        force_f = corner*(_REAR/_BASE)*(wheel-np.arctan((sideways+_FRONT*rate)/speed))
        force_r = -corner*(_FRONT/_BASE)*np.arctan((sideways-_REAR*rate)/speed)
        x = lateral-.39
        sine = np.sin(yaw)
        mark_f = _paint(x+_FRONT*sine, distance+_FRONT)
        mark_r = _paint(x-_REAR*sine, distance-_REAR)
        brake_f, fy, uf = _axle(request, force_f, load, grip+(paint-grip)*mark_f)
        brake_r, ry, ur = _axle(request, force_r, 1.-load, grip+(paint-grip)*mark_r)
        decel = brake_f+brake_r
        accel = fy+ry
        floor_f = _deck(distance+_FRONT, roughness)
        floor_r = _deck(distance-_REAR, roughness)
        demand = np.maximum(uf, ur)
        contact = .5*(mark_f+mark_r)
        # Keep the worst sub-frame contact even if the tyre is clear
        # again when the shutter opens.
        if i==0 or i%_SUBSTEPS==1:
            peak_demand, peak_contact = demand, contact
        else:
            peak_demand = np.maximum(demand, peak_demand)
            peak_contact = np.maximum(contact, peak_contact)
        if i%_SUBSTEPS==0:
            values = (distance, speed, lateral, yaw, wheel*_RATIO, wheel,
                      (zf-zr)/_BASE, (_REAR*zf+_FRONT*zr)/_BASE, roll,
                      floor_f-zf, floor_r-zr, slip, peak_demand, peak_contact, decel)
            for dst, value in zip(out.values(), values):
                dst[:,i//_SUBSTEPS] = value
        if i==len(trim)-1:
            break
        # Euler-Cromer on two damped springs. Relative damper velocity
        # transfers the deck impact before the body follows the tyre.
        vf = vf + _DT*(98.*(floor_f-zf) - 8.6*vf - decel*_CG_HEIGHT/_REAR) + 8.6*(floor_f-old_f)
        vr = vr + _DT*(91.*(floor_r-zr) - 8.2*vr + decel*_CG_HEIGHT/_FRONT) + 8.2*(floor_r-old_r)
        zf, zr = zf+vf*_DT, zr+vr*_DT
        old_f, old_r = floor_f, floor_r
        roll_rate = roll_rate+_DT*(87.*(-.0062*accel-roll)-8.9*roll_rate)
        roll = roll+roll_rate*_DT
        distance = distance+_DT*(forward-.5*_DT*decel)
        lateral = lateral+_DT*cross
        yaw = yaw+_DT*(rate-forward/RADIUS)
        sideways = sideways+_DT*(accel-speed*rate)
        rate = rate+_DT*(_FRONT*fy-_REAR*ry)/1.82
        speed = speed-_DT*decel
    return out
