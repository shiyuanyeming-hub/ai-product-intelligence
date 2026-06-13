import unittest

from intelligence import (
    build_prompt,
    format_markdown_briefing,
    normalize_report,
    parse_intelligence_json,
)


class IntelligenceHelpersTest(unittest.TestCase):
    def test_parse_json_from_fenced_response(self):
        payload = parse_intelligence_json(
            """
            ```json
            {
              "generated_at": "2026-06-14",
              "period": "过去 7 天",
              "executive_summary": ["头部公司继续加速产品化"],
              "companies": []
            }
            ```
            """
        )

        self.assertEqual(payload["generated_at"], "2026-06-14")
        self.assertEqual(payload["executive_summary"][0], "头部公司继续加速产品化")

    def test_normalize_report_keeps_selected_company_order(self):
        payload = {
            "generated_at": "2026-06-14",
            "period": "过去 7 天",
            "companies": [
                {
                    "name": "Anthropic",
                    "updates": [
                        {
                            "title": "Claude 产品更新",
                            "confidence": "HIGH",
                            "what_happened": "发布新功能。",
                        }
                    ],
                }
            ],
        }

        report = normalize_report(payload, selected_companies=["OpenAI", "Anthropic"])

        self.assertEqual([company["name"] for company in report["companies"]], ["OpenAI", "Anthropic"])
        self.assertEqual(report["companies"][0]["updates"], [])
        self.assertEqual(report["companies"][1]["updates"][0]["confidence"], "high")

    def test_format_markdown_contains_three_layer_analysis(self):
        report = {
            "generated_at": "2026-06-14",
            "period": "过去 7 天",
            "executive_summary": ["AI 产品竞争进入更高频迭代。"],
            "companies": [
                {
                    "name": "OpenAI",
                    "updates": [
                        {
                            "title": "ChatGPT 产品更新",
                            "date": "2026-06-12",
                            "source_title": "OpenAI Blog",
                            "source_url": "https://openai.com/",
                            "confidence": "high",
                            "what_happened": "推出新能力。",
                            "why_now": "强化用户留存。",
                            "competitive_signal": "给同类助手施压。",
                        }
                    ],
                }
            ],
        }

        markdown = format_markdown_briefing(report)

        self.assertIn("# 本周 AI 产品情报简报", markdown)
        self.assertIn("发生了什么：推出新能力。", markdown)
        self.assertIn("为什么现在做：强化用户留存。", markdown)
        self.assertIn("对竞品意味着什么：给同类助手施压。", markdown)
        self.assertIn("[OpenAI Blog](https://openai.com/)", markdown)

    def test_prompt_mentions_companies_and_time_window(self):
        prompt = build_prompt(["OpenAI", "Perplexity"], days=7)

        self.assertIn("OpenAI", prompt)
        self.assertIn("Perplexity", prompt)
        self.assertIn("过去 7 天", prompt)


if __name__ == "__main__":
    unittest.main()
