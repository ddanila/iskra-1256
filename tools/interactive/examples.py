"""The example programs: a title, the keys to type and the words they show."""

from pathlib import Path

ROOT = Path("examples/fast/common")
EXAMPLES = {
    "sum": ("Counted sum", "", "210"),
    "multiply": ("Product", "", "240"),
    "fibonacci": ("Fibonacci", "", "144"),
    "gcd": ("Euclid", "", "17"),
    "primes": ("Count primes", "", "6"),
    "sieve": ("Sieve", "", "15"),
    "sort": ("Bubble sort", "", "1 3 4 7"),
    "checksum": ("Byte checksum", "", "128"),
    "calculator": ("Calculator · number, operator, number", "13\n*4\n", "13 4 52"),
    "game": ("Guess the number · 1 to 99", "12\n55\n37\n", "12 +55 -37 37"),
    "fraction": (
        "Fractions · 5% interest over 10 years",
        "",
        "162.88947 162.88 1.4142136 0 0.33333333",
    ),
    "frost": (
        "Frost · day and temperature, 0 to end",
        "MO\n-7\nTU\n4\nWE\n-12\n0\n",
        "MO -7 TU 4 WE -12 0 AVERAGE -5 COLDEST WE -12, 12 BELOW ZERO",
    ),
    "mandelbrot": ("Mandelbrot · 32 × 16", "", None),
}


def source(name):
    return (ROOT / (name + ".fi")).read_text()
