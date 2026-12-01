import unittest
from datetime import date
from unittest.mock import patch

from pipeline.config import _load_review_contact


class ReviewContactTest(unittest.TestCase):
    def setUp(self):
        self.today = patch("pipeline.config.today_kst", return_value=date(2026, 12, 2))
        self.today.start()
        self.addCleanup(self.today.stop)
        self.config = {
            "kind": "paid_review",
            "url": "https://example.com/review-request",
            "verification_url": "https://example.com/review-info",
            "verified_on": "2026-12-02",
        }

    def test_contact_requires_complete_verification_fields(self):
        self.assertIsNone(_load_review_contact(None, sample=False))
        for key in self.config:
            with self.subTest(key=key):
                incomplete = self.config.copy()
                del incomplete[key]
                self.assertIsNone(_load_review_contact(incomplete, sample=False))

    def test_only_supported_routes_and_current_verification_are_accepted(self):
        for overrides in (
            {"kind": "sponsor"},
            {"url": "javascript:alert(1)"},
            {"url": "mailto:review@example.com?bcc=another@example.com"},
            {"verification_url": "http://example.com/review-info"},
            {"verified_on": "2026-12-03"},
            {"verified_on": "20261202"},
        ):
            with self.subTest(overrides=overrides):
                self.assertIsNone(_load_review_contact({**self.config, **overrides}, sample=False))

    def test_confirmed_routes_are_available_only_for_live_builds(self):
        self.assertIsNone(_load_review_contact(self.config, sample=True))
        paid_review = _load_review_contact(self.config, sample=False)
        self.assertEqual(paid_review.verified_on, date(2026, 12, 2))
        self.assertEqual(paid_review.url, self.config["url"])

        inquiry = {**self.config, "kind": "operator_contact", "url": "mailto:review+site@example.com"}
        operator_contact = _load_review_contact(inquiry, sample=False)
        self.assertEqual(operator_contact.url, inquiry["url"])
