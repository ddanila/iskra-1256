"""Museum labels and physical contact streams for the programming trainer."""
if __package__:
    from .credits import credit, listing
    from .trainer import EXAMPLES, contacts, program
else:
    from credits import credit, listing
    from trainer import EXAMPLES, contacts, program

ENGINEERING = "https://djvu.online/file/cdkbW1J2zGWmd"
HANDBOOK = "https://github.com/ddanila/iskra-1256/blob/main/docs/trainer.md"
POINTS = "N, all X values, all Y values, M, then M sample readings."
CAL = ("Abbreviated numeric reports. We joined wrapped expressions and read 2.45 "
       "in the Student table. The F statistic differs slightly from a separate calculation.")
BOOK = "Pavlov, Romankov & Noskov · 1987"
CHEM = "Калинкин & Серова · 1988"


def entry(name, title, expected, *, language="FORTRAN IV", **notes):
    path = EXAMPLES / (name + ".txt")
    source = listing(path).rstrip()
    start = list(contacts(program(source) + notes.get("modeKeys", "") + "<DISPLAY>"))
    result = dict(id=name, title=title, language=language, lines=source.splitlines(),
                  expected=expected, credit=credit(f"examples/trainer/{name}.txt").notice, **notes)
    data = path.with_suffix(".in")
    if data.is_file():
        values = data.read_text().split()
        result.update(inputs=values, start=len(start))
        start.extend(contacts(" ".join(values) + " "))
    result["contacts"] = [f"{c:02x}" for c in start]
    return result


def programs():
    return [
        entry("product", "Multiply 372 × 123", "The formatted product is 45756.0."),
        entry("boiler", "Steam-heated boiler · 1987",
              "Look for K = 861.6 and F = 48.5 m². The book’s graphical estimate is 50 m².",
              inputGuide="T1 R1 L1 RO1 MU1 DT1 / T2 RO2 ROP2 L2 MU2 SIGMA R2 / Q H DST LST RZ1 RZ2 EPS. SI units with temperatures in °C.",
              source=BOOK + " · pp. 237–243", url=ENGINEERING,
              corrections="Restored a missing parenthesis in the temperature update. Condensed the printer report for the CRT, omitted comments and shortened the film-boiling warning. Sample steam properties are estimates. For historical study only."),
        entry("dryer", "Drying gases · 1987",
              "The second numeric row gives air volumes 9.9271 and 12.4089, furnace temperature 1668 °C and mixing air 17.9462. Partial restoration.",
              inputGuide="Fuel fractions C H N S O water, four temperatures, five molecular masses, W Q AL, then three columns of six heat-capacity coefficients.",
              source=BOOK + " · pp. 457–460", url=ENGINEERING,
              corrections="Repaired array bounds, nested input, scaling and the V0 assignment. Moved the water update after the fuel-flow calculation so B is defined. The five gas ratios do not sum to one. They and the humidity disagree with the book. Numeric report shortened. For historical study only."),
        entry("calibration1", "Linear calibration · 1988",
              "F exceeds 18.51. The line has intercept 10 and slope 2.1. The sample gives 2.3810 ± 1.0511.",
              source=CHEM + " · pp. 368–369", url=HANDBOOK, corrections=CAL, inputGuide=POINTS),
        entry("calibration2", "Calibration through zero · 1988",
              "Slope 2.1333. The sample gives 2.3438 ± 0.4860.",
              source=CHEM + " · pp. 369–371", url=HANDBOOK, inputGuide=POINTS,
              corrections=CAL + " Added TS(11) = 2.20 for the twelfth point to avoid error 0105."),
        entry("sum", "Sum 1 to 10", "The FOR loop prints A=55.0000.", language="ALGOL 60"),
        entry("double", "Double your number", "Enter 21 to see A=42.0000.", language="ALGOL 60",
              inputGuide="One value for A."),
        entry("assignment", "A first assignment", "A:=1 runs silently. Look for !0017 STOP.", language="ALGOL 60"),
    ]


def exercises():
    """Additional verified decks, kept separate from the fixed ISA baseline."""
    algol = "ALGOL 60"
    return [
        entry("algol-precision", "Twelve digits · D-RUN", "D-RUN gives A=-0.516515745727. Compare with ordinary RUN by removing <D-RUN> from the draft.", language=algol, modeKeys="<D-RUN>"),
        entry("fortran-common", "Shared array · COMMON", "DBL updates X(2) through COMMON. The main program prints 6.00."),
        entry("euler", "Euler transformation · ln 2", "13 transformed terms give A=0.693138.", language=algol,
              source="Revised Report on ALGOL 60 · §5.4.4, Euler example",
              url="https://cseweb.ucsd.edu/~goguen/courses/130/algol60.html",
              corrections="Adaptation for the trainer. Specialize the series to the alternating harmonic series and use 13 fixed forward differences in place of adaptive termination."),
        entry("triangle", "Triangle test · FUNCTION", "The triples 3,4,5 and 2,3,7 give 0 and 1.",
              source="Gordon College · FORTRAN IV reference, CMPVAL",
              url="https://www.math-cs.gordon.edu/courses/cs323/FORTRAN/fortran.html",
              corrections="Adapted comparison with the half perimeter to real arguments and numeric flags. Each program unit ends in a single dollar sign."),
        entry("algol-procedure", "Polynomial · PROCEDURE", "P(7) gives A=50.", language=algol),
        entry("fortran-call", "Polynomial · CALL", "POLY changes its argument to 50.00."),
        entry("algol-sort", "Exchange sort · arrays", "The last swap saves T=5. The sorted digits give A=12345.", language=algol),
        entry("fortran-sort", "Exchange sort · DO", "Sorted digits give 12345."),
        entry("algol-primes", "Sieve of Eratosthenes", "15 primes through 50.", language=algol),
        entry("fortran-primes", "Sieve of Eratosthenes", "15 primes through 50."),
    ]


def manual_programs():
    """Additional exercises from the Dushanbe manual, outside the ISA baseline."""
    rows = [
        ("table", 35, "Tabulate a function", "First X, step, row count.",
         "The last row is 3.00 and 11.8564."),
        ("sum", 36, "Sum a logarithmic series", "First and last integer indices.",
         "Terms 1 through 3 give 6.6349."),
        ("max", 37, "Find the first maximum", "Four array elements.",
         "The first 7 occurs at index 2."),
        ("root", 39, "Bisect a root", "Interval endpoints, tolerance, iteration limit.",
         "For x² − 2 look for 1.41456 and status 11."),
        ("simp", 42, "Simpson integration", "Endpoints, tolerance, initial even count ≥ 4, limit.",
         "Integrating x² gives 0.333333 at 8 subdivisions and status 1."),
    ]
    return [
        entry("f86-" + name, title, result, inputGuide=guide,
              source=f"Ильясов & Самандаров · 1986 · p. {page}",
              url="https://retro-computer.ru/Lists/PrintedMediaList/DispForm.aspx?ID=60",
              corrections="Sample inputs supplied." if page < 37 else
                          "Added a driver and sample data." +
                          (" Added FUNCTION F." if page > 37 else ""))
        for name, page, title, guide, result in rows
    ]
