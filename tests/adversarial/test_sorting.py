"""T2: malformed local task/output records; candidate text is never executed."""

from hashlib import sha256
import unittest

from verification_runtime.sorting import INVALID_CANDIDATE_REASON, verify_integer_sort


class SortingRejectionTests(unittest.TestCase):
    def test_bad_textual_candidates_fail_closed_with_fixed_reason(self):
        invalid = (
            "", "garbage", "[1,]", "{}", '"[1]"', "null", "1", "[[1]]",
            "[true]", "[false]", "[1.0]", "[1e0]", "[NaN]", "[Infinity]", "[-Infinity]",
            "[9223372036854775808]", "[-9223372036854775809]", '["1"]',
            "[" * 2000 + "0" + "]" * 2000,
            "[" + "1" * 5000 + "]",
            "__import__('os').system('echo should-never-run')",
        )
        for candidate in invalid:
            with self.subTest(candidate=candidate[:30]):
                result = verify_integer_sort(subject_id="sort", candidate=candidate, input_json="[1]")
                self.assertFalse(result.accepted)
                self.assertEqual(result.reason, INVALID_CANDIDATE_REASON)
                self.assertEqual(result.candidate_sha256, sha256(candidate.encode()).hexdigest())

    def test_invalid_task_is_an_error_not_a_negative_label(self):
        for source in ("", "{}", "null", "[true]", "[1.0]", "[NaN]", "[9223372036854775808]", "[" * 2000 + "0" + "]" * 2000):
            with self.subTest(source=source[:30]):
                with self.assertRaises(ValueError):
                    verify_integer_sort(subject_id="sort", candidate="[1]", input_json=source)

    def test_oversized_candidate_is_hashed_then_rejected_without_parsing(self):
        candidate = "[]" + " " * 100000
        result = verify_integer_sort(subject_id="sort", candidate=candidate, input_json="[]")
        self.assertFalse(result.accepted)
        self.assertEqual(result.reason, INVALID_CANDIDATE_REASON)
        self.assertEqual(result.candidate_sha256, sha256(candidate.encode()).hexdigest())

    def test_utf8_byte_size_is_not_character_count(self):
        candidate = "é" * 4097
        self.assertLess(len(candidate), 8192)
        result = verify_integer_sort(subject_id="sort", candidate=candidate, input_json="[]")
        self.assertFalse(result.accepted)
        self.assertEqual(result.candidate_sha256, sha256(candidate.encode()).hexdigest())
        with self.assertRaises(ValueError):
            verify_integer_sort(subject_id="sort", candidate="[]", input_json=candidate)

    def test_invalid_subject_and_unhashable_text_contract_are_errors(self):
        for subject in ("", " \t", None, 1, "\ud800"):
            with self.subTest(subject=repr(subject)):
                with self.assertRaises(ValueError):
                    verify_integer_sort(subject_id=subject, candidate="[]", input_json="[]")
        for candidate in (None, [], True, "\ud800"):
            with self.subTest(candidate=repr(candidate)):
                with self.assertRaises(ValueError):
                    verify_integer_sort(subject_id="sort", candidate=candidate, input_json="[]")
        for source in (None, [], True, "\ud800"):
            with self.subTest(source=repr(source)):
                with self.assertRaises(ValueError):
                    verify_integer_sort(subject_id="sort", candidate="[]", input_json=source)


if __name__ == "__main__":
    unittest.main()
