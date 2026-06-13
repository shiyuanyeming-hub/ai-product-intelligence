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
DEFAULT_PROVIDER = "openai"
CUSTOM_MODEL_OPTION = "自定义模型"
PROVIDER_OPTIONS = {
    "openai": {
        "label": "OpenAI 官方",
        "base_url": DEFAULT_BASE_URL,
        "default_model": DEFAULT_MODEL,
        "models": ["gpt-4.1", "gpt-4o", "gpt-4o-mini", "o4-mini", CUSTOM_MODEL_OPTION],
        "supports_web_search": True,
        "note": "支持 Responses API 和内置 web search，适合产品情报主功能。",
    },
    "deepseek": {
        "label": "DeepSeek",
        "base_url": "https://api.deepseek.com/v1",
        "default_model": "deepseek-chat",
        "models": ["deepseek-chat", "deepseek-reasoner", CUSTOM_MODEL_OPTION],
        "supports_web_search": False,
        "note": "OpenAI-compatible 接口；是否联网取决于服务商能力。",
    },
    "qwen": {
        "label": "通义千问 Qwen",
        "base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1",
        "default_model": "qwen-plus",
        "models": ["qwen-plus", "qwen-max", "qwen-turbo", CUSTOM_MODEL_OPTION],
        "supports_web_search": False,
        "note": "使用 DashScope 兼容模式，适合国内可访问环境。",
    },
    "kimi": {
        "label": "Moonshot Kimi",
        "base_url": "https://api.moonshot.cn/v1",
        "default_model": "moonshot-v1-32k",
        "models": ["moonshot-v1-8k", "moonshot-v1-32k", "moonshot-v1-128k", CUSTOM_MODEL_OPTION],
        "supports_web_search": False,
        "note": "OpenAI-compatible 接口，长上下文场景可按账号权限选择模型。",
    },
    "zhipu": {
        "label": "智谱 GLM",
        "base_url": "https://open.bigmodel.cn/api/paas/v4",
        "default_model": "glm-4-flash",
        "models": ["glm-4-flash", "glm-4-plus", CUSTOM_MODEL_OPTION],
        "supports_web_search": False,
        "note": "OpenAI-compatible 接口，适合 GLM 系模型用户。",
    },
    "openrouter": {
        "label": "OpenRouter 多模型",
        "base_url": "https://openrouter.ai/api/v1",
        "default_model": "openai/gpt-4o-mini",
        "models": [
            "openai/gpt-4o-mini",
            "anthropic/claude-sonnet-4-6",
            "google/gemini-2.0-flash-001",
            "deepseek/deepseek-chat",
            CUSTOM_MODEL_OPTION,
        ],
        "supports_web_search": False,
        "note": "通过 OpenRouter 选择多家模型，适合同时测试 Claude/Gemini/开源模型。",
    },
    "openrouter_claude": {
        "label": "Claude（OpenRouter）",
        "base_url": "https://openrouter.ai/api/v1",
        "default_model": "anthropic/claude-sonnet-4-6",
        "models": [
            "anthropic/claude-sonnet-4-6",
            "anthropic/claude-opus-4-8",
            "anthropic/claude-haiku-4-5",
            "anthropic/claude-3.7-sonnet",
            CUSTOM_MODEL_OPTION,
        ],
        "supports_web_search": False,
        "note": "Claude 走 OpenAI-compatible 聚合接口；模型名以你的 OpenRouter 账号可用列表为准。",
    },
    "openrouter_gemini": {
        "label": "Gemini（OpenRouter）",
        "base_url": "https://openrouter.ai/api/v1",
        "default_model": "google/gemini-2.0-flash-001",
        "models": [
            "google/gemini-2.0-flash-001",
            "google/gemini-pro-1.5",
            CUSTOM_MODEL_OPTION,
        ],
        "supports_web_search": False,
        "note": "Gemini 走 OpenAI-compatible 聚合接口；可用模型以平台实际权限为准。",
    },
    "compatible": {
        "label": "自定义兼容 API",
        "base_url": DEFAULT_BASE_URL,
        "default_model": DEFAULT_MODEL,
        "models": [DEFAULT_MODEL, CUSTOM_MODEL_OPTION],
        "supports_web_search": False,
        "note": "填入任意 OpenAI-compatible 服务商提供的 /v1 地址和模型名。",
    },
}
SEARCH_CONTEXT_SIZES = ("low", "medium", "high")


def build_prompt(
    companies: list[str],
    *,
    days: int = 7,
    max_updates_per_company: int = 3,
    supports_web_search: bool = True,
    today: date | None = None,
) -> str:
    """Build the product intelligence prompt sent to the model."""
    current_date = today or date.today()
    company_lines = "\n".join(f"- {company}" for company in companies)
    search_instruction = (
        f"请使用 web search 搜索以下公司在过去 {days} 天内的产品更新、官方博客、发布说明、重要产品动态或可信媒体报道。"
        if supports_web_search
        else f"当前 API 未提供内置 web search。请只基于模型可可靠访问的信息生成分析；如果无法确认过去 {days} 天内的动态，请返回空 updates 数组，不要编造。"
    )

    return f"""
你是一个面向 AI 产品经理的产品情报分析师。{search_instruction}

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
8. 重要度必须由你根据影响力判断，不可随机或固定。请综合：用户可见影响、战略相关性、竞品压力、市场信号强度、来源可信度。importance_score 使用 1-5 分，importance 使用 high | medium | low。
9. strategic_theme 用 2-8 个汉字概括该动作瞄准的产品/市场方向，例如 Agent、搜索、设计工具、办公协作、企业市场、开发者生态。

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
          "importance": "high | medium | low",
          "importance_score": 1,
          "importance_reason": "为什么这个重要度成立",
          "strategic_theme": "产品/市场方向",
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
    provider: str = DEFAULT_PROVIDER,
    days: int = 7,
    search_context_size: str = "medium",
) -> dict[str, Any]:
    """Generate a normalized intelligence report with the selected API provider."""
    if not api_key:
        raise ValueError("Missing API key.")
    if not companies:
        raise ValueError("Select at least one company.")
    if search_context_size not in SEARCH_CONTEXT_SIZES:
        raise ValueError("search_context_size must be low, medium, or high.")

    try:
        from openai import OpenAI
    except ImportError as exc:
        raise RuntimeError("请先安装依赖：pip install -r requirements.txt") from exc

    provider = _normalize_provider(provider)
    client = OpenAI(api_key=api_key, base_url=_normalize_base_url(base_url))
    prompt = build_prompt(
        companies,
        days=days,
        supports_web_search=PROVIDER_OPTIONS[provider]["supports_web_search"],
    )

    if provider == "openai":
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
    else:
        response = _create_chat_completion(
            client=client,
            model=model,
            prompt=prompt,
        )

    output_text = _extract_output_text(response)
    payload = parse_intelligence_json(output_text)
    return normalize_report(payload, selected_companies=companies)


def test_api_connection(
    *,
    api_key: str,
    model: str = DEFAULT_MODEL,
    base_url: str = DEFAULT_BASE_URL,
    provider: str = DEFAULT_PROVIDER,
    client: Any | None = None,
    client_factory: Any | None = None,
) -> dict[str, Any]:
    """Run a tiny API request to verify the key and model without web search."""
    api_key = (api_key or "").strip()
    if not api_key:
        return {
            "ok": False,
            "model": model,
            "message": "请先输入 API Key。",
        }

    provider = _normalize_provider(provider)

    if client is None:
        if client_factory is None:
            try:
                from openai import OpenAI
            except ImportError as exc:
                return {
                    "ok": False,
                    "model": model,
                    "message": "请先安装依赖：pip install -r requirements.txt",
                    "error": str(exc),
                }
            client_factory = OpenAI
        client = client_factory(api_key=api_key, base_url=_normalize_base_url(base_url))

    try:
        if provider == "openai":
            response = client.responses.create(
                model=model,
                input="Reply with only the word pong.",
                max_output_tokens=16,
            )
        else:
            response = client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "user", "content": "Reply with only the word pong."}
                ],
                max_tokens=16,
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
        "provider": provider,
        "message": f"API 连接成功，模型 {model} 可用。",
        "output_text": output_text,
    }


def _normalize_provider(provider: str) -> str:
    return provider if provider in PROVIDER_OPTIONS else DEFAULT_PROVIDER


def get_provider_base_url(provider: str) -> str:
    """Return the default base URL for a configured provider."""
    provider = _normalize_provider(provider)
    return str(PROVIDER_OPTIONS[provider].get("base_url") or DEFAULT_BASE_URL)


def get_provider_default_model(provider: str) -> str:
    """Return the default model for a configured provider."""
    provider = _normalize_provider(provider)
    return str(PROVIDER_OPTIONS[provider].get("default_model") or DEFAULT_MODEL)


def get_provider_models(provider: str) -> list[str]:
    """Return selectable model presets for a configured provider."""
    provider = _normalize_provider(provider)
    models = PROVIDER_OPTIONS[provider].get("models") or [get_provider_default_model(provider)]
    return [str(model) for model in models]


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
        return "API Key 无效：请检查是否复制完整、是否选对 API 服务商和 Base URL、以及该 Key 是否有当前模型权限。"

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


def _create_chat_completion(
    *,
    client: Any,
    model: str,
    prompt: str,
) -> Any:
    return client.chat.completions.create(
        model=model,
        messages=[
            {
                "role": "system",
                "content": "你是严谨的 AI 产品情报分析师，只输出可解析 JSON。",
            },
            {"role": "user", "content": prompt},
        ],
        response_format={"type": "json_object"},
        max_tokens=7000,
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
    if fragments:
        return "\n".join(fragments)

    choices = getattr(response, "choices", []) or []
    if choices:
        message = getattr(choices[0], "message", None)
        content = getattr(message, "content", None)
        if content:
            return str(content)

    return ""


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

    importance = _clean_text(update.get("importance")).lower() or confidence
    if importance not in {"high", "medium", "low"}:
        importance = confidence

    importance_score = _clean_text(update.get("importance_score"))
    if not importance_score:
        importance_score = {"high": "5", "medium": "3", "low": "1"}.get(importance, "3")
    importance_score = _clamp_score(importance_score)

    return {
        "title": _clean_text(update.get("title")) or "未命名动态",
        "date": _clean_text(update.get("date")) or "unknown",
        "source_title": _clean_text(update.get("source_title")),
        "source_url": _clean_text(update.get("source_url")),
        "what_happened": _clean_text(update.get("what_happened")),
        "why_now": _clean_text(update.get("why_now")),
        "competitive_signal": _clean_text(update.get("competitive_signal")),
        "importance": importance,
        "importance_score": importance_score,
        "importance_reason": _clean_text(update.get("importance_reason")),
        "strategic_theme": _clean_text(update.get("strategic_theme")) or "未分类",
        "confidence": confidence,
    }


def _clamp_score(value: str) -> str:
    try:
        score = int(float(value))
    except (TypeError, ValueError):
        return "3"
    return str(min(5, max(1, score)))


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
                    f"- 重要度：{update.get('importance', 'medium')} ({update.get('importance_score', '3')}/5)",
                    f"- 置信度：{update.get('confidence', 'medium')}",
                    f"- 发生了什么：{update.get('what_happened', '')}",
                    f"- 为什么现在做：{update.get('why_now', '')}",
                    f"- 对竞品意味着什么：{update.get('competitive_signal', '')}",
                    "",
                ]
            )

    return "\n".join(lines).strip() + "\n"


def build_comparison_rows(report: dict[str, Any]) -> list[dict[str, str]]:
    """Build one comparison row per company using its highest-impact update."""
    rows: list[dict[str, str]] = []
    for company in report.get("companies", []):
        name = _clean_text(company.get("name")) or "Unknown"
        updates = company.get("updates", []) or []
        if not updates:
            rows.append(
                {
                    "company": name,
                    "title": "暂无高置信动态",
                    "importance": "low",
                    "importance_score": "0",
                    "strategic_theme": "无",
                    "why_now": "过去 7 天没有可核验动作。",
                    "competitive_signal": "暂无明显竞争信号。",
                }
            )
            continue

        top_update = max(
            updates,
            key=lambda update: int(_clamp_score(_clean_text(update.get("importance_score")) or "3")),
        )
        rows.append(
            {
                "company": name,
                "title": _clean_text(top_update.get("title")) or "未命名动态",
                "importance": _clean_text(top_update.get("importance")) or "medium",
                "importance_score": _clamp_score(_clean_text(top_update.get("importance_score")) or "3"),
                "strategic_theme": _clean_text(top_update.get("strategic_theme")) or "未分类",
                "why_now": _clean_text(top_update.get("why_now")),
                "competitive_signal": _clean_text(top_update.get("competitive_signal")),
            }
        )
    return rows
