"""Offline checks for the markdown pages of the book. No Beacon instance is necessary."""
import ast
import sys
from pathlib import Path

import pytest
import sqlglot

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from run_book_examples import python_blocks  # noqa: E402

PAGES = sorted((ROOT / "book").rglob("*.md"))
CONTENTS = (ROOT / "myst.yml").read_text(encoding="utf-8")


def sql_strings(block):
    """Return the text of each sql_query call in a code block."""
    found = []
    for node in ast.walk(ast.parse(block)):
        if isinstance(node, ast.Call) and getattr(node.func, "attr", "") == "sql_query":
            found.append(ast.literal_eval(node.args[0]))
    return found


def test_python_blocks_are_found(tmp_path):
    page = tmp_path / "page.md"
    page.write_text("text\n\n```python\nx = 1\n```\n\n```bash\nls\n```\n\n```python\ny = 2\n```\n", encoding="utf-8")
    assert python_blocks(page) == ["x = 1\n", "y = 2\n"]


@pytest.mark.parametrize("page", PAGES, ids=lambda p: p.relative_to(ROOT).as_posix())
def test_page(page):
    text = page.read_text(encoding="utf-8")
    assert page.relative_to(ROOT).as_posix() in CONTENTS, "the page is not in myst.yml"
    assert "eyJ" not in text, "the page holds a token"
    assert "This part comes in a later release." not in text
    for block in python_blocks(page):
        for sql in sql_strings(block):
            assert isinstance(sqlglot.parse_one(sql, read="postgres"), sqlglot.exp.Select)
            assert "WHERE" in sql or "LIMIT" in sql, "an example must have a filter or a limit"
