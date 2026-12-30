"""T1: exact decimal comparison, bounded grammar, and evidence identities."""

from hashlib import sha256
import unittest

from verification_runtime.bound import json_sha256
from verification_runtime.numeric import verify_decimal


def request(candidate="100.1", reference="100", *, absolute="0", relative="0.001"):
    return {"schema": "decimal-tolerance-input/v1", "subject_id": "measurement-1",
            "candidate": candidate, "reference": reference,
            "configuration": {"absolute": absolute, "relative": relative}}


class DecimalToleranceTests(unittest.TestCase):
    def test_inclusive_boundary_scales_with_absolute_reference(self):
        for candidate, reference in (("100.1", "100"), ("-100.1", "-100"), ("99.9", "100")):
            with self.subTest(candidate=candidate, reference=reference):
                self.assertTrue(verify_decimal(request(candidate, reference))["accepted"])
        self.assertFalse(verify_decimal(request("100.10000000000000001"))["accepted"])
        self.assertFalse(verify_decimal(request("100", "99.9"))["accepted"])

    def test_absolute_tolerance_controls_near_zero_and_is_combined_by_maximum(self):
        self.assertTrue(verify_decimal(request("-2e-7", "-0", absolute="2e-7"))["accepted"])
        self.assertFalse(verify_decimal(request("1e-100", "0"))["accepted"])
        self.assertFalse(verify_decimal(request("1.15", "1", absolute="0.1", relative="0.1"))["accepted"])

    def test_exact_text_comparison_retains_a_difference_binary_float_loses(self):
        candidate = "100000000.00000000001"
        reference = "100000000"
        self.assertEqual(float(candidate), float(reference))
        result = verify_decimal(request(candidate, reference, absolute="1e-12", relative="0"))
        self.assertFalse(result["accepted"])
        self.assertEqual(result["reason"], "outside_tolerance")

    def test_bad_candidate_text_yields_a_bound_rejection(self):
        for candidate in ("", "01", "+1", ".1", "1.", " 1", "1\n", "１", "NaN", "inf", "1/2",
                          "1e101", "1e-101", "1e0001", "8" * 129):
            with self.subTest(candidate=candidate):
                result = verify_decimal(request(candidate))
                self.assertEqual((result["accepted"], result["reason"]), (False, "invalid_candidate_decimal"))
                self.assertEqual(result["candidate_sha256"], sha256(candidate.encode("utf-8")).hexdigest())

    def test_invalid_task_and_non_text_inputs_raise(self):
        for kwargs in ({"reference": "NaN"}, {"reference": None}, {"absolute": "-1e-100"},
                       {"relative": 0}, {"relative": "1e101"}, {"candidate": True},
                       {"candidate": "\ud800"}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                verify_decimal(request(**kwargs))
        with self.assertRaises(ValueError):
            verify_decimal(request("1" * 65536))
        with self.assertRaises(ValueError):
            verify_decimal({**request(), "extra": "unexpected"})
        with self.assertRaises(ValueError):
            verify_decimal({**request(), "configuration": {"absolute": "0", "relative": "0", "units": "ms"}})

    def test_valid_equal_decimals_still_bind_original_text_and_all_configuration(self):
        first = request("1.00e+100", "1e100", absolute="-0", relative="0")
        report = verify_decimal(first)
        self.assertTrue(report["accepted"])
        self.assertEqual(report["schema"], "decimal-tolerance-evidence/v1")
        self.assertEqual(report["verifier"], "decimal_tolerance/v1")
        self.assertEqual(report["request_sha256"], json_sha256(first))
        self.assertEqual(report["reference_sha256"], sha256(b"1e100").hexdigest())
        self.assertEqual(report["configuration_sha256"], json_sha256(first["configuration"]))
        same_number = verify_decimal({**first, "candidate": "1e100"})
        self.assertTrue(same_number["accepted"])
        self.assertNotEqual(report["candidate_sha256"], same_number["candidate_sha256"])
        revised = verify_decimal({**first, "configuration": {"absolute": "1", "relative": "0"}})
        self.assertTrue(revised["accepted"])
        self.assertNotEqual(report["configuration_sha256"], revised["configuration_sha256"])
        self.assertNotEqual(report["request_sha256"], revised["request_sha256"])
