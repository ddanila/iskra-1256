"""Portable bytecode layouts, verifier and independent execution oracle."""

from .language import BASE, STACK, Mark, OPS, COMPARE

ENGINES = ("register", "stack", "threaded", "fused", "stack-fused", "hybrid")
ARITH = tuple(OPS.values())
BRANCH = tuple(o + "j" for o in COMPARE)
COMMON = {
    "halt": 0,
    "mov": 2,
    "read": 3,
    "write": 3,
    "jump": 1,
    "zero": 2,
    "call": 2,
    "ret": 1,
    "bcdadd": 3,
    "bcdsub": 3,
    "input": 1,
    "output": 1,
    **dict.fromkeys(BRANCH, 3),
}
WIDE = ("movw", *(o + "w" for o in ARITH), "qmul", "norm", "slt")
FUSED = {"up": 3, "down": 3, "plus": 2, "minus": 2, "sumat": 3, "copyat": 3, "mac": 3}


def layout(engine):
    if engine not in ENGINES:
        raise ValueError("unknown engine")
    spec = COMMON.copy()
    if engine.startswith("stack"):
        spec.update(push=1, pop=1)
        spec.update(dict.fromkeys(ARITH, 0))
    else:
        spec.update(dict.fromkeys(ARITH, 3))
    if "fused" in engine or engine == "hybrid":
        spec.update(FUSED)
    spec.update(dict.fromkeys(WIDE, 3))
    spec["movw"] = 2
    return spec


def lower(p, engine):
    rows = p.rows
    targets = set(p.labels.values())
    offsets = {}
    out = []
    stack = engine.startswith("stack")
    i = pc = 0
    while i < len(rows):
        line, op, args = rows[i]
        offsets[i] = pc
        n = 1
        future = [
            (o, a)
            for j, (_, o, a) in enumerate(rows[i + 1 : i + 3], i + 1)
            if j not in targets
        ]
        a, b = (
            rows[i + 1][1:] if i + 1 < len(rows) and i + 1 not in targets else ("", ())
        )
        if "fused" in engine or engine == "hybrid":
            if (
                op == "eqj"
                and a in ("add", "sub")
                and len(future) == 2
                and future[1][0] == "jump"
                and b == (args[0], args[0], p.constants.get(1))
                and p.labels[args[2]] == i + 3
            ):
                op, args, n = (
                    ("up" if a == "add" else "down"),
                    (*args[:2], future[1][1][0]),
                    3,
                )
            elif (
                op in COMPARE
                and a == "zero"
                and b[0] == args[0]
                and p.temporary(args[0])
            ):
                op, args, n = (
                    dict(eq="nej", ne="eqj", gt="lej", lt="gej", ge="ltj", le="gtj")[
                        op
                    ],
                    (*args[1:], b[1]),
                    2,
                )
            elif op in ("add", "sub") and args[0] == args[1]:
                op, args = ("plus" if op == "add" else "minus"), (args[0], args[2])
            elif (
                op in ("read", "mul")
                and a == "add"
                and b[0] == b[1]
                and b[2] == args[0]
                and p.temporary(args[0])
            ):
                op, args, n = ("sumat" if op == "read" else "mac"), (b[0], *args[1:]), 2
            elif (
                op == "read"
                and a == "write"
                and args[2] == b[1]
                and args[0] == b[2]
                and p.temporary(args[0])
            ):
                op, args, n = "copyat", (b[0], args[1], b[1]), 2
        seq = [(op, args)]
        if stack and op in ARITH:
            d, x, y = args
            seq = [("push", (x,)), ("push", (y,)), (op, ()), ("pop", (d,))]
        elif stack and op == "mov":
            seq = [("push", (args[1],)), ("pop", (args[0],))]
        for name, params in seq:
            out.append((pc, line, name, params))
            pc += 1 + len(params)
        i += n
    if pc > BASE:
        raise ValueError(f"{engine} bytecode exceeds {BASE} bytes ({pc})")
    spec = layout(engine)
    code = bytearray()
    listing = []
    for at, line, op, args in out:
        values = [offsets[p.labels[x]] if isinstance(x, Mark) else x for x in args]
        assert spec[op] == len(values)
        code.extend([list(spec).index(op), *values])
        listing.append((at, line, op, values))
    verify(code, engine)
    return bytes(code), listing


def verify(code, engine):
    spec = layout(engine)
    if not 0 < len(code) <= BASE:
        raise ValueError("invalid length")
    starts = set()
    branches = []
    pc = depth = 0
    while pc < len(code):
        if depth == 0:
            starts.add(pc)
        if code[pc] >= len(spec):
            raise ValueError("unknown opcode")
        o = list(spec)[code[pc]]
        pc += 1
        a = code[pc : pc + spec[o]]
        if len(a) != spec[o]:
            raise ValueError("truncated operation")
        pc += len(a)
        if o in (*BRANCH, "up", "down", "zero", "jump", "call"):
            branches.append(a[-1])
            a = a[:-1]
        for j, x in enumerate(a):
            if (
                (o in ("read", "sumat") and j == 1)
                or (o == "write" and j == 0)
                or (o == "copyat" and j < 2)
            ):
                if not 2 <= x < 16:
                    raise ValueError("array page")
            elif o.startswith("bcd") and x + 8 > STACK:
                raise ValueError("decimal slot")
            elif not BASE <= x < STACK or x % 2:
                raise ValueError("invalid slot")
        if o == "push":
            depth += 1
        elif o == "pop":
            depth -= 1
        elif engine.startswith("stack") and o in ARITH:
            if depth < 2:
                raise ValueError("stack underflow")
            depth -= 1
        elif depth:
            raise ValueError("unbalanced expression")
        if not 0 <= depth <= 256 - STACK:
            raise ValueError("stack overflow")
    if depth or o not in ("halt", "ret") or any(x not in starts for x in branches):
        raise ValueError("invalid branch or termination")


def compute(op, x, y):
    if op in ("div", "mod") and not y:
        raise ValueError("division by zero")
    if op in ("norm", "qmul", "slt"):
        x, y = ((n ^ 32768) - 32768 for n in (x, y))
        if op == "norm":
            return int(x * x + y * y > 4 << 24)
        if op == "slt":
            return int(x < y)
        return abs(x * y) // 4096 * (-1 if x * y < 0 else 1)
    return {
        "add": lambda: x + y,
        "sub": lambda: x - y,
        "mul": lambda: x * y,
        "div": lambda: x // y,
        "mod": lambda: x % y,
        "shl": lambda: x << y,
        "shr": lambda: x >> y,
        "band": lambda: x & y,
        "bor": lambda: x | y,
        "bxor": lambda: x ^ y,
        "lt": lambda: x < y,
        "gt": lambda: x > y,
        "eq": lambda: x == y,
        "ne": lambda: x != y,
        "le": lambda: x <= y,
        "ge": lambda: x >= y,
    }[op]()


def reference(p, initial):
    ram = bytearray(initial)
    bounds = dict(p.arrays.values())
    mem = memoryview(ram)[256:512]
    pc = 0

    def read(x):
        return mem[x] + 256 * mem[x + 1]

    for _ in range(2000000):
        _, op, args = p.rows[pc]
        pc += 1
        d, x, y = (*args, 0, 0, 0)[:3]
        if op == "halt":
            return ram
        if op == "call":
            mem[d] = pc
            pc = p.labels[x]
        elif op == "ret":
            pc = mem[d]
        elif op in BRANCH:
            if compute(op[:-1], mem[d], mem[x]):
                pc = p.labels[y]
        elif op == "jump":
            pc = p.labels[d]
        elif op == "zero":
            if not mem[d]:
                pc = p.labels[x]
        elif op == "read":
            if mem[y] >= bounds[x]:
                raise ValueError("array bound")
            mem[d] = ram[x * 256 + mem[y]]
        elif op == "write":
            if mem[x] >= bounds[d]:
                raise ValueError("array bound")
            ram[d * 256 + mem[x]] = mem[y]
        elif op == "mov":
            mem[d] = mem[x]
        elif op.startswith("bcd"):

            def decimal(i):
                return int(bytes(mem[i : i + 8][::-1]).hex())

            v = compute(op[3:], decimal(x), decimal(y)) % 10**16
            mem[d : d + 8] = bytes.fromhex(f"{v:016d}")[::-1]
        elif op in WIDE:
            value = (
                read(x)
                if op == "movw"
                else compute(op.removesuffix("w"), read(x), read(y))
            )
            mem[d] = value & 255
            if op.removesuffix("w") not in COMPARE:
                mem[d + 1] = value >> 8 & 255
        elif op in ARITH:
            mem[d] = compute(op, mem[x], mem[y]) & 255
        else:
            raise ValueError("I/O requires device replay")
    raise ValueError("budget")
