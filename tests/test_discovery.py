import unittest

from pipeline.discovery import contact_segments, official_excerpts, official_url


class OfficialDiscoveryTest(unittest.TestCase):
    def test_quotes_eligibility_and_loan_terms_instead_of_an_unrelated_number(self):
        target, amount = official_excerpts({
            "summary_text": (
                "2026년 모집 공고\n"
                "\u200b☞ 구미시 소재 중소제조업체\n"
                "- 공장등록을 마친 업체\n"
                "☞ 융자 이자 지원\n"
                "- 일반 2.5%, 융자 한도 5억원\n"
                "- 우대 4%, 융자 한도 7억원"
            ),
        })
        self.assertIn("공장등록을 마친", target)
        self.assertIn("융자 이자 지원", amount)
        self.assertIn("2.5%, 융자 한도 5억원", amount)
        self.assertIn("4%, 융자 한도 7억원", amount)

    def test_no_amount_is_inferred_from_eligibility_or_generated_summary(self):
        self.assertEqual(official_excerpts({
            "summary_text": "□ 지원대상: 전년도 수출 100만 달러 이하 중소기업\n□ 지원내용: 마케팅 상담",
            "ai": {"amount": "최대 100만원"},
        }), ("전년도 수출 100만 달러 이하 중소기업", ""))

    def test_original_must_point_at_the_matching_official_notice(self):
        matching = "https://www.bizinfo.go.kr/sii/siia/selectSIIA200Detail.do?pblancId=PBLN_1"
        self.assertEqual(official_url({"id": "PBLN_1", "url": matching}), matching)
        self.assertEqual(official_url({"id": "PBLN_2", "url": matching}), "")
        self.assertEqual(official_url({"id": "PBLN_1", "url": "https://www.bizinfo.go.kr/"}), "")

    def test_contact_references_without_a_number_do_not_become_links(self):
        self.assertEqual(contact_segments("세부사업별 문의처 상이, 공고문 참조"), [
            ("세부사업별 문의처 상이, 공고문 참조", ""),
        ])
        self.assertEqual(contact_segments("수행기관 (031) 123-4567 / grants@example.org"), [
            ("수행기관 ", ""),
            ("(031) 123-4567", "tel:0311234567"),
            (" / ", ""),
            ("grants@example.org", "mailto:grants@example.org"),
        ])
