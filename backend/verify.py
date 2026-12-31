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
    r"\b(?:or|either|alternatively|depending|maybe|perhaps|possibly|might|could)\b"
    r"|\band/or\b",
    re.IGNORECASE,
)
_NON_AFFIRMATIVE_WORDING = re.compile(
    r"\b(?:not|never|no|without|unless|if|except|exclude|excluded|avoid|avoids"
    r"|cannot|can't|won't|shouldn't|mustn't)\b|\w+n['’]t\b",
    re.IGNORECASE,
)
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


def _has_ambiguous_wording(requirement: RequirementItem) -> bool:
    """Return whether the requirement states alternatives or uncertainty."""
    if len(requirement.readings) >= 2:
        return True

    text = " ".join(
        part
        for part in (
            requirement.label,
            requirement.value or "",
            requirement.quote or "",
        )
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
        updates.update(status="missing", value=None, quote=None)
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

    # Derive status from the evidence; never trust a model-provided status.
    if (
        quote_is_valid
        and value_is_specific
        and value_is_supported
        and not _has_vague_wording(requirement)
        and not _has_ambiguous_wording(requirement)
    ):
        updates["status"] = "confirmed"
    else:
        updates["status"] = "unclear"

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

    def test_negated_value_stays_unclear(self):
        quote = "Do not include payments."
        checked = verify_requirement(
            quote,
            self.make_requirement(
                label="Payment feature",
                value="payments",
                quote=quote,
            ),
        )
        self.assertEqual(checked.status, "unclear")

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


if __name__ == "__main__":
    unittest.main()