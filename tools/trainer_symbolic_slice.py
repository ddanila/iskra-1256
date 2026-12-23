"""Finite-domain propagation along one recorded path. Missing edges stay concrete."""

from .trainer_rom import require, rom

CONTACTS = tuple(i + s for i in range(107) for s in (0, 128))


def predict(nodes, changes):
    """Propagate changed keyboard data over the recorded dependency DAG.

    An omitted dependency is fixed at its measured value. Reject changed
    branch decisions and pointer addresses. Only cold replay validates a model.
    """
    image = rom()
    outputs = {}
    stores = {}
    flags = {}
    inputs = {}
    last = max(nodes)
    for n, r in sorted(nodes.items()):
        pc, op = r["pc"], r["op"]
        if op in (0x33, 0x37, 0x38, 0x39, 0x3D, 0x3E):
            op ^= 8
        if op == 0x29 and r["mask"] == 255:
            inputs[n] = changes.get(r["contact"], r["output"])
        if op == 0x27:
            outputs[n] = inputs.get(r["acc"], r["after"])
            continue
        if 0x2C <= op <= 0x2E:
            bit = 2 if op == 0x2E else 1
            if (flags.get(r["flags"], r["prior"]) ^ r["prior"]) & bit:
                return None
            continue
        if op in (0x28, 0x29, 0x35, 0x36) or op < 32:
            continue
        a = outputs.get(r["acc"], r["before"])
        if op == 0x26:
            outputs[n] = image[pc & 0xFF00 | a]
            continue
        if op == 0x30:
            if n == last:
                return (pc & 0xFF00) | ((pc + 2 + a) & 255)
            if a != r["before"]:
                return None
            continue
        if op == 0x3F:
            if a != r["before"]:
                return None
            continue
        b = r["value"]
        mask = r["mask"]
        if r["ptr"] or (
            r["address"]
            and op >= 0x40
            and op & 8
            and op >> 4 not in (4, 8, 12)
            and not 0x58 <= op <= 0x6F
        ):
            for edge, bits in (("ptr", 15), ("address", 240)):
                if (stores.get(r[edge], r["cell"]) ^ r["cell"]) & bits:
                    return None
        if op == 0x25 or op >= 0xC0:
            stores[n] = a if mask == 255 else (a & 15) << (4 if mask == 240 else 0)
            continue
        if op in (0x20, 0x21, 0x22, 0x23):
            b = image[(pc & 0xFF00) | ((pc + 1) & 255)]
        if op in (0x20, 0x21, 0x22):
            y = (a ^ b, a & b, a | b)[op - 32]
            carry = (op == 32 and a + b >= 256) or (op == 33 and a + (a & ~b) >= 256)
            outputs[n] = y
            flags[n] = int(y == 0) + 2 * carry
            continue
        kstore = 0x58 <= op < 0x60
        if kstore or 0x68 <= op < 0x70:
            b = 1 + (op & 3)
            minus = not op & 4
        elif op == 0x23 or op == 0x24 or op >= 0x40:
            if op != 0x23:
                b = (stores.get(r["low"], b) & 15) | (stores.get(r["high"], b) & 240)
                b = (b & mask) >> (4 if mask == 240 else 0)
            minus = 0x40 <= op < 0x80
        else:
            continue
        y = (a - b if minus else a + b) & 255
        flags[n] = (
            int((a & 15) >= (b & 15)) + 2 * (a >= b)
            if minus
            else int((a & 15) + (b & 15) >= 16) + 2 * (a + b >= 256)
        )
        if kstore:
            stores[n] = y
        else:
            outputs[n] = y
    end = nodes[max(nodes)]
    return (end["pc"] & 0xFF00) | outputs.get(end["acc"], end["before"])


def proposals(t, keys, targets, limit):
    """Try symbolic solutions first, then deterministic substitutions at the slice."""
    require(predict(t["nodes"], {}) == t["event"][0], "inconsistent slice")
    edits = []
    for pos in t["positions"]:
        original = keys[pos - 1]
        if len(original) != 2:
            continue
        for code in CONTACTS:
            if code == int(original, 16):
                continue
            prediction = (
                predict(t["nodes"], {pos: code}) if pos in t["keyboard"] else None
            )
            rank = 0 if prediction in targets else 1 if code < 10 else 2
            edits.append((rank, code, pos, prediction))
    for _rank, code, pos, prediction in sorted(edits)[:limit]:
        variant = keys.copy()
        variant[pos - 1] = f"{code:02x}"
        yield variant, prediction
