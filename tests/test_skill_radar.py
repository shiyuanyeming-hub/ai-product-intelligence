import unittest

from skill_radar import (
    GitHubRateLimitError,
    build_github_search_urls,
    build_skill_report,
    fetch_skill_repositories,
    format_github_error_message,
    format_skill_markdown_report,
    normalize_repository,
)


class SkillRadarTest(unittest.TestCase):
    def test_build_github_search_urls_uses_recent_window_for_rising(self):
        urls = build_github_search_urls(
            target="claude_code",
            trend="rising",
            days=14,
            today="2026-06-14",
        )

        joined = "\n".join(urls)
        self.assertIn("created%3A%3E%3D2026-05-31", joined)
        self.assertIn("claude", joined.lower())
        self.assertIn("sort=stars", joined)

    def test_build_github_search_urls_respects_query_budget(self):
        urls = build_github_search_urls(
            target="both",
            trend="rising",
            days=30,
            today="2026-06-14",
            max_queries=4,
        )

        joined = "\n".join(urls).lower()
        self.assertLessEqual(len(urls), 4)
        self.assertIn("codex", joined)
        self.assertIn("claude", joined)

    def test_fetch_skill_repositories_passes_github_token_to_opener(self):
        calls = []

        def opener(url, github_token=None):
            calls.append((url, github_token))
            return {
                "items": [
                    {
                        "full_name": "team/token-test",
                        "html_url": "https://github.com/team/token-test",
                        "description": "Codex skill",
                        "stargazers_count": 5,
                        "forks_count": 1,
                        "language": "Python",
                        "updated_at": "2026-06-10T00:00:00Z",
                        "topics": ["codex"],
                    }
                ]
            }

        repos = fetch_skill_repositories(
            target="codex",
            trend="hot",
            limit=1,
            github_token="ghp_test",
            query_budget=1,
            opener=opener,
        )

        self.assertEqual(repos[0]["full_name"], "team/token-test")
        self.assertEqual(calls[0][1], "ghp_test")

    def test_format_github_error_message_explains_rate_limit(self):
        message = format_github_error_message(
            GitHubRateLimitError("rate limit exceeded")
        )

        self.assertIn("GitHub 公共搜索额度", message)
        self.assertIn("GitHub Token", message)

    def test_normalize_repository_keeps_useful_fields(self):
        repo = normalize_repository(
            {
                "full_name": "owner/repo",
                "html_url": "https://github.com/owner/repo",
                "description": "Claude Code commands for review automation",
                "stargazers_count": 1234,
                "forks_count": 56,
                "language": "Python",
                "updated_at": "2026-06-12T00:00:00Z",
                "topics": ["claude-code", "agents"],
            }
        )

        self.assertEqual(repo["full_name"], "owner/repo")
        self.assertEqual(repo["stars"], 1234)
        self.assertIn("代码审查", repo["use_cases"])
        self.assertIn("Claude Code", repo["fit"])

    def test_build_skill_report_ranks_by_stars_and_adds_usage(self):
        repos = [
            normalize_repository(
                {
                    "full_name": "team/small",
                    "html_url": "https://github.com/team/small",
                    "description": "Codex skill collection",
                    "stargazers_count": 10,
                    "forks_count": 1,
                    "language": "Markdown",
                    "updated_at": "2026-06-01T00:00:00Z",
                    "topics": ["codex"],
                }
            ),
            normalize_repository(
                {
                    "full_name": "team/big",
                    "html_url": "https://github.com/team/big",
                    "description": "Claude Code command pack for testing and agents",
                    "stargazers_count": 200,
                    "forks_count": 20,
                    "language": "TypeScript",
                    "updated_at": "2026-06-10T00:00:00Z",
                    "topics": ["claude-code", "testing"],
                }
            ),
        ]

        report = build_skill_report(
            repositories=repos,
            target="both",
            trend="hot",
            days=30,
            generated_at="2026-06-14",
        )

        self.assertEqual(report["repositories"][0]["full_name"], "team/big")
        self.assertIn("使用方法", report["sections"])
        self.assertIn("GitHub", report["methodology"])

    def test_format_skill_markdown_report_contains_scenarios(self):
        report = build_skill_report(
            repositories=[
                normalize_repository(
                    {
                        "full_name": "team/big",
                        "html_url": "https://github.com/team/big",
                        "description": "Claude Code command pack for testing",
                        "stargazers_count": 200,
                        "forks_count": 20,
                        "language": "TypeScript",
                        "updated_at": "2026-06-10T00:00:00Z",
                        "topics": ["claude-code", "testing"],
                    }
                )
            ],
            target="claude_code",
            trend="rising",
            days=30,
            generated_at="2026-06-14",
        )

        markdown = format_skill_markdown_report(report)

        self.assertIn("# Codex / Claude Code Skill 雷达", markdown)
        self.assertIn("team/big", markdown)
        self.assertIn("适用场景", markdown)
        self.assertIn("使用方法", markdown)


if __name__ == "__main__":
    unittest.main()
