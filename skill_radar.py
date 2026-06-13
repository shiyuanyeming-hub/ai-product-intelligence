"""GitHub skill radar helpers for Codex and Claude Code workflows."""

from __future__ import annotations

import json
from datetime import date, datetime, timedelta
from typing import Any
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


TARGET_OPTIONS = {
    "both": "Codex + Claude Code",
    "codex": "Codex",
    "claude_code": "Claude Code",
}

TREND_OPTIONS = {
    "hot": "最火",
    "rising": "Star 飙升",
}

GITHUB_API_URL = "https://api.github.com/search/repositories"
DEFAULT_QUERY_BUDGET = 4


class GitHubRateLimitError(RuntimeError):
    """Raised when GitHub Search API rate limits the request."""


class GitHubSearchError(RuntimeError):
    """Raised for non-rate-limit GitHub Search API failures."""


def build_github_search_urls(
    *,
    target: str,
    trend: str,
    days: int,
    today: str | date | None = None,
    per_page: int = 10,
    max_queries: int = DEFAULT_QUERY_BUDGET,
) -> list[str]:
    """Build GitHub Search API URLs for skill-like Codex/Claude Code repos."""
    today_date = _coerce_date(today)
    since = today_date - timedelta(days=days)
    target = target if target in TARGET_OPTIONS else "both"
    trend = trend if trend in TREND_OPTIONS else "hot"
    query_budget = max(1, int(max_queries or DEFAULT_QUERY_BUDGET))
    queries = _target_queries(target)
    urls: list[str] = []

    for query in queries:
        if len(urls) >= query_budget:
            break
        query_parts = [query]
        if trend == "rising":
            query_parts.append(f"created:>={since.isoformat()}")
        params = {
            "q": " ".join(query_parts),
            "sort": "stars",
            "order": "desc",
            "per_page": str(per_page),
        }
        urls.append(f"{GITHUB_API_URL}?{urlencode(params)}")

    if trend == "rising":
        for query in queries[:2]:
            if len(urls) >= query_budget:
                break
            params = {
                "q": f"{query} pushed:>={since.isoformat()}",
                "sort": "stars",
                "order": "desc",
                "per_page": str(per_page),
            }
            urls.append(f"{GITHUB_API_URL}?{urlencode(params)}")

    return urls


def fetch_skill_repositories(
    *,
    target: str = "both",
    trend: str = "rising",
    days: int = 30,
    limit: int = 8,
    github_token: str = "",
    query_budget: int = DEFAULT_QUERY_BUDGET,
    opener: Any | None = None,
) -> list[dict[str, Any]]:
    """Fetch and deduplicate candidate skill repositories from GitHub."""
    opener = opener or _default_json_opener
    repositories: dict[str, dict[str, Any]] = {}
    urls = build_github_search_urls(
        target=target,
        trend=trend,
        days=days,
        per_page=limit,
        max_queries=query_budget,
    )

    for url in urls:
        try:
            payload = opener(url, github_token=(github_token or "").strip())
        except TypeError:
            payload = opener(url)
        except HTTPError as exc:
            if exc.code == 403:
                raise GitHubRateLimitError("rate limit exceeded") from exc
            raise GitHubSearchError(f"GitHub Search HTTP {exc.code}") from exc
        except json.JSONDecodeError as exc:
            raise GitHubSearchError("GitHub API 返回了非 JSON 响应，可能是频率限制或服务异常。") from exc
        if not isinstance(payload, dict):
            continue
        for item in payload.get("items", []) or []:
            if not isinstance(item, dict):
                continue
            repo = normalize_repository(item)
            if repo["full_name"] not in repositories:
                repositories[repo["full_name"]] = repo

    ranked = sorted(
        repositories.values(),
        key=lambda repo: (repo["stars"], repo["forks"], repo["updated_at"]),
        reverse=True,
    )
    return ranked[:limit]


def normalize_repository(raw_repo: dict[str, Any]) -> dict[str, Any]:
    """Normalize a GitHub repository object into report-ready fields."""
    full_name = _clean_text(raw_repo.get("full_name")) or "unknown/repo"
    description = _clean_text(raw_repo.get("description"))
    topics = raw_repo.get("topics") or []
    if not isinstance(topics, list):
        topics = []

    return {
        "full_name": full_name,
        "html_url": _clean_text(raw_repo.get("html_url")),
        "description": description or "暂无描述",
        "stars": int(raw_repo.get("stargazers_count") or 0),
        "forks": int(raw_repo.get("forks_count") or 0),
        "language": _clean_text(raw_repo.get("language")) or "Unknown",
        "updated_at": _clean_text(raw_repo.get("updated_at")),
        "topics": [str(topic) for topic in topics],
        "fit": _infer_fit(full_name, description, topics),
        "category": _infer_category(description, topics),
        "use_cases": _infer_use_cases(description, topics),
        "usage": _infer_usage(full_name, description, topics),
        "risk_notes": _infer_risk_notes(description, topics),
    }


def build_skill_report(
    *,
    repositories: list[dict[str, Any]],
    target: str,
    trend: str,
    days: int,
    generated_at: str | None = None,
) -> dict[str, Any]:
    """Build a latest skill radar report from normalized repositories."""
    target = target if target in TARGET_OPTIONS else "both"
    trend = trend if trend in TREND_OPTIONS else "rising"
    generated_at = generated_at or date.today().isoformat()
    repositories = sorted(
        repositories,
        key=lambda repo: (int(repo.get("stars") or 0), int(repo.get("forks") or 0)),
        reverse=True,
    )

    return {
        "title": "Codex / Claude Code Skill 雷达",
        "generated_at": generated_at,
        "target": TARGET_OPTIONS[target],
        "trend": TREND_OPTIONS[trend],
        "period": f"过去 {days} 天" if trend == "rising" else "全量热门",
        "repositories": repositories,
        "sections": ["趋势摘要", "适用场景", "使用方法", "注意事项"],
        "summary": _build_report_summary(repositories, target, trend),
        "methodology": _methodology(trend, days),
    }


def format_skill_markdown_report(report: dict[str, Any]) -> str:
    """Format a skill radar report as copy-ready Markdown."""
    lines = [
        "# Codex / Claude Code Skill 雷达",
        "",
        f"生成日期：{report.get('generated_at', '')}",
        f"范围：{report.get('target', '')}",
        f"榜单：{report.get('trend', '')} · {report.get('period', '')}",
        "",
        "## 趋势摘要",
        "",
    ]
    for item in report.get("summary", []):
        lines.append(f"- {item}")

    lines.extend(["", "## 候选项目", ""])
    for index, repo in enumerate(report.get("repositories", []), start=1):
        topics = ", ".join(repo.get("topics", [])[:6]) or "无"
        lines.extend(
            [
                f"### {index}. [{repo.get('full_name')}]({repo.get('html_url')})",
                "",
                f"- Stars：{repo.get('stars')} · Forks：{repo.get('forks')} · Language：{repo.get('language')}",
                f"- 最近更新：{repo.get('updated_at')}",
                f"- 描述：{repo.get('description')}",
                f"- 适配对象：{repo.get('fit')}",
                f"- 适用场景：{repo.get('use_cases')}",
                f"- 使用方法：{repo.get('usage')}",
                f"- Topics：{topics}",
                "",
            ]
        )

    lines.extend(
        [
            "## 注意事项",
            "",
            f"- {report.get('methodology', '')}",
            "- Star 数和搜索结果只能代表公开 GitHub 信号，实际可用性仍需阅读 README、检查最近提交和试运行。",
            "- 引入任何 skill/command 前，建议先审查脚本内容和权限边界。",
            "",
        ]
    )
    return "\n".join(lines).strip() + "\n"


def format_github_error_message(error: Exception) -> str:
    """Return a reader-friendly GitHub error for the Streamlit UI."""
    raw = str(error)
    lowered = raw.lower()
    if isinstance(error, GitHubRateLimitError) or "rate limit" in lowered or "403" in lowered:
        return (
            "GitHub 公共搜索额度暂时用完了。可以稍等一会儿再试，"
            "或在 Skill 雷达的高级设置里填写 GitHub Token 后重新生成。"
        )
    return f"GitHub 检索失败：{raw}"


def _target_queries(target: str) -> list[str]:
    codex_queries = [
        'codex skill',
        'codex skills agents',
        'AGENTS.md codex',
        'codex commands workflow',
    ]
    claude_queries = [
        'claude code commands',
        'claude-code skill',
        '.claude commands',
        'claude skills workflow',
    ]
    if target == "codex":
        return codex_queries
    if target == "claude_code":
        return claude_queries
    return [
        codex_queries[0],
        claude_queries[0],
        codex_queries[1],
        claude_queries[1],
        codex_queries[2],
        claude_queries[2],
        codex_queries[3],
        claude_queries[3],
    ]


def _infer_category(description: str, topics: list[str]) -> str:
    """Infer the content type category of a repo."""
    text = _combined_text(description, "", topics)
    if any(word in text for word in ("mcp", "server", "mcp-server", "modelcontextprotocol")):
        return "MCP Server"
    if any(word in text for word in ("command", "commands", ".claude", "slash")):
        return "Commands"
    if any(word in text for word in ("skill", "skills", "tool", "plugin")):
        return "Skills"
    if any(word in text for word in ("agent", "workflow", "pipeline", "orchestrat")):
        return "Agent Workflow"
    if any(word in text for word in ("template", "starter", "boilerplate", "scaffold")):
        return "Tool Template"
    if any(word in text for word in ("prompt", "提示词")):
        return "Prompt Library"
    return "Other"


def _infer_risk_notes(description: str, topics: list[str]) -> str:
    """Infer potential risk notes from repo metadata."""
    text = _combined_text(description, "", topics)
    risks = []
    if any(word in text for word in ("shell", "exec", "bash", "command", "run", "script")):
        risks.append("可能执行 Shell 命令")
    if any(word in text for word in ("network", "http", "api", "fetch", "request", "url")):
        risks.append("可能发起网络请求")
    if any(word in text for word in ("file", "write", "save", "output", "disk")):
        risks.append("可能读写本地文件")
    if any(word in text for word in ("token", "key", "secret", "auth", "password")):
        risks.append("可能涉及凭证或敏感信息")
    if not risks:
        return "未检测到明显风险信号，但仍建议审查源码后使用。"
    return "；".join(risks) + "，请审查源码确认权限边界。"


def _infer_fit(full_name: str, description: str, topics: list[str]) -> str:
    text = _combined_text(full_name, description, topics)
    fits = []
    if "codex" in text or "agents.md" in text:
        fits.append("Codex")
    if "claude" in text or ".claude" in text:
        fits.append("Claude Code")
    if not fits:
        fits.append("通用 Agent 工作流")
    return " / ".join(fits)


def _infer_use_cases(description: str, topics: list[str]) -> str:
    text = _combined_text(description, "", topics)
    cases = []
    if any(word in text for word in ("review", "lint", "quality", "pr")):
        cases.append("代码审查")
    if any(word in text for word in ("test", "testing", "pytest", "jest")):
        cases.append("测试生成与回归")
    if any(word in text for word in ("agent", "workflow", "automation", "pipeline")):
        cases.append("Agent 工作流自动化")
    if any(word in text for word in ("command", "commands", ".claude", "slash")):
        cases.append("命令集/提示词复用")
    if any(word in text for word in ("docs", "documentation", "readme", "changelog")):
        cases.append("文档生成与维护")
    if any(word in text for word in ("ci", "cd", "deploy", "docker", "build", "release")):
        cases.append("CI/CD 集成")
    if any(word in text for word in ("mcp", "server", "tool", "api")):
        cases.append("工具/MCP 集成")
    if any(word in text for word in ("security", "vuln", "audit", "dependency")):
        cases.append("安全审计")
    if not cases:
        cases.append("提升 Codex/Claude Code 的任务执行模板化能力")
    return "、".join(dict.fromkeys(cases))


def _infer_usage(full_name: str, description: str, topics: list[str]) -> str:
    text = _combined_text(full_name, description, topics)
    if ".claude" in text or "command" in text:
        return "阅读 README 后，将命令或提示词文件放入项目的 .claude/commands 或对应配置目录，再按团队规范裁剪。"
    if "agents.md" in text or "codex" in text:
        return "阅读 README 后，把适合的 skill/AGENTS.md 片段复制到当前项目，先在低风险任务上试运行。"
    return "先阅读 README 和示例，确认权限边界后，把可复用模板引入当前项目工作流。"


def _build_report_summary(
    repositories: list[dict[str, Any]],
    target: str,
    trend: str,
) -> list[str]:
    if not repositories:
        return ["未找到足够候选项目，可以扩大时间窗口或切换搜索目标。"]

    top_repo = repositories[0]
    summary = [
        f"当前最值得先看的项目是 {top_repo['full_name']}，公开星标 {top_repo['stars']}，适配 {top_repo['fit']}。",
        "高价值项目通常围绕命令集、审查流程、测试自动化和 Agent 工作流沉淀，而不是单个提示词片段。",
    ]
    if trend == "rising":
        summary.append("Star 飙升榜使用近期创建/更新且星标靠前的公开仓库作为增长代理信号。")
    else:
        summary.append("最火榜更适合找成熟模板和社区验证过的 workflow。")
    return summary


def _methodology(trend: str, days: int) -> str:
    if trend == "rising":
        return (
            "GitHub Search API 不直接提供历史 star 增量；本报告用近期创建或更新、"
            f"并按 stars 排序的仓库作为过去 {days} 天的增长代理信号。"
        )
    return "本报告使用 GitHub Search API 按 stars 排序，代表公开社区热度。"


def _default_json_opener(url: str, github_token: str = "") -> dict[str, Any]:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "ai-product-intelligence-station",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if github_token:
        headers["Authorization"] = f"Bearer {github_token}"

    request = Request(
        url,
        headers=headers,
    )
    with urlopen(request, timeout=20) as response:
        return json.loads(response.read().decode("utf-8"))


def _coerce_date(value: str | date | None) -> date:
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        return datetime.strptime(value, "%Y-%m-%d").date()
    return date.today()


def _combined_text(*parts: Any) -> str:
    flattened = []
    for part in parts:
        if isinstance(part, list):
            flattened.extend(str(item) for item in part)
        else:
            flattened.append(str(part))
    return " ".join(flattened).lower()


def _clean_text(value: Any) -> str:
    if value is None:
        return ""
    return str(value).strip()
