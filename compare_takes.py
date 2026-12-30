"""Find visible edits in two synchronized portrait takes from PupilForge."""
import argparse
import json
from pathlib import Path

import cv2 as cv
import numpy as np


def _windows(before, after):
    """Search three bands independently so a large road edit cannot hide the hand."""
    h, w = before.shape[:2]
    # Integrate over 4 x 4 pixels before suppressing small codec differences.
    small = [cv.resize(frame, (w//4, h//4), interpolation=cv.INTER_AREA)
             for frame in (before, after)]
    delta = cv.absdiff(*small).max(axis=2)
    # Favour edits on resolved surfaces over broad differences during a pan.
    # Measure detail in both views so losing a feature can also win.
    detail = np.zeros(delta.shape, dtype=np.float32)
    for image in small:
        gray = cv.cvtColor(image, cv.COLOR_BGR2GRAY)
        np.maximum(detail, np.abs(cv.Laplacian(gray, cv.CV_32F)), out=detail)
    energy = cv.subtract(delta, 5) * (0.16 + np.minimum(detail / 44, 1.0))
    # Integer crop coordinates remain in the original frame, even at 1080p.
    cw, ch = min(w//6, 160), min(h//24, 80)
    scores = cv.boxFilter(energy, cv.CV_32F, (cw, ch), anchor=(0, 0))
    # Isolated light streaks can be bright even when the rest of the view
    # is blurred. Prefer a crop with enough neighbouring detail to judge it.
    context = cv.boxFilter(np.minimum(detail, 32), -1, (cw, ch), anchor=(0, 0))
    # Only weight the distant scenery. Skin under dashboard light and wet pavement may
    # have low contrast even at rest.
    scores[:h//8] *= 0.10 + np.minimum(context[:h//8] / 11, 1.0) ** 2
    # A boulevard frame usually has buildings in its top half and the grip
    # in the bottom sixth. Use the full interval in between for the road.
    for top, bottom in ((0, 1/2), (1/2, 5/6), (5/6, 1.0)):
        first = round(top*(h//4))
        last = round(bottom*(h//4))-ch
        _, score, _, (x, y) = cv.minMaxLoc(scores[first:last+1, :w//4-cw+1])
        yield score, (4*x, 4*(y+first), 4*cw, 4*ch)


def compare(before, after, *, before_start=None, after_start=None):
    """Align explicitly numbered excerpts. Default to strict whole-take comparison."""
    excerpt = before_start is not None or after_start is not None
    starts = tuple(1 if x is None else x for x in (before_start, after_start))
    if any(type(x) is not int or not 1 <= x <= 192 for x in starts):
        raise ValueError("Start frames must be integers from 1 to 192")
    paths = [Path(p).resolve(strict=True) for p in (before, after)]
    if not all(p.is_file() and p.suffix.lower() == ".mp4" for p in paths):
        raise ValueError("Select two local MP4 files")
    readers = []
    picks = {}
    try:
        for path in paths:
            reader = cv.VideoCapture(str(path))
            readers.append(reader)
            if not reader.isOpened() or not 23.99 <= reader.get(cv.CAP_PROP_FPS) <= 24.01:
                raise ValueError("Expected 24 fps PupilForge takes")
        counts = [int(r.get(cv.CAP_PROP_FRAME_COUNT)) for r in readers]
        ends = [start+count for start, count in zip(starts, counts)]
        if min(counts) < 1 or max(ends) > 193:
            raise ValueError("Each take must fit within frames 1 to 192")
        if not excerpt and counts[0] != counts[1]:
            raise ValueError("For excerpts supply --before-start or --after-start")
        begin, end = max(starts), min(ends)
        if begin >= end:
            raise ValueError("The clips have no source frames in common")
        # Decode without copying unneeded pixels. Seeking by timestamp can
        # land on an adjacent keyframe when a clip starts between GOPs.
        for reader, start in zip(readers, starts):
            for _ in range(begin-start):
                if not reader.grab():
                    raise ValueError("Incomplete clip before the selected interval")
        for n in range(begin, end):
            a, b = (r.read()[1] for r in readers)
            for frame in (a, b):
                if frame is None:
                    raise ValueError(f"Incomplete video at frame {n}")
                h, w = frame.shape[:2]
                if h not in (640, 1280, 1920) or w != h*9//16:
                    raise ValueError("Expected portrait exports at 640, 1280 or 1920 pixels high")
            if a.shape != b.shape:
                if not excerpt:
                    raise ValueError("Expected matching dimensions for full takes")
                # One proof may be a fast export. Keep both in the smaller
                # pixel grid so a lower resolution frame never gets enlarged.
                h = min(a.shape[0], b.shape[0])
                w = h*9//16
                if a.shape[0] != h:
                    a = cv.resize(a, (w, h), interpolation=cv.INTER_AREA)
                else:
                    b = cv.resize(b, (w, h), interpolation=cv.INTER_AREA)
            grid = w, h
            for key, (score, box) in zip(("upper", "middle", "lower"), _windows(a, b)):
                if key in picks and score <= picks[key][0]["score"]:
                    continue
                x, y, width, height = box
                crops = [im[y:y+height, x:x+width].copy() for im in (a, b)]
                picks[key] = dict(band=key, frame=n, xywh=list(box), score=score), crops
        if any(r.grab() for r, stop in zip(readers, ends) if stop == end):
            raise ValueError("Unexpected extra frames")
    finally:
        for reader in readers:
            reader.release()
    rows = []
    report = []
    for info, (a, b) in picks.values():
        h, w = a.shape[:2]
        row = np.full((h+40, 2*w+8, 3), (22, 19, 17), np.uint8)
        for panel, start, label in ((a, 0, "A"), (b, w+8, "B")):
            row[40:, start:start+w] = panel
            text = f"{label}   {info['band']}   f{info['frame']:03}  {(info['frame']-1)/24:.2f}s"
            cv.putText(row, text, (start+7, 26), cv.FONT_HERSHEY_SIMPLEX, .53,
                       (224, 229, 233), 1, cv.LINE_AA)
        info["score"] = round(info["score"], 4)
        rows.append(row)
        report.append(info)
    result = dict(frames=end-begin, regions=report)
    if excerpt:
        result.update(start_frame=begin, width=grid[0], height=grid[1])
    return result, np.vstack(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    parser.add_argument("--before-start", type=int, help="First scene frame in A (default 1)")
    parser.add_argument("--after-start", type=int, help="First scene frame in B (default 1)")
    parser.add_argument("--out", type=Path, required=True, help="New comparison JPG or PNG")
    args = parser.parse_args()
    ext = args.out.suffix.lower()
    if ext not in (".jpg", ".png") or args.out.exists():
        parser.error("Choose an unused JPG or PNG path")
    report, sheet = compare(args.before, args.after, before_start=args.before_start,
                            after_start=args.after_start)
    ok, data = cv.imencode(ext, sheet)
    if not ok:
        raise RuntimeError("Could not encode the comparison")
    with args.out.open("xb") as output:
        output.write(data)
    print(json.dumps(report))


if __name__ == "__main__":
    main()
