"""Look for a completed cold session near a bounded or guarded TABLE read."""

from . import trainer_keyboard_routes as keyboard
from .decimal_witness import probe
from .rtl_search import minimize
from .trainer_rom import require
from .trainer_symbolic_probe import OUT, batch, save, trace
from .trainer_symbolic_slice import CONTACTS, predict


def changes(keys, pos):
    for code in sorted(CONTACTS):
        value = f"{code:02x}"
        if len(keys[pos - 1]) == 2 and value != keys[pos - 1]:
            yield keys[: pos - 1] + [value] + keys[pos:]


def waiting(reader, slot, variants, limit):
    trials = [(v, limit) for v in variants]
    if not trials:
        return
    for (keys, _), (status, n, _, hits, _) in zip(
        trials, batch(reader, trials), strict=True
    ):
        if status == "wait" and slot in hits:
            yield keys, n, hits[slot]


def clean(keys):
    # A cheap rejection filter only. The mandatory circuit comparison below
    # also covers missing terminal output, timeouts and later invalid digits.
    return probe(keys) is None


def paired(reader, slot, keys, first, second, limit):
    require(1 <= first < second <= len(keys), "bad contact positions")
    singles = sorted(
        waiting(reader, slot, changes(keys, first), limit), key=lambda x: x[1]
    )
    for seed, _, _ in singles:
        for v, _, _ in waiting(reader, slot, changes(seed, second), limit):
            if clean(v):
                return v
    raise ValueError("no completed pair")


def finish(reader, slot, keys, limit):
    ((v, n, hit),) = waiting(reader, slot, [keys], limit)
    h = {
        "id": f"{slot:04x}",
        "contacts": v,
        "retired": n,
        "events": [[hit[0], "L", slot, reader]],
    }
    verified = keyboard.compare(h)
    require(verified["events"] == h["events"], "wrong reader")
    return verified, hit


def extend(reviewed):
    """Continue each bounded recording unedited. Require an actual circuit wait."""
    report = {}
    for name, h in reviewed.items():
        if h["retired"]:
            continue
        end = max(event[0] for event in h["events"])
        status, n, *_ = batch(0x59, [(h["contacts"], end + 500000)])[0]
        record = {"functional": status, "steps": n}
        if status == "wait":
            try:
                candidate = keyboard.compare({**h, "retired": n})
            except ValueError as exc:
                detail = exc.args[0]
                if (
                    not isinstance(detail, tuple)
                    or detail[0] != "model disagreement"
                    or not detail[2]
                ):
                    raise
                record["circuit_stop"] = detail[2]
            else:
                require(candidate["events"] == h["events"], "changed reader")
                record["completed"] = candidate
        report[name] = record
    save(OUT / "extensions.json", report)


def reproduce():
    reviewed = {h["id"]: h for h in keyboard.reviewed()}
    extend(reviewed)
    reader = 0x59
    limit = 3400000
    original = reviewed["0040"]["contacts"][:58]
    seed = paired(reader, 75, original, 57, 58, limit)

    def keep(v):
        return bool(next(waiting(reader, 75, [v], limit), None)) and clean(v)

    keys = minimize(seed, keep)
    first, hit = finish(reader, 75, keys, limit)
    results = [first]
    t = trace(reader, [75, "pair", *hit], 1024, contacts=keys)
    require(predict(t["nodes"], {}) == 75, "inconsistent repaired trace")
    for slot in (76, 77):
        for pos in t["positions"]:
            variants = (
                v
                for v in changes(keys, pos)
                if predict(t["nodes"], {pos: int(v[pos - 1], 16)}) == slot
            )
            v = next(
                (k for k, _, _ in waiting(reader, slot, variants, limit) if clean(k)),
                None,
            )
            if v:
                results.append(finish(reader, slot, v, limit)[0])
                break
        else:
            raise ValueError(f"no predicted neighbor for {slot:04x}")
    for h in results:
        require(h == reviewed[h["id"]], "changed completed replay")
    save(OUT / "refined.json", {"pair": seed, "sessions": results})


if __name__ == "__main__":
    reproduce()
