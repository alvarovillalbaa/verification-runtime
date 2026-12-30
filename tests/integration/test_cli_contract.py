"""T2: separate rejection from malformed input at the verifier CLI boundary."""
from contextlib import redirect_stderr, redirect_stdout
import io
import json
from pathlib import Path
import tempfile
import unittest

from verification_runtime.cli import main


class CliContractTests(unittest.TestCase):
    def invoke(self, content):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "request.json"
            path.write_text(content, encoding="utf-8")
            stdout, stderr = io.StringIO(), io.StringIO()
            with redirect_stdout(stdout), redirect_stderr(stderr):
                code = main([str(path)])
            return code, stdout.getvalue(), stderr.getvalue()

    def test_accepted_request_emits_bound_result_and_zero(self):
        code, stdout, stderr = self.invoke('{"subject_id":"x","candidate":"4","reference":"4"}')
        self.assertEqual((code, stderr), (0, ""))
        result = json.loads(stdout)
        self.assertTrue(result["accepted"])
        self.assertEqual(result["subject_id"], "x")
        self.assertEqual(result["verifier"], "exact_match/v1")
        self.assertEqual(result["candidate_sha256"], result["reference_sha256"])

    def test_rejected_and_missing_reference_emit_results_and_one(self):
        for request in ({"subject_id": "x", "candidate": "5", "reference": "4"},
                        {"subject_id": "x", "candidate": "4"}):
            with self.subTest(request=request):
                code, stdout, stderr = self.invoke(json.dumps(request))
                self.assertEqual((code, stderr), (1, ""))
                self.assertFalse(json.loads(stdout)["accepted"])

    def test_invalid_input_emits_error_and_two_without_result(self):
        for content in ("{", "[]", "null", "{}", '{"subject_id":"x","candidate":4}'):
            with self.subTest(content=content):
                code, stdout, stderr = self.invoke(content)
                self.assertEqual((code, stdout), (2, ""))
                self.assertTrue(stderr.startswith("ERROR:"))

    def test_missing_file_exits_two(self):
        with tempfile.TemporaryDirectory() as directory:
            stderr, stdout = io.StringIO(), io.StringIO()
            with redirect_stderr(stderr), redirect_stdout(stdout):
                self.assertEqual(main([str(Path(directory) / "missing.json")]), 2)
            self.assertEqual(stdout.getvalue(), "")
            self.assertTrue(stderr.getvalue().startswith("ERROR:"))


if __name__ == "__main__":
    unittest.main()
