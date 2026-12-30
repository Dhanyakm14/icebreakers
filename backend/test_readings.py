"""Offline tests for the Two Readings validation and parsing helpers."""

import json
import unittest

from llm import _parse_requirements, _validate_readings


class ValidateReadingsTests(unittest.TestCase):
    def setUp(self) -> None:
        self.request = "Build a website for businesses or individuals."
        self.quote = "Build a website for businesses or individuals"

    def test_accepts_two_distinct_readings(self) -> None:
        readings = [
            "Build a website for businesses",
            "Build a website for individuals",
        ]
        self.assertEqual(
            _validate_readings(self.request, self.quote, readings),
            readings,
        )

    def test_rejects_empty_readings(self) -> None:
        self.assertEqual(_validate_readings(self.request, self.quote, []), [])

    def test_rejects_one_reading(self) -> None:
        self.assertEqual(
            _validate_readings(self.request, self.quote, ["Build a website"]),
            [],
        )

    def test_rejects_three_readings(self) -> None:
        readings = [
            "Build a website for businesses",
            "Build a website for individuals",
            "Build a website for both",
        ]
        self.assertEqual(
            _validate_readings(self.request, self.quote, readings),
            [],
        )

    def test_rejects_duplicate_readings(self) -> None:
        reading = "Build a website for businesses"
        self.assertEqual(
            _validate_readings(self.request, self.quote, [reading, reading]),
            [],
        )

    def test_rejects_readings_with_no_meaningful_quote_connection(self) -> None:
        readings = ["Integrate payroll", "Add analytics"]
        self.assertEqual(
            _validate_readings(self.request, self.quote, readings),
            [],
        )

    def test_rejects_unsupported_payment_detail(self) -> None:
        request = "Build a website."
        readings = [
            "Build a website for businesses with payments",
            "Build a website for individuals",
        ]
        self.assertEqual(
            _validate_readings(request, "Build a website", readings),
            [],
        )

    def test_rejects_unsupported_business_and_customer_details(self) -> None:
        request = "Build a website."
        readings = [
            "Build a website for businesses",
            "Build a website for customers",
        ]
        self.assertEqual(
            _validate_readings(request, "Build a website", readings),
            [],
        )

    def test_rejects_missing_quote(self) -> None:
        readings = [
            "Build a website for businesses",
            "Build a website for individuals",
        ]
        self.assertEqual(_validate_readings(self.request, None, readings), [])

    def test_rejects_empty_quote(self) -> None:
        readings = [
            "Build a website for businesses",
            "Build a website for individuals",
        ]
        self.assertEqual(_validate_readings(self.request, " ", readings), [])

    def test_rejects_case_only_duplicate_readings(self) -> None:
        readings = ["Build a website", "build a website"]
        self.assertEqual(
            _validate_readings("Build a website.", "Build a website", readings),
            [],
        )

    def test_rejects_reading_over_160_characters(self) -> None:
        long_reading = "Build a website " + "with extra details " * 10
        self.assertGreater(len(long_reading), 160)
        self.assertEqual(
            _validate_readings(
                self.request,
                self.quote,
                [long_reading, "Build a website for individuals"],
            ),
            [],
        )

    def test_rejects_quote_not_in_original_request(self) -> None:
        self.assertEqual(
            _validate_readings(
                self.request,
                "Design a mobile app",
                ["Build a website for businesses", "Build a website for users"],
            ),
            [],
        )

    def test_accepts_explanatory_words_not_in_quote(self) -> None:
        request = "Build a website quickly."
        quote = "Build a website quickly"
        readings = ["Build a website faster", "Build a website soon"]

        self.assertEqual(
            _validate_readings(request, quote, readings),
            readings,
        )

    def test_parse_never_marks_requirement_confirmed(self) -> None:
        payload = {
            "requirements": [
                {
                    "id": "audience",
                    "category": "feature",
                    "label": "Website audience",
                    "status": "confirmed",
                    "value": "Businesses",
                    "quote": self.quote,
                    "question": "Which audience do you mean?",
                    "priority": 1,
                    "readings": [
                        "Build a website for businesses",
                        "Build a website for individuals",
                    ],
                }
            ]
        }

        result = _parse_requirements(self.request, json.dumps(payload))

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0].status, "unclear")


if __name__ == "__main__":
    unittest.main()
