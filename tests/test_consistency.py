"""Checks that the pieces of the project still fit together.

Run:  pytest tests/test_consistency.py

(1) Every generated text file uses "\n" line endings, so a rebuild gives the same
bytes on Windows, Mac and Linux (and git shows no false "modified" files).
(2) The number of tests quoted in both READMEs is the number pytest really finds.
(3) Every local link in the hand-written documents points to a file that exists.
"""

import re
import subprocess
import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Folders written by the scripts, and the text file types inside them
GENERATED_DIRS = ["data/processed", "outputs/charts/html", "powerbi", "sql/results", "docs"]
TEXT_SUFFIXES = {".csv", ".json", ".md", ".html", ".tmdl", ".pbip", ".pbir", ".pbism"}

# Hand-written documents (paths in links are relative to each document's folder)
DOCUMENTS = [
    "README.md",
    "README_FR.md",
    "DATA_NOTICE.md",
    "data/SOURCES.md",
    "powerbi/POWER_BI_GUIDE.md",
    "powerbi/EXPECTED_VALUES.md",
]


def generated_text_files() -> list[Path]:
    files = []
    for folder in GENERATED_DIRS:
        for path in (PROJECT_ROOT / folder).rglob("*"):
            # .pbi/ = Power BI Desktop's own local settings, not written by our scripts
            if path.is_file() and path.suffix in TEXT_SUFFIXES and ".pbi" not in path.parts:
                files.append(path)
    return files


def test_generated_files_use_unix_line_endings():
    files = generated_text_files()
    assert len(files) > 30, "generated files not found: run python run_all.py first"
    with_crlf = [str(p.relative_to(PROJECT_ROOT)) for p in files if b"\r\n" in p.read_bytes()]
    assert not with_crlf, f"Windows line endings (\\r\\n) in: {with_crlf}"


def test_readmes_quote_the_real_number_of_tests():
    # --collect-only lists the tests without running them
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "--collect-only", "-q", "-p", "no:cacheprovider"],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
    )
    collected = int(re.search(r"(\d+) tests? collected", result.stdout).group(1))
    for name in ["README.md", "README_FR.md"]:
        text = (PROJECT_ROOT / name).read_text(encoding="utf-8")
        # "142 `pytest` tests", "142 data-quality tests", "142 tests `pytest`"
        quoted = {int(n) for n in re.findall(r"(\d+) (?:`pytest` |data-quality )?tests\b", text)}
        assert quoted == {collected}, f"{name} quotes {quoted} tests, pytest finds {collected}"


def test_french_readme_uses_non_breaking_spaces():
    """Canadian French typography (OQLF): a non-breaking space (U+00A0), not a normal one,
    in 1 955,1 / 88,84 $ / 47 % / 915 MW / 17 h, before ":" and inside « »."""
    text = (PROJECT_ROOT / "README_FR.md").read_text(encoding="utf-8")
    prose = re.sub(r"```.*?```|`[^`\n]*`|\]\([^)]*\)", "", text, flags=re.S)
    rules = {
        "between digit groups": r"\d (?=\d{3}(?!\d))",
        "before a unit": r"\d (?=(?:\$|%|MWh?\b|GWh\b|TWh\b|h\b))",
        "before a colon": r"\S (?=:(?!//))",
        "inside guillemets": r"« | »",
    }
    for rule, pattern in rules.items():
        found = [prose[max(0, m.start() - 15) : m.end() + 10] for m in re.finditer(pattern, prose)]
        # In VS Code: replace the space with a non-breaking one (Alt+0160 on Windows)
        assert not found, f"normal space {rule} in README_FR.md: {found}"


@pytest.mark.parametrize("document", DOCUMENTS)
def test_document_links_exist(document):
    """[text](path) and ![alt](path): every local path must exist."""
    path = PROJECT_ROOT / document
    targets = re.findall(r"\]\(([^)\s]+)\)", path.read_text(encoding="utf-8"))
    for target in targets:
        if target.startswith(("http://", "https://", "mailto:", "#")):
            continue
        local = target.split("#")[0]  # drop a #section anchor
        assert (path.parent / local).exists(), f"{document}: broken link {target}"


def roadmap_items(document: str, heading: str) -> list[str]:
    """The bold item names in the Roadmap section of one README."""
    text = (PROJECT_ROOT / document).read_text(encoding="utf-8")
    section = text.split(heading, 1)[1].split("\n## ", 1)[0]
    return re.findall(r"^- \*\*(.+?)\s*:\*\*", section, flags=re.M)


def test_roadmap_matches_in_both_readmes_and_has_no_dates():
    english = roadmap_items("README.md", "## 6. Roadmap")
    french = roadmap_items("README_FR.md", "## 6. Feuille de route")
    assert len(english) == len(french) == 6, (english, french)
    for document, heading in [("README.md", "## 6. Roadmap"), ("README_FR.md", "## 6. Feuille")]:
        text = (PROJECT_ROOT / document).read_text(encoding="utf-8")
        section = text.split(heading, 1)[1].split("\n## ", 1)[0]
        # A plan, not a schedule: no years, quarters or deadlines
        assert not re.search(r"\b20\d\d\b|\bQ[1-4]\b|deadline|by the end|échéance", section)
