"""Resident editor, statement compiler and expression translator."""

from .console_rom import TOKENS, LETTERS, opcode, COMPARE
from .demo import parts


def editor():
    yield (
        "entry",
        """ST A0
CALL clearall
go prompt""",
    )
    yield (
        "reset",
        """ANDI 0
go entry""",
    )
    yield (
        "clearall",
        """page 0
set A1 64
again:
set [A1]
inc A1
ne A1 128 again
page 15
set A1
clear:
set [A1]
inc A1
ne A1 0 clear
CALL clearvars
RET""",
    )
    yield (
        "clearvars",
        """set A1
set A2 1
loop:
page A2
zero:
set [A1]
inc A1
ne A1 0 zero
inc A2
ne A2 2 check
set A2 6
check:
ne A2 10 loop
page 1
set A1 168
set [A1] 1
inc A1 2
set [A1] 2
inc A1 2
set [A1] 255
set A1 114
set [A1] 255
inc A1
set [A1] 255
page 14
set A1 224
cleardec:
set [A1]
inc A1
ne A1 0 cleardec
RET""",
    )
    yield (
        "prompt",
        """set debug
set A7 128
CALL key
set err
set line
set immediate
eq B0 @<RUN> runall
eq B0 @STEP single
eq B0 @CONTINUE resume
eq B0 @<LIST> listing
eq B0 @<ERASE> erase
eq B0 @<MEM> memcmd
eq B0 @STOP idle
loop:
page 0
eq B0 @STOP idle
eq B0 15 more
eq B0 81 finish
ge A7 191 longline
set [A7] B0
inc A7
more:
CALL key
JMP loop
longline:
CALL key
ne B0 81 longline
set err 2
go reporterror
finish:
set [A7] 81
set cursor 128
CALL peek
eq token 81 idle
CALL command
go checkerr
idle:
go prompt
erase:
CALL clearall
go prompt
listing:
set fromline 1
set toline 199
CALL listall
go prompt
memcmd:
CALL memory
go prompt
runall:
set stepping
go restart
single:
set stepping 1
eq paused 0 freshstep
set stepping 2
JMP proceed
freshstep:
go restart
resume:
set stepping
eq paused 0 lost
proceed:
set paused
go dispatch
lost:
set err 9
go reporterror""",
    )
    yield (
        "checkerr",
        """eq err 0 again
go reporterror
again:
ne immediate 0 now
go prompt
now:
set saved stepping
set stepping
set mark current
set low ip
set high bank
set ip 176
set bank 1
go dispatch""",
    )
    yield (
        "reporterror",
        """say ?
set B0 err
set B1
CALL numberout
say _
set B0 line
set B1
CALL numberout
CALL newline
go prompt""",
    )
    yield (
        "command",
        """eq token @<BREAK> breakpoint
eq token @<LINE> range
ge token 10 instant
try linenum
set line lo
try edit
set valid
set paused
RET
instant:
eq token @IF bad
eq token @WHILE bad
eq token @FOR bad
eq token @REPEAT bad
set immediate 1
set opage 1
set offset 176
set nest 192
set routine
try statement
try eos
emit %halt
RET
breakpoint:
CALL advance
try linenum
try eos
set A2 lo
page 15
ADD [A2]
XORI 128
ST [A2]
RET
range:
CALL advance
try linenum
set fromline lo
set toline lo
ne token 30 single
CALL advance
try linenum
set toline lo
single:
try eos
lt toline fromline bad
CALL listall
RET
bad:
fail 1""",
    )
    yield (
        "linenum",
        """try numberin
ne hi 0 bad
eq lo 0 bad
ge lo 200 bad
RET
bad:
fail 3""",
    )
    yield (
        "lookup",
        """set A1 line
page 14
set A2 [A1]
page 15
ADD [A1]
ANDI 15
ST dest
RET""",
    )
    # Each source page contains packed records [line, contacts..., newline].
    yield (
        "edit",
        """CALL lookup
set old dest
set size
eq old 0 fresh
page old
set A3 A2
skip:
inc A3
ne [A3] 81 skip
inc A3
set BF A2
ADD A3
SUB BF
ST size
fresh:
eq token 81 remove
set BF cursor
ADD A7
SUB BF
ADDI 2
ST len
set dest 10
find:
page 0
set A4 dest 62

set B2 [A4]
ne dest old test
set BF size
ADD B2
SUB BF
ST B2
test:
ADD B2
ADD len
BW2 next
JMP fits
next:
inc dest
ne dest 14 find
fail 4
fits:
CALL delete
page 0
set A4 dest 62
set A2 [A4]
set [A4] [A4] len
set A1 line
page 14
set [A1] A2
page 15
ADD [A1]
ANDI 128
ADD dest
ST [A1]
page dest
set [A2] line
set A5 cursor
copy:
inc A2
page 0
set B3 [A5]
page dest
set [A2] B3
inc A5
ne B3 81 copy
RET
remove:
CALL delete
RET""",
    )
    yield (
        "delete",
        """eq old 0 done
page 0
set A4 old 62
set B4 [A4]
set BF size
ADD B4
SUB BF
ST [A4]
set B5 A2
page old
copy:
eq A3 B4 dir
set [A2] [A3]
inc A2
inc A3
JMP copy
dir:
set A1 line
page 15
set [A1]
set A1 1
loop:
page 15
ADD [A1]
ANDI 15
ST B6
ne B6 old next
page 14
lt [A1] B5 next
set BF size
ADD [A1]
SUB BF
ST [A1]
next:
inc A1
ne A1 200 loop
done:
RET""",
    )
    yield (
        "getsource",
        """CALL lookup
eq dest 0 done
set A7 128
copy:
page dest
inc A2
set B2 [A2]
page 0
set [A7] B2
inc A7
ne B2 81 copy
set cursor 128
CALL peek
done:
RET""",
    )
    yield (
        "listall",
        """set line fromline
loop:
CALL getsource
eq dest 0 next
set B0 line
set B1
CALL numberout
say _
chars:
CALL glyph
CALL advance
ne token 81 chars
CALL newline
next:
eq line toline done
inc line
JMP loop
done:
RET""",
    )
    yield "peek", "page 0\nset A6 cursor\nset token [A6]\nRET"
    yield "advance", "eq token 81 done\ninc cursor\nCALL peek\ndone:\nRET"
    yield "eos", "eq token 81 done\nfail 1\ndone:\nRET"
    yield (
        "numberin",
        """ge token 10 bad
set lo
set hi
loop:
lt hi 25 safe
ge hi 26 overflow
lt lo 153 safe
ge lo 154 overflow
ge token 6 overflow
safe:
set B0 lo
set B1 hi
CALL doubleword
ne B5 0 overflow
set B2 B0
set B3 B1
CALL doubleword
ne B5 0 overflow
CALL doubleword
ne B5 0 overflow
CALL fn_add
BW2 overflow
set B2 token
set B3
CALL fn_add
BW2 overflow
set lo B0
set hi B1
CALL advance
lt token 10 loop
RET
overflow:
fail 3
bad:
fail 1""",
    )
    yield "print", "ST B0\nCALL put\nRET"
    yield "newline", "ADDI 13\nCALL print\nADDI 10\nCALL print\nRET"
    old = dict(parts("hybrid"))
    yield (
        "numberout",
        "ST B9\n" + old["decimal"].split("ST B9\n")[1].replace("CALL newline\n", ""),
    )
    yield "digit", old["digit"].replace("low", "lsb").replace("BANK\nCALL13", "CALL")
    yield (
        "memory",
        """say FREE_
set B0
set B1 3
set B0 252
set B3
"""
        + "".join(f"set B2 end{i}\nCALL fn_sub\n" for i in range(4))
        + """CALL numberout
say _CODE_
set B0
set B1 4
eq valid 0 show
set B2 state
set B3 work 254
CALL fn_sub
show:
CALL numberout
say _DATA_1024
CALL newline
RET""",
    )
    # Letter conversion and keyword expansion use the same physical key map.
    for i, portion in enumerate([LETTERS[:13], LETTERS[13:]]):
        yield (
            f"letters{i}",
            "".join(
                f"ne token @{c} n{c}\nset result {2 * LETTERS.index(c)}\nRET\nn{c}:\n"
                for c in portion
            )
            + "RET",
        )
    yield "letter", "set result 255\nCALL letters0\nCALL letters1\nRET"
    yield "variable", "CALL letter\nne result 255 ok\nfail 1\nok:\nCALL advance\nRET"
    yield (
        "glyph",
        """ge token 10 other
ADD token
ADDI 48
CALL print
RET
other:
CALL letter
eq result 255 symbol
set B0 result
set B1
set B2 1
set B3
CALL fn_shr
ADD B0
ADDI 65
CALL print
RET
symbol:
CALL symbols0
RET""",
    )
    symbols = [
        (v, k)
        for k, v in TOKENS.items()
        if k not in LETTERS + "0123456789\n" and not k.endswith(">")
    ] + [(157, ">")]
    for i in range(0, len(symbols), 6):
        group = symbols[i : i + 6]
        yield (
            f"symbols{i}",
            "".join(f"ne token {v} s{v}\nsay {k}\nRET\ns{v}:\n" for v, k in group)
            + (f"CALL symbols{i + 6}\nRET" if i + 6 < len(symbols) else "say ?\nRET"),
        )


def compiler():
    yield (
        "restart",
        """set paused
set calls
set line
set current
CALL clearvars
page 1
ne valid 0 resetactive
CALL compile
eq err 0 cached
go reporterror
resetactive:
page 15
set A1 200
next:
ADD [A1]
ANDI 15
ST [A1]
inc A1 2
ne A1 252 next
cached:
set ip
set bank 2
go dispatch""",
    )
    yield (
        "compile",
        """set opage 2
set offset
set nest 192
set last 96
set routine
set A1 200
page 15
clear:
set [A1]
inc A1
ne A1 252 clear
set line 1
loop:
CALL getsource
eq dest 0 skip
set startp opage
set starto offset
emit %line line
try statement
try eos
skip:
inc line
ne line 200 loop
ne nest 192 bad
emit %halt
ne err 0 done
set valid 1
set work opage
set state offset
done:
RET
bad:
page 0
set A5 nest 255
set line [A5]
fail 5""",
    )
    yield (
        "beginop",
        """ST BE
ne err 0 done
lt offset 245 write
eq opage 1 full
eq opage 5 full
set A5 offset
page opage
set [A5] %next
set offset
inc opage
write:
set tmp opage
set tmp2 offset 1
ADD BE
CALL emit
done:
RET
full:
fail 6""",
    )
    yield (
        "emit",
        """ST BD
ne err 0 done
page opage
set A5 offset
set [A5] BD
inc offset
done:
RET""",
    )
    # Prefix table, including local escapes for immediate assignments.
    yield (
        "statement",
        """set temp 52
set stack
eq token @PRINT show
eq token @INPUT inputvar
eq token @KEY readkey
eq token @PUT putchar
eq token @= direct
eq token @DEC packdigits
eq token @DPRINT showdec
eq token @BCDADD badd
eq token @BCDSUB bsub
CALL control
RET
direct:
CALL advance
JMP printval
show:
CALL advance
printval:
try expression
emit %print lhs
RET
putchar:
CALL advance
try expression
emit %put lhs
RET
readkey:
CALL advance
try variable
emit %key result
RET
inputvar:
CALL advance
try variable
emit %input result
RET
packdigits:
CALL literalbcd
RET
showdec:
CALL advance
try decimalvar
emit %dprint result
RET
badd:
set arg %bcdadd
CALL bcd
RET
bsub:
set arg %bcdsub
CALL bcd
RET""",
    )
    yield (
        "bcd",
        """CALL advance
try decimalvar
set target result
try comma
try decimalvar
set first result
try comma
try decimalvar
emit arg target first result
RET""",
    )
    yield (
        "decimalvar",
        """try variable
ge result 8 bad
set result result result
set result result result 224
RET
bad:
fail 7""",
    )
    yield (
        "literalbcd",
        """CALL advance
try decimalvar
set target result
try equals
ge token 10 bad
set A1 cursor
digits:
CALL advance
lt token 10 digits
set BF A1
ADD cursor
SUB BF
ST B4
ge B4 17 bad
emit %dec target
set A1 cursor
set B5 8
loop:
page 0
set A2
eq B4 0 write
dec A1
ADD [A1]
ST.L A2
dec B4
eq B4 0 write
dec A1
ADD [A1]
ST.H A2
dec B4
write:
ADD A2
CALL emit
dec B5
ne B5 0 loop
RET
bad:
fail 3""",
    )
    yield "comma", "ne token 30 bad\nCALL advance\nRET\nbad:\nfail 1"
    yield (
        "control",
        """eq token @IF openif
eq token @ELSE otherwise
eq token @WHILE openwhile
eq token @REPEAT again
eq token @UNTIL closeuntil
eq token @FOR counted
eq token @END close
eq token @CALL invoke
eq token @PROC define
eq token @BYTE declare
CALL assign
RET
declare:
CALL advance
try variable
emit %byte result
RET
invoke:
ne immediate 0 bad
CALL advance
try variable
emit %call result
RET
define:
CALL defineproc
RET
openif:
set block @IF
CALL conditional
RET
openwhile:
set block @WHILE
CALL conditional
RET
otherwise:
CALL alternative
RET
again:
CALL advance
set block @REPEAT
set beginp opage
set begino offset
CALL pushframe
RET
closeuntil:
CALL advance
try popframe
ne block @REPEAT bad
try expression
emit %zero lhs begino beginp
RET
counted:
CALL forloop
RET
close:
CALL closeblock
RET
bad:
fail 5""",
    )
    yield (
        "assign",
        """try variable
set target result
eq token @[ indexed
try equals
try expression
lt lhs 52 plain
ge lhs 96 plain
page tmp
set A5 tmp2
set [A5] target
RET
plain:
emit %mov target lhs
RET
indexed:
try arraypage
set target array
CALL advance
try expression
set index lhs
try bracket
try equals
try expression
emit %write target index lhs
RET""",
    )
    for n, key in (("equals", "="), ("bracket", "]"), ("paren", ")")):
        yield n, f"ne token @{key} bad\nCALL advance\nRET\nbad:\nfail 1"
    yield (
        "arraypage",
        "".join(
            f"ne result {2 * i} n{i}\nset array {6 + i}\nRET\nn{i}:\n" for i in range(4)
        )
        + "fail 7",
    )


def expressions():
    # Climbing precedence, with one saved (prec, lhs, operator) per level.
    yield "expression", "set prec 1\nCALL parseexpr\nRET"
    yield (
        "parseexpr",
        """eq token @( group
eq token @- negate
eq token @NOT invert
ge token 10 name
try numberin
try literal
go moreexpr
group:
go grouping
negate:
set oper %sub
go unaryexpr
invert:
set oper %bxor
go unaryexpr
name:
try variable
set lhs result
eq token @[ getindex
go moreexpr
getindex:
try arraypage
set oper array
try saveexpr
CALL advance
set prec 1
try parseexpr
try restoreexpr
try bracket
try alloc
emit %read lhs oper rhs
go moreexpr
""",
    )
    yield (
        "grouping",
        """try saveexpr
CALL advance
set prec 1
try parseexpr
try restoreexpr
set lhs rhs
try paren
go moreexpr
""",
    )
    yield (
        "unaryexpr",
        """
try saveexpr
CALL advance
set prec 8
try parseexpr
try restoreexpr
try alloc
set first 112
eq oper %sub apply
set first 114
apply:
emit oper lhs first rhs
go moreexpr""",
    )
    yield (
        "moreexpr",
        """CALL operator
lt count prec done
try saveexpr
set prec count 1
CALL advance
try parseexpr
try restoreexpr
set first lhs
try alloc
emit oper lhs first rhs
go moreexpr
done:
RET""",
    )
    yield (
        "literal",
        """ne hi 0 large
set lhs 112
eq lo 0 done
set lhs 168
eq lo 1 done
set lhs 170
eq lo 2 done
set lhs 172
eq lo 255 done
large:
try alloc
emit %lit lhs lo hi
done:
RET""",
    )
    yield "alloc", "ge temp 96 bad\nset lhs temp\ninc temp 2\nRET\nbad:\nfail 8"
    yield (
        "saveexpr",
        """ge stack 15 bad
page 0
set A5 stack
set [A5] prec
inc A5
set [A5] lhs
inc A5
set [A5] oper
inc stack 3
RET
bad:
fail 8""",
    )
    yield (
        "restoreexpr",
        """set rhs lhs
page 0
set A5 stack
dec A5
set oper [A5]
dec A5
set lhs [A5]
dec A5
set prec [A5]
dec stack 3
RET""",
    )
    ops = [
        ("OR", "bor", 1),
        ("XOR", "bxor", 2),
        ("AND", "band", 3),
        ("=", "eq", 4),
        ("#", "ne", 4),
        ("<", "lt", 4),
        (">", "gt", 4),
        ("<=", "le", 4),
        (">=", "ge", 4),
        ("SLT", "slt", 4),
        ("NORM", "norm", 4),
        ("SHL", "shl", 5),
        ("SHR", "shr", 5),
        ("+", "add", 6),
        ("-", "sub", 6),
        ("*", "mul", 7),
        ("/", "div", 7),
        ("MOD", "mod", 7),
        ("QMUL", "qmul", 7),
    ]
    for i in (0, 9):
        yield (
            ("operator" if i == 0 else "operator2"),
            "".join(
                f"ne token @{k} n{j}\nset count {prec}\nset oper %{op}\nRET\nn{j}:\n"
                for j, (k, op, prec) in enumerate(ops[i : 9 if not i else None])
            )
            + ("CALL operator2\nRET" if not i else "set count\nRET"),
        )


def flow():
    fields = "block beginp begino patchp patcho var limit".split()
    yield (
        "pushframe",
        """ne immediate 0 bad
eq nest 0 bad
page 0
set A5 nest
"""
        + "".join(f"set [A5] {f}\ninc A5\n" for f in fields)
        + "set [A5] line\ninc nest 4\ninc nest 4\nRET\nbad:\nfail 5",
    )
    yield (
        "popframe",
        """eq nest 192 bad
dec nest 4
dec nest 4
page 0
set A5 nest
"""
        + "".join(f"set {f} [A5]\ninc A5\n" for f in fields)
        + "RET\nbad:\nfail 5",
    )
    yield (
        "hole",
        """set patchp opage
set patcho offset
CALL emit
CALL emit
RET""",
    )
    yield (
        "patch",
        """page patchp
set A5 patcho
set [A5] offset
inc A5
set [A5] opage
RET""",
    )
    # A comparison immediately consumed by a branch needs no stored Boolean.
    # Replace the destination byte by a spare operand and append the address.
    yield (
        "testzero",
        """lt lhs 52 plain
ge lhs 96 plain
page tmp
set A5 tmp2
dec A5
set B8 [A5]
"""
        + "".join(
            f"ne B8 %{op} n{i}\nset [A5] {opcode('if_' + op)}\nRET\nn{i}:\n"
            for i, op in enumerate(COMPARE)
        )
        + """plain:
emit %zero lhs
RET""",
    )
    yield (
        "conditional",
        """CALL advance
try expression
set beginp startp
set begino starto
try testzero
try hole
CALL pushframe
RET""",
    )
    yield (
        "alternative",
        """CALL advance
try popframe
ne block @IF bad
emit %jump
set beginp patchp
set begino patcho
try hole
set first patchp
set target patcho
set patchp beginp
set patcho begino
CALL patch
set patchp first
set patcho target
set block @ELSE
CALL pushframe
RET
bad:
fail 5""",
    )
    yield (
        "forloop",
        """CALL advance
try variable
set var result
try equals
try expression
emit %mov var lhs
ne token @UNTIL bad
CALL advance
try expression
ge last 112 bad
set limit last
inc last 2
emit %mov limit lhs
try alloc
emit %le lhs var limit
try testzero
try hole
set beginp opage
set begino offset
set block @FOR
CALL pushframe
RET
bad:
fail 1""",
    )
    yield (
        "closeblock",
        """CALL advance
try popframe
eq block @WHILE loop
eq block @FOR counted
eq block @PROC finish
eq block @REPEAT bad
JMP close
counted:
emit %up var limit begino beginp
JMP close
loop:
emit %jump begino beginp
JMP close
finish:
emit %ret
set routine
close:
CALL patch
RET
bad:
fail 5""",
    )
    yield (
        "defineproc",
        """ne nest 192 bad
ne immediate 0 bad
CALL advance
try variable
emit %jump
try hole
set A1 result 200
page 15
ne [A1] 0 bad
set [A1] opage
inc A1
set [A1] offset
set routine 1
set block @PROC
CALL pushframe
RET
bad:
fail 5""",
    )
