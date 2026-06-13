from __future__ import annotations

import html
import json
import os

import streamlit as st
import streamlit.components.v1 as components
from dotenv import dotenv_values, load_dotenv

from intelligence import (
    DEFAULT_COMPANIES,
    DEFAULT_MODEL,
    format_markdown_briefing,
    generate_intelligence,
)


load_dotenv()

st.set_page_config(
    page_title="AI 产品情报站",
    page_icon="AI",
    layout="wide",
    initial_sidebar_state="expanded",
)


def inject_css() -> None:
    st.markdown(
        """
        <style>
        :root {
            color-scheme: dark;
        }

        html, body, [class*="css"] {
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
        }

        .stApp {
            background: #0f0f0f;
            color: #f7f7f7;
        }

        [data-testid="stSidebar"] {
            background: #101010;
            border-right: 1px solid rgba(255, 255, 255, 0.12);
        }

        [data-testid="stHeader"] {
            background: rgba(15, 15, 15, 0.92);
        }

        h1, h2, h3, p, label, span {
            color: #f7f7f7;
        }

        .subtitle {
            color: #b8b8b8;
            margin-top: -0.6rem;
            margin-bottom: 1.25rem;
            max-width: 920px;
        }

        .meta-row {
            display: flex;
            flex-wrap: wrap;
            gap: 0.5rem;
            margin-bottom: 1rem;
        }

        .pill {
            border: 1px solid rgba(255, 255, 255, 0.18);
            border-radius: 999px;
            color: #d8d8d8;
            font-size: 0.82rem;
            padding: 0.25rem 0.65rem;
        }

        .intel-card {
            background: #1a1a1a;
            border: 1px solid rgba(255, 255, 255, 0.22);
            border-radius: 8px;
            padding: 1rem 1.05rem;
            margin-bottom: 0.85rem;
        }

        .company-name {
            color: #ffffff;
            font-size: 0.82rem;
            font-weight: 700;
            margin-bottom: 0.35rem;
            text-transform: uppercase;
        }

        .update-title {
            color: #ffffff;
            font-size: 1.05rem;
            font-weight: 700;
            line-height: 1.35;
            margin-bottom: 0.6rem;
        }

        .source-line {
            color: #b8b8b8;
            font-size: 0.82rem;
            margin-bottom: 0.75rem;
            overflow-wrap: anywhere;
        }

        .source-line a {
            color: #ffffff;
            text-decoration: underline;
            text-underline-offset: 3px;
        }

        .analysis-block {
            border-top: 1px solid rgba(255, 255, 255, 0.1);
            padding-top: 0.65rem;
            margin-top: 0.65rem;
        }

        .analysis-label {
            color: #a8a8a8;
            font-size: 0.78rem;
            font-weight: 700;
            margin-bottom: 0.2rem;
        }

        .analysis-text {
            color: #eeeeee;
            font-size: 0.94rem;
            line-height: 1.65;
        }

        .empty-state {
            background: #1a1a1a;
            border: 1px solid rgba(255, 255, 255, 0.18);
            border-radius: 8px;
            padding: 1rem;
            color: #cfcfcf;
        }

        div.stButton > button {
            background: #f7f7f7;
            color: #0f0f0f;
            border: 1px solid #f7f7f7;
            border-radius: 6px;
            font-weight: 700;
            min-height: 2.6rem;
        }

        div.stButton > button:hover {
            background: #ffffff;
            color: #0f0f0f;
            border-color: #ffffff;
        }

        textarea, input {
            border-radius: 6px !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def parse_custom_companies(raw_value: str) -> list[str]:
    separators = [",", "，", "\n", "、"]
    normalized = raw_value
    for separator in separators:
        normalized = normalized.replace(separator, "|")
    return [item.strip() for item in normalized.split("|") if item.strip()]


def render_update_card(company_name: str, update: dict[str, str]) -> None:
    source_title = html.escape(update.get("source_title") or "来源")
    source_url = html.escape(update.get("source_url") or "")
    source_html = (
        f'<a href="{source_url}" target="_blank" rel="noopener noreferrer">{source_title}</a>'
        if source_url
        else source_title
    )

    st.markdown(
        f"""
        <article class="intel-card">
            <div class="company-name">{html.escape(company_name)}</div>
            <div class="update-title">{html.escape(update.get("title", "未命名动态"))}</div>
            <div class="source-line">
                {html.escape(update.get("date", "unknown"))}
                · {html.escape(update.get("confidence", "medium"))}
                · {source_html}
            </div>
            <section class="analysis-block">
                <div class="analysis-label">发生了什么</div>
                <div class="analysis-text">{html.escape(update.get("what_happened", ""))}</div>
            </section>
            <section class="analysis-block">
                <div class="analysis-label">为什么现在做</div>
                <div class="analysis-text">{html.escape(update.get("why_now", ""))}</div>
            </section>
            <section class="analysis-block">
                <div class="analysis-label">对竞品意味着什么</div>
                <div class="analysis-text">{html.escape(update.get("competitive_signal", ""))}</div>
            </section>
        </article>
        """,
        unsafe_allow_html=True,
    )


def render_copy_widget(markdown_text: str) -> None:
    textarea_value = html.escape(markdown_text)
    js_value = json.dumps(markdown_text)
    components.html(
        f"""
        <div style="background:#1a1a1a;border:1px solid rgba(255,255,255,.22);border-radius:8px;padding:12px;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;">
            <button id="copyBriefing" style="background:#f7f7f7;color:#0f0f0f;border:0;border-radius:6px;font-weight:700;padding:10px 14px;cursor:pointer;margin-bottom:10px;">
                复制简报
            </button>
            <span id="copyStatus" style="color:#b8b8b8;font-size:13px;margin-left:8px;"></span>
            <textarea id="briefingText" style="box-sizing:border-box;width:100%;height:260px;background:#101010;color:#f7f7f7;border:1px solid rgba(255,255,255,.18);border-radius:6px;padding:12px;font-size:14px;line-height:1.55;">{textarea_value}</textarea>
        </div>
        <script>
            const button = document.getElementById("copyBriefing");
            const status = document.getElementById("copyStatus");
            const text = {js_value};
            button.addEventListener("click", async () => {{
                try {{
                    await navigator.clipboard.writeText(text);
                    status.textContent = "已复制";
                }} catch (error) {{
                    document.getElementById("briefingText").select();
                    status.textContent = "已选中文本";
                }}
            }});
        </script>
        """,
        height=350,
    )


inject_css()

env_api_key = os.getenv("OPENAI_API_KEY", "")
env_file_values = dotenv_values(".env")
env_model = env_file_values.get("OPENAI_MODEL") or DEFAULT_MODEL

with st.sidebar:
    st.header("追踪设置")
    api_key_input = st.text_input(
        "OpenAI API Key",
        value="",
        type="password",
        placeholder="sk-...",
        help="优先使用这里输入的 key；留空时读取 .env 里的 OPENAI_API_KEY。",
    )
    if env_api_key and not api_key_input:
        st.caption("已检测到 .env 中的 OPENAI_API_KEY")

    selected_defaults = st.multiselect(
        "AI 公司",
        options=DEFAULT_COMPANIES,
        default=DEFAULT_COMPANIES,
    )
    custom_companies = st.text_area(
        "添加其他公司",
        value="",
        placeholder="例如：Cursor，Canva，Adobe",
        height=88,
    )
    model = st.text_input("模型", value=env_model)
    search_context_size = st.selectbox(
        "搜索深度",
        options=["low", "medium", "high"],
        index=1,
        format_func={"low": "低：更快", "medium": "中：均衡", "high": "高：更细"}.get,
    )
    generate_clicked = st.button("生成今日情报", type="primary", use_container_width=True)

selected_companies = selected_defaults + parse_custom_companies(custom_companies)
selected_companies = list(dict.fromkeys(selected_companies))
api_key = api_key_input.strip() or env_api_key

st.title("AI 产品情报站")
st.markdown(
    '<p class="subtitle">面向 AI 产品经理和行业关注者的本周产品动态、战略意图与竞争信号简报。</p>',
    unsafe_allow_html=True,
)

if generate_clicked:
    if not api_key:
        st.error("请在侧边栏输入 OpenAI API Key，或在 .env 中配置 OPENAI_API_KEY。")
    elif not selected_companies:
        st.warning("请至少选择或输入一家公司。")
    else:
        with st.spinner("正在搜索过去 7 天的产品动态，并生成情报分析..."):
            try:
                st.session_state.report = generate_intelligence(
                    api_key=api_key,
                    companies=selected_companies,
                    model=model.strip() or DEFAULT_MODEL,
                    search_context_size=search_context_size,
                )
            except Exception as exc:
                st.session_state.pop("report", None)
                st.error(str(exc))

report = st.session_state.get("report")

if not report:
    st.markdown(
        """
        <div class="empty-state">
            等待生成今日情报。
        </div>
        """,
        unsafe_allow_html=True,
    )
else:
    st.markdown(
        f"""
        <div class="meta-row">
            <span class="pill">生成日期：{html.escape(report.get("generated_at", ""))}</span>
            <span class="pill">追踪窗口：{html.escape(report.get("period", "过去 7 天"))}</span>
            <span class="pill">公司数：{len(report.get("companies", []))}</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    summary = report.get("executive_summary", [])
    if summary:
        st.subheader("总览")
        for item in summary:
            st.markdown(f"- {item}")

    st.subheader("公司动态")
    for company in report.get("companies", []):
        updates = company.get("updates", [])
        if not updates:
            st.markdown(
                f"""
                <article class="intel-card">
                    <div class="company-name">{html.escape(company.get("name", ""))}</div>
                    <div class="analysis-text">暂无高置信动态。</div>
                </article>
                """,
                unsafe_allow_html=True,
            )
            continue

        for update in updates:
            render_update_card(company.get("name", ""), update)

    st.subheader("本周 AI 产品情报简报")
    markdown_text = format_markdown_briefing(report)
    render_copy_widget(markdown_text)
    st.download_button(
        "下载 Markdown",
        data=markdown_text,
        file_name="ai_product_intelligence_briefing.md",
        mime="text/markdown",
        use_container_width=True,
    )
