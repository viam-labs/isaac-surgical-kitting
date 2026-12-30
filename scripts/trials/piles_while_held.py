"""Do the piles stay still while the label press holds something and moves?
usage: python3 scripts/trials/piles_while_held.py"""
import asyncio
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from kit.client import Scene, job  # noqa: E402
from kit.scene import DATA  # noqa: E402


async def main():
    s, press = await Scene.connect(), DATA["press"]
    pouches = [u["prop"] for us in job()["stock"].values() for u in us]
    names = [*pouches, "insert1", "insert2", "insert3"]
    await s.cmd("reset")
    await s.rest(5)
    first = await s.poses(names)
    label = job()["orders"][0]["label"]
    await s.cmd("pause")
    await s.put(label, (*press["centre"], press["pad_home"] - .0002), quat=DATA["carton"]["quat"])
    held = await s.hold("label-press-vacuum")
    await s.cmd("play")
    t = await s.now()
    while await s.now() - t < 60:
        await s.glide("label-press", 80, 200, 600)
        await s.glide("label-press", 0, 200, 600)
    last = await s.poses(names)
    moved = sorted(((1000 * math.dist(first[n][0], last[n][0]), n) for n in names), reverse=True)
    still = (await s.pose(label))[0][2] > press["pad_home"] - .01
    print(f"label held {held and still} for {await s.now() - t:.0f} s, press moving; most moved of {len(names)}:", [(n, round(d, 2)) for d, n in moved[:4]])
    print("PASS" if held and still and moved[0][0] < 2 else "FAIL", "all within 2 mm")
    await s.hold("label-press-vacuum", False)
    await s.close()


asyncio.run(main())
