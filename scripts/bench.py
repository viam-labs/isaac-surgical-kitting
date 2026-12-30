"""Work the fixed machinery of the packing bench.
usage: python3 scripts/bench.py STEP [STEP ...], run in the order given
  feed:N    roll carton N (1 or 2) to the packing place
  close:N   shut the lid of carton N and tuck its flap in       open:N   open it again
  label:N   print the label of the order whose tray is in carton N, roll the carton under the press, press the label on, roll it to the check camera
  read:N    read the label back with the check camera and hold it against the order whose tray is in carton N
  out:N     roll the finished carton to the end of the lane"""
import asyncio
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from kit.client import GAP, TRAVEL, Scene, job  # noqa: E402
from kit.scene import DATA  # noqa: E402
from kit.score import tray_in_carton  # noqa: E402

CARTON, PRESS = DATA["carton"], DATA["press"]


async def order_in(s, number, orders):
    slides = await s.slides(len(orders))
    for o in orders:
        if tray_in_carton(await s.pose(o["tray"]), slides) == number:
            return o
    raise SystemExit(f"no tray lies in carton {number}: nothing to label")


async def label(s, n, orders):
    o = await order_in(s, n, orders)
    lid, tuck = await s.joints(f"carton-{n}-lid")
    if lid > 1.5:
        raise SystemExit(f"the lid of carton {n} stands at {lid:.0f} degrees: close it first")
    base = GAP * (n - 1)
    await s.hold("label-press-vacuum", False)
    await s.cmd("pause")                       # the printer feeds the label onto the pad
    await s.put(o["label"], (*PRESS["centre"], PRESS["pad_home"] - .0002), quat=CARTON["quat"])
    await s.hold("label-press-vacuum")
    await s.cmd("play")
    await s.rest(.5)
    await s.set_slide(n, base + TRAVEL)
    down = 1000 * (PRESS["pad_home"] - CARTON["lid_top"] + .0005)
    await s.glide("label-press", down, 200, 600)
    stuck = await s.hold(f"carton-{n}-glue")
    await s.hold("label-press-vacuum", False)
    await s.glide("label-press", 0, 200, 600)
    await s.set_slide(n, base + TRAVEL - .15)
    print(f"carton {n}: label of {o['id']}", "is on" if stuck else "did NOT stick", flush=True)


async def read(s, n, orders):
    o = await order_in(s, n, orders)
    import cv2
    import numpy as np
    for cam in ("label-check-camera", "label-check-camera-2"):
        im = cv2.imdecode(np.frombuffer(await s.picture(cam), np.uint8), cv2.IMREAD_COLOR)
        text, *_ = cv2.QRCodeDetector().detectAndDecode(im)
        if text:
            break
    print(f"carton {n}: label reads {text or 'nothing'},", "as it should" if text == o["id"] else f"NOT {o['id']}", flush=True)
    if text != o["id"]:
        raise SystemExit(1)


async def main(steps):
    s, orders = await Scene.connect(), job()["orders"]
    for step in steps:
        what, _, n = step.partition(":")
        n = int(n)
        if what == "feed":
            await s.set_slide(n, GAP * (n - 1))
        elif what == "close":
            await s.close_lid(n)
        elif what == "open":
            await s.open_lid(n)
        elif what == "label":
            await label(s, n, orders)
        elif what == "read":
            await read(s, n, orders)
        elif what == "out":
            await s.set_slide(n, GAP * (n - 1) + .80 + .40 * (len(orders) - n))
        else:
            raise SystemExit(__doc__)
        if what in ("feed", "close", "open", "out"):
            print(step, "done", [round(v, 2) for v in await s.joints(f"carton-{n}-lid")], flush=True)
    await s.close()


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1:])) if len(sys.argv) > 1 else sys.exit(__doc__)
