"""RAM-only search for more plausible steering and braking on the boulevard."""
from functools import lru_cache
from time import perf_counter

import numpy as np

from . import BOULEVARD_FRAMES, boulevard, dynamics


def settings(drive):
    """Normalize scalar controls used by the renderer and the search."""
    if drive is None:
        drive = {}
    if not isinstance(drive, dict) or drive.keys() - dynamics.LIMITS.keys():
        raise ValueError("Expected an object of boulevard driving controls")
    for key, value in drive.items():
        lo, hi = dynamics.LIMITS[key]
        if type(value) not in (float, int) or not lo <= value <= hi:
            raise ValueError(f"Expected {key} in [{lo}, {hi}]")
    return {**dynamics.DEFAULTS, **drive}


@lru_cache(maxsize=1)
def _traffic():
    """Bound the six animated bodies in road coordinates at each shutter centre."""
    from .metropolis import shot_time

    sizes = {"saloon": (.94, 4.72), "taxi": (.88, 4.38),
             "van": (.92, 4.89), "estate": (.88, 4.57)}
    rows = []
    for n in range(1, BOULEVARD_FRAMES + 1):
        row = []
        for model, _, lane, s, ds, dx, *_ in boulevard.traffic(shot_time(n, True)):
            width, length = sizes[model]
            speed = ds * (1 - lane / boulevard.RADIUS)
            # Traffic is posed about the back bumper, not the midpoint.
            angle = 2.27 / boulevard.RADIUS + dx / speed
            side, ahead = np.sin(angle), np.cos(angle)
            row.append((lane + length * side / 2, s + length * ahead / 2,
                        width * ahead + length * abs(side) / 2,
                        length * ahead / 2 + width * abs(side)))
        rows.append(row)
    return np.array(rows).transpose(1, 2, 0)


def _evaluate(params):
    state = dynamics.simulate(**params)
    yaw = state["yaw"]
    # The estate extends from -2.49 to +2.08 m relative to the eye rig.
    side, ahead = np.sin(yaw), np.cos(yaw)
    x = state["lateral"] - .39 - .205 * side
    s = state["distance"] - .205 * ahead
    hw = .88 * abs(ahead) + 2.285 * abs(side)
    hl = 2.285 * abs(ahead) + .88 * abs(side)
    gap = np.full_like(x, np.inf)
    for tx, ts, tw, tl in _traffic():
        np.minimum(gap, np.maximum(abs(tx - x) - hw - tw, abs(ts - s) - hl - tl), out=gap)
    # Conservative screening proxies. Positive means a limit was exceeded.
    # A lane change is penalized even when the neighbouring lane is clear.
    lane = 3.45 * round((params["offset"] - .39) / 3.45)
    excess = {
        "traffic_overlap_m": -gap,
        "lane_overrun_m": abs(x - lane) + hw - 3.45 / 2,
        "grip_excess": state["demand"] - 1.,
        "slip_excess_deg": np.degrees(abs(state["slip"])) - 4.,
    }
    # Make 10 cm of overlap cost more than a brief 10% tyre overload.
    loss = (10 * np.maximum(0., excess["traffic_overlap_m"])
            + 2 * np.maximum(0., excess["lane_overrun_m"])
            + np.maximum(0., excess["grip_excess"])
            + .25 * np.maximum(0., excess["slip_excess_deg"]))
    score = loss.max(axis=1) + loss.mean(axis=1)
    if not np.isfinite(score).all():
        raise ValueError("Non-finite driving result")
    return score, excess, loss, gap, state["demand"], state["on_paint"]


def _summary(batch, index):
    score, excess, loss, gap, demand, paint = batch
    failures = {}
    for name, trace in excess.items():
        frame = int(trace[index].argmax())
        if trace[index, frame] > 0:
            failures[name] = dict(peak=float(trace[index, frame]), frame=frame + 1)
    return dict(score=float(score[index]), failures=failures,
                min_traffic_margin_m=float(gap[index].min()),
                max_demand=float(demand[index].max()),
                max_paint_contact=float(paint[index].max()),
                worst_frame=int(loss[index].argmax()) + 1 if failures else None)


def tune(drive=None, count=256, rounds=3):
    """Refine two driver inputs under fixed speed, start pose and surface conditions.

    Each batch includes the incumbent. Ties preserve the original direction.
    The shortlist is for visual review, never a collision or safety certificate.
    """
    start = perf_counter()
    if type(count) is not int or not 16 <= count <= 1024:
        raise ValueError("count must be 16..1024")
    if type(rounds) is not int or not 1 <= rounds <= 6:
        raise ValueError("rounds must be 1..6")
    baseline = best = settings(drive)
    rng = np.random.default_rng(0)
    history = []
    steer_span = max(.6, .8 * baseline["steer"])
    for step in range(rounds):
        options = dict(best)
        for key, radius, keep in (("brake", 1.5, 1), ("steer", steer_span, 2)):
            lo, hi = dynamics.LIMITS[key]
            span = radius / 2**step
            choices = rng.uniform(max(lo, best[key] - span), min(hi, best[key] + span), count)
            # Keep pure steering or braking corrections in the proposal set.
            choices[0] = best[key]
            choices[keep::4] = best[key]
            options[key] = choices
        batch = _evaluate(options)
        if step == 0:
            before = _summary(batch, 0)
        # Never trade a smaller tyre penalty for a deeper traffic overlap.
        # For equally good fixes, retain as much of the direction as possible.
        score = batch[0]
        overlap = np.maximum(0., batch[1]["traffic_overlap_m"].max(axis=1))
        allowed = (overlap <= overlap[0]) & (score <= score[0])
        edit = (abs(options["brake"] - baseline["brake"]) / 1.5
                + abs(options["steer"] - baseline["steer"]) / steer_span)
        i = int(np.lexsort((edit, score, ~allowed))[0])
        after = _summary(batch, i)
        best = dict(best, brake=float(options["brake"][i]), steer=float(options["steer"][i]))
        history.append(dict(score=after["score"], brake=best["brake"], steer=best["steer"]))
        del batch

    # Always compare like for like. Include the original failure even if it moved.
    worst = before["worst_frame"] or BOULEVARD_FRAMES
    frames = []
    peaks = [item["frame"] for item in before["failures"].values()]
    for pos in (worst, after["worst_frame"], *peaks, worst - 6, worst + 6, worst - 12, worst + 12):
        if pos and 1 <= pos <= BOULEVARD_FRAMES and pos not in frames:
            frames.append(pos)
        if len(frames) == 3:
            break
    return dict(baseline=baseline, drive=best, frames=sorted(frames),
                history=history, before=before, after=after, count=count, rounds=rounds,
                trials=count * rounds, needs_review=True, ms=round((perf_counter() - start) * 1000, 2))
