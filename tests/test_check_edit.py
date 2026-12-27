import io
import json
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "skills" / "natural-author-editor" / "scripts" / "check_edit.py"
sys.path[:0] = [str(SCRIPT.parent), str(ROOT / "evals")]

import check_edit  # noqa: E402
from check_edit import CHANGED, compare, pairs  # noqa: E402


def kinds(before, after, level=None):
    return {f.kind for f in compare(before, after) if level in (None, f.level)}


def run(*args, stdin=""):
    out, err, old = io.StringIO(), io.StringIO(), sys.stdin
    sys.stdin = io.StringIO(stdin)
    try:
        with redirect_stdout(out), redirect_stderr(err):
            code = check_edit.main([str(a) for a in args])
    except SystemExit as stop:
        code = stop.code
    finally:
        sys.stdin = old
    return code, out.getvalue(), err.getvalue()


class LabelledCases(unittest.TestCase):
    """Every pair in evals/checker_cases.json, one subtest each."""

    cases = json.loads((ROOT / "evals" / "checker_cases.json").read_text(encoding="utf-8"))

    def test_moved_claims_are_reported(self):
        for case in self.cases:
            if case["expect"] and not case.get("known_miss"):
                with self.subTest(case["id"]):
                    self.assertTrue(kinds(case["original"], case["edited"]) & set(case["expect"]))

    def test_faithful_edits_are_quiet(self):
        for case in self.cases:
            if not case["expect"]:
                with self.subTest(case["id"]):
                    self.assertEqual(compare(case["original"], case["edited"]), [])

    def test_known_misses_are_still_misses(self):
        # When a rule starts to catch one, move it out of the known misses and
        # update the numbers in the README.
        for case in self.cases:
            if case.get("known_miss"):
                with self.subTest(case["id"]):
                    self.assertFalse(kinds(case["original"], case["edited"]) & set(case["expect"]))


class Reading(unittest.TestCase):
    def test_same_text_has_no_findings(self):
        for path in [*ROOT.glob("*.md"), *ROOT.glob("skills/**/*.md"), *ROOT.glob("examples/*.md")]:
            with self.subTest(path.name):
                text = path.read_text(encoding="utf-8")
                self.assertEqual(compare(text, text), [])

    def test_odd_input_does_not_crash(self):
        for a, b in [("", ""), ("a", ""), ("", "x"), ("```\nx", "y"), ('"""" \' [ ](', "((("),
                     ("१२ हिन्दी", "हिन्दी"), ("\r\n\r\n", "\n")]:
            with self.subTest(a=a, b=b):
                compare(a, b)

    def test_long_single_sentence_is_fast_enough(self):
        text = " ".join(f"the team may ship {i} parts and" for i in range(3000))
        self.assertEqual(compare(text, text), [])

    def test_markdown_marks_do_not_matter(self):
        self.assertEqual(kinds("Costs fell **12%** in *May 2026*.", "Costs fell 12% in May 2026."), set())

    def test_a_title_is_not_joined_to_the_next_line(self):
        text = check_edit.Text("Exports\nFiles finish in 2 minutes.\nThey stay\nfor a week.")
        self.assertEqual(text.sentences, ["Exports", "Files finish in 2 minutes.", "They stay for a week."])

    def test_abbreviation_does_not_end_a_sentence(self):
        self.assertEqual(len(check_edit.Text("We met Dr. Rao. She agreed.").sentences), 2)


class Exact(unittest.TestCase):
    def test_indian_numbering(self):
        self.assertEqual(kinds("It cost ₹5 lakh.", "It cost ₹5,00,000."), set())
        self.assertIn("number", kinds("It cost ₹5 lakh.", "It cost ₹5 crore."))

    def test_code_with_markdown_inside(self):
        self.assertEqual(kinds("Type `[text](url)` here.", "Here, type `[text](url)`."), set())
        self.assertIn("code", kinds("Run `make test` first.", "Run `make tests-all` first."))

    def test_fenced_code_must_match(self):
        self.assertIn("code", kinds("Do:\n```\nrm a\n```\n", "Do:\n```\nrm b\n```\n"))

    def test_date_that_leaves_out_the_year_is_not_a_change(self):
        self.assertEqual(kinds("Due May 3, 2026.", "Due May 3."), set())

    def test_named_citation(self):
        self.assertIn("citation", kinds("Sleep matters (Rao et al., 2021).", "Sleep matters (Rao et al., 2012)."))

    def test_word_after_may_is_not_a_date(self):
        self.assertEqual(kinds("It may rain.", "It might rain."), set())

    def test_the_month_of_may_is_not_a_hedge(self):
        self.assertEqual(kinds("The dock closes in May for repairs.", "In May the dock is closed for repairs."), set())

    def test_both_directions_in_the_original(self):
        text = "Errors fell from 36 to 8. Calls did not go from 8 to 36."
        self.assertEqual(kinds(text, text + " Good."), set())


class CommandLine(unittest.TestCase):
    def setUp(self):
        self.dir = Path(self.enterContext(tempfile.TemporaryDirectory())) if hasattr(self, "enterContext") else None
        if self.dir is None:
            tmp = tempfile.TemporaryDirectory()
            self.addCleanup(tmp.cleanup)
            self.dir = Path(tmp.name)
        self.a, self.b = self.dir / "a.md", self.dir / "b.md"
        self.a.write_text("It may save 5 hours.\n", encoding="utf-8")

    def test_exit_codes(self):
        self.b.write_text("It might save 5 hours.\n", encoding="utf-8")
        self.assertEqual(run(self.a, self.b)[0], 0)
        self.b.write_text("It saves 5 hours.\n", encoding="utf-8")
        self.assertEqual(run(self.a, self.b)[0], 0)
        self.assertEqual(run("--strict", self.a, self.b)[0], 1)
        self.b.write_text("It may save 6 hours.\n", encoding="utf-8")
        self.assertEqual(run(self.a, self.b)[0], 1)

    def test_missing_file_is_not_a_pass(self):
        code, _, err = run(self.a, self.dir / "nope.md")
        self.assertEqual(code, 2)
        self.assertIn("nope.md", err)

    def test_wrong_number_of_files(self):
        self.assertEqual(run(self.a)[0], 2)

    def test_allow_and_stdin(self):
        self.assertEqual(run(self.a, "-", "--allow", "5 hours", "--allow", "6 hours", stdin="It may save 6 hours.")[0], 0)

    def test_json_and_pairs(self):
        self.b.write_text("It saves 5 hours.\n", encoding="utf-8")
        _, out, _ = run("--json", "--pairs", self.a, self.b)
        data = json.loads(out)[0]
        self.assertEqual(data["findings"][0]["kind"], "certainty")
        self.assertEqual(data["pairs"], [{"before": "It may save 5 hours.", "after": "It saves 5 hours."}])

    def test_git(self):
        def git(*args):
            subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com",
                            "-c", "commit.gpgsign=false", *args], cwd=self.dir, check=True, capture_output=True)
        git("init", "-q")
        git("add", "a.md")
        git("commit", "-qm", "x")
        self.a.write_text("It may save 7 hours.\n", encoding="utf-8")
        code, out, _ = run("--git", "HEAD", self.a)
        self.assertEqual(code, 1)
        self.assertIn("5 hours", out)
        self.assertEqual(run("--git", "HEAD", self.b)[0], 2)


class Pairs(unittest.TestCase):
    def test_only_changed_claims_are_listed(self):
        before = "We may close early. The sky was blue. Bring 2 forms."
        after = "We close early. The sky was blue. Bring 2 forms."
        self.assertEqual(pairs(before, after), [("We may close early.", "We close early.")])

    def test_lost_claim_has_an_empty_counterpart(self):
        self.assertEqual(pairs("Lunch is free. Results may vary between sites.", "Lunch is free."),
                         [("Results may vary between sites.", "")])


if __name__ == "__main__":
    unittest.main()
