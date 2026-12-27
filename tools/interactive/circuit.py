"""Load small RAM fixtures via ordinary instructions before circuit replay."""

from .. import assembler
from ..fast.trace import compare
from .engine import source
from .bytecode import lower
from .profile import run
from .language import Program


def replay(engine, src, args, expected):
    p = Program(src)
    code, _ = lower(p, engine)
    ram = p.memory(args)
    ram[256 : 256 + len(code)] = code
    init = "init:\nADDK 1\nPAGE\n"
    for i, x in enumerate(ram[256:512]):
        if x:
            init += f"ADDI {i}\nST A0\nADDI {x}\nST [A0]\n"
    asm = (
        source(engine).replace("CALL run", "ST A0\nCALL init\nCALL run")
        + "\n.org 7936\n"
        + init
        + "RET\n"
    )
    data, kind, _, _, names = assembler.assemble(asm)
    stats, out, _ = run((data, kind, names), bytes(4096))
    if out[p.result + 256] != expected:
        raise ValueError("fixture result")
    image = dict(bytes=data, kind=kind, debug=dict(kib=4, initial={}, pcs={}))
    trace = compare(image, stats["instructions"] + 5)
    if trace["firstDifference"] or trace["pcs"][-1] != names["DONE"]:
        raise ValueError((trace["firstDifference"], trace["pcs"][-3:]))
    return dict(image=trace["image"], retirements=len(trace["pcs"]), result=expected)


def keyboard(image, keys, screen):
    """Drive contacts by retirement number, including through busy POLL loops."""
    import subprocess
    from ..console import display
    from ..circuit import OUT

    schedule = ["continuous"]
    due = 200
    for key in keys:
        schedule.append(f"{due} {key:02x}")
        due += 9000 if key in (0x26, 0x4D) else 220
    data = image[0] + image[1] + ("\n".join(schedule) + "\n").encode()

    def trace(model):
        return subprocess.check_output(
            [OUT / ("library-" + model), "0", "0", "0", "4", str(due), "1", "0", "0"],
            input=data,
            timeout=120,
        )

    reference = trace("reference")
    if reference != trace("edge"):
        raise ValueError("keyboard circuit mismatch")
    output = bytes(
        int(row.split()[2], 16)
        for row in reference.splitlines()
        if row.startswith(b"D ")
    )
    if display(output) != screen or not reference.endswith(
        f"S {due} budget\n".encode()
    ):
        raise ValueError("incomplete circuit keyboard session")
    return dict(retirements=due, schedule=schedule)
