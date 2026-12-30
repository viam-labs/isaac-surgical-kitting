"""After a start: is every component of machine.json there and answering, and do the pouches lie as they should? Exit code 1 if not: stop and start the simulation.
usage: python3 scripts/check_ready.py"""
import asyncio
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from kit.client import Scene  # noqa: E402

CFG = json.loads((ROOT / "machine.json").read_text())["components"]


async def main():
    s, bad = await Scene.connect(), []
    for _ in range(20):                       # they come up one after another
        await s.machine.refresh()
        bad = sorted({c["name"] for c in CFG} - {n.name for n in s.machine.resource_names})
        if not bad:
            break
        await asyncio.sleep(6)
    for c in CFG:
        if c["name"] in bad or c["api"].endswith("generic"):
            continue
        try:
            if c["api"].endswith("arm"):
                await s.joints(c["name"])
            elif c["api"].endswith("camera"):
                await s.picture(c["name"])
            else:
                from viam.components.gripper import Gripper
                await Gripper.from_robot(s.machine, c["name"]).is_holding_something()
        except Exception as e:  # noqa: BLE001
            bad.append(f"{c['name']} ({str(e)[:80]})")
    start = {p["name"]: p["position"] for p in CFG[0]["attributes"]["props"]}
    now = await s.poses(start)
    far = {n: round(1000 * math.dist(now[n][0], p), 1) for n, p in start.items() if math.dist(now[n][0], p) > .003}
    perf = (await s.cmd("status")).get("perf", {})
    print(len(CFG) - len(bad), "of", len(CFG), "components answer;", len(start) - len(far), "of", len(start), "props within 3 mm of their start; real-time factor", round(perf.get("real_time_factor", 0), 2))
    if bad:
        print("NOT READY:", ", ".join(bad), "\nStop the simulation and start it again.")
    if far:
        print("NOT READY: moved, in mm:", far)
    await s.close()
    return not bad and not far


if __name__ == "__main__":
    sys.exit(0 if asyncio.run(main()) else 1)
