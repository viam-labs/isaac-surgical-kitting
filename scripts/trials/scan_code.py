"""Can scan-camera read the pouches? One pouch of each item is held still at the spot the camera looks at, label towards it, and its code is held against orders.json.
usage: python3 scripts/trials/scan_code.py [OUT_DIR]"""
import asyncio
import sys
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from kit.client import Scene, job  # noqa: E402
from kit.scene import DATA  # noqa: E402


def facing(towards):
    """Quaternion that turns a pouch lying on its back so that its label looks along `towards`; its length lies across the picture."""
    z = np.array(towards, float) / np.linalg.norm(towards)
    y = np.array([0.0, 1.0, 0.0])
    x = np.cross(y, z)
    m = np.column_stack([x, y, z])
    w = np.sqrt(1 + np.trace(m)) / 2
    return [w, (m[2, 1] - m[1, 2]) / (4 * w), (m[0, 2] - m[2, 0]) / (4 * w), (m[1, 0] - m[0, 1]) / (4 * w)]


def decode(im):
    for scale in (1, .5, .75):
        for turn in (None, cv2.ROTATE_90_CLOCKWISE, cv2.ROTATE_180, cv2.ROTATE_90_COUNTERCLOCKWISE):
            k = cv2.resize(im, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
            text, *_ = cv2.QRCodeDetector().detectAndDecode(k if turn is None else cv2.rotate(k, turn))
            if text:
                return text
    return ""


async def main(out):
    s, good, one = await Scene.connect(), 0, {}
    for units in job()["stock"].values():
        for u in units:
            one[u["item"]] = u
    cart = DATA["cart"]
    at = np.array(cart["position"])                    # the camera and its spot are given on the cart
    aim, lens = at + cart["scan_aim"], at + cart["scan_lens"]
    q = facing(lens - aim)
    await s.cmd("reset")
    await s.rest(1)
    await s.cmd("pause")
    for item, u in one.items():
        home = await s.pose(u["prop"])
        await s.put(u["prop"], aim, quat=q)
        data = await s.picture("scan-camera")
        text = decode(cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR))
        good += text == u["code"]
        print("PASS" if text == u["code"] else "FAIL", u["prop"], text or "nothing read", flush=True)
        if out:
            out.mkdir(parents=True, exist_ok=True)
            (out / f"scan_{item}.jpg").write_bytes(data)
        await s.put(u["prop"], home[0], quat=home[1])
    await s.cmd("play")
    print(good, "of", len(one))
    await s.close()


asyncio.run(main(Path(sys.argv[1]) if len(sys.argv) > 1 else None))
