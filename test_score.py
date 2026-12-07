#!/usr/bin/env python3
"""tests for score.py"""

from __future__ import annotations

import io
import json
import sys
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SCRIPTS = ROOT
EXAMPLES = ROOT
sys.path.insert(0, str(SCRIPTS))

import score  # noqa: E402


def safe_answers(**overrides: bool) -> dict[str, bool]:
    answers = {qid: False for qid in score.question_ids()}
    for qid, question in score.QUESTIONS_BY_ID.items():
        if question.polarity == "protective":
            answers[qid] = True
        else:
            answers[qid] = False
    answers.update(overrides)
    return answers


class ParseBoolTests(unittest.TestCase):
    def test_true_variants(self):
        for value in (True, "yes", "Y", "true", "1", "是", "有"):
            self.assertTrue(score.parse_bool(value), msg=repr(value))

    def test_false_variants(self):
        for value in (False, "no", "N", "false", "0", "否", "没有"):
            self.assertFalse(score.parse_bool(value), msg=repr(value))

    def test_invalid(self):
        with self.assertRaises(ValueError):
            score.parse_bool("maybe")


class YamlAndLoaderTests(unittest.TestCase):
    def test_parse_simple_yaml_ignores_comments(self):
        text = """
# comment
official_domain: yes  # inline
contract_verified: "no"
"""
        data = score.parse_simple_yaml(text)
        self.assertEqual(data["official_domain"], "yes")
        self.assertEqual(data["contract_verified"], "no")

    def test_parse_simple_yaml_rejects_lists(self):
        with self.assertRaises(ValueError):
            score.parse_simple_yaml("- official_domain: yes\n")

    def test_load_sample_yaml_and_json_agree(self):
        yaml_answers = score.load_answers(EXAMPLES / "sample-answers.yaml")
        json_answers = score.load_answers(EXAMPLES / "sample-answers.json")
        self.assertEqual(yaml_answers, json_answers)
        self.assertTrue(yaml_answers["points_cancellable"])
        self.assertFalse(yaml_answers["seed_guessing_bounty"])

    def test_unknown_key_is_error(self):
        with self.assertRaises(ValueError) as ctx:
            score.normalize_answers({"official_domain": True, "not_a_question": True})
        self.assertIn("not_a_question", str(ctx.exception))

    def test_missing_key_is_error_in_strict_mode(self):
        with self.assertRaises(ValueError) as ctx:
            score.normalize_answers({"official_domain": True}, strict=True)
        self.assertIn("Missing answers", str(ctx.exception))

    def test_load_json_from_tempfile(self):
        payload = safe_answers(points_cancellable=True)
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as handle:
            json.dump(payload, handle)
            path = handle.name
        try:
            loaded = score.load_answers(path)
        finally:
            Path(path).unlink(missing_ok=True)
        self.assertTrue(loaded["points_cancellable"])
        self.assertTrue(loaded["official_domain"])


class ScoringTests(unittest.TestCase):
    def test_all_safe_is_low_score(self):
        result = score.score_answers(safe_answers())
        self.assertFalse(result.critical)
        self.assertEqual(result.score, 0)
        self.assertEqual(result.red_flags, [])
        self.assertIn("较低关注", result.band_zh)
        self.assertIn("Lower concern", result.band_en)

    def test_sample_answers_are_moderate_or_high_but_not_critical(self):
        answers = score.load_answers(EXAMPLES / "sample-answers.yaml")
        result = score.score_answers(answers)
        self.assertFalse(result.critical)
        self.assertGreaterEqual(result.score, 25)
        self.assertLess(result.score, 75)
        flag_ids = {flag.question_id for flag in result.red_flags}
        self.assertIn("points_cancellable", flag_ids)
        self.assertIn("marketing_vs_tokenomics", flag_ids)
        self.assertIn("wallet_key_export_only", flag_ids)
        self.assertNotIn("seed_guessing_bounty", flag_ids)
        self.assertNotIn("import_main_wallet", flag_ids)

    def test_seed_guessing_is_critical(self):
        result = score.score_answers(safe_answers(seed_guessing_bounty=True))
        self.assertTrue(result.critical)
        self.assertEqual(result.score, 100)
        self.assertTrue(any(flag.question_id == "seed_guessing_bounty" and flag.critical for flag in result.red_flags))
        self.assertIn("不要参与", result.advice_zh)
        self.assertIn("Do not participate", result.band_en)

    def test_import_main_wallet_is_critical(self):
        result = score.score_answers(safe_answers(import_main_wallet=True))
        self.assertTrue(result.critical)
        self.assertEqual(result.score, 100)
        self.assertTrue(any(flag.question_id == "import_main_wallet" and flag.critical for flag in result.red_flags))

    def test_missing_protective_practice_raises_score(self):
        safe = score.score_answers(safe_answers())
        result = score.score_answers(safe_answers(isolated_wallet=False, official_domain=False))
        self.assertGreater(result.score, safe.score)
        self.assertFalse(result.critical)
        flag_ids = {flag.question_id for flag in result.red_flags}
        self.assertIn("isolated_wallet", flag_ids)
        self.assertIn("official_domain", flag_ids)

    def test_unanswered_questions_are_skipped(self):
        result = score.score_answers({"seed_guessing_bounty": False})
        self.assertEqual(result.score, 0)
        self.assertFalse(result.critical)


class ReportAndCliTests(unittest.TestCase):
    def test_report_includes_disclaimer(self):
        report = score.format_report(score.score_answers(safe_answers()))
        self.assertIn("不构成投资建议", report)
        self.assertIn("Not investment advice", report)
        self.assertIn("无。/ None.", report)

    def test_report_marks_critical_flags(self):
        report = score.format_report(score.score_answers(safe_answers(seed_guessing_bounty=True)))
        self.assertIn("致命 / Critical", report)
        self.assertIn("不要参与", report)

    def test_main_with_sample_file(self):
        stdout = io.StringIO()
        with patch("sys.stdout", stdout):
            exit_code = score.main(["--answers", str(EXAMPLES / "sample-answers.yaml")])
        self.assertEqual(exit_code, 0)
        self.assertIn("Risk score", stdout.getvalue())

    def test_main_rejects_missing_file(self):
        stderr = io.StringIO()
        with patch("sys.stderr", stderr):
            exit_code = score.main(["--answers", str(ROOT / "does-not-exist.yaml")])
        self.assertEqual(exit_code, 1)
        self.assertIn("Error", stderr.getvalue())

    def test_interactive_answers(self):
        # All "n" except protective questions need "y" for a safe result.
        responses = []
        for question in score.QUESTIONS:
            responses.append("y\n" if question.polarity == "protective" else "n\n")
        stdin = io.StringIO("".join(responses))
        stdout = io.StringIO()
        answers = score.ask_interactive(stream_in=stdin, stream_out=stdout)
        self.assertEqual(answers, safe_answers())
        self.assertIn("y/n", stdout.getvalue())


if __name__ == "__main__":
    unittest.main()
