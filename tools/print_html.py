"""Use the same offline A4 print pipeline for both Iskra manuals."""

import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


def chrome():
    if override := os.environ.get("CHROME"):
        return override
    if executable := shutil.which("google-chrome"):
        return executable
    if sys.platform == "darwin":
        for folder in (Path("/Applications"), Path.home() / "Applications"):
            app = folder / "Google Chrome.app/Contents/MacOS/Google Chrome"
            if app.is_file() and os.access(app, os.X_OK):
                return str(app)
    raise FileNotFoundError("Install Google Chrome or set CHROME to its executable")


def print_html(src, dest):
    # Chrome exits with 0 when it cannot write the file. An old PDF would pass.
    dest.unlink(missing_ok=True)
    with tempfile.TemporaryDirectory() as profile:
        subprocess.run(
            [
                chrome(),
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
    if not dest.is_file():
        raise FileNotFoundError(f"Chrome did not write {dest}")
    return subprocess.check_output(["pdftotext", "-layout", dest, "-"], text=True)
