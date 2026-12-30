"""Shut the lid of carton 1 five times over a kit that place_kit.py has laid in it, with the insert laid afresh each time. Is it shut every time, with the insert seated?
usage: python3 scripts/place_kit.py && python3 scripts/trials/lid.py [--keep]     --keep: do not lay the insert afresh; shows what opening the lid again does to it"""
import asyncio
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from kit import score as sc  # noqa: E402
from kit.client import Scene, job  # noqa: E402
from kit.scene import DATA, carton_at  # noqa: E402

C = DATA["carton"]


def short(d):
    return {k: round(float(v), 2) for k, v in d.items()}


async def main(keep):
    s, good = await Scene.connect(), 0
    order = job()["orders"][0]
    centre = carton_at(1, (await s.slides(1))[1])
    for i in range(5):
        await s.open_lid(1)
        if not keep:
            await s.put("insert1", (*centre, DATA["insert"]["seat"] + .004), C["heading_deg"])
        await s.rest(1)
        before = sc.insert_seated(await s.pose("insert1"), await s.pose(order["tray"]))
        await s.close_lid(1)
        await s.rest(1)
        lid = sc.lid_shut(*await s.joints("carton-1-lid"))
        after = sc.insert_seated(await s.pose("insert1"), await s.pose(order["tray"]))
        good += lid[0] and before[0] and after[0]
        print(i + 1, "shut" if lid[0] else "NOT shut", short(lid[1]), "insert before", before[0], short(before[1]), "after", after[0], short(after[1]), flush=True)
    print("PASS" if good == 5 else "FAIL", good, "of 5")
    await s.close()


asyncio.run(main("--keep" in sys.argv))
