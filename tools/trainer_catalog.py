"""Museum labels and physical contact streams for the programming trainer."""
from trainer import EXAMPLES, contacts

ENGINEERING = "https://djvu.online/file/cdkbW1J2zGWmd"
HANDBOOK = "https://github.com/ddanila/iskra-1256/blob/main/docs/trainer.md"
POINTS = "N, all X values, all Y values, M, then M sample readings."
CAL = ("Abbreviated numeric reports. We joined wrapped expressions and read 2.45 "
       "in the Student table. The F statistic differs slightly from a separate calculation.")
BOOK = "Pavlov, Romankov & Noskov · 1987"
CHEM = "Калинкин & Серова · 1988"


def entry(name, title, expected, *, language="FORTRAN IV", **notes):
    path = EXAMPLES / (name + ".txt")
    source = path.read_text().rstrip()
    start = list(contacts(source + "$$<DISPLAY>"))
    result = dict(id=name, title=title, language=language, lines=source.splitlines(),
                  expected=expected, **notes)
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
