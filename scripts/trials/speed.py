"""Real-time factor with the cameras asleep, and while one is read as fast as it answers. usage: python3 scripts/trials/speed.py [camera]"""
import asyncio
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from kit.client import Camera, Scene  # noqa: E402


async def main(name):
    s = await Scene.connect()
    cam = Camera.from_robot(s.machine, name)
    for reading in (False, True):
        await asyncio.sleep(2)
        t, w, n = await s.now(), time.time(), 0
        while time.time() - w < 15:
            if reading:
                await cam.get_images()
                n += 1
            else:
                await asyncio.sleep(.5)
        print(f"{name} read {n / 15:.1f} times a second:" if reading else "cameras asleep:", f"real-time factor {(await s.now() - t) / (time.time() - w):.2f}", flush=True)
    await s.close()


asyncio.run(main(sys.argv[1] if len(sys.argv) > 1 else "shelves-camera"))
