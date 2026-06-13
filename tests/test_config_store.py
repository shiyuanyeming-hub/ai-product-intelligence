import tempfile
import unittest
from pathlib import Path

from config_store import write_env_settings


class ConfigStoreTest(unittest.TestCase):
    def test_write_env_settings_creates_env_file(self):
        with tempfile.TemporaryDirectory() as directory:
            env_path = Path(directory) / ".env"

            write_env_settings(
                env_path,
                {
                    "API_PROVIDER": "openai",
                    "API_KEY": "sk-test",
                    "API_MODEL": "gpt-4.1",
                    "API_BASE_URL": "https://api.openai.com/v1",
                    "GITHUB_TOKEN": "ghp-test",
                },
            )

            self.assertEqual(
                env_path.read_text(encoding="utf-8"),
                "\n".join(
                    [
                        "API_PROVIDER=openai",
                        "API_KEY=sk-test",
                        "API_MODEL=gpt-4.1",
                        "API_BASE_URL=https://api.openai.com/v1",
                        "GITHUB_TOKEN=ghp-test",
                        "",
                    ]
                ),
            )

    def test_write_env_settings_updates_known_keys_and_preserves_comments(self):
        with tempfile.TemporaryDirectory() as directory:
            env_path = Path(directory) / ".env"
            env_path.write_text(
                "# local settings\nAPI_KEY=old\nOTHER_FLAG=1\n",
                encoding="utf-8",
            )

            write_env_settings(
                env_path,
                {
                    "API_PROVIDER": "deepseek",
                    "API_KEY": "sk-new",
                    "API_MODEL": "deepseek-chat",
                    "API_BASE_URL": "https://api.deepseek.com/v1",
                },
            )

            content = env_path.read_text(encoding="utf-8")

            self.assertIn("# local settings", content)
            self.assertIn("OTHER_FLAG=1", content)
            self.assertIn("API_KEY=sk-new", content)
            self.assertIn("API_PROVIDER=deepseek", content)
            self.assertNotIn("API_KEY=old", content)


if __name__ == "__main__":
    unittest.main()
