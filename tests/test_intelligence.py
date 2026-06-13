import unittest

from intelligence import (
    DEFAULT_BASE_URL,
    DEFAULT_MODEL,
    PROVIDER_OPTIONS,
    build_comparison_rows,
    build_prompt,
    describe_api_key,
    format_api_error_message,
    format_markdown_briefing,
    get_provider_base_url,
    get_provider_default_model,
    normalize_report,
    parse_intelligence_json,
    test_api_connection,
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
        self.assertEqual(report["companies"][1]["updates"][0]["importance"], "high")
        self.assertEqual(report["companies"][1]["updates"][0]["importance_score"], "5")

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
        self.assertIn("importance_score", prompt)
        self.assertIn("不可随机", prompt)

    def test_api_connection_uses_small_plain_response_without_search(self):
        class FakeOpenAI:
            kwargs = None

            def __init__(self, **kwargs):
                FakeOpenAI.kwargs = kwargs
                self.responses = FakeResponses()

        class FakeResponses:
            def __init__(self):
                self.kwargs = None

            def create(self, **kwargs):
                self.kwargs = kwargs

                class Response:
                    output_text = "pong"

                return Response()

        class FakeClient:
            def __init__(self):
                self.responses = FakeResponses()

        client = FakeClient()

        result = test_api_connection(
            api_key="sk-test",
            model="gpt-test",
            client=client,
        )

        self.assertTrue(result["ok"])
        self.assertIn("连接成功", result["message"])
        self.assertEqual(result["model"], "gpt-test")
        self.assertEqual(client.responses.kwargs["model"], "gpt-test")
        self.assertNotIn("tools", client.responses.kwargs)
        self.assertLessEqual(client.responses.kwargs["max_output_tokens"], 32)

        result_with_factory = test_api_connection(
            api_key="sk-test",
            model="gpt-test",
            base_url="https://example.com/v1",
            client_factory=FakeOpenAI,
        )

        self.assertTrue(result_with_factory["ok"])
        self.assertEqual(FakeOpenAI.kwargs["api_key"], "sk-test")
        self.assertEqual(FakeOpenAI.kwargs["base_url"], "https://example.com/v1")

    def test_compatible_api_connection_uses_chat_completions(self):
        class FakeChatCompletions:
            def __init__(self):
                self.kwargs = None

            def create(self, **kwargs):
                self.kwargs = kwargs

                class Message:
                    content = "pong"

                class Choice:
                    message = Message()

                class Response:
                    choices = [Choice()]

                return Response()

        class FakeChat:
            def __init__(self):
                self.completions = FakeChatCompletions()

        class FakeClient:
            def __init__(self):
                self.chat = FakeChat()

        client = FakeClient()

        result = test_api_connection(
            api_key="sk-test",
            model="compatible-model",
            provider="compatible",
            client=client,
        )

        self.assertTrue(result["ok"])
        self.assertEqual(client.chat.completions.kwargs["model"], "compatible-model")
        self.assertNotIn("tools", client.chat.completions.kwargs)

    def test_api_connection_returns_friendly_error(self):
        class FakeResponses:
            def create(self, **kwargs):
                raise RuntimeError("invalid api key")

        class FakeClient:
            responses = FakeResponses()

        result = test_api_connection(
            api_key="sk-test",
            model="gpt-test",
            client=FakeClient(),
        )

        self.assertFalse(result["ok"])
        self.assertIn("invalid api key", result["message"])

    def test_api_connection_hides_raw_invalid_key_details(self):
        class FakeResponses:
            def create(self, **kwargs):
                raise RuntimeError(
                    "Error code: 401 - {'code': 'InvalidApiKey', "
                    "'message': 'Invalid API-key provided.', "
                    "'request_id': 'req_123'}"
                )

        class FakeClient:
            responses = FakeResponses()

        result = test_api_connection(
            api_key="sk-test",
            model="gpt-test",
            client=FakeClient(),
        )

        self.assertFalse(result["ok"])
        self.assertIn("API Key 无效", result["message"])
        self.assertNotIn("request_id", result["message"])
        self.assertNotIn("req_123", result["message"])

    def test_friendly_api_error_is_not_wrapped_twice(self):
        message = "API Key 无效：请检查是否复制完整。"

        self.assertEqual(format_api_error_message(message), message)

    def test_describe_api_key_returns_safe_metadata(self):
        description = describe_api_key(" sk-proj-example-secret-1234 ")

        self.assertTrue(description["has_key"])
        self.assertEqual(description["length"], len("sk-proj-example-secret-1234"))
        self.assertTrue(description["starts_with_sk"])
        self.assertTrue(description["starts_with_sk_proj"])
        self.assertFalse(description["has_whitespace"])
        self.assertEqual(description["last4"], "1234")
        self.assertNotIn("example-secret", str(description))

    def test_build_comparison_rows_picks_highest_importance_update(self):
        report = {
            "companies": [
                {
                    "name": "OpenAI",
                    "updates": [
                        {
                            "title": "小更新",
                            "importance": "low",
                            "importance_score": "1",
                            "strategic_theme": "办公协作",
                            "competitive_signal": "局部补强。",
                            "why_now": "修补体验。",
                        },
                        {
                            "title": "Agent 平台升级",
                            "importance": "high",
                            "importance_score": "5",
                            "strategic_theme": "Agent",
                            "competitive_signal": "向企业自动化市场施压。",
                            "why_now": "抢占企业工作流入口。",
                        },
                    ],
                },
                {"name": "Anthropic", "updates": []},
            ]
        }

        rows = build_comparison_rows(report)

        self.assertEqual(rows[0]["company"], "OpenAI")
        self.assertEqual(rows[0]["title"], "Agent 平台升级")
        self.assertEqual(rows[0]["importance_score"], "5")
        self.assertEqual(rows[1]["title"], "暂无高置信动态")

    def test_provider_presets_cover_mainstream_ai_services(self):
        expected_providers = {
            "openai",
            "deepseek",
            "qwen",
            "kimi",
            "zhipu",
            "openrouter",
            "openrouter_claude",
            "openrouter_gemini",
            "compatible",
        }

        self.assertTrue(expected_providers.issubset(PROVIDER_OPTIONS))
        for provider_key in expected_providers:
            config = PROVIDER_OPTIONS[provider_key]
            self.assertIn("label", config)
            self.assertIn("base_url", config)
            self.assertIn("models", config)
            self.assertGreaterEqual(len(config["models"]), 1)

    def test_provider_helpers_fallback_to_openai_defaults(self):
        self.assertEqual(get_provider_base_url("missing-provider"), DEFAULT_BASE_URL)
        self.assertEqual(get_provider_default_model("missing-provider"), DEFAULT_MODEL)
        self.assertEqual(get_provider_base_url("deepseek"), "https://api.deepseek.com/v1")
        self.assertEqual(get_provider_default_model("deepseek"), "deepseek-chat")


if __name__ == "__main__":
    unittest.main()
