"""Offline bounded instruction selection. No memory writes or device effects."""

from itertools import product
from .rules import PRODUCTS, IMMEDIATES
from .flow import TIMES


def evaluate(seq, x, y, acc=0):
    # Every candidate writes both flags before either can be observed.
    # Register operands retain their address for a following K.ST.
    retained = None
    for op in seq:
        code, v = op.split()
        if v in ("X", "Y"):
            retained = v
            b = x if v == "X" else y
        else:
            b = int(v)
        if code.startswith("SUB"):
            w1, w2 = (acc & 15) >= (b & 15), acc >= b
            acc = (acc - b) & 255
        elif code == "XORI":
            w2 = acc + b >= 256
            acc ^= b
            w1 = acc == 0
        else:
            w1, w2 = (acc & 15) + (b & 15) >= 16, acc + b >= 256
            acc = (acc + b) & 255
    return acc, w1, w2, retained


def best(target, alphabet, domain, budget, limit=4):
    probes = [(a, b, 0) for a, b in [(0, 0), (1, 3), (15, 15), (255, 2), (128, 128)]]

    def cost(seq):
        return sum(TIMES.get(op.split()[0], 20) for op in seq)

    candidates = (
        seq for n in range(1, limit + 1) for seq in product(alphabet, repeat=n)
    )
    for seq in sorted((s for s in candidates if cost(s) <= budget), key=cost):
        if all(evaluate(seq, *args) == target(*args) for args in probes) and all(
            evaluate(seq, *args) == target(*args) for args in domain()
        ):
            return seq
    raise ValueError("no selection within budget")


def main():
    for k, rule in PRODUCTS.items():

        def target(x, y, a, k=k):
            v = x * (k - 1) & 255
            return ((x + v) & 255, (v & 15) + (x & 15) >= 16, x + v >= 256, "X")

        selected = best(
            target,
            ["ADD X", "SUB X", "ADDK 1", "SUBK 1"],
            lambda: ((x, 0, 0) for x in range(256)),
            80,
        )
        if selected != rule:
            raise ValueError(selected)
        print(k, selected)
    for n, rule in IMMEDIATES.items():
        selected = best(
            lambda x, y, a, n=n: evaluate([f"ADDI {n}"], x, y, a),
            [f"SUBK {k}" for k in range(1, 5)],
            lambda: ((0, 0, a) for a in range(256)),
            26,
        )
        if selected != (rule,):
            raise ValueError(selected)
        print(n, selected)
    # Check the subtract-and-test idiom across both independent operands.
    compare = ("ADD X", "SUB Y", "XORI 0")
    print(
        "compare",
        best(
            lambda *args: evaluate(compare, *args),
            ["ADD X", "SUB X", "ADD Y", "SUB Y", "XORI 0"],
            lambda: ((x, y, 0) for x, y in product(range(256), repeat=2)),
            68,
        ),
    )


if __name__ == "__main__":
    main()
