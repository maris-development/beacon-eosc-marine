"""Run the Python examples of the book pages on a Beacon instance.

The script runs the `python` code blocks of each page in order, in a temporary folder.
It needs the environment variable BEACON_TOKEN.

Usage: python tools/run_book_examples.py [page.md ...]
"""
import contextlib
import io
import os
import re
import sys
import tempfile
import warnings
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BLOCK = re.compile(r"^```python\n(.*?)^```", re.M | re.S)


def python_blocks(path: Path) -> list[str]:
    return BLOCK.findall(path.read_text(encoding="utf-8"))


def run_page(path: Path) -> str | None:
    """Run the blocks of one page. Return the error text, or None."""
    scope, output = {}, io.StringIO()
    start_dir = os.getcwd()
    with tempfile.TemporaryDirectory() as work:
        os.chdir(work)
        try:
            for number, block in enumerate(python_blocks(path), start=1):
                try:
                    with contextlib.redirect_stdout(output), warnings.catch_warnings():
                        warnings.simplefilter("ignore")
                        exec(block, scope)
                except Exception as error:
                    return f"block {number}: {' '.join(str(error).split())[:600]}"
        finally:
            os.chdir(start_dir)
    if os.environ.get("SHOW_OUTPUT"):
        print(output.getvalue())
    return None


def main(arguments: list[str]) -> int:
    pages = [Path(a).resolve() for a in arguments] or sorted((ROOT / "book").rglob("*.md"))
    failed = 0
    for page in pages:
        if not python_blocks(page):
            continue
        error = run_page(page)
        failed += error is not None
        print(f"{page.relative_to(ROOT).as_posix()}: {'FAILED ' + error if error else 'OK'}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
