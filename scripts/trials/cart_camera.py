"""Does the scan camera ride with the cart? A picture, the cart 0.5 m on, a picture, the cart back, a picture.
usage: python3 scripts/trials/cart_camera.py OUT_DIR"""
import asyncio
import sys
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from kit.client import Scene  # noqa: E402
from kit.scene import DATA  # noqa: E402


async def main(out):
    s, ims = await Scene.connect(), []
    out.mkdir(parents=True, exist_ok=True)
    await s.cmd("reset")
    x, y, z = DATA["cart"]["position"]
    for i, dx in enumerate((0, .5, 0)):
        await s.cmd("pause")                    # the trays on the cart go along
        await s.put("cart", (x + dx, y, z))
        for tray, (tx, ty, tz) in zip(("tray1", "tray2"), DATA["tray"]["on_cart"]):
            await s.put(tray, (tx + dx, ty, tz), quat=DATA["tray"]["quat"])
        await s.cmd("play")
        await s.rest(1)
        data = await s.picture("scan-camera")
        (out / f"cart_{i}.jpg").write_bytes(data)
        ims.append(cv2.resize(cv2.imdecode(np.frombuffer(data, np.uint8), 1), (640, 480)))
        print("cart at", [round(v, 4) for v in (await s.pose("cart"))[0]], flush=True)
    diff = [float(np.abs(ims[a].astype(float) - ims[b]).mean()) for a, b in ((0, 1), (0, 2))]
    print(f"mean picture difference: moved {diff[0]:.1f}, back {diff[1]:.1f} (of 255)")
    await s.close()


asyncio.run(main(Path(sys.argv[1])))
