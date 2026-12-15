"""Checks ca_profile.xml and templates/*.xml before they reach Community Apps.

Usage: python3 scripts/check_templates.py [repo-root]
Prints one line per problem and exits 1 if there is any. Standard library only.
"""

import datetime
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

RAW_PREFIX = "https://raw.githubusercontent.com/mygrexit/unraid-templates/main/"
REQUIRED = ("Name", "Repository", "Support", "Project", "Overview", "Category", "TemplateURL", "Icon")
HEADING = re.compile(r"^### (\S+) \((\d{4}-\d{2}-\d{2})\)$")


def _parse(path: Path, problems: list[str]) -> ET.Element | None:
    try:
        return ET.parse(path).getroot()
    except ET.ParseError as err:
        problems.append(f"{path.name}: not valid XML ({err})")
        return None


def _check_own_url(where: str, field: str, url: str, root: Path, problems: list[str]) -> None:
    """A URL into this repo must point to a file that exists on this branch."""
    if url.startswith(RAW_PREFIX) and not (root / url[len(RAW_PREFIX):]).is_file():
        problems.append(f"{where}: {field} points to a missing file: {url}")


def _check_changes(where: str, text: str, problems: list[str]) -> None:
    previous: datetime.date | None = None
    for line in text.splitlines():
        if not line.startswith("#"):
            continue
        match = HEADING.match(line.strip())
        if not match:
            problems.append(f"{where}: Changes heading is not '### <version> (YYYY-MM-DD)': {line.strip()}")
            continue
        try:
            date = datetime.date.fromisoformat(match.group(2))
        except ValueError:
            problems.append(f"{where}: Changes heading has an invalid date: {line.strip()}")
            continue
        if previous is not None and date > previous:
            problems.append(f"{where}: Changes are not newest first: {line.strip()}")
        previous = date


def check_template(path: Path, root: Path) -> list[str]:
    problems: list[str] = []
    where = f"templates/{path.name}"
    tree = _parse(path, problems)
    if tree is None:
        return problems
    if tree.tag != "Container":
        return [f"{where}: root element is <{tree.tag}>, expected <Container>"]

    def text(tag: str) -> str:
        return (tree.findtext(tag) or "").strip()

    for tag in REQUIRED:
        if not text(tag):
            problems.append(f"{where}: <{tag}> is missing or empty")
    if text("Name") and text("Name") != path.stem:
        problems.append(f"{where}: <Name> is '{text('Name')}', expected the file name '{path.stem}'")
    expected_url = f"{RAW_PREFIX}templates/{path.name}"
    if text("TemplateURL") and text("TemplateURL") != expected_url:
        problems.append(f"{where}: <TemplateURL> should be {expected_url}")
    _check_own_url(where, "<Icon>", text("Icon"), root, problems)
    beta_tag = text("Repository").endswith(":beta")
    beta_flag = text("Beta").lower() == "true"
    if beta_tag != beta_flag:
        problems.append(f"{where}: image tag ':beta' and <Beta>true</Beta> must go together")
    _check_changes(where, tree.findtext("Changes") or "", problems)
    return problems


def check_repo(root: Path) -> list[str]:
    problems: list[str] = []
    profile = root / "ca_profile.xml"
    if not profile.is_file():
        problems.append("ca_profile.xml is missing")
    else:
        tree = _parse(profile, problems)
        if tree is not None:
            _check_own_url("ca_profile.xml", "<Icon>", (tree.findtext("Icon") or "").strip(), root, problems)
    templates = sorted((root / "templates").glob("*.xml"))
    if not templates:
        problems.append("templates/ has no *.xml files")
    for path in templates:
        problems.extend(check_template(path, root))
    return problems


def main() -> int:
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
    problems = check_repo(root)
    for problem in problems:
        print(problem)
    if problems:
        return 1
    print("templates ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
