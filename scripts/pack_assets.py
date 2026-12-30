"""Pack assets/ into an archive for the module, with nothing in it about who packed it. The same files give the same tar inside; the compressed
bytes, and so the hash, can differ between Python versions.
usage: python3 scripts/pack_assets.py OUT.tar.gz
To run a changed scene: upload the archive to your own organization
  viam packages upload --path OUT.tar.gz --org-id ORG --name surgical-kitting-assets --version 0.0.1 --type archive
and build the config with --org ORG --version 0.0.1."""
import gzip
import hashlib
import sys
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ALLOWED = {".usda", ".png", ".urdf"}


def pack(path):
    files = sorted(p for p in (ROOT / "assets").rglob("*") if p.is_file())
    odd = [str(p) for p in files if p.suffix not in ALLOWED]
    assert files and not odd, f"only {sorted(ALLOWED)} belong in assets/: {odd}"

    def clean(t):
        t.uid = t.gid = 0
        t.uname = t.gname = ""
        t.mtime = 0
        t.mode = 0o644
        return t
    with open(path, "wb") as f, gzip.GzipFile(filename="", mode="wb", fileobj=f, mtime=0) as z, tarfile.open(fileobj=z, mode="w") as tar:
        for p in files:
            tar.add(p, arcname=str(p.relative_to(ROOT / "assets")), filter=clean)
    return len(files)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    n = pack(sys.argv[1])
    data = Path(sys.argv[1]).read_bytes()
    print(n, "files,", len(data), "bytes, sha256", hashlib.sha256(data).hexdigest())
