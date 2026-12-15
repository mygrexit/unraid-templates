import shutil
import subprocess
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
        self.assert_one_problem(GOOD.replace(":latest", ":beta"), "':beta'")

    def test_beta_flag_without_tag(self) -> None:
        self.assert_one_problem(GOOD.replace("<Overview>", "<Beta>true</Beta><Overview>"), "':beta'")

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

    def test_indented_bad_heading(self) -> None:
        self.assert_one_problem(GOOD.replace("### 1.0.0 (2026-01-01)", "  ### 1.0.0"), "heading")

    def test_indented_heading_not_newest_first(self) -> None:
        self.assert_one_problem(GOOD.replace("### 1.0.0 (2026-01-01)", "  ### 1.0.0 (2026-09-01)"), "newest first")

    def test_hash_without_space_is_not_a_heading(self) -> None:
        self.assertEqual(self.check(GOOD.replace("- First.", "#12 fixed upstream")), [])

    def test_heading_at_another_level(self) -> None:
        self.assert_one_problem(GOOD.replace("### 1.0.0 (2026-01-01)", "## 1.0.0 (2026-01-01)"), "heading")

    def test_subheading_in_changes(self) -> None:
        self.assert_one_problem(GOOD.replace("- First.", "#### Fixed"), "heading")

    def test_pinned_prerelease_tag_is_not_the_beta_tag(self) -> None:
        template = GOOD.replace(":latest", ":0.3.0-beta.1").replace("<Overview>", "<Beta>true</Beta><Overview>")
        self.assert_one_problem(template, "':beta'")

    def test_blob_url_into_this_repo(self) -> None:
        blob = "https://github.com/mygrexit/unraid-templates/blob/main/images/demo.png"
        self.assert_one_problem(GOOD.replace(f"{RAW}images/demo.png", blob), "raw.githubusercontent.com")

    def test_icon_not_tracked_by_git(self) -> None:
        subprocess.run(["git", "init", "-q", str(self.root)], check=True)
        subprocess.run(["git", "-C", str(self.root), "add", "templates", "ca_profile.xml"], check=True)
        problems = self.check(GOOD)
        self.assertTrue(problems and all("not in git" in p for p in problems), problems)

    def test_icon_tracked_by_git(self) -> None:
        subprocess.run(["git", "init", "-q", str(self.root)], check=True)
        subprocess.run(["git", "-C", str(self.root), "add", "."], check=True)
        self.assertEqual(self.check(GOOD), [])

    def test_profile_wrong_root(self) -> None:
        (self.root / "ca_profile.xml").write_text("<Container/>")
        self.assert_one_problem(GOOD, "<CommunityApplications>")

    def test_unreadable_template_is_reported(self) -> None:
        (self.root / "templates" / "x.xml").mkdir()
        self.assert_one_problem(GOOD, "cannot read")


if __name__ == "__main__":
    unittest.main()
