"""Small tests of the trusted renderer and evidence handling. No solver required."""
import contextlib
import io
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from tools import equivalence, equivalence_coverage, equivalence_decimal as decimal, equivalence_flow as flow
from tools import equivalence_memory as memory, rattle
from tools.equivalence import CORE, c_input, replace_once, rtl_input
from tools.equivalence_reference import SELECTORS, render


class Equivalence(unittest.TestCase):
    def setUp(self):
        self.text = "".join(
            f"Emit {op} {sel} Page (Byte (Plus Offset (Num 2))) Acc Z C Arg Z C Z ∷ "
            for op, sel in SELECTORS.items()
        ) + "[]"

    def test_widths(self):
        self.assertIn("offset + 2u", render(self.text, False))
        self.assertIn("16'd0 | offset", render(self.text, True))
        for bad in ["(Num 256)", "(Plus Acc Arg)", "(Choose Acc Acc Arg)",
                    "(Bad Arg)", "(Byte (Plus (Num 65535) Arg))"]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                render(self.text.replace(" Acc ", f" {bad} ", 1), True)

    def test_protocol(self):
        for bad in [self.text + " []", self.text.replace("32 9", "32 11"),
                    self.text.replace("45 0", "44 0"), self.text.replace("Page", "Arg")]:
            with self.assertRaises(ValueError):
                render(bad, False)
        for text in ["", "aa"]:
            with self.assertRaises(ValueError):
                replace_once(text, "a", "b")

    def test_trace_fields(self):
        assignment = dict(assignmentType="variable", sourceLocation={"function": "main"},
                          lhs="acc", value={"binary": "10000000"})
        self.assertEqual(c_input(32, [assignment]), "20 00 00 00 80 00 00 00")
        signals = [{"name": "acc", "data": ["", "10000000", "00000000"]},
                   {"name": "c", "wave": "41."}, {"name": "flags.d10a.q", "wave": "044"}]
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "model.json"
            path.write_text(json.dumps({"signal": signals}))
            self.assertEqual(rtl_input(46, path, False), "2e 00 00 00 80 00 01 00")
            self.assertEqual(rtl_input(32, path, True), "20 00 00 00 80 00 00 00")


class Sources(unittest.TestCase):
    """The proofs depend on names in the C model and the Verilog that others edit."""

    # Ordinary state, which a proof leaves arbitrary or sets by itself.
    STATE = set("""image ram_size ram acc page sp device output input pc bank address stack
        written fault w1 w2 polled printer keys instructions continuous ticks""".split())

    def test_optional_parts_are_disconnected(self):
        text = re.sub(r"/\*.*?\*/", "", (CORE / "functional.h").read_text(), flags=re.S)
        machine = text[:text.index("} iskra_functional;")].rpartition("typedef struct {")[2]
        fields = {re.search(r"(\w+)(\[\w+\])?$", part.strip()).group(1)
                  for line in machine.split(";") if line.strip() for part in line.split(",")}
        header = Path("cosim/equivalence_machine.h").read_text()
        parts = set(re.findall(r"m->(\w+) = ", header))
        self.assertEqual(fields - self.STATE, parts,
                         "disconnect a new optional part in cosim/equivalence_machine.h, or list it as state here")
        for path in Path("cosim").glob("equivalence*.c"):
            proof = path.read_text()
            if "__CPROVER" in proof and "iskra_functional m;" in proof:
                self.assertIn("disconnect(&m);", proof, path)

    def test_every_fault_still_applies(self):
        functional = CORE / "functional.c"
        edits = [((CORE if file.endswith(".c") else Path("rtl")) / file, old, new)
                 for _, _, _, file, old, new in equivalence.FAULTS]
        edits += [(functional, old, new) for _, _, old, new, _ in
                  equivalence.MEMORY_FAULTS + flow.FAULTS + flow.CARD_FAULTS]
        edits += [(functional, old, new) for _, _, _, old, new, _ in decimal.FAULTS]
        edits += [(Path("rtl") / file, old, new) for _, _, file, old, new in decimal.RTL_FAULTS]
        edits.append((functional, "carry = " + decimal.QUOTIENT + ";", ""))
        for path, old, new in edits:
            with self.subTest(old=old):
                self.assertNotEqual(replace_once(path.read_text(), old, new), path.read_text())

    def test_first_failure_stops_the_rest(self):
        started = []

        def fail(item, *_):
            started.append(item["name"])
            raise ValueError("no proof")

        jobs, run = 3, SimpleNamespace(stdout="6.6.0\n")
        with tempfile.TemporaryDirectory() as temp, contextlib.ExitStack() as patches:
            patches.enter_context(contextlib.redirect_stdout(io.StringIO()))
            for target, name, value in [
                (equivalence, "EVIDENCE", Path(temp)), (equivalence, "digest", lambda _: ""),
                (equivalence, "generate", Mock()), (equivalence, "replay", Mock(return_value=1)),
                (memory, "generate", Mock()), (memory, "replay", Mock(return_value=1)),
                (decimal, "generate", Mock()), (rattle, "revision", lambda _: "head"),
                (equivalence_coverage, "coverage", Mock()), (subprocess, "run", Mock(return_value=run)),
                (equivalence, "c_proof", fail), (flow, "prove", fail),
                (sys, "argv", ["equivalence", "c", "--standalone", "--jobs", str(jobs)]),
            ]:
                patches.enter_context(patch.object(target, name, value))
            with self.assertRaisesRegex(ValueError, "no proof"):
                equivalence.main()
            report = json.loads((Path(temp) / "report.json").read_text())
        self.assertEqual(report["status"], "FAILED")
        # Proofs that already run may finish, but no other starts.
        self.assertIn(len(started), range(1, jobs + 1))
        self.assertEqual({c["name"] for c in report["checks"]}, {"reference", *started})


class MemoryEquivalence(unittest.TestCase):
    def test_domain_and_k_exceptions(self):
        from tools.equivalence_memory import opcodes
        families = opcodes()
        self.assertEqual(set(families), {35, 36, 37, *range(63, 256)})
        self.assertTrue(set(families).isdisjoint(SELECTORS))
        for op in range(88, 96):
            self.assertEqual(families[op], "k-store")
            self.assertEqual(families[op + 16], "k")
        self.assertEqual(families[0x57], "sub-low")
        self.assertEqual(families[0x67], "sub-high")

    def test_term_limits(self):
        from tools.equivalence_memory import TERMS, render
        tail = " ∷ ".join(["N 0"] * (len(TERMS) - 1)) + " ∷ []"
        for sv in (False, True):
            self.assertIn("ref_mode", render("Rem X (N 4) ∷ " + tail, sv))
            for bad in ("Div X (N 0)", "Rem X X", "N 8", "If X (N 0) (N 1)",
                        "U", "Rem (Mul X (N 4294967295)) (N 2)"):
                with self.subTest(bad=bad), self.assertRaises(ValueError):
                    render(bad + " ∷ " + tail, sv)

    def test_coverage_separates_layers(self):
        from tools.equivalence_coverage import rows
        checks = [dict(name=name, status="passed") for name in
                  ["reference", "c-memory-addi", "rtl-arithmetic", "rtl-expansion-trial"]]
        report = dict(pilot=False, checks=checks)
        entries = list(rows(report, None))
        self.assertEqual([int(row["opcode"], 16) for row in entries], list(range(256)))
        self.assertEqual(entries[0x23]["c"]["status"], "passed")
        self.assertEqual(entries[0x23]["rtl"]["status"], "partial")
        self.assertEqual(entries[0x23]["rattle"]["status"], "not_run")
        self.assertEqual(entries[0x25]["rtl"]["status"], "not_run")
        self.assertEqual(entries[0x33]["canonical"], "3b")
        self.assertEqual(entries[0x32]["c"]["status"], "unsupported")
        self.assertIsNone(entries[0x23]["firmware"])
        report["pilot"] = True
        checks.append(dict(name="c-memory-k", status="FAILED"))
        entries = list(rows(report, None))
        self.assertEqual(entries[0x68]["rattle"]["status"], "passed")
        self.assertEqual(entries[0x68]["c"]["status"], "failed")
        self.assertEqual(entries[0x58]["c"]["status"], "not_run")

    def test_stale_evidence(self):
        from tools.equivalence_coverage import validate
        with patch.object(rattle, "revision", return_value="head"):
            report = dict(iskra="head", core="head", rattle=rattle.PIN, hashes={__file__: "wrong"})
            with self.assertRaisesRegex(ValueError, "stale evidence"):
                validate(report)
            report["core"] = "old"
            with self.assertRaisesRegex(ValueError, "stale revision"):
                validate(report)

    def test_profile_counts_by_raw_byte(self):
        from tools.equivalence_coverage import firmware
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)
            (path / "provenance.json").write_text(json.dumps(dict(core="head", hashes={"a": "x"})))
            (path / "sessions.json").write_text(json.dumps({
                "one": dict(group="П7", counts={"33 alias": 7, "00 same": 2, "00 cross": 3}),
                "two": dict(group="ALGOL 60", counts={"3b return": 8})
            }))
            with patch("tools.equivalence_coverage.Path", return_value=path), \
                    patch("tools.isa_profile.profile_hashes", return_value={"a": "x"}):
                counts, _ = firmware("head")
                self.assertEqual(counts[0], dict(p7=5, trainer=0))
                self.assertEqual(counts[0x33], dict(p7=7, trainer=0))
                self.assertEqual(counts[0x3b], dict(p7=0, trainer=8))
                self.assertEqual(firmware("old"), (None, "stale"))

    def test_complete_map_requires_all_components(self):
        from tools import equivalence_coverage as coverage
        report = dict(iskra="head", core="head", rattle=rattle.PIN, versions={}, domain="test",
                      status="PASSED", hashes={}, task="ci", pilot=False, checks=[])
        keys = {key for row in coverage.rows(report, None) for layer in coverage.LAYERS
                for key in row[layer]["checks"]}
        with tempfile.TemporaryDirectory() as temp, patch.object(coverage, "EVIDENCE", Path(temp)), \
                patch.object(rattle, "revision", return_value="head"), \
                patch.object(coverage, "firmware", return_value=(None, None)):
            source = Path(temp) / "report.json"
            report["checks"] = [dict(name=k, status="passed") for k in keys - {"rtl-memory"}]
            source.write_text(json.dumps(report))
            with self.assertRaisesRegex(ValueError, "incomplete proof"):
                coverage.coverage()
            report["checks"].append(dict(name="rtl-memory", status="passed"))
            source.write_text(json.dumps(report))
            coverage.coverage()
            data = json.loads((Path(temp) / "coverage.json").read_text())
            self.assertEqual(len(data["opcodes"]), 256)
            self.assertNotIn("passed", data["totals"]["rattle"])


class DecimalEquivalence(unittest.TestCase):
    def test_solver_framing(self):
        from tools.equivalence_decimal import query
        prefix = "(assert a)\n(assert b)\n"
        self.assertTrue(query(prefix + "(check-sat)\n(get-value (a))\n(exit)").startswith(
            prefix + "(check-sat-using "))
        for bad in ["(check-sat)", prefix, prefix + "(check-sat)\n(assert false)"]:
            with self.assertRaises(ValueError):
                query(bad)

    def test_invalid_is_separate(self):
        from tools.equivalence_coverage import rows
        report = dict(pilot=False, checks=[dict(name="c-decimal-quotient", status="passed")])
        partial = list(rows(report, None))
        self.assertEqual(partial[0x3d]["invalid"]["status"], "partial")
        for op in (0x35, 0x36, 0x3d, 0x3e):
            report["checks"].append(dict(name=f"c-decimal-{op:02x}", status="passed"))
        entries = list(rows(report, None))
        for op in (0x35, 0x36):
            self.assertEqual(entries[op]["c"]["status"], "passed")
            self.assertEqual(entries[op]["invalid"], dict(policy="comparison only", status="not_run"))
            self.assertEqual(entries[op+8]["canonical"], entries[op]["opcode"])
            self.assertEqual(entries[op+8]["invalid"], dict(policy="reject before retirement", status="passed"))

    def test_local_comparison_expires(self):
        from tools import equivalence_coverage as coverage
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as temp, patch.object(coverage, "EVIDENCE", Path(temp)):
            report = dict(iskra="head", core="core")
            source = Path(temp) / "bytes.tsv"
            source.write_text("original")
            evidence = dict(report, hashes={str(source): coverage.digest(source)})
            (Path(temp) / "decimal-invalid.json").write_text(json.dumps(evidence))
            self.assertIn("decimal-invalid", coverage.local_evidence(report))
            self.assertFalse(coverage.local_evidence(dict(report, core="other")))
            source.write_text("changed")
            self.assertFalse(coverage.local_evidence(report))


class ProofDiagnostics(unittest.TestCase):
    def test_partial_timeout(self):
        import subprocess
        from tools.equivalence import timeout_evidence

        item = {"name": "c-step-20", "status": "FAILED"}
        error = subprocess.TimeoutExpired(["cbmc", Path("test.c")], 90,
                                          output=b"[partial", stderr="diagnostic")
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)
            timeout_evidence(item, error, path)
            self.assertEqual(item["status"], "FAILED")
            self.assertEqual(item["failure"], "timeout")
            self.assertEqual(item["command"], ["cbmc", "test.c"])
            self.assertEqual((path / "c-step-20.partial.stdout").read_bytes(), b"[partial")
            self.assertEqual((path / "c-step-20.partial.stderr").read_text(), "diagnostic")
