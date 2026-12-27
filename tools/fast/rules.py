"""Reviewed selections verified offline by python -m tools.fast.search."""

# ACC initially clear. X is an unaliased byte register. Final flags are
# those of the final addition in the binary multiplication expansion.
PRODUCTS = {2: ("ADD X", "ADD X"), 3: ("ADD X", "ADD X", "ADD X")}
IMMEDIATES = {252: "SUBK 4", 253: "SUBK 3", 254: "SUBK 2", 255: "SUBK 1"}
