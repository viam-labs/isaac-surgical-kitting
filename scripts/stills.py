"""Save a picture from each camera. usage: python3 scripts/stills.py OUT_DIR [camera ...]"""
import asyncio
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from kit.client import Scene  # noqa: E402


async def main(out, names):
    s = await Scene.connect()
    out.mkdir(parents=True, exist_ok=True)
    for n in names or [c["name"] for c in json.loads((ROOT / "machine.json").read_text())["components"] if c["api"].endswith("camera")]:
        (out / f"{n}.jpg").write_bytes(await s.picture(n))
        print(out / f"{n}.jpg", flush=True)
    await s.close()


if __name__ == "__main__":
    asyncio.run(main(Path(sys.argv[1]), sys.argv[2:])) if len(sys.argv) > 1 else sys.exit(__doc__)
