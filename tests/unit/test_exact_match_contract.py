"""T1: exact_match/v1 normalization and original UTF-8 input identities."""
import hashlib
import unittest

from verification_runtime import text_sha256, verify_exact_match


class ExactMatchContractTests(unittest.TestCase):
    def verify(self, candidate, reference):
        return verify_exact_match(subject_id="fixture", candidate=candidate, reference=reference)

    def test_only_edge_whitespace_is_normalized(self):
        self.assertTrue(self.verify("\t answer\n", "answer").accepted)
        for candidate, reference in (("a b", "ab"), ("Answer", "answer"),
                                      ("4.0", "4"), ("x\ny", "xy")):
            with self.subTest(candidate=candidate, reference=reference):
                self.assertFalse(self.verify(candidate, reference).accepted)

    def test_unicode_is_not_implicitly_canonicalized(self):
        self.assertFalse(self.verify("\u00e9", "e\u0301").accepted)

    def test_empty_reference_differs_from_missing_reference(self):
        self.assertTrue(self.verify(" \n", "").accepted)
        self.assertFalse(self.verify(" \n", None).accepted)
        self.assertEqual(self.verify("", "").reference_sha256, hashlib.sha256(b"").hexdigest())

    def test_hash_uses_original_unicode_utf8_bytes(self):
        value = " \u03bb\n"
        self.assertEqual(text_sha256(value), hashlib.sha256(value.encode("utf-8")).hexdigest())
        self.assertNotEqual(text_sha256(value), text_sha256(value.strip()))

    def test_swapping_inputs_swaps_hashes_without_changing_verdict(self):
        forward, backward = self.verify(" x ", "x"), self.verify("x", " x ")
        self.assertEqual(forward.accepted, backward.accepted)
        self.assertEqual(forward.candidate_sha256, backward.reference_sha256)
        self.assertEqual(forward.reference_sha256, backward.candidate_sha256)

    def test_blank_or_nonstring_subjects_are_rejected(self):
        for subject in (" \n", None, [], 1, True):
            with self.subTest(subject=subject), self.assertRaises(ValueError):
                verify_exact_match(subject_id=subject, candidate="4", reference="4")


if __name__ == "__main__":
    unittest.main()
