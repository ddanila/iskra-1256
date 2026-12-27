"""Measure fixed point escape counts on two 256-pixel strips."""

from ..fast.mandelbrot import grid, hand, measure as native
from .profile import measure, OUT
from .language import Program

STRIP = """byte pixels[256]
proc main(ci: word)
 byte k=0
 for row=0 to 7
  word cr=57536
  for col=0 to 31
   word x=0
   word y=0
   byte count=0
   repeat
    word xy=qmul(x,y)
    x=qmul(x,x)-qmul(y,y)+cr
    y=xy+xy+ci
    count+=1
    word outside=norm(x,y)
   until outside != 0 or count == 32
   if outside == 0
    count=0
   end
   pixels[k]=count
   k+=1
   cr+=384
  end
  ci+=512
 end
end"""


def mandelbrot(engine):
    p = Program(STRIP)
    pixels = b""
    ticks = 0
    for start in (61696, 256):
        stats, ram = measure(p, engine, p.memory((start,)), OUT / f"strip-{start}")
        pixels += ram[512:768]
        ticks += stats["ticks"]
    if pixels != grid():
        raise ValueError("fixed-point escape count mismatch")
    return dict(
        ticks=ticks,
        asm=hand()["ticks"],
        native=native()[0]["ticks"],
        bytes=stats["bytes"],
    )


def decimal(engine, baseline):
    rows = {}
    for op, name in [("+", "BCDADD"), ("-", "BCDSUB")]:
        p = Program(f"proc main(a: decimal,b: decimal): decimal\nreturn a{op}b\nend")
        row = {
            k: v["ticks"] for k, v in baseline[name].items() if k in ("asm", "П7", "O2")
        }
        stats, ram = measure(p, engine, p.memory((12345, 6789)), OUT / name)
        result = ram[256 + p.result : 264 + p.result][::-1].hex()
        if int(result) != (19134 if op == "+" else 5556):
            raise ValueError(name)
        row[engine] = stats["ticks"]
        rows[name] = row
    return rows
