"""Arithmetic for the registered decimal tolerance checker."""

from fractions import Fraction
import re


VERIFIER = "decimal_tolerance/v1"
MAX_DECIMAL_BYTES = 128
MAX_EXPONENT = 100
DECIMAL = re.compile(r"-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE](?P<exponent>[+-]?[0-9]{1,3}))?")


def _parse_decimal(text):
    if type(text) is not str or len(text) > MAX_DECIMAL_BYTES:
        return None
    match = DECIMAL.fullmatch(text)
    if match is None or abs(int(match["exponent"] or "0")) > MAX_EXPONENT:
        return None
    return Fraction(text)


def parse_tolerances(configuration):
    """Return the two nonnegative tolerances as exact fractions."""
    if type(configuration) is not dict or configuration.keys() != {"absolute", "relative"}:
        raise ValueError("configuration requires exactly absolute and relative tolerances")
    absolute = _parse_decimal(configuration["absolute"])
    relative = _parse_decimal(configuration["relative"])
    if absolute is None or relative is None or min(absolute, relative) < 0:
        raise ValueError("tolerances must be nonnegative bounded decimal strings")
    return absolute, relative


class DecimalComparison:
    """Reuse one reference and tolerance boundary across candidate comparisons."""

    def __init__(self, reference, configuration):
        absolute, relative = parse_tolerances(configuration)
        self._reference = _parse_decimal(reference)
        if self._reference is None:
            raise ValueError("reference must be a bounded decimal string")
        self._limit = max(absolute, relative * abs(self._reference))

    def compare(self, candidate):
        """Return the verdict and diagnostic for one decimal answer string."""
        if type(candidate) is not str:
            raise ValueError("candidate must be UTF-8 text")
        value = _parse_decimal(candidate)
        if value is None:
            return False, "invalid_candidate_decimal"
        accepted = abs(value - self._reference) <= self._limit
        return accepted, "within_tolerance" if accepted else "outside_tolerance"
