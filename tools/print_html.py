"""Use the same offline A4 print pipeline for both Iskra manuals."""

import os
import subprocess
import tempfile


def print_html(src, dest):
    with tempfile.TemporaryDirectory() as profile:
        subprocess.run(
            [
                os.environ.get("CHROME", "google-chrome"),
                "--headless",
                "--disable-gpu",
                "--disable-background-networking",
                f"--user-data-dir={profile}",
                "--no-pdf-header-footer",
                f"--print-to-pdf={dest}",
                src.as_uri(),
            ],
            check=True,
            timeout=80,
        )
    return subprocess.check_output(["pdftotext", "-layout", dest, "-"], text=True)
