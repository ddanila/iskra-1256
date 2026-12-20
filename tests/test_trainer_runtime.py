"""Independent controls for the runtime inspector."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from tools import trainer_program as lab
from tools.trainer import prepare
from tools.trainer_cases import algol
from tools.trainer_computation import inspect
from tools.trainer_lifetimes import checkpoints, resolve
from tools.trainer_program_inspect import inspect_block
from tools.trainer_runtime import local, model


class Runtime(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        prepare()

    def playback(self, source, wide=False):
        with TemporaryDirectory() as folder, patch.object(lab, "OUT", Path(folder)):
            item, block = lab.record("a", "held-runtime", source)
            key = item["id"]
            (lab.OUT / (key + ".block")).write_bytes(block)
            play, after = lab.run(
                "play-" + key,
                "<TAPE>" + ("<D-RUN>" if wide else "") + "<DISPLAY>",
                block,
                True,
                compute=True,
                runtime=True,
            )
            self.assertEqual(block, after)
            self.assertIn("!0017 STOP", play["output"])
            rows = list(checkpoints(lab.OUT / ("play-" + key + ".memory")))
            return block, inspect(key, {"playback": play}, memory_events=rows)

    def test_independent_array_sizes(self):
        for size, wide in ((71, False), (421, True)):
            _, report = self.playback(local(size), wide)
            model("rt-array-" + str(size), report, 7 if wide else 4, 7)
            m = report["memory"]
            self.assertEqual(m["minimumGap"], m["predictedGap"])
            self.assertEqual(
                report["calls"][0]["localCells"][0]["size"], size * (7 if wide else 4)
            )

    def test_two_value_arguments_and_missing_evidence(self):
        source = algol(
            "A:=2;P(A,A)", "REAL A;PROCEDURE P(X,Y);VALUE X,Y;REAL X,Y;A:=X+Y;"
        )
        block, report = self.playback(source, True)
        (call,) = report["calls"]
        memory = call["memory"]
        self.assertEqual(
            memory["start"]["workspace"] - memory["before"]["workspace"], 17
        )
        self.assertEqual(memory["last"]["workspace"], memory["before"]["workspace"])
        self.assertEqual([b["copiedValue"] for b in call["bindings"]], ["2", "2"])
        run = report["execution"]
        run["memoryEvents"].remove(memory["before"])
        with self.assertRaisesRegex(ValueError, "missing call site"):
            inspect_block(block, {"trial": run})
        del run["memoryEvents"]
        self.assertNotIn("memory", inspect_block(block, {"trial": run}))

    def test_unresolved_formal(self):
        binding = {"tag": 200, "storage": "indirect", "address": 250}
        other = {"tag": 250, "storage": "indirect", "address": 200}
        parent = {"parent": None, "bindings": [other]}
        child = {"parent": 1, "bindings": [binding]}
        self.assertEqual(
            resolve({"calls": [parent, child]}, child, binding), ([200, 250], None)
        )
        self.assertEqual(
            resolve({"calls": [parent]}, parent, other), ([250, 200], None)
        )
