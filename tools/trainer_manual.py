"""Keyboard experiments from the 1986 Dushanbe manual. Pages are printed pages."""

import argparse
import hashlib
import json
import math
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, replace

from . import circuit_library as circuit
from . import trainer_program
from .archive import FORTRAN_SCAN, FORTRAN_SHA, FORTRAN_SITE
from .trainer import BUILD, KEYS, prepare, program
from .trainer_cases import FUNCTIONS, Case, expression, fortran
from .trainer_catalog import manual_programs
from .trainer_coverage import OUT, session

STOP = "!0017 STOP\r\n"
RUN = "!0003 RUN\r\n"


@dataclass(frozen=True)
class Probe:
    section: str
    page: int
    name: str
    keys: str
    result: str
    paper: str = ""
    mode: str = "result"
    note: str = ""
    reference: str = ""
    more: int = 0

    def stream(self):
        before, reset, after = self.keys.partition("<RESET>")
        data = Case(self.name, "f", "", keys=before).stream()
        if reset:
            data.extend(["reset", *Case(self.name, "f", "", keys=after).stream()])
        if self.name == "pause":
            data[-1] += "@6000"
        return data + [format(KEYS["<DISPLAY>"], "02x")] * self.more

    def verify(self, screen, paper):
        if paper != self.paper:
            raise ValueError(f"printer {paper!r} expected {self.paper!r}")
        if "BUST" in screen or screen.count(" ERROR") != self.result.count(" ERROR"):
            raise ValueError(f"diagnostic {screen[:180]!r}")
        if self.mode == "numeric":
            _, banner, body = screen.partition(RUN)
            value = body.removesuffix(STOP).strip()
            if (
                not banner
                or not body.endswith(STOP)
                or not math.isclose(
                    float(value), float(self.result), abs_tol=1e-6, rel_tol=6e-6
                )
            ):
                raise ValueError(f"{body!r} expected approximately {self.result}")
        elif self.mode == "diagnostic":
            if RUN in screen or self.result not in screen:
                raise ValueError(f"missing rejection {self.result!r}")
        elif self.mode == "result":
            _, banner, body = screen.partition(RUN)
            if not banner or body != "\r\n" + self.result + "\r\n" + STOP:
                raise ValueError(f"{body!r} expected {self.result!r}")
        elif self.mode == "tail":
            if RUN not in screen or not screen.endswith(self.result + "\r\n" + STOP):
                raise ValueError(f"{screen[-210:]!r} expected {self.result!r}")
        elif self.mode == "session":
            if not screen.endswith(self.result):
                raise ValueError(f"{screen[-210:]!r} expected {self.result!r}")
        else:
            raise ValueError(self.mode)

        # Compare mathematical references only after checking the exact ROM
        # fields, so a missing row or a second STOP fails as a transcript error.
        if self.name == "root":
            x, y, n = map(float, screen.splitlines()[-2].split())
            if (
                abs(x - float(self.reference)) > 0.001
                or abs(x * x - 2 - y) > 2e-5
                or n != 11
            ):
                raise ValueError("bisection accuracy")
        if (
            self.name == "inverse-squares"
            and abs(float(screen.splitlines()[-2]) - float(self.reference)) > 5e-5
        ):
            raise ValueError("excessive accumulated error")


def sample(
    section,
    page,
    name,
    body,
    args,
    fmt,
    output,
    *,
    inputs="",
    units="",
    note="",
    reference="",
    more=0,
):
    text = f"PROGRAM\n{body}\nWRITE(7,99){args}\n99FORMAT({fmt})\nSTOP\nEND"
    if units:
        text += "$\n" + units + "\nEND$"
    return Probe(
        str(section),
        page,
        name,
        program(text) + "<DISPLAY>" + inputs,
        output,
        mode="tail" if inputs else "result",
        note=note,
        reference=reference,
        more=more,
    )


def language():
    yield sample(1, 4, "alphabet", "A=1.", "A", "'АБВ XYZ',F3.0", "AБB XYZ 1.")
    yield sample(
        2,
        5,
        "constants",
        "A=-125.\nB=.51\nC=1.E-5\nD=1.2E8\nE=1.E7",
        "A,B,C,D,E",
        "3E14.6/2E14.6",
        " -0.125000E+03  0.510000E+00  0.100000E-04\r\n  0.120000E+09  0.100000E+08",
    )
    yield sample(2, 5, "six-digits", "I=999999", "I", "I6", "999999")
    yield Probe(
        "2",
        5,
        "integer-overflow",
        "PROGRAM\nINTEGER I\nI=1000000\nSTOP\nEND$$<DISPLAY>",
        RUN + "\r\n!0113 ERROR  \r\n",
        mode="session",
    )
    yield Probe(
        "2",
        5,
        "twelve-digits",
        "PROGRAM\nI=999999999999\nWRITE(7,1)I\n1FORMAT(I12)\nSTOP\nEND$$<D-RUN><DISPLAY>",
        "!0004 D-RUN\r\n\r\n999999999999",
    )
    yield sample(
        3,
        6,
        "types",
        "INTEGER Y,R1,Z\nREAL M1\nY=3.6\nR1=2.\nZ=1.\nM1=1.5\nM4=1.9",
        "Y,R1,Z,M1,M4",
        "3I2,F4.1,I2",
        " 3 2 1 1.5 1",
    )
    yield sample(
        3, 5, "identifier", "ABCDEFGHIJKLMNO=2.", "ABCDEFGHIJKLMNO", "F4.1", " 2.0"
    )
    yield Probe(
        "3",
        5,
        "identifier-limit",
        "PROGRAM\nABCDEFGHIJKLMNOP=",
        "!4325 ERROR  P",
        mode="diagnostic",
    )
    yield sample(
        4,
        7,
        "division",
        "A=7./5\nI=7/5\nB=2.**(-3)\nJ=2**(-3)",
        "A,I,B,J",
        "F4.1,I2,F6.3,I2",
        " 1.4 1 0.125 0",
    )
    yield sample(
        4,
        7,
        "precedence",
        "Z=4.\nA=.01\nB=3.17*Z**(5./2)\nC=5.E4*A/(A+.01)",
        "B,C",
        "2F10.2",
        f"{3.17 * 4**2.5:10.2f}{25000:10.2f}",
    )
    yield sample(4, 6, "left-power", "A=2.**3**2", "A", "F6.1", "  64.0")
    yield sample(
        5,
        8,
        "not-or",
        "I=1\nJ=2\nK=3\nA=0.\nIF(NOT I=J OR K#3)A=1.",
        "A",
        "F4.1",
        " 1.0",
    )
    for d in (1, 2):
        yield sample(
            5,
            8,
            f"logic-{d}",
            f"A=2.\nN=5\nC1=1.\nD={d}.\nI=0\nIF(A*A<N AND C1=D)I=1",
            "I",
            "I2",
            f"{int(d == 1):2}",
        )
    for fn, action in FUNCTIONS.items():
        x = -0.5 if fn not in ("SQRT", "LN") else 0.5
        integer = fn in ("SIGN", "ENTIER")
        yield replace(
            sample(
                6,
                9,
                fn.lower(),
                f"{'I' if integer else 'A'}={fn}({x})",
                "I" if integer else "A",
                "I3" if integer else "F10.6",
                f"{int(action(x)):3}" if integer else str(action(x)),
            ),
            mode="result" if integer else "numeric",
        )
    for rank in (7, 8):
        shape = "A(" + ",".join(["2"] * rank) + ")"
        origin = shape.replace("2", "1")
        first = origin.replace("(1", "(2")
        last = origin.replace("1)", "2)")
        yield sample(
            7,
            10,
            f"rank-{rank}",
            f"DIMENSION {shape}\n{origin}=1.\n{first}=2.\n{last}=3.",
            f"{origin},{first},{last}",
            "3F4.1",
            " 1.0 2.0 3.0",
            note="§7.3 gives seven as the maximum. Eight indices work for these three elements."
            if rank == 8
            else "",
        )
    yield sample(
        7,
        11,
        "dimensions",
        "DIMENSION A(15),N(10),S(11,14)\nA(15)=1.\nN(10)=2\nS(11,14)=3.",
        "A(15),N(10),S(11,14)",
        "F4.1,I2,F4.1",
        " 1.0 2 3.0",
    )
    yield sample(
        7,
        11,
        "initialize",
        "DIMENSION V(7),A(12)=5.1,7.2,10*3.1",
        "A",
        "12F4.1",
        " 5.1 7.2" + " 3.1" * 10,
    )
    yield sample(
        7,
        11,
        "array-integer",
        "DIMENSION B(12)\nINTEGER B\nB(2)=3.7",
        "B(2)",
        "I2",
        " 3",
    )
    z = abs(math.log(8 + 2.8))
    yield sample(
        8,
        12,
        "assignment",
        "A=2.\nZ=0.\nY=A**3+SIN(2.*Z)\nZ=ABS(LN(Y+2.8))\nV=EXP(SQRT(Z+.5))\nZ=Z+V",
        "Y,Z",
        "2F10.3",
        f"{8:10.3f}{z + math.exp(math.sqrt(z + 0.5)):10.3f}",
    )
    yield sample(8, 12, "truncate", "A=3.6\nB=2.\nN=2*A+B", "N", "I3", "  9")
    yield sample(
        9, 13, "jump", "N1=2\nM1N=3\nGO TO8\n4H=0.\n8M=N1+M1N", "M", "I3", "  5"
    )
    for x, label in [(4, 5), (2.25, 8), (1, 11)]:
        yield sample(
            9,
            13,
            f"branch-{label}",
            f"Z={x:.2f}\nIF(1.5-SQRT(Z))5,8,11\n5I=5\nGO TO12\n8I=8\nGO TO12\n11I=11\n12CONTINUE",
            "I",
            "I3",
            f"{label:3}",
            more=1,
        )
    series = sample(
        9,
        14,
        "inverse-squares",
        "S=0.\nK=1\n2IF(K>95)GO TO5\nS=S+1./(K*K)\nK=K+1\nGO TO2\n5CONTINUE",
        "S",
        "F9.6",
        " 1.634500",
        reference=f"{sum(1 / k**2 for k in range(1, 96)):.9f}",
        note="Six significant digits accumulate rounding in 95 additions.",
    )
    yield series
    yield replace(
        series,
        name="inverse-squares-double",
        keys=series.keys.replace("<DISPLAY>", "<D-RUN><DISPLAY>"),
        result=f"!0004 D-RUN\r\n\r\n{float(series.reference):9.6f}",
        note="Round the reference sum to six fractional digits.",
    )
    yield sample(10, 15, "stride", "A=0.\nDO1I=1,5,2\n1A=A+I", "A", "F4.1", " 9.0")
    yield sample(
        10,
        15,
        "product",
        "P=1.\nDO3K=1,18\nP=P*K/(K+4.)\n3CONTINUE",
        "P",
        "F10.7",
        f"{1 / math.comb(22, 4):10.7f}",
    )


def io_examples():
    for i, (decl, read, fields, fmt, count, expected) in enumerate(
        [
            ("", "A1,B,LIM", "A1,B,LIM", "2F4.1,I2", 3, " 1.0 2.0 3"),
            (
                "DIMENSION A(2)\n",
                "F1,N,A(1),A(2)",
                "F1,N,A",
                "F4.1,I2,2F4.1",
                4,
                " 1.0 2 3.0 4.0",
            ),
            (
                "DIMENSION H(22)\n",
                "(H(K),K=1,22)",
                "H(1),H(22)",
                "2F5.1",
                22,
                "  1.0 22.0",
            ),
            (
                "DIMENSION ZV(10),L(7)\n",
                "(ZV(K),K=1,10),(L(K),K=1,7)",
                "ZV(10),L(1),L(7)",
                "F5.1,2I3",
                17,
                " 10.0 11 17",
            ),
            (
                "DIMENSION A(5,7)\n",
                "((A(K,N),K=1,5),N=1,7)",
                "A(1,2),A(2,1)",
                "2F4.1",
                35,
                " 6.0 2.0",
            ),
            (
                "DIMENSION A(5,7)\n",
                "((A(K,N),N=1,7),K=1,5)",
                "A(1,2),A(2,1)",
                "2F4.1",
                35,
                " 2.0 8.0",
            ),
        ],
        1,
    ):
        yield sample(
            11,
            16 if i <= 3 else 17,
            f"read-{i}",
            decl + "READ(5)" + read,
            fields,
            fmt,
            expected,
            inputs="".join(f"{n} " for n in range(1, count + 1)),
            more=int(i >= 5),
        )
    for i, (args, fmt, out) in enumerate(
        [
            ("N,A,B", "7X,I5,3X,2F8.4", " " * 11 + "3     1.0000  2.0000"),
            ("A", "/'ОТВЕТ:',2X,E12.4", "\r\nOTBET:    0.1000E+01"),
            (
                "",
                "//5X,'РЕШЕНИЕ'/5X,7('-')/",
                "\r\n\r\n     PEШEHИE\r\n     -------\r\n",
            ),
        ],
        1,
    ):
        yield sample(
            12, 19 if i < 3 else 20, f"format-{i}", "N=3\nA=1.\nB=2.", args, fmt, out
        )
    yield sample(
        13,
        20,
        "write-1",
        "A=7.2\nE6=9.1567\nN1=5311",
        "A,E6,N1",
        "2F6.2,3X,I4",
        "  7.20  9.16   5311",
    )
    yield sample(
        13,
        21,
        "write-2",
        "P=-335.5\nH7=345.11",
        "P,H7",
        "4X,F4.1,E15.7",
        "    $$$$  0.3451100E+03",
    )
    yield sample(
        13,
        21,
        "write-3",
        "REN=13.145\nN8=789",
        "REN,N8",
        "'REN=',F7.2,2X,'N8=',I4/20('-')",
        "REN=  13.15  N8= 789\r\n" + "-" * 20,
    )
    rounding = sample(
        13,
        21,
        "write-4",
        "A=789.6016",
        "A",
        "'РЕШЕНИЕ УРАВНЕНИЯ =',F8.3",
        "PEШEHИE УPABHEHИЯ = 789.602",
    )
    yield replace(
        rounding,
        result=rounding.result.replace("602", "601"),
        reference=rounding.result,
        note="Single precision loses the seventh digit. The book does not specify the mode.",
    )
    yield replace(
        rounding,
        name="write-4-double",
        keys=rounding.keys.replace("<DISPLAY>", "<D-RUN><DISPLAY>"),
        result="!0004 D-RUN\r\n\r\n" + rounding.result,
    )
    for i, args in enumerate(["(R(K),K=1,12)", "R"]):
        yield sample(
            13,
            21 + i,
            f"write-5-{i}",
            "DIMENSION R(12)\nDO1K=1,12\n1R(K)=K",
            args,
            "4F6.1",
            "\r\n".join(
                "".join(f"{k:6.1f}" for k in range(j, j + 4)) for j in (1, 5, 9)
            ),
        )
    yield sample(
        13,
        22,
        "write-6",
        "DIMENSION X(100),Y(100)\nDO1K=1,100\nX(K)=K\n1Y(K)=-K",
        "(X(K),Y(K),X(K+50),Y(K+50),K=1,50)",
        "2(F8.3,F10.4,4X)",
        "\r\n".join(
            f"{k:8.3f}{-k:10.4f}    {k + 50:8.3f}{-k - 50:10.4f}    "
            for k in range(1, 51)
        ).rstrip(),
        more=4,
    )
    yield sample(
        13,
        22,
        "write-7",
        "DIMENSION A(6,5)\nDO1K=1,6\nDO1N=1,5\n1A(K,N)=K*10+N",
        "((A(K,N),N=1,5),K=1,6)",
        "5F9.3",
        "\r\n".join(
            "".join(f"{10 * k + n:9.3f}" for n in range(1, 6)) for k in range(1, 7)
        ),
        more=1,
    )


def units():
    yield sample(
        14,
        24,
        "statement-1",
        "Y(A)=A**3+LN(3.5+A**4)\nT1=1.\nV=1.\nZ=Y(T1+V)",
        "Z",
        "F9.3",
        f"{8 + math.log(19.5):9.3f}",
    )
    yield sample(
        14,
        24,
        "statement-2",
        "H(Y,Z)=EXP(2.1*Y-Z)\nD=1.\nZ=2.\nV=SQRT(H(D,1./Z))",
        "V",
        "F9.3",
        f"{math.exp(0.8):9.3f}",
    )
    yield sample(
        14,
        24,
        "statement-3",
        "Y(A)=A*A+1.5\nZ(B,C)=2*B+SIN(C)\nREAD(5)A,B,C\nZ1=Y(A*C+2.)+Z(A+B,.5)",
        "Z1",
        "F9.3",
        f"{25 + 1.5 + 6 + math.sin(0.5):9.3f}",
        inputs="1 2 3 ",
    )
    yield Probe(
        "15",
        25,
        "self-call",
        "PROGRAM\nA=F(1.)\nSTOP\nEND$\nFUNCTION F(X)\nF=F(",
        "!2251 ERROR  F",
        mode="diagnostic",
    )
    yield sample(
        15,
        26,
        "sam",
        "A=SAM(2.,.5)",
        "A",
        "F9.3",
        f"{8.5 + math.e:9.3f}",
        units="FUNCTION SAM(Y,Z)\nSAM=4.5+Y**2+EXP(2.*Z)\nRETURN",
    )
    yield sample(
        15,
        27,
        "external",
        "EXTERNAL BETTA,GAMMA\nQ1=1.\nQ2=2.\nY=ALFA(BETTA,Q1)+ALFA(GAMMA,Q2)",
        "Y",
        "F9.3",
        f"{math.sqrt(9.1) + 6.9 + math.sqrt(12.1) + 4.5 * math.log(12.12):9.3f}",
        units="FUNCTION ALFA(A,B)\nALFA=SQRT(B*B+8.1)+A(B)\nRETURN\nEND\nFUNCTION BETTA(R)\nBETTA=2.*R+4.9\nRETURN\nEND\nFUNCTION GAMMA(Z)\nGAMMA=4.5*LN(Z*Z+8.12)\nRETURN",
    )
    yield sample(
        16,
        28,
        "res",
        "A=.5\nD=.5\nCALL RES(A+D,B1,B2)",
        "B1,B2",
        "2F9.3",
        f"{21 * math.e:9.3f}{4 + 21 * math.e:9.3f}",
        more=1,
        units="SUBROUTINE RES(X,Y1,Y2)\nY1=21.*EXP(X)\nY2=4.*X+Y1\nRETURN",
    )
    yield sample(
        17,
        29,
        "common",
        "COMMON N,R\nN=5\nR=2.\nCALL TOM(S1,S2)",
        "S1,S2",
        "2F4.1",
        " 5.0 2.0",
        units="SUBROUTINE TOM(Z,V)\nCOMMON M,D\nZ=M\nV=D\nRETURN",
    )


def controls():
    basic = program(fortran("A=2.", "F4.1"))
    read = basic.replace("A=2.", "READ(5)A")
    listing = (
        " PROGRAM \r\nA=2.\r\n WRITE(7,1)A\r\n1 FORMAT(F4.1)\r\n STOP \r\n END $$\r\n"
    )
    answer = "\r\n 2.0\r\n" + STOP
    done = RUN + answer
    listing_print = "\r\n!0010 LIST\r\n\r\n!0002 TRAN\r\n" + listing + done
    printed = "\r\n!0010 LIST\r\n\r\n" + done + "\r\n!0011 SUPPRES\r\n"

    def key(n, page, name, keys, end, paper="", note=""):
        return Probe(f"18.{n}", page, name, keys, end, paper, "session", note)

    yield Probe(
        "13",
        20,
        "printer",
        basic.replace("WRITE(7", "WRITE(6") + "<DISPLAY>",
        RUN + "\r\n" + STOP,
        "\r\n 2.0",
        "session",
    )
    yield key(
        1, 30, "tran", "<TRAN>" + basic + "<DISPLAY>", "!0002 TRAN\r\n" + listing + done
    )
    yield key(
        1,
        30,
        "edit",
        "<EDIT>" + basic + "<TRAN><DISPLAY><DISPLAY>",
        "!0001 EDIT\r\n" + listing + "!0002 TRAN\r\n" + listing + done,
    )
    yield key(2, 31, "delimiter", basic + "<DISPLAY>", " END $$\r\n" + done)
    yield Probe(
        "18.3", 31, "end-alone", "PROGRAM\nEND", "!2640 ERROR", mode="diagnostic"
    )
    yield key(
        3,
        31,
        "stop",
        basic.replace("A=2.", "A=2.\nSTOP") + "<DISPLAY>",
        RUN + "\r\n" + STOP,
    )
    yield key(
        3,
        31,
        "implicit-stop",
        basic.replace("STOP\n", "") + "<DISPLAY>",
        done,
        note="A nonempty main unit can fall through to 0017 without explicit STOP.",
    )
    yield key(
        4,
        31,
        "single",
        program(fortran("A=1./3.", "F15.12")) + "<DISPLAY>",
        RUN + "\r\n 0.333333000000\r\n" + STOP,
    )
    yield key(
        4,
        31,
        "double",
        program(fortran("A=1./3.", "F15.12")) + "<D-RUN><DISPLAY>",
        RUN + "\r\n!0004 D-RUN\r\n\r\n 0.333333333333\r\n" + STOP,
    )
    yield key(
        5,
        32,
        "list",
        basic + "<LIST><TRAN><DISPLAY><DISPLAY>",
        listing_print,
        listing_print,
    )
    double_print = listing_print.replace(done, RUN + "\r\n!0004 D-RUN\r\n" + answer)
    yield key(
        5,
        32,
        "list-double",
        basic + "<LIST><TRAN><DISPLAY><D-RUN><DISPLAY>",
        double_print,
        double_print,
    )
    yield key(
        5,
        32,
        "suppres",
        basic + "<LIST><RUN><DISPLAY><SUPPRES><RUN><DISPLAY>",
        printed + "\r\n" + done,
        printed,
    )
    yield key(
        6,
        32,
        "delete",
        basic + "<EDIT><LINE><CHAR><DELETE>",
        "!0001 EDIT\r\n PROGRAM \r\nA" + "<01>" + "\n" * 10 + " " + "<01>" + "\n" * 10,
    )
    yield key(
        7,
        33,
        "erase",
        basic + "<EDIT><LINE><RECALL><CHAR><LINE><ERASE>",
        "!0001 EDIT\r\n PROGRAM \r\n\r\n!0014 RECALL\r\n PROGRAM \r\n\r\n!0012 ERASE\r\n<01>"
        + "\n" * 13,
    )
    yield key(
        8,
        33,
        "trace",
        basic + "<TRACE><DISPLAY>",
        "!0006 TRACE\r\n\r\n 2.0 1\r\n" + STOP,
    )
    yield key(
        8,
        33,
        "debug",
        basic + "<DEBUG><DISPLAY>",
        "!0007 DEBUG\r\n PROGRAM \r\nA=2.\r\n WRITE(7,1)\r\nA 2.0\r\n1 FORMAT( & )\r\n\r\n"
        + STOP,
    )
    yield key(
        8,
        33,
        "exec",
        basic + "<TRACE><EXEC><DISPLAY>",
        "!0006 TRACE\r\n\r\n!0005 EXEC\r\n" + answer,
    )
    yield key(
        8,
        33,
        "pause",
        "PROGRAM\nA=2**3.\nEND$$<CHAR>",
        "!0015 PAUSE\r\n",
        note="Timed second contact at 6000 instructions, see word-pause.",
    )
    yield key(
        9,
        33,
        "reset",
        basic + "<DISPLAY><RESET><RUN><RUN><DISPLAY>",
        done + "\r\n" + done,
        note="Idle S108 only. First RUN is consumed on warm entry.",
    )
    yield key(10, 33, "crlf", read + "<DISPLAY>2\n", " A=2\r\n\r\n 2.0\r\n" + STOP)
    yield key(
        11,
        34,
        "shift",
        program("PROGRAM\nINTEGER A\nA=2\nWRITE(7,1)A\n1FORMAT(I2)\nSTOP\nEND")
        + "<DISPLAY>",
        " INTEGER  A\r\nA=2\r\n WRITE(7,1)A\r\n1 FORMAT(I2)\r\n STOP \r\n END $$\r\n"
        + RUN
        + "\r\n 2\r\n"
        + STOP,
        note="Shifted INTEGER. Repeated LOCK is a separate open issue tested by keyprobe and keyboard-rtl.",
    )
    yield key(
        13,
        34,
        "comment",
        "PROGRAM\nCOMMENT ТЕСТ\nSTOP\nEND$$<DISPLAY>",
        " COMMENT  TECT\r\n STOP \r\n END $$\r\n" + RUN + "\r\n" + STOP,
    )
    yield Probe(
        "18.13",
        34,
        "comment-key",
        "PROGRAM\nCOMMENT PROGRAM",
        "!3200 ERROR   PROGRAM",
        mode="diagnostic",
    )
    yield key(
        14,
        34,
        "correct",
        read + "<DISPLAY>4X2 ",
        " A=4X\r\n!0111 ERROR  \r\n\r\n!0012 ERASE\r\n2 \r\n 2.0\r\n" + STOP,
        note="X provokes 0111 before the documented 0012 ERASE.",
    )


def programs():
    catalog = {item["id"]: item for item in manual_programs()}

    def deck(section, page, name, expected, extra="", inputs=None):
        item = catalog["f86-" + name]
        keys = (
            program("\n".join(item["lines"]))
            + "<DISPLAY>"
            + " ".join(inputs or item["inputs"])
            + " "
        )
        probe = Probe(str(section), page, name + extra, keys, expected, mode="tail")
        if not extra and probe.stream() != item["contacts"]:
            raise ValueError(f"{name} catalog input differs")
        return probe

    rule = "-" * 20
    rows = [f"{x:7.2f}   {x * x + 2.6 * math.log(x):10.4f}" for x in (1, 2, 3)]
    yield deck(
        19,
        35,
        "table",
        "\r\n".join([" " * 16 + "TAБЛИЦA", "", "    X          Y", rule, *rows, rule]),
    )
    total = sum((k * k + 3) / (k + math.log(k + 1.9)) for k in (1, 2, 3))
    yield deck(20, 36, "sum", f"ЗHAЧEHИE CУMMЫ S={total:10.4f}")
    yield deck(21, 37, "max", "  2    7.00")
    yield deck(21, 37, "max", "  4   -1.00", "-negative", ["-3", "-2", "-4", "-1"])
    # Six-digit ROM arithmetic can move the midpoint by a few last places.
    root = deck(22, 39, "root", "   1.41456   0.00098  11")
    yield replace(
        root,
        reference=str(math.sqrt(2)),
        note="Check X within EPS, residual and iteration count.",
    )
    yield deck(
        22, 39, "root", "   1.25000  -0.43750   0", "-limit", ["1", "2", ".001", "1"]
    )
    yield deck(23, 42, "simp", f"{1 / 3:12.6f}   8   1")
    yield deck(
        23, 42, "simp", f"{1 / 3:12.6f}   4   0", "-limit", ["0", "1", ".001", "4", "4"]
    )
    yield deck(
        23,
        42,
        "simp",
        f"{3**3 / 3:12.6f}   8   1",
        "-relative",
        ["0", "3", ".001", "4", "16"],
    )


def probes():
    return [*language(), *io_examples(), *units(), *controls(), *programs()]


def cassette(compare):
    saved, block = trainer_program.record("f86", "record", expression("f", "9+3"))
    loaded, after = trainer_program.run("f86-load", "<TAPE><DISPLAY>", block)
    message = "!0022 END OF FILE\r\n"
    if (
        not saved["output"].endswith(message)
        or block != after
        or not loaded["output"].endswith(message + "\r\n  0.120000E+02\r\n" + STOP)
    ):
        raise ValueError("cold load did not reproduce 9+3")
    for item, medium in ((saved, b""), (loaded, block)):
        row = {
            "section": "18.12",
            "page": 34,
            "name": item["id"],
            "contacts": item["contacts"],
            "retired": item["retired"],
            "output": item["output"],
            "sha256": item["sha256"],
        }
        if compare:
            row["circuit"] = circuit.replay(
                item, True, item["retired"], media_in=medium, media_out=block
            )
        yield row


def verify(p, compare):
    stream = p.stream()
    row = {
        "section": p.section,
        "page": p.page,
        "name": p.name,
        "contacts": stream,
        "keys": p.keys,
        "check": p.mode,
        "expected": p.result,
        "expectedPaper": p.paper,
        "note": p.note,
        "reference": p.reference,
    }
    try:
        count, _, text, paper = session(Case(p.name, "f", ""), keys=stream)
        row.update(retired=count, output=text, paper=paper)
        p.verify(text, paper)
    except (ValueError, RuntimeError) as exc:
        row["error"] = str(exc)
    if compare and "retired" in row:
        row["circuit"] = circuit.replay(
            {"id": "trainer-f86-" + p.name, "contacts": stream}, True, row["retired"]
        )
    return row


def validate(rows):
    names = Counter(r["name"] for r in rows)
    if any(n != 1 for n in names.values()):
        raise ValueError("duplicate manual case")
    required = {str(n) for n in range(1, 24) if n != 18} | {
        f"18.{n}" for n in range(1, 15)
    }
    if required != {r["section"] for r in rows}:
        raise ValueError("incomplete manual coverage")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--circuit", action="store_true")
    parser.add_argument("--jobs", type=int, default=4, choices=range(1, 33))
    args = parser.parse_args()
    prepare()
    OUT.mkdir(exist_ok=True, parents=True)
    if args.circuit:
        circuit.FOLDER.mkdir(exist_ok=True, parents=True)
    with ThreadPoolExecutor(args.jobs) as pool:
        rows = list(pool.map(lambda p: verify(p, args.circuit), probes()))
    rows.extend(cassette(args.circuit))
    validate(rows)
    failures = []
    for row in rows:
        row["verification"] = "failed" if "error" in row else "passed"
        if args.circuit and not row.get("circuit", {}).get("matched"):
            row.setdefault("error", "circuit divergence")
        if "error" in row:
            failures.append(row["name"] + " " + row["error"])
    for row in rows:
        row["scan"] = FORTRAN_SCAN + "#page=" + str(row["page"] // 2 + 2)
        row["evidence"] = {
            "write-4": "mode-dependent",
            "rank-8": "beyond documented range",
            "shift": "encoded plane only, the 007-30 manual describes a set-only latch",
            "correct": "additional diagnostic",
            "inverse-squares": "rounded intermediate results",
            "reset": "idle only",
        }.get(
            row["name"],
            "printed output"
            if row["name"] in ("write-1", "write-2", "write-3", "write-4-double")
            else "derived test",
        )
    report = {
        "openQuestions": {
            "171": "Repeated LOCK. §18.11 says toggle, keyprobe and keyboard-rtl model set until SHIFT release.",
            "172": "Array rank. §7.3 specifies seven indices. Three locations work at rank eight.",
        },
        "scan": FORTRAN_SCAN,
        "source": FORTRAN_SITE + "DispForm.aspx?ID=60",
        "edition": FORTRAN_SHA,
        "rom": hashlib.sha256((BUILD / "rom.bin").read_bytes()).hexdigest(),
        "ramKiB": 4,
        "circuit": args.circuit,
        "failures": len(failures),
        "cases": rows,
    }
    dest = OUT / ("manual-circuit.json" if args.circuit else "manual.json")
    dest.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n")
    summary = [
        "# FORTRAN 1986 verification",
        "",
        "4 KiB, П10 + П9. Passing checks include documented differences. See docs/fortran-1986.md.",
        "",
        "| Section | Page | Case | Native | Circuit | Evidence |",
        "|---|---|---|---|---|---|",
    ]
    links = {}
    for row in sorted(
        rows, key=lambda r: (r["page"], tuple(map(int, r["section"].split("."))))
    ):
        links[row["page"]] = row["scan"]
        match = row.get("circuit", {}).get("matched")
        compared = "not run" if match is None else "matched" if match else "diverged"
        summary.append(
            f"| {row['section']} | [{row['page']}][p{row['page']}] | {row['name']} | {row['verification']} | {compared} | {row['evidence']} |"
        )
    summary.extend(["", "## Open questions", ""])
    summary.extend(f"* {key} — {text}" for key, text in report["openQuestions"].items())
    summary.append("")
    summary.extend(f"[p{page}]: {url}" for page, url in links.items())
    dest.with_suffix(".md").write_text("\n".join(summary) + "\n")
    print(dest, len(rows), "checks,", len(failures), "failures")
    if failures:
        raise SystemExit("\n".join(failures))


if __name__ == "__main__":
    main()
