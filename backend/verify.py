"""Verify extracted requirements against the original request."""

import re
import unittest
from typing import Optional

from models import RequirementItem


_VAGUE_WORDS = re.compile(
    r"\b(?:quickly|soon|modern|simple|affordable)\b|\buser[-\s]+friendly\b",
    re.IGNORECASE,
)
_AMBIGUOUS_WORDING = re.compile(
    r"\b(?:or|either|alternatively|depending|maybe|perhaps|possibly|might|could"
    r"|if|unless|when|whenever|but|however)\b"
    r"|\band/or\b|\b(?:provided\s+that|as\s+long\s+as|in\s+case)\b",
    re.IGNORECASE,
)
_NON_AFFIRMATIVE_WORDING = re.compile(
    r"\b(?:not|never|no|without|unless|if|except|exclude|excluded|avoid|avoids"
    r"|cannot|can't|won't|shouldn't|mustn't)\b|\w+n['’]t\b",
    re.IGNORECASE,
)
_EXPLICIT_EXCLUSION_PREFIX = re.compile(
    r"\b(?:do\s+not|don't|must\s+not|mustn't|should\s+not|shouldn't)\s+"
    r"(?:include|add|support|provide|use|enable)"
    r"(?:\s+(?:any|the|a|an))?",
    re.IGNORECASE,
)
_CLAUSE_BOUNDARIES = re.compile(r"[.!?;,\n]")
_UNSPECIFIC_VALUES = {
    "tbd",
    "to be decided",
    "to be determined",
    "unknown",
    "unspecified",
    "something",
    "anything",
    "etc",
}


def _has_vague_wording(requirement: RequirementItem) -> bool:
    """Return whether the requirement uses vague wording."""
    text = " ".join(
        part for part in (requirement.label, requirement.value or "") if part
    )
    return bool(_VAGUE_WORDS.search(text))


def _find_explicit_exclusion(
    quote: str, value: str
) -> tuple[int, int] | None:
    """Find a narrowly phrased exclusion cue immediately before its target."""
    target_match = re.search(re.escape(value), quote, re.IGNORECASE)
    if target_match is None:
        return None

    clause_start = 0
    for boundary in _CLAUSE_BOUNDARIES.finditer(quote, 0, target_match.start()):
        clause_start = boundary.end()

    prefix = quote[clause_start : target_match.start()]
    leading_whitespace = len(prefix) - len(prefix.lstrip())
    cue_match = _EXPLICIT_EXCLUSION_PREFIX.fullmatch(prefix.strip())
    if cue_match is None:
        return None
    cue_start = clause_start + leading_whitespace + cue_match.start()
    return cue_start, cue_start + cue_match.end()


def _has_ambiguous_or_unhandled_negative_wording(
    requirement: RequirementItem,
    exclusion_cue: tuple[int, int] | None,
) -> bool:
    """Allow only the recognized exclusion cue; reject other uncertain wording."""
    if len(requirement.readings) >= 2:
        return True

    quote = requirement.quote or ""
    if exclusion_cue is not None:
        start, end = exclusion_cue
        quote = quote[:start] + quote[end:]

    text = " ".join(
        part
        for part in (requirement.label, requirement.value or "", quote)
        if part
    )
    return bool(
        _AMBIGUOUS_WORDING.search(text)
        or _NON_AFFIRMATIVE_WORDING.search(text)
    )


def quote_exists(original_request: str, quote: Optional[str]) -> bool:
    """Return whether the complete non-empty quote appears literally, ignoring case."""
    cleaned_quote = quote.strip() if quote else ""
    if not original_request or not cleaned_quote:
        return False
    return cleaned_quote.casefold() in original_request.casefold()


def verify_requirement(
    original_request: str, requirement: RequirementItem
) -> RequirementItem:
    """Return a copy whose confirmation and quote are checked against the request."""
    updates = {}
    status = requirement.status.strip().lower()

    # Missing information must not be filled with a guessed value or citation.
    if status == "missing":
        updates.update(status="missing", value=None, quote=None, polarity=None)
        return requirement.model_copy(update=updates)

    quote = requirement.quote
    cleaned_quote = quote.strip() if quote else ""
    quote_is_valid = quote_exists(original_request, quote)

    if quote_is_valid:
        # Keep the citation itself free of accidental surrounding whitespace.
        if cleaned_quote != quote:
            updates["quote"] = cleaned_quote
    else:
        # Invalid or absent quotes cannot be used as supporting evidence.
        updates["quote"] = None

    value = requirement.value.strip() if requirement.value else ""
    value_is_specific = bool(value) and value.casefold() not in _UNSPECIFIC_VALUES
    value_is_supported = bool(
        quote_is_valid
        and value
        and cleaned_quote.casefold().find(value.casefold()) >= 0
    )
    exclusion_cue = (
        _find_explicit_exclusion(cleaned_quote, value)
        if quote_is_valid and value_is_supported
        else None
    )
    has_ambiguous_or_unhandled_negative_wording = (
        _has_ambiguous_or_unhandled_negative_wording(
            requirement,
            exclusion_cue,
        )
    )

    # Derive status from the evidence; never trust a model-provided status.
    if (
        quote_is_valid
        and value_is_specific
        and value_is_supported
        and not _has_vague_wording(requirement)
        and not has_ambiguous_or_unhandled_negative_wording
    ):
        updates["status"] = "confirmed"
        updates["polarity"] = "excluded" if exclusion_cue else "required"
    else:
        updates["status"] = "unclear"
        updates["polarity"] = None

    return requirement.model_copy(update=updates)


def verify_requirements(
    original_request: str, requirements: list[RequirementItem]
) -> list[RequirementItem]:
    """Verify each extracted requirement and return the checked items."""
    return [
        verify_requirement(original_request, requirement)
        for requirement in requirements
    ]


class VerifyRequirementTests(unittest.TestCase):
    """Basic examples for quote verification and unclear requirements."""

    def make_requirement(self, **overrides) -> RequirementItem:
        values = {
            "id": "r1",
            "category": "performance",
            "label": "Response time",
            "status": "confirmed",
            "value": "under 2 seconds",
            "quote": "The page should load under 2 seconds.",
        }
        values.update(overrides)
        return RequirementItem(**values)

    def test_valid_quote_keeps_confirmation(self):
        original = "The page should load under 2 seconds."
        checked = verify_requirement(original, self.make_requirement())
        self.assertEqual(checked.status, "confirmed")
        self.assertEqual(checked.quote, original)

    def test_supported_specific_value_is_confirmed_from_unclear_status(self):
        original = "The page should load under 2 seconds."
        checked = verify_requirement(
            original,
            self.make_requirement(status="unclear"),
        )
        self.assertEqual(checked.status, "confirmed")

    def test_unsupported_value_stays_unclear_even_if_model_says_confirmed(self):
        original = "The page should load under 2 seconds."
        checked = verify_requirement(
            original,
            self.make_requirement(value="under 1 second"),
        )
        self.assertEqual(checked.status, "unclear")

    def test_clear_explicit_exclusion_is_confirmed_as_excluded(self):
        quote = "Do not include payment processing."
        checked = verify_requirement(
            quote,
            self.make_requirement(
                label="Payment processing",
                value="payment processing",
                quote=quote,
                polarity="required",
            ),
        )
        self.assertEqual(checked.status, "confirmed")
        self.assertEqual(checked.value, "payment processing")
        self.assertEqual(checked.quote, quote)
        self.assertEqual(checked.polarity, "excluded")

    def test_unrelated_earlier_exclusion_does_not_apply_to_later_target(self):
        quote = "Do not include analytics, but payment processing is optional."
        self.assertIsNone(_find_explicit_exclusion(quote, "payment processing"))

        checked = verify_requirement(
            quote,
            self.make_requirement(
                label="Payment processing",
                value="payment processing",
                quote=quote,
            ),
        )
        self.assertEqual(checked.status, "unclear")
        self.assertIsNone(checked.polarity)

    def test_exclusion_does_not_extend_to_coordinated_alternative(self):
        quote = "Do not include analytics, payment processing is optional."
        self.assertIsNone(_find_explicit_exclusion(quote, "payment processing"))

        checked = verify_requirement(
            quote,
            self.make_requirement(
                label="Payment processing",
                value="payment processing",
                quote=quote,
            ),
        )
        self.assertEqual(checked.status, "unclear")
        self.assertIsNone(checked.polarity)

    def test_exclusion_does_not_extend_across_or_alternative(self):
        quote = "Do not include analytics or payment processing."
        self.assertIsNone(_find_explicit_exclusion(quote, "payment processing"))

        checked = verify_requirement(
            quote,
            self.make_requirement(
                label="Payment processing",
                value="payment processing",
                quote=quote,
            ),
        )
        self.assertEqual(checked.status, "unclear")
        self.assertIsNone(checked.polarity)

    def test_double_negative_stays_unclear(self):
        quote = "Do not not include payment processing."
        checked = verify_requirement(
            quote,
            self.make_requirement(
                label="Payment processing",
                value="payment processing",
                quote=quote,
                polarity="excluded",
            ),
        )
        self.assertEqual(checked.status, "unclear")
        self.assertIsNone(checked.polarity)

    def test_conditional_exclusion_stays_unclear(self):
        quote = "If needed, do not include payment processing."
        checked = verify_requirement(
            quote,
            self.make_requirement(
                label="Payment processing",
                value="payment processing",
                quote=quote,
            ),
        )
        self.assertEqual(checked.status, "unclear")
        self.assertIsNone(checked.polarity)

    def test_when_conditional_exclusion_stays_unclear(self):
        quote = "When requested, do not include payment processing."
        checked = verify_requirement(
            quote,
            self.make_requirement(
                label="Payment processing",
                value="payment processing",
                quote=quote,
            ),
        )
        self.assertEqual(checked.status, "unclear")
        self.assertIsNone(checked.polarity)

    def test_ambiguous_exclusion_stays_unclear(self):
        quote = "Do not include payment processing or analytics."
        checked = verify_requirement(
            quote,
            self.make_requirement(
                label="Payment processing",
                value="payment processing",
                quote=quote,
            ),
        )
        self.assertEqual(checked.status, "unclear")
        self.assertIsNone(checked.polarity)

    def test_unsupported_exclusion_target_stays_unclear(self):
        quote = "Do not include payment processing."
        checked = verify_requirement(
            quote,
            self.make_requirement(
                label="Analytics",
                value="analytics",
                quote=quote,
                polarity="excluded",
            ),
        )
        self.assertEqual(checked.status, "unclear")
        self.assertIsNone(checked.polarity)

    def test_vague_exclusion_stays_unclear(self):
        quote = "Do not include a modern payment system."
        checked = verify_requirement(
            quote,
            self.make_requirement(
                label="Payment system",
                value="modern payment system",
                quote=quote,
            ),
        )
        self.assertEqual(checked.status, "unclear")
        self.assertIsNone(checked.polarity)

    def test_model_polarity_is_not_trusted_for_positive_requirement(self):
        quote = "The page should load under 2 seconds."
        checked = verify_requirement(
            quote,
            self.make_requirement(quote=quote, polarity="excluded"),
        )
        self.assertEqual(checked.status, "confirmed")
        self.assertEqual(checked.polarity, "required")

    def test_quote_matching_ignores_case(self):
        original = "the page should load under 2 seconds."
        quote = "The Page Should Load Under 2 Seconds."
        checked = verify_requirement(original, self.make_requirement(quote=quote))
        self.assertEqual(checked.status, "confirmed")
        self.assertEqual(checked.quote, quote)

    def test_invalid_quote_removes_confirmation_and_quote(self):
        checked = verify_requirement(
            "The page should load quickly.",
            self.make_requirement(quote="The page must load under 2 seconds."),
        )
        self.assertEqual(checked.status, "unclear")
        self.assertIsNone(checked.quote)

    def test_vague_detail_stays_unclear(self):
        original = "The interface should look modern."
        checked = verify_requirement(
            original,
            self.make_requirement(
                label="Interface",
                value="modern",
                quote=original,
            ),
        )
        self.assertEqual(checked.status, "unclear")

    def test_vague_values_stay_unclear(self):
        original = "The page should load under 2 seconds."
        vague_values = (
            "quickly",
            "soon",
            "modern",
            "simple",
            "affordable",
            "user-friendly",
        )
        for value in vague_values:
            with self.subTest(value=value):
                checked = verify_requirement(
                    original,
                    self.make_requirement(value=value),
                )
                self.assertEqual(checked.status, "unclear")

    def test_vague_label_stays_unclear(self):
        original = "The page should load under 2 seconds."
        checked = verify_requirement(
            original,
            self.make_requirement(label="Modern page"),
        )
        self.assertEqual(checked.status, "unclear")

    def test_explicit_alternatives_stay_unclear(self):
        quote = "The website is for businesses or individuals."
        checked = verify_requirement(
            quote,
            self.make_requirement(
                label="Website audience",
                value="businesses or individuals",
                quote=quote,
                readings=["Businesses", "Individuals"],
            ),
        )
        self.assertEqual(checked.status, "unclear")

    def test_generic_value_stays_unclear(self):
        quote = "The page should use something."
        checked = verify_requirement(
            quote,
            self.make_requirement(
                label="Page detail",
                value="something",
                quote=quote,
            ),
        )
        self.assertEqual(checked.status, "unclear")

    def test_missing_quote_cannot_be_confirmed(self):
        checked = verify_requirement(
            "The user can export a report.",
            self.make_requirement(quote=None),
        )
        self.assertEqual(checked.status, "unclear")
        self.assertIsNone(checked.quote)

    def test_empty_original_request_cannot_confirm_requirement(self):
        checked = verify_requirement("", self.make_requirement())
        self.assertEqual(checked.status, "unclear")
        self.assertIsNone(checked.quote)

    def test_unrecognized_status_is_derived_from_evidence(self):
        checked = verify_requirement(
            "The page should load under 2 seconds.",
            self.make_requirement(status="verified"),
        )
        self.assertEqual(checked.status, "confirmed")

    def test_missing_requirement_has_no_value_or_quote(self):
        checked = verify_requirement(
            "The user can export a report.",
            self.make_requirement(
                status="missing",
                value="CSV",
                quote="The user can export a report.",
            ),
        )
        self.assertEqual(checked.status, "missing")
        self.assertIsNone(checked.value)
        self.assertIsNone(checked.quote)
        self.assertIsNone(checked.polarity)


if __name__ == "__main__":
    unittest.main()