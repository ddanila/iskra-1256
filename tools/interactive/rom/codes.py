"""Codes of the stored program, and the keyboard contact of each word.

A line is [length, statement, ...]. An expression keeps the order of its source.
Operand and operator bytes alternate, so both need only one byte each.
"""

from ...console import SCREEN
from ...trainer import KEYS

# Statements. A jump target takes two bytes, which RUN fills in.
STATEMENTS = (
    "next",  # ends a page of program
    *(
        "let",
        "addto",
        "subto",
        "multo",
        "divto",
        "sdivto",
        "leta",
        "flet",
        "fleta",
        "tell",
    ),
    *("if", "elif", "else", "endif", "while", "endw", "repeat", "until"),
    *("for", "endf", "break", "continue", "proc", "endp", "return", "end"),
    *(
        "call",
        "print",
        "write",
        "put",
        "input",
        "inputs",
        "finput",
        "key",
        "poll",
        "wait",
        "at",
        "output",
    ),
    *("save", "load", "verify", "rewind"),
    # The arrays keep this order, and so do the kinds of names.
    *("word", "byte", "integer", "fraction"),
    *("warray", "array", "iarray", "farray", "pages", "table"),
    "ask",  # input into an array
    "stop",  # ends an immediate statement
)
STATEMENT = {n: i for i, n in enumerate(STATEMENTS)}

# Operators and the marks that end an expression.
MARKS = ("eol", "rp", "rb", "close", "comma", "to", "colon", "assign")
BINARY = {
    "or": 1,
    "xor": 2,
    "and": 3,
    **dict.fromkeys(("eq", "ne", "slt", "norm"), 4),
    "shl": 5,
    **dict.fromkeys(("add", "sub"), 6),
    **dict.fromkeys(("mul", "qmul"), 7),
    "pow": 8,
    # From here on the result depends on the sign.
    **dict.fromkeys(("lt", "gt", "le", "ge"), 4),
    "shr": 5,
    **dict.fromkeys(("div", "mod"), 7),
}
# What follows the index of an element that a statement changes.
UPDATES = {"addeq": "add", "subeq": "sub", "muleq": "mul", "diveq": "div"}
OPERATOR = {n: i for i, n in enumerate((*MARKS, *BINARY, *UPDATES))}
# In an expression with a sign, these operators have codes of their own. Adding
# GROUPED tells the evaluator that a group follows the operator.
GROUPED = 32
FIRST_SIGNED = OPERATOR["lt"]
SIGNED = {
    n: 32 + i for i, n in enumerate(("lt", "gt", "le", "ge", "shr", "div", "mod"))
}
SIGNED_LOOP = GROUPED + OPERATOR["assign"]
SIGNED_DIVEQ = 64 + OPERATOR["diveq"]
SLOW = ("slt", "pow")  # without a routine in the main loop
SYMBOL = dict(eol="", rp=")", rb="]", close="", comma=", ", to=" TO ", colon=" : ")
SYMBOL |= {"assign": " = ", "eq": " == ", "ne": " != ", "lt": " < ", "gt": " > "}
SYMBOL |= {"le": " <= ", "ge": " >= ", "add": " + ", "sub": " - ", "mul": " * "}
SYMBOL |= {"div": " / ", "pow": " ^ "}
SYMBOL |= {n: f" {n.upper()} " for n in "or xor and slt norm shl shr mod qmul".split()}
SYMBOL |= {"addeq": " += ", "subeq": " -= ", "muleq": " *= ", "diveq": " /= "}

# Operands. 0 to 95 stand for themselves and 128 + n for variable n.
SMALL = 96
FUNCTIONS = ("sqrt", "ln", "exp", "sin", "cos", "tan", "atan")
OPERANDS = (
    # "real" is a number with a point and "fvar" a fraction. "fraction" goes in
    # front of an expression with either, and "signed" of a number with a sign.
    *("lit8", "lit16", "real", "fvar", "neg", "not", "text", "signed", "fraction"),
    *("paren", "open", *FUNCTIONS),
    # Inside these, signs are a matter of their own.
    *("abs", "random", "number", "device", "int"),
    *("item", "witem", "fitem", "slice", "same"),
)
OPERAND = {n: SMALL + i for i, n in enumerate(OPERANDS)}

# What the scanner returns: a digit, a letter from 10, an operator from 64,
# punctuation from 96 or a statement from 128.
LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
PUNCTUATION = (
    *("lparen", "lbracket", "point", "not", "quote", "call"),
    # In the order of the operands.
    *(*FUNCTIONS, "abs", "random", "number", "device", "bad"),
)
CLASS = {
    **{c: 10 + i for i, c in enumerate(LETTERS)},
    **{n: 64 + i for n, i in OPERATOR.items()},
    **{n: 96 + i for i, n in enumerate(PUNCTUATION)},
    **{n + "_": 128 + i for n, i in STATEMENT.items()},
}

# Where a word is typed. Keys keep the contacts of the earlier editor.
WORDS = {
    "if": (101, "if_"),
    "else": (231, "else_"),
    "while": (215, "while_"),
    "repeat": (99, "repeat_"),
    "until": (85, "until_"),
    "to": (85, "until_"),
    "for": (104, "for_"),
    "break": (86, "break_"),
    "continue": (90, "continue_"),
    "proc": (219, "proc_"),
    "return": (93, "return_"),
    "end": (100, "end_"),
    "call": (87, "call"),
    "print": (88, "print_"),
    "write": (102, "write_"),
    "put": (98, "put_"),
    "input": (89, "input_"),
    "key": (95, "key_"),
    "poll": (92, "poll_"),
    "wait": (96, "wait_"),
    "at": (201, "at_"),
    # П7 has ВВОД and ВЫВОД here.
    "device": (217, "device"),
    "output": (216, "output_"),
    "save": (232, "save_"),
    "load": (218, "load_"),
    "verify": (228, "verify_"),
    "rewind": (213, "rewind_"),
    "word": (97, "word_"),
    "byte": (225, "byte_"),
    "integer": (229, "integer_"),
    "fraction": (220, "fraction_"),
    # П7 has its functions on the same keys.
    "sin": (163, "sin"),
    "cos": (164, "cos"),
    "tan": (165, "tan"),
    "atan": (166, "atan"),
    "sqrt": (171, "sqrt"),
    "ln": (40, "ln"),
    "exp": (41, "exp"),
    ".": (10, "point"),
    "abs": (214, "abs"),
    "number": (230, "number"),
    "table": (91, "table_"),
    "random": (148, "random"),
    "not": (146, "not"),
    "or": (149, "or"),
    "and": (150, "and"),
    "xor": (194, "xor"),
    "mod": (193, "mod"),
    "shl": (222, "shl"),
    "shr": (223, "shr"),
    "qmul": (224, "qmul"),
    "slt": (226, "slt"),
    "norm": (227, "norm"),
    "==": (155, "eq"),
    "=": (155, "eq"),
    "!=": (147, "ne"),
    "<": (158, "lt"),
    ">": (157, "gt"),
    "<=": (145, "le"),
    ">=": (154, "ge"),
    "+": (12, "add"),
    "-": (11, "sub"),
    "*": (14, "mul"),
    "^": (142, "pow"),
    "/": (13, "div"),
    "(": (42, "lparen"),
    ")": (43, "rp"),
    "[": (179, "lbracket"),
    "]": (180, "rb"),
    ",": (30, "comma"),
    ":": (28, "colon"),
    '"': (151, "quote"),
    "\n": (81, "eol"),
}
COMMANDS = {
    "<RUN>": 77,
    "<LIST>": 38,
    "<ERASE>": 37,
    "<MEM>": 36,
    "<BREAK>": 39,
    "<LINE>": 79,
    "<STEP>": 106,
    "<CONTINUE>": 103,
    "<STOP>": 94,
    "?": 159,
    " ": 15,
}


def contact_classes():
    """The scanner's table, by contact."""
    table = [CLASS["bad"]] * 256
    for i in range(10):
        table[i] = i
    for c in LETTERS:
        table[KEYS[c]] = CLASS[c]
    for contact, name in WORDS.values():
        table[contact] = CLASS[name]
    return table


def typed():
    """The character that each contact enters inside quotes."""
    result = {}
    for char, contact in KEYS.items():
        if len(char) == 1 and char in SCREEN and char != "\n":
            result[contact] = char
    # 007-30 has no exclamation mark. Its number and ' keys are taken.
    result.pop(WORDS['"'][0], None)
    result[33] = "!"
    return result


def contact_glyphs():
    table = [32] * 256
    for contact, char in typed().items():
        table[contact] = SCREEN.index(char, 32) if char != " " else 32
    return table


def check():
    contacts = {}
    for word, (contact, name) in WORDS.items():
        if contacts.setdefault(contact, name) != name:
            raise ValueError(word)
    if set(contacts) & (set(COMMANDS.values()) | {KEYS[c] for c in LETTERS}):
        raise ValueError("a word shares a contact")


check()
