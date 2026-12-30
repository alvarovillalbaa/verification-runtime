"""T2: malformed local transports, strict schema mutations and clock failures."""

from contextlib import redirect_stderr
from io import StringIO
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from verification_runtime.bound import canonical_json, main, read_json, validate_request, verify_request


def request():
    return {"schema": "verification-request/v1", "request_id": "r1", "issued_at": 100,
            "expires_at": 200, "task": {"id": "task"}, "candidate": "4", "reference": "4",
            "checker": "exact_match/v2", "configuration": {"normalization": "strip"}}


class BoundRequestRejectionTests(unittest.TestCase):
    def test_unknown_and_missing_request_fields_are_rejected(self):
        for field in request():
            changed = request()
            del changed[field]
            with self.subTest(field=field):
                with self.assertRaises(ValueError):
                    validate_request(changed)
        with self.assertRaises(ValueError):
            validate_request({**request(), "ignored": True})

    def test_schema_checker_and_configuration_require_exact_registered_contract(self):
        variants = (
            {**request(), "schema": "verification-request/v0"},
            {**request(), "checker": "exact_match/v1"},
            {**request(), "checker": "arbitrary-executable"},
            {**request(), "configuration": {}},
            {**request(), "configuration": {"normalization": "strip", "ignored": True}},
            {**request(), "configuration": {"normalization": "casefold"}},
            {**request(), "configuration": {"normalization": True}},
            {**request(), "configuration": []},
        )
        for variant in variants:
            with self.subTest(variant=variant):
                with self.assertRaises(ValueError):
                    verify_request(variant, completed_at=150)

    def test_request_id_byte_bounds_and_task_shape(self):
        for identifier in ("", " \t", None, True, "a" * 257, "é" * 129):
            with self.subTest(identifier=repr(identifier)):
                with self.assertRaises(ValueError):
                    validate_request({**request(), "request_id": identifier})
        self.assertEqual(validate_request({**request(), "request_id": "é" * 128})["request_id"], "é" * 128)
        for task in ({}, [], None, "task"):
            with self.assertRaises(ValueError):
                validate_request({**request(), "task": task})

    def test_timestamps_are_native_integers_with_positive_interval(self):
        for issued, expires in ((True, 200), (100, True), (100.0, 200), (-1, 200), (100, 100), (100, 99)):
            with self.assertRaises(ValueError):
                validate_request({**request(), "issued_at": issued, "expires_at": expires})

    def test_expired_or_future_completion_fails_before_checker_execution(self):
        for completed in (99, 201, 150.0, True):
            with patch("verification_runtime.bound._execute_exact_match", side_effect=AssertionError("checker executed")) as checker:
                with self.assertRaises(ValueError):
                    verify_request(request(), completed_at=completed)
                checker.assert_not_called()

    def test_default_clock_expiry_is_checked_before_and_after_execution(self):
        with patch("verification_runtime.bound.time.time", return_value=201):
            with patch("verification_runtime.bound._execute_exact_match") as checker:
                with self.assertRaises(ValueError):
                    verify_request(request())
                checker.assert_not_called()
        with patch("verification_runtime.bound.time.time", side_effect=(150, 201)):
            with self.assertRaises(ValueError):
                verify_request(request())

    def test_duplicate_keys_are_rejected_at_every_json_object_depth(self):
        for text in ('{"request_id":"one","request_id":"two"}', '{"task":{"id":1,"id":2}}',
                     '{"configuration":{"normalization":"strip","normalization":"identity"}}',
                     '{"a":1,"\\u0061":2}'):
            with self.subTest(text=text):
                with self.assertRaisesRegex(ValueError, "duplicate"):
                    read_json(text)

    def test_nonfinite_and_non_native_json_values_are_rejected(self):
        class IntSubclass(int):
            pass
        for value in (float("nan"), float("inf"), float("-inf"), (1, 2), {1: "not a string key"}, object(), IntSubclass(1)):
            with self.subTest(value=repr(value)):
                with self.assertRaises(ValueError):
                    canonical_json({"task_value": value})
        for text in ("NaN", "Infinity", "-Infinity", "1e999", '{"nested":[NaN]}'):
            with self.assertRaises(ValueError):
                read_json(text)
        for field in ("candidate", "reference"):
            with self.assertRaises(ValueError):
                validate_request({**request(), field: 4})

    def test_invalid_utf8_cycles_and_excessive_nesting_fail_closed(self):
        for value in ("\ud800", {"\ud800": 1}, {"nested": ["\ud800"]}):
            with self.assertRaises(ValueError):
                canonical_json(value)
        circular = []
        circular.append(circular)
        with self.assertRaises(ValueError):
            canonical_json(circular)
        with self.assertRaises(ValueError):
            read_json("[" * 2000 + "0" + "]" * 2000)

    def test_canonical_request_and_transport_size_limits(self):
        payload = request()
        payload["candidate"] = ""
        baseline = len(canonical_json(payload).encode())
        payload["candidate"] = "x" * (65536 - baseline)
        self.assertEqual(len(canonical_json(payload).encode()), 65536)
        self.assertEqual(validate_request(payload), payload)
        payload["candidate"] += "x"
        with self.assertRaises(ValueError):
            validate_request(payload)
        with self.assertRaises(ValueError):
            read_json(" " * 65537)

    def test_depth_boundary_counts_values_but_not_object_keys(self):
        value = "leaf"
        for _ in range(64):
            value = {"same-key": value}
        self.assertEqual(read_json(canonical_json(value)), value)
        with self.assertRaisesRegex(ValueError, "depth 64"):
            canonical_json({"extra-level": value})
        list_value = 0
        for _ in range(64):
            list_value = [list_value]
        self.assertEqual(read_json(canonical_json(list_value)), list_value)
        empty_container = {}
        for _ in range(64):
            empty_container = [empty_container]
        self.assertEqual(read_json(canonical_json(empty_container)), empty_container)
        with self.assertRaises(ValueError):
            read_json("[" * 65 + "0" + "]" * 65)

    def test_invalid_cli_input_creates_no_evidence_file(self):
        with tempfile.TemporaryDirectory(prefix="bound-invalid-test-") as directory:
            root = Path(directory)
            source, destination = root / "input.json", root / "output.json"
            for data in (b"{}", b"\xff", b" " * 65537, b'{"a":1,"a":2}'):
                source.write_bytes(data)
                with redirect_stderr(StringIO()):
                    self.assertEqual(main(["--input", str(source), "--output", str(destination), "--completed-at", "150"]), 2)
                self.assertFalse(destination.exists())


if __name__ == "__main__":
    unittest.main()
