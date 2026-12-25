"""Language-neutral notation and worked postconditions for the English reference."""

from tools.isa_manual import LONG, ROWS

# Every entry starts from the same boundary. These are independently authored
# expectations, checked against execution in isa_diff.
FIXTURE = (
    "PC 0000, ACC 12, W1/W2 0/1, PAGE 01, EA 0043, BANK 0. "
    "RAM bytes 01, unused ROM bytes 2A, top continuation 1234 in slot 1. "
    "IN 34, OUT and DEVICE 00, request high, IO times out. All numbers are hexadecimal."
)

# Inputs, updates, W1/W2, PC override, result in the common fixture.
SPECIAL = {
    "CALL13": (
        "BANK SP",
        "SP ← (SP + 1) mod 16; STACK[new SP] ← next(PC,2)",
        "= =",
        "BANK ‖ target13",
        "PC=1234 SP=2 TOP=0002",
    ),
    "RET": ("SP STACK", "BANK ← top[13]; SP ← (SP − 1) mod 16", "= =", "old top", "PC=1234 SP=0"),
    "XORI": ("ACC", "ACC ← a XOR i", "Z ?¹", "", "ACC=00 W=10"),
    "ANDI": ("ACC", "ACC ← a AND i", "Z ?¹", "", "ACC=02 W=00"),
    "ORI": ("ACC", "ACC ← a OR i", "Z ?¹", "", "ACC=92 W=00"),
    "ADDI": ("ACC", "ACC ← a + i", "C4 C8", "", "ACC=00 W=11"),
    "TABLE": ("ACC ROM", "ACC ← ROM[page(PC) ‖ a]", "? ?", "", "ACC=2A"),
    "PAGE": ("ACC", "PAGE ← a; ACC ← 0", "? ?", "", "PAGE=12 ACC=00"),
    "BANK": ("PC", "BANK ← complement(PC[13]) in reconstruction", "= =", "", "BANK=1"),
    "XCHG": ("ACC IN", "OUT ← a; ACC ← IN; IN ← 0 in reconstruction", "= =", "", "OUT=12 ACC=34 IN=00"),
    "POLL": ("request", "ACC ← 0 in reconstruction", "1 request", "", "ACC=00 W=11"),
    "IO": (
        "ACC OUT DEVICE",
        "issue(a, OUT); if a=0 select OUT; ACC ← status; IN ← reply if present",
        "answer 0",
        "",
        "ACC=00 W=00",
    ),
    "JMP": ("PC", "Preserve ACC", "= =", "page(PC) ‖ i", "PC=0034"),
    "DISPATCH": (
        "ACC ROM",
        "BANK ← i[5]; ACC ← 0",
        "? ?",
        "i ‖ ROM[next(PC,2+a)]",
        "ACC=00 PC=232A BANK=1",
    ),
    "BCDADD": (
        "ACC D O",
        "D ← decimal(D + O + round); EA ← (a[3] ? F0h : 70h) + 7 − a[2:0]; ACC ← 0",
        "DC4 DC8",
        "",
        "D0=02 ACC=00 W=00",
    ),
    "BCDSUB": (
        "ACC D O",
        "D ← decimal(D − O − round); EA ← (a[3] ? F0h : 70h) + 7 − a[2:0]; ACC ← 0",
        "NB4 NB8¹",
        "",
        "D0=00 ACC=00 W=11",
    ),
}
FORM = {
    "call": "target13",
    "imm": "i",
    "direct": "[i]",
    "branch": "i",
    "page": "page6",
    "short": "Aj",
    "indirect": "[Aj]",
    "reg": "Bj",
    "small": "K",
    "none": "",
}


def entry(row):
    name, form = row["mnemonic"], row["form"]
    if name in SPECIAL:
        return SPECIAL[name]
    if form == "branch":
        cond = {"BNW1": "¬W1", "BW1": "W1", "BW2": "W2"}[name]
        return (
            cond.strip("¬"),
            "ACC ← 0",
            "= =",
            f"{cond} ? page(PC) ‖ i : next(PC,2)",
            ("ACC=00 PC=0002" if name == "BW1" else "ACC=00 PC=0034"),
        )
    sub = name.startswith("SUB")
    sign, flags = ("−", "NB4 NB8") if sub else ("+", "C4 C8")
    if form == "small":
        if name.endswith(".ST"):
            return (
                "ACC EA",
                f"EA ← lo8(EA); RAM[new EA] ← a {sign} K; ACC ← 0",
                flags,
                "",
                ("ACC=00 M=0F W=01" if sub else "ACC=00 M=15 W=00"),
            )
        return "ACC", f"ACC ← a {sign} K", flags, "", ("ACC=0F W=01" if sub else "ACC=15 W=00")
    addr = {"direct": "i", "reg": "20h+j", "short": "18h+j", "indirect": "PAGE ‖ RAM[18h+j]"}[form]
    inputs = "ACC" + (" PAGE RAM" if form == "indirect" else "")
    lane = "[7:4]" if name.endswith(".H") else "[3:0]" if name.endswith(".L") else ""
    cell = f"RAM[new EA]{lane}"
    if name.startswith("ST"):
        result = {"": "12", "[7:4]": "21", "[3:0]": "02"}[lane]
        return (
            inputs + (" RAM" if lane and form != "indirect" else ""),
            (f"EA ← {addr}; {cell} ← {'lo(a)' if lane else 'a'}; ACC ← 0"),
            "= =",
            "",
            f"ACC=00 M={result}",
        )
    result = "12" if name.endswith(".H") else ("11" if sub else "13")
    return (
        inputs if form == "indirect" else inputs + " RAM",
        f"EA ← {addr}; ACC ← a {sign} {cell}",
        flags,
        "",
        (f"ACC={result} W=" + ("11" if sub else "00")),
    )


def entries():
    for row in ROWS:
        reads, effect, flags, pc, result = entry(row)
        length = 1 + (row["form"] in LONG)
        yield dict(
            row,
            reads=reads,
            effect=effect,
            flags=flags,
            pc=pc or f"next(PC,{length})",
            result=result,
            length=length,
            syntax=(row["mnemonic"] + " " + FORM[row["form"]]).strip(),
        )
