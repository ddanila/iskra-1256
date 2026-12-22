import tempfile
import unittest
from pathlib import Path

from tools import docs_check


class Documents(unittest.TestCase):
    def errors(self, pages, submodules=()):
        with tempfile.TemporaryDirectory() as tmp:
            for name, text in pages.items():
                path = Path(tmp, name)
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text)
            for name in submodules:
                Path(tmp, name).mkdir(parents=True)
            return docs_check.check(Path(tmp), list(pages), submodules)

    def test_valid(self):
        pages = {
            "README.md": "[a](docs/a.md#п7-and-ram-1) [f](firmware/) [web](https://x.org/#y)",
            "docs/a.md": "# П7 and RAM\n## П7 and `RAM`\n```\n[x](absent.md)\n```\n`[y](no.md)`",
            "firmware/README.md": "[b](b.md)",
            "firmware/b.md": "[sheet](../third_party/s/x.pdf)",
        }
        self.assertEqual(self.errors(pages, ["third_party/s"]), [])

    def test_broken(self):
        pages = {
            "README.md": "[a](docs/a.md#absent) [f](firmware/README.md) [b](firmware/b.md)",
            "docs/a.md": "# Title\n[gone](gone.md)\n```\n# Not a heading\n```\n[c](#not-a-heading)",
            "docs/lost.md": "# Lost",
            "firmware/README.md": "",
            "firmware/b.md": "",
        }
        self.assertEqual(
            sorted(self.errors(pages)),
            [
                "README.md: no heading for docs/a.md#absent",
                "docs/a.md: missing gone.md",
                "docs/a.md: no heading for #not-a-heading",
                "docs/lost.md: cannot be reached from README.md",
                "firmware/b.md: not listed in firmware/README.md",
            ],
        )
