import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / "skills" / "natural-author-editor"
sys.path[:0] = [str(SKILL / "scripts"), str(ROOT / "evals")]

import check_edit  # noqa: E402
import run_checker  # noqa: E402


class Package(unittest.TestCase):
    def test_frontmatter(self):
        text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        self.assertTrue(text.startswith("---\n"))
        head = text.split("---\n", 2)[1]
        self.assertRegex(head, rf"(?m)^name: {SKILL.name}$")
        description = re.search(r"(?ms)^description: >\n(.*?)^\w", head).group(1)
        self.assertLessEqual(len(" ".join(description.split())), 1024)

    def test_versions_agree(self):
        plugin = json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
        newest = re.search(r"(?m)^## (\S+)", (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")).group(1)
        self.assertEqual({check_edit.VERSION, plugin["version"], newest}, {check_edit.VERSION})

    def test_files_named_in_the_text_exist(self):
        for path in [*ROOT.glob("*.md"), ROOT / "evals" / "README.md"]:
            for link in re.findall(r"\]\((?!https?:|#)([^)#]+)\)", path.read_text(encoding="utf-8")):
                with self.subTest(f"{path.name}: {link}"):
                    self.assertTrue((path.parent / link).exists())
        for name in re.findall(r"`((?:references|scripts)/[\w./]+)`", (SKILL / "SKILL.md").read_text(encoding="utf-8")):
            with self.subTest(name):
                self.assertTrue((SKILL / name).exists())

    def test_checker_numbers_in_the_docs_are_current(self):
        cases = json.loads((ROOT / "evals" / "checker_cases.json").read_text(encoding="utf-8"))
        caught, missed, quiet, noisy = run_checker.score(cases)
        text = (ROOT / "evals" / "README.md").read_text(encoding="utf-8")
        self.assertIn(f"catches {len(caught)} of the {len(caught) + len(missed)}", text)
        self.assertIn(f"stays quiet on all {len(quiet)}", text)
        self.assertEqual(noisy, [])

    def test_comparison_table_matches_the_verdicts(self):
        import contextlib
        import io

        import tally_rewrites
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            tally_rewrites.main()
        text = (ROOT / "evals" / "README.md").read_text(encoding="utf-8")
        self.assertIn(out.getvalue().strip(), text)


if __name__ == "__main__":
    unittest.main()
