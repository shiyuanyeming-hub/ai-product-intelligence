"""Core intelligence generation and formatting helpers."""

from __future__ import annotations

import json
import re
from datetime import date
from typing import Any


DEFAULT_COMPANIES = [
    "OpenAI",
    "Anthropic",
    "Google DeepMind",
    "Figma",
    "Notion AI",
    "Perplexity",
]

DEFAULT_MODEL = "gpt-4.1"
DEFAULT_BASE_URL = "https://api.openai.com/v1"
SEARCH_CONTEXT_SIZES = ("low", "medium", "high")


def build_prompt(
    companies: list[str],
    *,
    days: int = 7,
    max_updates_per_company: int = 3,
    today: date | None = None,
) -> str:
    """Build the product intelligence prompt sent to the model."""
    current_date = today or date.today()
    company_lines = "\n".join(f"- {company}" for company in companies)

    return f"""
你是一个面向 AI 产品经理的产品情报分析师。请使用 web search 搜索以下公司在过去 {days} 天内的产品更新、官方博客、发布说明、重要产品动态或可信媒体报道。

今天日期：{current_date.isoformat()}
追踪公司：
{company_lines}

要求：
1. 每家公司最多输出 {max_updates_per_company} 条高价值动态。
2. 优先使用官方博客、发布说明、产品文档、公司新闻稿；其次使用可信媒体报道。
3. 只收录过去 {days} 天内发生或发布的动态；不确定日期的内容不要强行收录。
4. 每条动态必须区分事实和推测。
5. 如果某家公司没有可靠动态，返回空 updates 数组。
6. 不要编造来源链接；找不到可核验来源时 source_url 留空并把 confidence 设为 low。
7. 全部内容使用简体中文。

请严格只输出 JSON，不要 Markdown，不要解释。JSON 结构如下：
{{
  "generated_at": "{current_date.isoformat()}",
  "period": "过去 {days} 天",
  "executive_summary": [
    "一句话总结本周 AI 产品竞争格局",
    "另一条关键趋势"
  ],
  "companies": [
    {{
      "name": "公司名",
      "updates": [
        {{
          "title": "动态标题",
          "date": "YYYY-MM-DD 或 unknown",
          "source_title": "来源标题",
          "source_url": "https://...",
          "what_happened": "发生了什么：一句话事实描述",
          "why_now": "为什么现在做：战略意图推测",
          "competitive_signal": "对竞品意味着什么：竞争信号解读",
          "confidence": "high | medium | low"
        }}
      ]
    }}
  ]
}}
""".strip()


def generate_intelligence(
    *,
    api_key: str,
    companies: list[str],
    model: str = DEFAULT_MODEL,
    base_url: str = DEFAULT_BASE_URL,
    days: int = 7,
    search_context_size: str = "medium",
) -> dict[str, Any]:
    """Generate a normalized intelligence report with the OpenAI Responses API."""
    if not api_key:
        raise ValueError("Missing OpenAI API key.")
    if not companies:
        raise ValueError("Select at least one company.")
    if search_context_size not in SEARCH_CONTEXT_SIZES:
        raise ValueError("search_context_size must be low, medium, or high.")

    try:
        from openai import OpenAI
    except ImportError as exc:
        raise RuntimeError("请先安装依赖：pip install -r requirements.txt") from exc

    client = OpenAI(api_key=api_key, base_url=_normalize_base_url(base_url))
    prompt = build_prompt(companies, days=days)

    try:
        response = _create_response(
            client=client,
            model=model,
            prompt=prompt,
            search_context_size=search_context_size,
            tool_type="web_search",
        )
    except Exception as exc:
        if "web_search" not in str(exc):
            raise
        response = _create_response(
            client=client,
            model=model,
            prompt=prompt,
            search_context_size=search_context_size,
            tool_type="web_search_preview",
        )

    output_text = _extract_output_text(response)
    payload = parse_intelligence_json(output_text)
    return normalize_report(payload, selected_companies=companies)


def test_api_connection(
    *,
    api_key: str,
    model: str = DEFAULT_MODEL,
    base_url: str = DEFAULT_BASE_URL,
    client: Any | None = None,
    client_factory: Any | None = None,
) -> dict[str, Any]:
    """Run a tiny API request to verify the key and model without web search."""
    api_key = (api_key or "").strip()
    if not api_key:
        return {
            "ok": False,
            "model": model,
            "message": "请先输入 OpenAI API Key。",
        }

    if client is None:
        try:
            from openai import OpenAI
        except ImportError as exc:
            return {
                "ok": False,
                "model": model,
                "message": "请先安装依赖：pip install -r requirements.txt",
                "error": str(exc),
            }
        client_factory = client_factory or OpenAI
        client = client_factory(api_key=api_key, base_url=_normalize_base_url(base_url))

    try:
        response = client.responses.create(
            model=model,
            input="Reply with only the word pong.",
            max_output_tokens=16,
        )
        output_text = _extract_output_text(response).strip()
    except Exception as exc:
        friendly_message = _friendly_api_error_message(exc)
        return {
            "ok": False,
            "model": model,
            "message": friendly_message,
            "error": str(exc),
        }

    if not output_text:
        return {
            "ok": False,
            "model": model,
            "message": "API 有响应，但没有返回文本，请检查模型是否支持 Responses API。",
        }

    return {
        "ok": True,
        "model": model,
        "base_url": _normalize_base_url(base_url),
        "message": f"API 连接成功，模型 {model} 可用。",
        "output_text": output_text,
    }


def _normalize_base_url(base_url: str) -> str:
    cleaned = (base_url or DEFAULT_BASE_URL).strip().rstrip("/")
    return cleaned or DEFAULT_BASE_URL


def describe_api_key(api_key: str) -> dict[str, Any]:
    """Return safe API key metadata for UI diagnostics."""
    cleaned = (api_key or "").strip()
    return {
        "has_key": bool(cleaned),
        "length": len(cleaned),
        "starts_with_sk": cleaned.startswith("sk-"),
        "starts_with_sk_proj": cleaned.startswith("sk-proj-"),
        "has_whitespace": any(character.isspace() for character in cleaned),
        "last4": cleaned[-4:] if cleaned else "",
    }


def format_api_error_message(error: Any) -> str:
    raw_error = str(error)
    friendly_prefixes = (
        "API Key 无效",
        "模型不可用",
        "请求过于频繁",
        "账号额度不足",
        "请先输入",
        "请先安装",
    )
    if raw_error.startswith(friendly_prefixes):
        return raw_error

    lowered = raw_error.lower()

    if "invalidapikey" in lowered or "invalid api-key" in lowered or "401" in lowered:
        return "API Key 无效：请检查是否复制完整、是否使用 OpenAI Platform 的 API Key；如果刚改过 .env，请重启应用后再试。"

    if "model_not_found" in lowered or "does not exist" in lowered:
        return "模型不可用：请检查模型名称是否正确，或换成你账号有权限使用的模型。"

    if "rate_limit" in lowered or "429" in lowered:
        return "请求过于频繁或额度不足：请稍后重试，或检查账号额度与限速。"

    if "insufficient_quota" in lowered or "quota" in lowered:
        return "账号额度不足：请检查 OpenAI 账户余额、账单状态或项目额度。"

    return f"API 连接失败：{raw_error}"


def _friendly_api_error_message(exc: Exception) -> str:
    return format_api_error_message(exc)


def _create_response(
    *,
    client: Any,
    model: str,
    prompt: str,
    search_context_size: str,
    tool_type: str,
) -> Any:
    return client.responses.create(
        model=model,
        tools=[{"type": tool_type, "search_context_size": search_context_size}],
        tool_choice="required",
        max_output_tokens=7000,
        input=[
            {
                "role": "system",
                "content": "你是严谨的 AI 产品情报分析师，只输出可解析 JSON。",
            },
            {"role": "user", "content": prompt},
        ],
    )


def _extract_output_text(response: Any) -> str:
    output_text = getattr(response, "output_text", None)
    if output_text:
        return str(output_text)

    fragments: list[str] = []
    for item in getattr(response, "output", []) or []:
        for content in getattr(item, "content", []) or []:
            text = getattr(content, "text", None)
            if text:
                fragments.append(str(text))
    return "\n".join(fragments)


def parse_intelligence_json(raw_text: str) -> dict[str, Any]:
    """Parse model JSON, tolerating fenced JSON blocks or surrounding text."""
    cleaned = _extract_json_block(raw_text)
    try:
        payload = json.loads(cleaned)
    except json.JSONDecodeError as exc:
        raise ValueError("模型返回内容不是有效 JSON，请重试或降低公司数量。") from exc
    if not isinstance(payload, dict):
        raise ValueError("模型返回 JSON 顶层必须是对象。")
    return payload


def _extract_json_block(raw_text: str) -> str:
    text = (raw_text or "").strip()
    fenced = re.search(r"```(?:json)?\s*(.*?)```", text, flags=re.DOTALL | re.IGNORECASE)
    if fenced:
        text = fenced.group(1).strip()

    start = text.find("{")
    end = text.rfind("}")
    if start >= 0 and end > start:
        return text[start : end + 1]
    return text


def normalize_report(
    payload: dict[str, Any],
    *,
    selected_companies: list[str] | None = None,
) -> dict[str, Any]:
    """Normalize optional or malformed fields into a stable UI shape."""
    selected_companies = selected_companies or []
    payload_companies = payload.get("companies")
    by_name: dict[str, dict[str, Any]] = {}

    if isinstance(payload_companies, list):
        for company_payload in payload_companies:
            if not isinstance(company_payload, dict):
                continue
            name = _clean_text(company_payload.get("name"))
            if not name:
                continue
            by_name[name] = {
                "name": name,
                "updates": [
                    _normalize_update(update)
                    for update in company_payload.get("updates", [])
                    if isinstance(update, dict)
                ],
            }

    ordered_names = selected_companies or list(by_name)
    companies = []
    for name in ordered_names:
        companies.append(by_name.get(name, {"name": name, "updates": []}))

    summary = payload.get("executive_summary", [])
    if not isinstance(summary, list):
        summary = []

    return {
        "generated_at": _clean_text(payload.get("generated_at")) or date.today().isoformat(),
        "period": _clean_text(payload.get("period")) or "过去 7 天",
        "executive_summary": [_clean_text(item) for item in summary if _clean_text(item)],
        "companies": companies,
    }


def _normalize_update(update: dict[str, Any]) -> dict[str, str]:
    confidence = _clean_text(update.get("confidence")).lower()
    if confidence not in {"high", "medium", "low"}:
        confidence = "medium"

    return {
        "title": _clean_text(update.get("title")) or "未命名动态",
        "date": _clean_text(update.get("date")) or "unknown",
        "source_title": _clean_text(update.get("source_title")),
        "source_url": _clean_text(update.get("source_url")),
        "what_happened": _clean_text(update.get("what_happened")),
        "why_now": _clean_text(update.get("why_now")),
        "competitive_signal": _clean_text(update.get("competitive_signal")),
        "confidence": confidence,
    }


def _clean_text(value: Any) -> str:
    if value is None:
        return ""
    return str(value).strip()


def format_markdown_briefing(report: dict[str, Any]) -> str:
    """Format the normalized report as copy-ready Markdown."""
    lines = [
        "# 本周 AI 产品情报简报",
        "",
        f"生成日期：{report.get('generated_at', '')}",
        f"追踪窗口：{report.get('period', '过去 7 天')}",
        "",
    ]

    summary = report.get("executive_summary", [])
    if summary:
        lines.extend(["## 总览", ""])
        lines.extend(f"- {item}" for item in summary)
        lines.append("")

    for company in report.get("companies", []):
        lines.extend([f"## {company.get('name', 'Unknown')}", ""])
        updates = company.get("updates", [])
        if not updates:
            lines.extend(["暂无高置信动态。", ""])
            continue

        for update in updates:
            source_title = update.get("source_title") or "来源"
            source_url = update.get("source_url")
            source = f"[{source_title}]({source_url})" if source_url else source_title

            lines.extend(
                [
                    f"### {update.get('title', '未命名动态')}",
                    "",
                    f"- 日期：{update.get('date', 'unknown')}",
                    f"- 来源：{source}",
                    f"- 置信度：{update.get('confidence', 'medium')}",
                    f"- 发生了什么：{update.get('what_happened', '')}",
                    f"- 为什么现在做：{update.get('why_now', '')}",
                    f"- 对竞品意味着什么：{update.get('competitive_signal', '')}",
                    "",
                ]
            )

    return "\n".join(lines).strip() + "\n"
