import shutil
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts"))

import check_templates  # noqa: E402

RAW = check_templates.RAW_PREFIX

GOOD = f"""<?xml version="1.0"?>
<Container version="2">
  <Name>demo</Name>
  <Repository>ghcr.io/example/demo:latest</Repository>
  <Support>https://example.com/issues</Support>
  <Project>https://example.com</Project>
  <Overview>Demo app.</Overview>
  <Changes>
### 1.1.0 (2026-02-01)
- Newer.
### 1.0.0 (2026-01-01)
- First.
</Changes>
  <Category>Tools:</Category>
  <TemplateURL>{RAW}templates/demo.xml</TemplateURL>
  <Icon>{RAW}images/demo.png</Icon>
</Container>
"""


class CheckTemplatesTest(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root)
        (self.root / "templates").mkdir()
        (self.root / "images").mkdir()
        (self.root / "images" / "demo.png").write_bytes(b"")
        (self.root / "ca_profile.xml").write_text(
            f"<CommunityApplications><Icon>{RAW}images/demo.png</Icon></CommunityApplications>"
        )

    def check(self, template: str) -> list[str]:
        (self.root / "templates" / "demo.xml").write_text(template)
        return check_templates.check_repo(self.root)

    def assert_one_problem(self, template: str, fragment: str) -> None:
        problems = self.check(template)
        self.assertEqual(len(problems), 1, problems)
        self.assertIn(fragment, problems[0])

    def test_good_template_passes(self) -> None:
        self.assertEqual(self.check(GOOD), [])

    def test_this_repo_passes(self) -> None:
        self.assertEqual(check_templates.check_repo(REPO), [])

    def test_broken_xml(self) -> None:
        self.assert_one_problem(GOOD.replace("</Overview>", ""), "not valid XML")

    def test_missing_required_field(self) -> None:
        self.assert_one_problem(GOOD.replace("<Support>https://example.com/issues</Support>", ""), "<Support>")

    def test_name_differs_from_file(self) -> None:
        self.assert_one_problem(GOOD.replace("<Name>demo</Name>", "<Name>other</Name>"), "<Name>")

    def test_wrong_template_url(self) -> None:
        self.assert_one_problem(GOOD.replace("templates/demo.xml", "templates/x.xml"), "<TemplateURL>")

    def test_icon_file_missing(self) -> None:
        self.assert_one_problem(GOOD.replace("images/demo.png</Icon>", "images/gone.png</Icon>"), "missing file")

    def test_external_icon_is_not_checked(self) -> None:
        self.assertEqual(self.check(GOOD.replace(f"{RAW}images/demo.png", "https://example.com/i.png")), [])

    def test_beta_tag_without_flag(self) -> None:
        self.assert_one_problem(GOOD.replace(":latest", ":beta"), ":beta")

    def test_beta_flag_without_tag(self) -> None:
        self.assert_one_problem(GOOD.replace("<Overview>", "<Beta>true</Beta><Overview>"), ":beta")

    def test_changes_heading_without_date(self) -> None:
        self.assert_one_problem(GOOD.replace("### 1.0.0 (2026-01-01)", "### 1.0.0"), "heading")

    def test_changes_invalid_date(self) -> None:
        self.assert_one_problem(GOOD.replace("2026-01-01", "2026-13-01"), "invalid date")

    def test_changes_not_newest_first(self) -> None:
        self.assert_one_problem(GOOD.replace("2026-01-01", "2026-03-01"), "newest first")

    def test_missing_profile_icon(self) -> None:
        (self.root / "ca_profile.xml").write_text(
            f"<CommunityApplications><Icon>{RAW}images/none.png</Icon></CommunityApplications>"
        )
        self.assert_one_problem(GOOD, "ca_profile.xml")


if __name__ == "__main__":
    unittest.main()
