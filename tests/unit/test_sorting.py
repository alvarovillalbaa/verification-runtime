"""T2: bounded authored integer arrays and raw-byte identity references."""

from contextlib import redirect_stderr, redirect_stdout
from dataclasses import FrozenInstanceError
from hashlib import sha256
from io import StringIO
import json
import tempfile
from pathlib import Path
import unittest

from verification_runtime.sorting import main, verify_integer_sort
from verification_runtime.verification import VerificationResult


class IntegerSortingTests(unittest.TestCase):
    def test_duplicates_negatives_and_extreme_integers_preserved(self):
        source = [3, -2, 0, -2, -(2**63), 2**63 - 1]
        result = verify_integer_sort(subject_id="sort", candidate=json.dumps(sorted(source)), input_json=json.dumps(source))
        self.assertTrue(result.accepted)
        self.assertIsInstance(result, VerificationResult)
        self.assertEqual(result.verifier, "integer_sort/v1")

    def test_empty_input_and_singletons(self):
        for values in ([], [0], [-1]):
            result = verify_integer_sort(subject_id="sort", candidate=json.dumps(values), input_json=json.dumps(values))
            self.assertTrue(result.accepted)

    def test_empty_output_does_not_solve_nonempty_input(self):
        result = verify_integer_sort(subject_id="sort", candidate="[]", input_json="[1]")
        self.assertFalse(result.accepted)
        self.assertEqual(result.reason, "candidate does not preserve the input multiset")

    def test_order_is_required_even_for_a_permutation(self):
        result = verify_integer_sort(subject_id="sort", candidate="[2,1]", input_json="[1,2]")
        self.assertFalse(result.accepted)
        self.assertEqual(result.reason, "candidate is not in nondecreasing order")

    def test_sorted_different_multiset_is_rejected(self):
        for candidate in ("[1]", "[1,2,2]", "[1,3]", "[1,1]"):
            with self.subTest(candidate=candidate):
                self.assertFalse(verify_integer_sort(subject_id="sort", candidate=candidate, input_json="[2,1]").accepted)

    def test_original_utf8_identity_and_subject_are_preserved(self):
        candidate, source = " \n[-1, 2]\t", "[ 2, -1 ]\n"
        result = verify_integer_sort(subject_id=" sort-é ", candidate=candidate, input_json=source)
        self.assertTrue(result.accepted)
        self.assertEqual(result.subject_id, " sort-é ")
        self.assertEqual(result.candidate_sha256, sha256(candidate.encode("utf-8")).hexdigest())
        self.assertEqual(result.reference_sha256, sha256(source.encode("utf-8")).hexdigest())
        self.assertNotEqual(result.candidate_sha256, result.reference_sha256)
        with self.assertRaises(FrozenInstanceError):
            result.accepted = False

    def test_rejected_candidate_retains_raw_identities(self):
        candidate, source = "[true]", "[1]"
        result = verify_integer_sort(subject_id="sort", candidate=candidate, input_json=source)
        self.assertFalse(result.accepted)
        self.assertEqual(result.candidate_sha256, sha256(candidate.encode()).hexdigest())
        self.assertEqual(result.reference_sha256, sha256(source.encode()).hexdigest())

    def test_exact_text_byte_boundary_and_array_size_boundary(self):
        source = "[]" + " " * 8190
        self.assertTrue(verify_integer_sort(subject_id="sort", candidate=source, input_json=source).accepted)
        with self.assertRaises(ValueError):
            verify_integer_sort(subject_id="sort", candidate="[]", input_json=source + " ")
        over = verify_integer_sort(subject_id="sort", candidate=source + " ", input_json="[]")
        self.assertFalse(over.accepted)
        self.assertEqual(over.candidate_sha256, sha256((source + " ").encode()).hexdigest())
        values = json.dumps([0] * 128)
        self.assertTrue(verify_integer_sort(subject_id="sort", candidate=values, input_json=values).accepted)
        with self.assertRaises(ValueError):
            verify_integer_sort(subject_id="sort", candidate=values, input_json=json.dumps([0] * 129))
        self.assertFalse(verify_integer_sort(subject_id="sort", candidate=json.dumps([0] * 129), input_json=values).accepted)

    def test_cli_exit_codes_and_json_result(self):
        with tempfile.TemporaryDirectory(prefix="integer-sort-test-") as directory:
            path = Path(directory) / "payload.json"
            for candidate, source, status in (("[1,2]", "[2,1]", 0), ("[]", "[1]", 1), ("[]", "{}", 2)):
                path.write_text(json.dumps({"subject_id": "sort", "candidate": candidate, "input_json": source}), encoding="utf-8")
                stdout, stderr = StringIO(), StringIO()
                with redirect_stdout(stdout), redirect_stderr(stderr):
                    actual = main([str(path)])
                self.assertEqual(actual, status)
                if status < 2:
                    self.assertEqual(json.loads(stdout.getvalue())["accepted"], status == 0)
                else:
                    self.assertTrue(stderr.getvalue().startswith("ERROR:"))


if __name__ == "__main__":
    unittest.main()
