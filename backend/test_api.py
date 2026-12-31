"""Offline API tests for the FastAPI requirement clarification backend."""

import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

import main
from models import RequirementItem


def make_requirements() -> list[RequirementItem]:
    """Return fresh sample data for each mocked analysis request."""
    return [
        RequirementItem(
            id="audience",
            category="feature",
            label="Website audience",
            status="unclear",
            value=None,
            quote="Build a website for businesses or individuals",
            question="Which audience do you mean?",
            readings=["Businesses", "Individuals"],
        ),
        RequirementItem(
            id="timeline",
            category="date",
            label="Delivery timeline",
            status="unclear",
            value="six weeks",
            quote="Finish soon",
            question="What is the exact delivery date?",
        ),
        RequirementItem(
            id="missing-owner",
            category="responsibility",
            label="Project owner",
            status="missing",
            value="Invented owner",
            quote=None,
            question="Who owns the project?",
        ),
    ]


class RequirementApiTests(unittest.TestCase):
    def setUp(self) -> None:
        main.analysis_store.clear()
        self.client = TestClient(main.app)
        self.extract_patch = patch(
            "main.extract_requirements",
            side_effect=lambda _text: make_requirements(),
        )
        self.extract_mock = self.extract_patch.start()
        self.addCleanup(self.extract_patch.stop)
        self.addCleanup(main.analysis_store.clear)

    def analyze_sample(self) -> tuple[str, dict]:
        response = self.client.post(
            "/analyze",
            json={"text": "Build a website for businesses or individuals"},
        )
        self.assertEqual(response.status_code, 200)
        body = response.json()
        return body["analysis_id"], body

    def test_analyze_valid_request_returns_analysis_id(self) -> None:
        response = self.client.post(
            "/analyze",
            json={"text": "Build a website for businesses or individuals"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["analysis_id"])
        self.assertEqual(self.extract_mock.call_count, 1)

    def test_analyze_empty_input_returns_400(self) -> None:
        response = self.client.post("/analyze", json={"text": "   "})

        self.assertEqual(response.status_code, 400)
        self.extract_mock.assert_not_called()

    def test_analyze_gemini_timeout_returns_504(self) -> None:
        self.extract_mock.side_effect = TimeoutError("private timeout detail")

        response = self.client.post(
            "/analyze",
            json={"text": "Build a bakery website."},
        )

        self.assertEqual(response.status_code, 504)
        self.assertEqual(
            response.json()["detail"],
            "Requirement analysis timed out.",
        )
        self.assertNotIn("private timeout detail", response.text)

    def test_analyze_service_and_parsing_errors_return_502(self) -> None:
        for error in (
            RuntimeError("private service detail"),
            ValueError("private parsing detail"),
        ):
            with self.subTest(error_type=type(error).__name__):
                self.extract_mock.side_effect = error

                response = self.client.post(
                    "/analyze",
                    json={"text": "Build a bakery website."},
                )

                self.assertEqual(response.status_code, 502)
                self.assertEqual(
                    response.json()["detail"],
                    "Requirement analysis service failed.",
                )
                self.assertNotIn(str(error), response.text)

    def test_analyze_unexpected_exception_is_logged_and_returns_safe_500(self) -> None:
        self.extract_mock.side_effect = KeyError("private diagnostic detail")

        with self.assertLogs("main", level="ERROR") as captured:
            response = self.client.post(
                "/analyze",
                json={"text": "Build a bakery website."},
            )

        self.assertEqual(response.status_code, 500)
        self.assertEqual(
            response.json()["detail"],
            "An unexpected server error occurred.",
        )
        self.assertNotIn("private diagnostic detail", response.text)
        self.assertIn("Unexpected exception in /analyze", captured.output[0])
        self.assertIn("Traceback", captured.output[0])
        self.assertIn("private diagnostic detail", captured.output[0])

    def test_analyze_reverifies_statuses_from_request_evidence(self) -> None:
        self.extract_mock.side_effect = lambda _text: [
            RequirementItem(
                id="response-time",
                category="constraint",
                label="Response time",
                status="unclear",
                value="under 2 seconds",
                quote="Load under 2 seconds.",
            ),
            RequirementItem(
                id="unsupported",
                category="feature",
                label="Payment feature",
                status="confirmed",
                value="payments",
                quote="Build a website.",
            ),
            RequirementItem(
                id="vague",
                category="feature",
                label="Style",
                status="unclear",
                value="modern",
                quote="Make it modern.",
            ),
            RequirementItem(
                id="missing-owner",
                category="responsibility",
                label="Project owner",
                status="missing",
                value="Invented owner",
                quote="Build a website.",
            ),
        ]

        response = self.client.post(
            "/analyze",
            json={
                "text": "Load under 2 seconds. Build a website. Make it modern."
            },
        )

        self.assertEqual(response.status_code, 200)
        items = {item["id"]: item for item in response.json()["requirements"]}
        self.assertEqual(items["response-time"]["status"], "confirmed")
        self.assertEqual(items["unsupported"]["status"], "unclear")
        self.assertEqual(items["unsupported"]["quote"], "Build a website.")
        self.assertEqual(items["vague"]["status"], "unclear")
        self.assertEqual(items["missing-owner"]["status"], "missing")
        self.assertIsNone(items["missing-owner"]["value"])
        self.assertIsNone(items["missing-owner"]["quote"])

    def test_analyze_confirms_explicit_exclusion_and_ignores_model_polarity(self) -> None:
        quote = "Do not include payment processing."
        self.extract_mock.side_effect = lambda _text: [
            RequirementItem(
                id="payments",
                category="constraint",
                label="Payment processing",
                status="unclear",
                value="payment processing",
                quote=quote,
                polarity="required",
            ),
            RequirementItem(
                id="analytics",
                category="feature",
                label="Analytics",
                status="confirmed",
                value="analytics",
                quote=quote,
                polarity="excluded",
            ),
        ]

        response = self.client.post(
            "/analyze",
            json={"text": quote},
        )

        self.assertEqual(response.status_code, 200)
        items = {item["id"]: item for item in response.json()["requirements"]}
        self.assertEqual(items["payments"]["status"], "confirmed")
        self.assertEqual(items["payments"]["value"], "payment processing")
        self.assertEqual(items["payments"]["quote"], quote)
        self.assertEqual(items["payments"]["polarity"], "excluded")
        self.assertEqual(items["analytics"]["status"], "unclear")
        self.assertIsNone(items["analytics"]["polarity"])

    def test_select_reading_confirms_only_the_selected_requirement(self) -> None:
        analysis_id, _ = self.analyze_sample()

        response = self.client.post(
            "/select-reading",
            json={
                "analysis_id": analysis_id,
                "requirement_id": "audience",
                "selected_reading": "Businesses",
            },
        )

        self.assertEqual(response.status_code, 200)
        body = response.json()
        selected = next(
            item for item in body["requirements"] if item["id"] == "audience"
        )
        other = next(
            item for item in body["requirements"] if item["id"] == "timeline"
        )
        self.assertEqual(selected["status"], "confirmed")
        self.assertEqual(selected["value"], "Businesses")
        self.assertEqual(selected["confirmation_source"], "client_choice")
        self.assertEqual(other["status"], "unclear")

    def test_failed_selection_requests_do_not_modify_stored_analysis(self) -> None:
        analysis_id, _ = self.analyze_sample()
        stored = main.analysis_store[analysis_id]
        before = stored.model_dump()

        invalid_reading = self.client.post(
            "/select-reading",
            json={
                "analysis_id": analysis_id,
                "requirement_id": "audience",
                "selected_reading": "All users",
            },
        )
        unknown_requirement = self.client.post(
            "/select-reading",
            json={
                "analysis_id": analysis_id,
                "requirement_id": "unknown",
                "selected_reading": "Businesses",
            },
        )

        self.assertEqual(invalid_reading.status_code, 400)
        self.assertEqual(unknown_requirement.status_code, 404)
        self.assertEqual(main.analysis_store[analysis_id].model_dump(), before)

    def test_select_reading_unknown_analysis_returns_404(self) -> None:
        response = self.client.post(
            "/select-reading",
            json={
                "analysis_id": "unknown-analysis",
                "requirement_id": "audience",
                "selected_reading": "Businesses",
            },
        )

        self.assertEqual(response.status_code, 404)
        self.assertEqual(main.analysis_store, {})

    def test_say_more_keeps_requirement_unclear(self) -> None:
        analysis_id, _ = self.analyze_sample()

        response = self.client.post(
            "/say-more",
            json={
                "analysis_id": analysis_id,
                "requirement_id": "audience",
            },
        )

        self.assertEqual(response.status_code, 200)
        selected = next(
            item
            for item in response.json()["requirements"]
            if item["id"] == "audience"
        )
        self.assertEqual(selected["status"], "unclear")
        self.assertIsNone(selected["confirmation_source"])
        self.assertEqual(selected["question"], "Which audience do you mean?")

    def test_say_more_unknown_analysis_returns_404(self) -> None:
        response = self.client.post(
            "/say-more",
            json={
                "analysis_id": "unknown-analysis",
                "requirement_id": "audience",
            },
        )

        self.assertEqual(response.status_code, 404)

    def test_final_brief_only_shows_confirmed_values_as_details(self) -> None:
        analysis_id, _ = self.analyze_sample()
        selected = self.client.post(
            "/select-reading",
            json={
                "analysis_id": analysis_id,
                "requirement_id": "audience",
                "selected_reading": "Businesses",
            },
        )
        self.assertEqual(selected.status_code, 200)

        response = self.client.get(f"/final-brief/{analysis_id}")

        self.assertEqual(response.status_code, 200)
        brief = response.json()["brief"]
        self.assertIn("- Website audience: Businesses", brief)
        self.assertIn("- Delivery timeline: To be confirmed", brief)
        self.assertIn("- Project owner: To be confirmed", brief)
        self.assertNotIn("six weeks", brief)
        self.assertNotIn("Invented owner", brief)

    def test_final_brief_labels_confirmed_exclusions_clearly(self) -> None:
        quote = "Do not include payment processing."
        self.extract_mock.side_effect = lambda _text: [
            RequirementItem(
                id="payments",
                category="constraint",
                label="Payment processing",
                status="unclear",
                value="payment processing",
                quote=quote,
                polarity="required",
            ),
            RequirementItem(
                id="style",
                category="feature",
                label="Visual style",
                status="unclear",
                value="modern",
                quote="Make the site modern.",
            ),
        ]
        analysis_response = self.client.post(
            "/analyze",
            json={"text": f"{quote} Make the site modern."},
        )
        self.assertEqual(analysis_response.status_code, 200)
        analysis_id = analysis_response.json()["analysis_id"]

        response = self.client.get(f"/final-brief/{analysis_id}")

        self.assertEqual(response.status_code, 200)
        brief = response.json()["brief"]
        self.assertIn("- Payment processing: Excluded (payment processing)", brief)
        self.assertIn("- Visual style: To be confirmed", brief)
        self.assertNotIn("Make the site modern.", brief)

    def test_final_brief_unknown_analysis_returns_404(self) -> None:
        response = self.client.get("/final-brief/unknown-analysis")

        self.assertEqual(response.status_code, 404)


if __name__ == "__main__":
    unittest.main()
