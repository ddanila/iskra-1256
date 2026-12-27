"""Tail loops with two live byte operands. The final result shares a cell."""


def tail_loop(c, body):
    if len(body) < 2 or c.proc.result != "byte":
        return False
    line, loop = body[-2]
    ret = body[-1][1]
    if loop[0] != "while" or ret[0] != "return" or not isinstance(ret[1], str):
        return False
    _, test, steps, _ = loop

    def reg(name):
        t, v = c.lookup(name)
        return (
            v[0]
            if t == "byte"
            and name not in c.global_env
            and isinstance(v[0], str)
            and len(v[0]) == 2
            else None
        )

    a = ret[1]
    x = reg(a)
    if not x or c.result != (x,):
        return False
    start, yes, again = c.label(), c.label(), c.label()
    match test, [s for _, s in steps]:
        case (
            ("<>" | ">", str(n), 0),
            [
                ("decl", str(tmp), "byte", None, ("+", left, str(b))),
                ("set", dest, rhs),
                ("set", second, src),
                ("set", counter, ("-", dec, 1)),
            ],
        ):
            if (left, dest, rhs, second, src, counter, dec) != (a, a, b, b, tmp, n, n):
                return False
            y, k = reg(b), reg(n)
            if not all((y, k, reg(tmp))) or len({a, b, n, tmp}) != 4:
                return False
            c.block(body[:-2])
            c.line = line
            c.mark(start)
            c.emit("ADD " + k, "SUBK.ST 1", "BW2 " + yes, "JMP " + c.exit)
            c.mark(yes)
            c.line = steps[0][0]
            c.emit("ADD " + x, "ADD " + y, "ST " + x)
            lo, hi = c.label(), c.label()
            c.mark(lo)
            c.line = steps[-1][0]
            c.emit("ADD " + k, "SUBK.ST 1", "BW2 " + again)
            c.move((x,), (y,))
            c.emit("JMP " + c.exit)
            c.mark(again)
            c.line = steps[0][0]
            c.emit("ADD " + x, "ADD " + y, "ST " + y)
            c.mark(hi)
            c.emit("JMP " + start)
            c.decisions.append("paired register rotation")
            c.hidden.update([n, b, tmp])
            c.rotated = (a, b, lo, hi)
            c.pair_start = start
        case (("<>", left, str(b)), [("if", cond, [(l, first)], [(r, second)])]):
            if (
                left != a
                or a == b
                or cond != (">", a, b)
                or first != ("set", a, ("-", a, b))
                or second != ("set", b, ("-", b, a))
            ):
                return False
            y = reg(b)
            if not y:
                return False
            c.block(body[:-2])
            tmp = c.scratch()[0]
            c.line = line
            c.mark(start)
            c.emit("ADD " + x, "SUB " + y, "ST " + tmp, "BW2 " + yes)
            c.line = r
            c.emit("ADD " + y, "SUB " + x, "ST " + y, "JMP " + start)
            c.line = steps[0][0]
            c.mark(yes)
            c.emit("ADD " + tmp, "XORI 0", "BW1 " + c.exit)
            c.line = l
            c.move((x,), (tmp,))
            c.emit("JMP " + start)
            c.decisions.append("reuse trial difference")
        case _:
            return False
    return True
