"""Offline checks for the optional reviewer. Never invoke a model."""
import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import Mock, patch

SCRIPTS = Path(__file__).resolve().parents[2] / "project-review" / "scripts"
sys.path.insert(0, str(SCRIPTS))
import review_turn as review


class Replies(unittest.TestCase):
    def test_empty_or_non_answer_retries_once(self):
        for value in ("\n No response requested.", "NO RESPONSE REQUESTED", None,
                      "  ", [], "<tool_call>unavailable"):
            with self.subTest(value=value):
                ask = Mock(side_effect=[value, "usable"])
                self.assertEqual(review.checked_call(ask, "original"), "usable")
                self.assertEqual(ask.call_count, 2)
                self.assertIn("original", ask.call_args.args[0])

    def test_empty_review_is_distinct_from_invalid_reply(self):
        for text in ("[]", "未发现冲突。", "The note said no response requested."):
            with self.subTest(text=text):
                ask = Mock(return_value=text)
                self.assertEqual(review.checked_call(ask, "p"), text)
                ask.assert_called_once()

    def test_missing_result_without_provider_error(self):
        with patch.object(review.subprocess, "run", side_effect=[
            Mock(stdout="{}"), Mock(stdout='{"result":"usable"}')
        ]) as run:
            self.assertEqual(review.checked_call(review.claude, "p"), "usable")
            self.assertEqual(run.call_count, 2)

    def test_provider_error_does_not_retry(self):
        with patch.object(review.subprocess, "run",
                          return_value=Mock(stdout='{"is_error":true}')) as run:
            with self.assertRaises(ValueError):
                review.checked_call(review.claude, "p")
            run.assert_called_once()


class Evidence(unittest.TestCase):
    data = dict(goal="goal", candidate_expectations="intent", surface="surface-only",
                implementation="implementation-only", ignored="not-authorized")

    def test_material_stays_in_its_assigned_review(self):
        def ask(prompt):
            item = json.loads(prompt.splitlines()[-1])
            self.assertEqual(item["goal"], "goal")
            self.assertNotIn("not-authorized", prompt)
            self.assertNotEqual("surface-only" in prompt, "implementation-only" in prompt)
            return item.get("surface") or item["implementation"]

        result = review.delivery_review(self.data, ask)
        self.assertEqual(result["status"], "unverified")
        self.assertEqual(result["findings"],
                         dict(handoff="surface-only", reentry="implementation-only"))

    def test_non_answer_does_not_count_as_delivery_evidence(self):
        def ask(prompt):
            return "No response requested." if "surface-only" in prompt else "ok"

        result = review.delivery_review(self.data, ask)
        self.assertEqual(result["unavailable"], ["handoff"])
        self.assertEqual(result["findings"], {"reentry": "ok"})
        with self.assertRaises(ValueError):
            review.delivery_review(self.data, lambda _: None)

    def test_acceptance_uses_conversation_without_draft(self):
        row = dict(history=[dict(role="user", content="intent")], draft="draft-only")
        ask = Mock(return_value="candidate")
        self.assertEqual(review.before_code(row, ask)["candidate_expectations"], "candidate")
        self.assertIn("intent", ask.call_args.args[0])
        self.assertNotIn("draft-only", ask.call_args.args[0])

    def test_review_only_returns_findings(self):
        data = dict(history=[dict(role="user", content="intent", private="hidden")],
                    draft="original", focus="ownership", ignored="hidden")
        for response in ("[]", "ownership conflict"):
            ask = Mock(return_value=response)
            result = review.review(data, ask)
            self.assertEqual(result, {"status": "unverified", "findings": response})
            self.assertEqual(data["draft"], "original")
            ask.assert_called_once()
            prompt = ask.call_args.args[0]
            self.assertNotIn("hidden", prompt)
            self.assertEqual(json.loads(prompt.splitlines()[-1])["focus"], "ownership")

    def test_cli_requires_explicit_provider_and_one_mode(self):
        for flags in (["--delivery"], ["--claude", "--rebuild"], ["--claude", "--delivery", "--before-code"]):
            with self.subTest(flags=flags):
                result = subprocess.run([sys.executable, "-B", review.__file__, *flags],
                                        input="{}", text=True, capture_output=True, timeout=5)
                self.assertEqual(result.returncode, 2)
                self.assertNotIn("Traceback", result.stderr)


if __name__ == "__main__":
    unittest.main()
