"""Does the score refuse every wrong kit, and for the right reason? Lays each case of place_kit.py and reads what score.py says.
usage: python3 scripts/trials/bad_kits.py [case ...]     The stock must be built with --faults expired,duplicate."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CASES = {                    # case -> what the refusing line must say
    "good": (), "missing": ("contents", "'missing': ['"), "extra": ("contents", "'count': 8}"), "wrong": ("contents", "'missing': ['scalpel']"),
    "expired": ("contents", "'x_expired': 'expired'"), "twice": ("contents", "'serial_twice': ['"), "tilted": ("pocket gauze", "'tilt': "), "no-insert": ("insert seated", "'off_mm': ")}


def run(*a):
    r = subprocess.run([sys.executable, *a], cwd=ROOT, capture_output=True, text=True)
    return r.returncode, r.stdout.splitlines(), r.stderr.splitlines()


good = 0
names = sys.argv[1:] or list(CASES)
for name in names:
    code, laid, err = run("scripts/place_kit.py", "--reset", "--order", "1", *(["--no-insert"] if name == "no-insert" else ["--bad", name] if name != "good" else []))
    if code or not any("lies in carton 1" in t for t in laid):
        print("FAIL", name, "| could not be laid:", (err or laid)[-1:], flush=True)
        continue
    _, lines, _ = run("scripts/score.py", "--order", "1")
    lines = [t.strip() for t in lines if "lid shut" not in t and "label" not in t]                # these two steps are not done here
    refused = [t for t in lines if t.startswith("NOT")]
    if name == "good":
        ok = not refused and any(t.startswith("ok   insert seated") for t in lines)
    else:
        rule, detail = CASES[name]
        ok = any(rule in t and detail in t for t in refused)
    good += ok
    print("PASS" if ok else "FAIL", name, "|", "; ".join(refused) or "nothing refused", flush=True)
print(good, "of", len(names))
sys.exit(good != len(names))
