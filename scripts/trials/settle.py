"""Do the piles lie still? Every pouch against its place in machine.json, now and after 30 simulated seconds.
usage: python3 scripts/trials/settle.py"""
import asyncio
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from kit.client import Scene, job  # noqa: E402


async def main():
    s = await Scene.connect()
    cfg = json.loads((ROOT / "machine.json").read_text())["components"][0]["attributes"]["props"]
    start = {p["name"]: p["position"] for p in cfg}
    pouches = [u["prop"] for us in job()["stock"].values() for u in us]
    t0 = await s.now()
    first = await s.poses(pouches)
    await s.rest(max(0, 30 - t0))
    await s.rest(10)
    last = await s.poses(pouches)
    off = sorted(((1000 * math.dist(last[n][0], start[n]), n) for n in pouches), reverse=True)
    crept = max(1000 * math.dist(last[n][0], first[n][0]) for n in pouches)
    print(f"{len(pouches)} pouches at {await s.now():.0f} s: farthest from the stored place", [(n, round(d, 2)) for d, n in off[:5]], f"; most moved since {t0:.0f} s: {crept:.2f} mm")
    print("PASS" if off[0][0] < 2 else "FAIL", "all within 2 mm")
    await s.close()


asyncio.run(main())
