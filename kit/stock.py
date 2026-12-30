"""Orders and stock: which pouch lies where, and what its label says."""
import datetime
import random

from kit.scene import BINS, DATA, ITEMS, KITS, piles

TODAY = datetime.date.fromisoformat(DATA["today"])      # the day on which the stock's expiry dates are judged


def label_text(item, lot, expiry, serial):
    return f"{ITEMS[item]['ref']}/{lot}/X{expiry:%y%m%d}/S{serial:03d}"


def parse(text):
    """(item, lot, expiry, serial) of a pouch's code, or None if it is not one."""
    try:
        ref, lot, expiry, serial = text.split("/")
        item = next(k for k, v in ITEMS.items() if v["ref"] == ref)
        return item, lot, datetime.datetime.strptime(expiry, "X%y%m%d").date(), int(serial[1:])
    except (ValueError, StopIteration, AttributeError):
        return None


def orders(kits):
    """One order per kit, numbered; its tray, its shipping label and the code on that label."""
    assert 1 <= len(kits) <= 2, "the cart holds two trays: one or two orders"
    assert all(k in KITS for k in kits), f"kits are {', '.join(KITS)}"
    return [dict(id=f"KIT-{k}-{142 + i:06d}", kit=k, tray=f"tray{i + 1}", label=f"label{i + 1}") for i, k in enumerate(kits)]


def stock(seed=1, faults=(), need=2):
    """bin -> list of pouches (prop, item, code, pose), top one last. `faults` names prepared mistakes in the stock, see DATA['faults']."""
    out, all_piles = {}, piles()
    expiry = datetime.date.fromisoformat(DATA["good_expiry"])
    at = {DATA["faults"][f]: f for f in faults}
    for place, item in BINS.items():
        fault, r = at.get(place), random.Random(f"{seed}{place}")
        choice = [p for p in all_piles[place] if len(p) >= need + (2 if fault else 0)]
        full = [p for p in choice if len(p) > 5]
        pile = r.choice(full if full and r.random() > 1 / 12 else choice)      # now and then a nearly empty bin
        units = [dict(prop=f"{item}_{i + 1}", item=item, code=label_text(item, DATA["good_lot"], expiry, DATA["serials"][place] + i)) for i in range(len(pile))]
        if fault == "short":
            units = units[:1]
        elif fault == "empty":
            units = []
        elif fault:
            if fault == "duplicate":                  # the top two carry the same serial number
                units[1], units[-1] = units[-1], units[1]
                units[-2] = dict(DATA["fault_units"][fault])
            else:
                units[-1] = dict(DATA["fault_units"][fault])
        out[place] = [dict(u, pose=p) for u, p in zip(units, pile)]
    return out
