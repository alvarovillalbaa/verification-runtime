"""T2: authored JSON requests, fixture clocks and independent SHA references."""

import copy
from contextlib import redirect_stderr
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from verification_runtime.bound import (
    EVIDENCE_KEYS, canonical_json, json_sha256, main, read_json, validate_request,
    verify_request,
)


def request():
    return {"schema": "verification-request/v1", "request_id": "req-é-001", "issued_at": 100,
            "expires_at": 200, "task": {"id": "task-1", "difficulty": 0.25,
                                        "metadata": {"nested": [1, True, None, "é"]}},
            "candidate": " 4\n", "reference": "4", "checker": "exact_match/v2",
            "configuration": {"normalization": "strip"}}


def independent_hash(value):
    encoded = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                         allow_nan=False).encode("utf-8")
    return sha256(encoded).hexdigest()


class BoundVerificationTests(unittest.TestCase):
    def test_decimal_checker_binds_the_full_request_and_preserves_raw_answer_identity(self):
        payload = {**request(), "checker": "decimal_tolerance/v1", "reference": "100",
                   "configuration": {"absolute": "0.05", "relative": "0.001"}}
        for candidate, accepted, reason in (
            ("100.1", True, "within_tolerance"),
            ("100.10000000000000001", False, "outside_tolerance"),
            (" 100", False, "invalid_candidate_decimal"),
        ):
            with self.subTest(candidate=candidate):
                payload["candidate"] = candidate
                evidence = verify_request(payload, completed_at=150)
                self.assertIs(evidence["accepted"], accepted)
                self.assertEqual(evidence["reason"], reason)
                self.assertEqual(evidence["checker"], "decimal_tolerance/v1")
                self.assertEqual(evidence["request_sha256"], independent_hash(payload))
                self.assertEqual(evidence["task_sha256"], independent_hash(payload["task"]))
                self.assertEqual(evidence["configuration_sha256"], independent_hash(payload["configuration"]))
                self.assertEqual(evidence["candidate_sha256"], sha256(candidate.encode()).hexdigest())

    def test_decimal_request_rejects_invalid_reference_and_configuration(self):
        payload = {**request(), "checker": "decimal_tolerance/v1", "reference": "100",
                   "configuration": {"absolute": "0", "relative": "0"}}
        for changes in ({"reference": None}, {"reference": "100e101"},
                        {"configuration": {"absolute": "-0.001", "relative": "0"}},
                        {"configuration": {"absolute": 0, "relative": "0"}},
                        {"configuration": {"normalization": "strip"}}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                validate_request({**payload, **changes})

    def test_decimal_comparison_obeys_the_completion_window(self):
        payload = {**request(), "checker": "decimal_tolerance/v1", "candidate": "100.1", "reference": "100",
                   "configuration": {"absolute": "0", "relative": "0.001"}}
        with patch("verification_runtime.bound.time.time", return_value=201), \
                patch("verification_runtime.bound.DecimalComparison.compare") as compare:
            with self.assertRaisesRegex(ValueError, "within the request validity interval"):
                verify_request(payload)
            compare.assert_not_called()
        with patch("verification_runtime.bound.time.time", side_effect=(200, 201)):
            with self.assertRaisesRegex(ValueError, "within the request validity interval"):
                verify_request(payload)
        self.assertEqual(verify_request(payload, completed_at=200)["completed_at"], 200)

    def test_opaque_task_numbers_keep_integer_precision_and_do_not_underflow_to_zero(self):
        payload = request()
        prefix = canonical_json(payload).replace('"difficulty":0.25', '"difficulty":TOKEN')
        self.assertIn("TOKEN", prefix)
        for literal in ("2e-324", "-1E-400"):
            with self.subTest(literal=literal), self.assertRaisesRegex(ValueError, "JSON number underflows to zero"):
                read_json(prefix.replace("TOKEN", literal))
        for literal, expected in (("9007199254740993", 2**53 + 1), ("0E+400", 0.0), ("3e-324", 5e-324)):
            with self.subTest(literal=literal):
                decoded = read_json(prefix.replace("TOKEN", literal))
                self.assertEqual(decoded["task"]["difficulty"], expected)
                self.assertIs(type(decoded["task"]["difficulty"]), type(expected))
                evidence = verify_request(decoded, completed_at=150)
                self.assertEqual(evidence["task_sha256"], independent_hash(decoded["task"]))

    def test_canonical_native_json_has_exact_declared_representation(self):
        value = {"é": [1, 2.0, True, None], "z": -0.0}
        self.assertEqual(canonical_json(value), '{"z":-0.0,"é":[1,2.0,true,null]}')
        self.assertEqual(json_sha256(value), independent_hash(value))
        self.assertNotEqual(json_sha256(1), json_sha256(1.0))
        self.assertNotEqual(json_sha256(0.0), json_sha256(-0.0))

    def test_complete_evidence_schema_and_all_identity_fields(self):
        payload = request()
        result = verify_request(payload, completed_at=150)
        self.assertEqual(set(result), EVIDENCE_KEYS)
        self.assertEqual(result["schema"], "verification-evidence/v1")
        self.assertIs(type(result["accepted"]), bool)
        self.assertTrue(result["accepted"])
        self.assertEqual(result["checker"], "exact_match/v2")
        self.assertEqual(result["request_id"], payload["request_id"])
        self.assertEqual(result["request_sha256"], independent_hash(payload))
        self.assertEqual(result["task_sha256"], independent_hash(payload["task"]))
        self.assertEqual(result["configuration_sha256"], independent_hash(payload["configuration"]))
        self.assertEqual(result["candidate_sha256"], sha256(payload["candidate"].encode()).hexdigest())
        self.assertEqual(result["reference_sha256"], sha256(payload["reference"].encode()).hexdigest())
        self.assertEqual(result["completed_at"], 150)

    def test_identity_and_strip_are_actual_different_execution_modes(self):
        payload = request()
        stripped = verify_request(payload, completed_at=150)
        payload["configuration"]["normalization"] = "identity"
        identity = verify_request(payload, completed_at=150)
        self.assertTrue(stripped["accepted"])
        self.assertFalse(identity["accepted"])
        self.assertNotEqual(stripped["request_sha256"], identity["request_sha256"])
        self.assertNotEqual(stripped["configuration_sha256"], identity["configuration_sha256"])
        self.assertEqual(stripped["candidate_sha256"], identity["candidate_sha256"])

    def test_missing_reference_is_a_bound_rejection(self):
        payload = request()
        payload["reference"] = None
        result = verify_request(payload, completed_at=150)
        self.assertFalse(result["accepted"])
        self.assertIsNone(result["reference_sha256"])
        self.assertEqual(result["reason"], "task has no expected answer")
        self.assertEqual(result["request_sha256"], independent_hash(payload))

    def test_empty_reference_is_distinct_from_missing_reference(self):
        payload = request()
        payload["candidate"], payload["reference"] = "", ""
        result = verify_request(payload, completed_at=150)
        self.assertTrue(result["accepted"])
        self.assertEqual(result["reference_sha256"], sha256(b"").hexdigest())

    def test_complete_task_metadata_is_bound_without_semantic_ownership(self):
        payload = request()
        original = verify_request(payload, completed_at=150)
        for changed_task in (
            {**payload["task"], "difficulty": 0.5},
            {**payload["task"], "new_field": {"opaque": [1, 2.0]}},
            {**payload["task"], "metadata": {"nested": [1, False, None, "é"]}},
        ):
            changed = verify_request({**payload, "task": changed_task}, completed_at=150)
            self.assertTrue(changed["accepted"])
            self.assertNotEqual(changed["task_sha256"], original["task_sha256"])
            self.assertNotEqual(changed["request_sha256"], original["request_sha256"])
        opaque = {**payload, "task": {"uninterpreted_future_field": [True, 0.5]}}
        self.assertTrue(verify_request(opaque, completed_at=150)["accepted"])

    def test_request_nonce_clocks_candidate_and_reference_all_change_full_binding(self):
        payload = request()
        original = verify_request(payload, completed_at=150)
        variants = (
            {**payload, "request_id": "another-nonce"},
            {**payload, "issued_at": 101},
            {**payload, "expires_at": 201},
            {**payload, "candidate": "4"},
            {**payload, "reference": " 4 "},
        )
        for changed in variants:
            self.assertNotEqual(verify_request(changed, completed_at=150)["request_sha256"], original["request_sha256"])

    def test_validation_returns_deep_detached_json_copy(self):
        payload = request()
        detached = validate_request(payload)
        self.assertEqual(detached, payload)
        self.assertIsNot(detached, payload)
        self.assertIs(type(detached["task"]["difficulty"]), float)
        payload["task"]["metadata"]["nested"].append("changed")
        payload["configuration"]["normalization"] = "identity"
        self.assertEqual(detached["task"]["metadata"]["nested"], [1, True, None, "é"])
        self.assertEqual(detached["configuration"], {"normalization": "strip"})

    def test_read_json_is_whitespace_independent_but_hashes_raw_embedded_text(self):
        payload = request()
        parsed = read_json(json.dumps(payload, indent=2, ensure_ascii=True))
        self.assertEqual(parsed, payload)
        self.assertEqual(json_sha256(parsed), independent_hash(payload))

    def test_valid_completion_interval_is_inclusive(self):
        for completed in (100, 150, 200):
            self.assertEqual(verify_request(request(), completed_at=completed)["completed_at"], completed)

    def test_default_completion_uses_current_integer_wall_clock(self):
        with patch("verification_runtime.bound.time.time", side_effect=(149.75, 150.75)):
            result = verify_request(request())
        self.assertEqual(result["completed_at"], 150)

    def test_runtime_does_not_claim_cross_call_replay_protection(self):
        payload = request()
        self.assertEqual(verify_request(payload, completed_at=150), verify_request(payload, completed_at=150))

    def test_shared_json_subtrees_are_valid_without_cycles(self):
        shared = {"v": [1.0]}
        value = {"a": shared, "b": shared}
        self.assertEqual(json_sha256(value), independent_hash(value))

    def test_cli_append_only_output_and_exit_codes(self):
        with tempfile.TemporaryDirectory(prefix="bound-verification-test-") as directory:
            root = Path(directory)
            source, destination = root / "request.json", root / "evidence.json"
            source.write_text(json.dumps(request()), encoding="utf-8")
            args = ["--input", str(source), "--output", str(destination), "--completed-at", "150"]
            self.assertEqual(main(args), 0)
            stored = destination.read_bytes()
            self.assertTrue(read_json(stored.decode())["accepted"])
            with redirect_stderr(StringIO()):
                self.assertEqual(main(args), 2)
            self.assertEqual(destination.read_bytes(), stored)
            rejected = copy.deepcopy(request())
            rejected["candidate"] = "5"
            source.write_text(json.dumps(rejected), encoding="utf-8")
            other = root / "rejected.json"
            self.assertEqual(main(["--input", str(source), "--output", str(other), "--completed-at", "150"]), 1)
            self.assertFalse(read_json(other.read_text())["accepted"])


if __name__ == "__main__":
    unittest.main()
