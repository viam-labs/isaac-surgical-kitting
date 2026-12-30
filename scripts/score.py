"""Judge every order from the poses in the scene. Exit code 0 when all orders are done.
usage: python3 scripts/score.py [--order 1] [--trays]
Without --trays: the shipped state, one line per rule. The insert is judged inside the closed carton too. With --trays: only the pouches in the open trays, wherever these stand."""
import argparse
import asyncio
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from kit import score as sc  # noqa: E402
from kit.client import Scene, job  # noqa: E402


def show(ok, rule, details):
    print("  ok  " if ok else "  NOT ", rule, {k: round(v, 2) if isinstance(v, float) else v for k, v in details.items() if v not in ([], {})})
    return ok


def judge(rule, result):
    return show(result[0], rule, result[1])


async def main(a):
    j, s = job(), await Scene.connect()
    orders = j["orders"]
    codes = {u["prop"]: u["code"] for us in j["stock"].values() for u in us}
    units = await s.poses(codes)
    trays = await s.poses(o["tray"] for o in orders)
    inserts = await s.poses(f"insert{i}" for i in (1, 2, 3))
    slides = await s.slides(len(orders))
    inside = {o["id"]: sc.units_in(trays[o["tray"]], units) for o in orders}
    done = []
    for o in orders if not a.order else orders[a.order - 1:a.order]:
        tray = trays[o["tray"]]
        print(o["id"])
        used = [codes[n] for k, v in inside.items() if k != o["id"] for n in v]
        ok = [judge("contents", sc.contents(o["kit"], inside[o["id"]], codes, used))]
        for item in sc.KITS[o["kit"]]["pockets"]:
            mine = [n for n in inside[o["id"]] if (v := sc.parse(codes[n])) and v[0] == item]
            ok.append(judge(f"pocket {item}", sc.in_pocket(o["kit"], item, units[mine[0]], tray) if mine else (False, {"unit": "none"})))
        if not a.trays:
            n = sc.tray_in_carton(tray, slides)
            ok.append(show(n is not None, "tray in a carton", dict(carton=n)))
            if n:
                best = min(inserts.values(), key=lambda p: sum((u - v) ** 2 for u, v in zip(p[0], tray[0])))
                ok.append(judge("insert seated", sc.insert_seated(best, tray)))
                ok.append(judge("lid shut and tucked", sc.lid_shut(*await s.joints(f"carton-{n}-lid"))))
                ok.append(judge("label on this carton", sc.label_on(await s.pose(o["label"]), n, slides[n])))
        done.append(all(ok))
        print("  ->", "DONE" if done[-1] else "not done")
    await s.close()
    print(f"RESULT {sum(done)} of {len(done)} orders", "with every pouch in its pocket" if a.trays else "ready to ship")
    return all(done)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--order", type=int, choices=(1, 2))
    ap.add_argument("--trays", action="store_true")
    sys.exit(0 if asyncio.run(main(ap.parse_args())) else 1)
