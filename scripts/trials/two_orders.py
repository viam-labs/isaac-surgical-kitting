"""The whole end state: both orders laid by hand, boxed, labelled, read back and judged. Then three faults of packing that the score must refuse: the labels swapped, a label
beside its place, a lid shut with the flap left out.
usage: python3 scripts/trials/two_orders.py"""
import asyncio
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from kit.client import Scene  # noqa: E402
from kit.scene import DATA  # noqa: E402


def run(*a, say=True):
    r = subprocess.run([sys.executable, "-W", "ignore", *a], cwd=ROOT, capture_output=True, text=True)
    lines = r.stdout.splitlines()
    if "Traceback" in r.stderr:
        lines.append(r.stderr.strip().splitlines()[-1][:300])
    lines = [t for t in lines if "viam.rpc.dial" not in t]
    if say:
        print("\n".join(lines), flush=True)
    return lines


def refused(what, rule):
    lines = [t.strip() for t in run("scripts/score.py", say=False)]
    bad = [t for t in lines if t.startswith("NOT")]
    print("PASS" if any(rule in t for t in bad) else "FAIL", what, "|", "; ".join(bad), "|", lines[-1], flush=True)


async def act(f):
    s = await Scene.connect()
    try:
        await f(s)
    finally:
        await s.close()

run("scripts/place_kit.py", "--reset", "--order", "1", "--carton", "1")
run("scripts/bench.py", "close:1", "label:1", "read:1", "out:1", "feed:2")
run("scripts/place_kit.py", "--order", "2", "--carton", "2")
run("scripts/bench.py", "close:2", "label:2", "read:2", "out:2")
run("scripts/score.py")


async def swap(s):
    a, b = await s.pose("label1"), await s.pose("label2")
    for n in (1, 2):
        await s.hold(f"carton-{n}-glue", False)
    await s.put("label1", b[0], quat=b[1])
    await s.put("label2", a[0], quat=a[1])


async def beside(s):
    await swap(s)
    p, q = await s.pose("label1")
    await s.put("label1", (p[0] + .02, p[1], p[2]), quat=q)


async def flap_out(s):
    await s.open_lid(1)
    await s.glide("carton-1-lid", (0, 0), 35, 60, settle=False)

for what, f, rule in (("labels swapped", swap, "label on this carton"), ("label 20 mm off", beside, "label on this carton"), ("flap left out", flap_out, "lid shut")):
    asyncio.run(act(f))
    refused(what, rule)
