from __future__ import annotations

import html
import json

import streamlit as st
import streamlit.components.v1 as components
from dotenv import dotenv_values

from intelligence import (
    DEFAULT_BASE_URL,
    DEFAULT_COMPANIES,
    DEFAULT_MODEL,
    describe_api_key,
    format_api_error_message,
    format_markdown_briefing,
    generate_intelligence,
    test_api_connection,
)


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
            background:
                linear-gradient(rgba(103, 232, 249, 0.035) 1px, transparent 1px),
                linear-gradient(90deg, rgba(103, 232, 249, 0.025) 1px, transparent 1px),
                #0b0f14;
            background-size: 42px 42px;
            color: #f7f7f7;
        }

        .block-container {
            max-width: 1180px;
            padding-top: 2.4rem;
            padding-bottom: 3rem;
        }

        [data-testid="stSidebar"] {
            background:
                linear-gradient(180deg, rgba(25, 35, 52, 0.92), rgba(9, 12, 18, 0.98)),
                #0b0f14;
            border-right: 1px solid rgba(103, 232, 249, 0.18);
        }

        [data-testid="stSidebar"] > div:first-child {
            padding-top: 1.5rem;
        }

        [data-testid="stHeader"] {
            background: rgba(15, 15, 15, 0.92);
        }

        [data-testid="stToolbar"],
        [data-testid="stDecoration"],
        [data-testid="stStatusWidget"],
        .stDeployButton,
        #MainMenu {
            display: none !important;
            visibility: hidden !important;
        }

        header,
        [data-testid="stHeader"] {
            background: transparent !important;
            height: 0 !important;
        }

        h1, h2, h3, p, label, span {
            color: #f7f7f7;
        }

        .sidebar-brand {
            border: 1px solid rgba(103, 232, 249, 0.22);
            border-radius: 8px;
            background:
                linear-gradient(135deg, rgba(103, 232, 249, 0.10), rgba(124, 247, 202, 0.04)),
                rgba(255, 255, 255, 0.025);
            padding: 0.85rem 0.9rem;
            margin: 0 0 1rem;
        }

        .sidebar-brand-kicker {
            color: #67e8f9;
            font-size: 0.72rem;
            font-weight: 850;
            margin-bottom: 0.25rem;
        }

        .sidebar-brand-title {
            color: #ffffff;
            font-size: 1.18rem;
            font-weight: 850;
            line-height: 1.25;
        }

        .sidebar-brand-copy {
            color: #a8b7c7;
            font-size: 0.82rem;
            line-height: 1.55;
            margin-top: 0.4rem;
        }

        .sidebar-mini-status {
            align-items: center;
            background: rgba(103, 232, 249, 0.055);
            border: 1px solid rgba(103, 232, 249, 0.18);
            border-radius: 8px;
            display: flex;
            justify-content: space-between;
            margin: -0.25rem 0 0.95rem;
            padding: 0.55rem 0.65rem;
        }

        .sidebar-mini-status span {
            color: #8ea4b8 !important;
            font-size: 0.68rem;
            font-weight: 800;
        }

        .sidebar-mini-status strong {
            color: #dffcff;
            font-size: 0.78rem;
            font-weight: 850;
        }

        .key-fingerprint {
            background: rgba(255, 255, 255, 0.028);
            border: 1px solid rgba(255, 255, 255, 0.10);
            border-radius: 8px;
            color: #8ea4b8;
            font-size: 0.76rem;
            line-height: 1.55;
            margin: -0.55rem 0 0.95rem;
            padding: 0.55rem 0.65rem;
        }

        .key-fingerprint strong {
            color: #dffcff;
            font-weight: 850;
        }

        .api-status {
            border-radius: 8px;
            line-height: 1.58;
            margin-top: 0.85rem;
            padding: 0.8rem 0.85rem;
            overflow-wrap: anywhere;
        }

        .api-status-title {
            color: #ffffff;
            font-size: 0.86rem;
            font-weight: 850;
            margin-bottom: 0.24rem;
        }

        .api-status-copy {
            color: #cbd5e1;
            font-size: 0.82rem;
        }

        .api-status-success {
            background: rgba(20, 83, 45, 0.34);
            border: 1px solid rgba(74, 222, 128, 0.36);
        }

        .api-status-error {
            background: rgba(127, 29, 29, 0.26);
            border: 1px solid rgba(248, 113, 113, 0.30);
        }

        .subtitle {
            color: #b8b8b8;
            font-size: 1.02rem;
            line-height: 1.7;
            margin: 0.45rem 0 0;
            max-width: 760px;
        }

        .hero-shell {
            background:
                linear-gradient(135deg, rgba(103, 232, 249, 0.12), rgba(124, 247, 202, 0.035)),
                linear-gradient(rgba(255, 255, 255, 0.045) 1px, transparent 1px),
                linear-gradient(90deg, rgba(255, 255, 255, 0.035) 1px, transparent 1px),
                #101722;
            background-size: auto, 26px 26px, 26px 26px, auto;
            border: 1px solid rgba(103, 232, 249, 0.25);
            border-radius: 8px;
            box-shadow: 0 24px 70px rgba(0, 0, 0, 0.32);
            padding: 1.35rem 1.45rem 1.1rem;
            margin-bottom: 1.15rem;
            overflow: hidden;
            position: relative;
        }

        .hero-shell::after {
            background: linear-gradient(90deg, transparent, rgba(103, 232, 249, 0.45), transparent);
            content: "";
            height: 1px;
            left: 0;
            position: absolute;
            right: 0;
            top: 0;
        }

        .eyebrow {
            color: #67e8f9;
            font-size: 0.78rem;
            font-weight: 800;
            letter-spacing: 0;
            margin-bottom: 0.25rem;
        }

        .hero-shell .hero-title {
            color: #ffffff;
            font-size: 2rem !important;
            font-weight: 800;
            line-height: 1.18;
            margin: 0;
        }

        .hero-grid {
            display: grid;
            grid-template-columns: repeat(3, minmax(0, 1fr));
            gap: 0.65rem;
            margin-top: 1.15rem;
        }

        .hero-stat {
            background: rgba(3, 10, 18, 0.48);
            border: 1px solid rgba(103, 232, 249, 0.18);
            border-radius: 8px;
            padding: 0.75rem 0.85rem;
            min-height: 4.25rem;
        }

        .stat-label {
            color: #a6a6a6;
            font-size: 0.76rem;
            font-weight: 700;
            margin-bottom: 0.25rem;
        }

        .stat-value {
            color: #ffffff;
            font-size: 1rem;
            font-weight: 750;
            line-height: 1.35;
        }

        .section-title {
            align-items: center;
            color: #ffffff;
            display: flex;
            font-size: 1.08rem;
            font-weight: 800;
            gap: 0.55rem;
            margin: 1.35rem 0 0.7rem;
        }

        .section-title::before {
            background: #67e8f9;
            border-radius: 999px;
            content: "";
            display: inline-block;
            height: 0.55rem;
            width: 0.55rem;
        }

        .summary-panel {
            background: #151515;
            border: 1px solid rgba(255, 255, 255, 0.16);
            border-radius: 8px;
            margin-bottom: 0.85rem;
            padding: 0.95rem 1rem;
        }

        .summary-item {
            border-left: 2px solid #8ab4ff;
            color: #eeeeee;
            line-height: 1.65;
            margin: 0.45rem 0;
            padding-left: 0.75rem;
        }

        .meta-row {
            display: flex;
            flex-wrap: wrap;
            gap: 0.5rem;
            margin: 0.1rem 0 1rem;
        }

        .pill {
            background: rgba(255, 255, 255, 0.04);
            border: 1px solid rgba(255, 255, 255, 0.14);
            border-radius: 999px;
            color: #d8d8d8;
            font-size: 0.82rem;
            padding: 0.28rem 0.7rem;
        }

        .intel-card {
            background: #1a1a1a;
            border: 1px solid rgba(255, 255, 255, 0.22);
            border-radius: 8px;
            box-shadow: 0 16px 44px rgba(0, 0, 0, 0.18);
            margin-bottom: 0.9rem;
            overflow: hidden;
        }

        .intel-card-inner {
            padding: 1rem 1.05rem 1.05rem;
        }

        .card-topline {
            align-items: center;
            border-bottom: 1px solid rgba(255, 255, 255, 0.08);
            display: flex;
            flex-wrap: wrap;
            gap: 0.5rem;
            justify-content: space-between;
            margin: -1rem -1.05rem 0.8rem;
            padding: 0.7rem 1.05rem;
        }

        .card-meta {
            align-items: center;
            display: flex;
            flex-wrap: wrap;
            gap: 0.45rem;
        }

        .company-name {
            color: #ffffff;
            font-size: 0.82rem;
            font-weight: 800;
            text-transform: uppercase;
        }

        .confidence-chip {
            border: 1px solid rgba(255, 255, 255, 0.16);
            border-radius: 999px;
            color: #d8d8d8;
            font-size: 0.72rem;
            font-weight: 750;
            padding: 0.16rem 0.5rem;
            text-transform: uppercase;
        }

        .confidence-high {
            background: rgba(110, 231, 183, 0.10);
            border-color: rgba(110, 231, 183, 0.42);
            color: #bff7df;
        }

        .confidence-medium {
            background: rgba(245, 197, 66, 0.10);
            border-color: rgba(245, 197, 66, 0.36);
            color: #f6dfa0;
        }

        .confidence-low {
            background: rgba(255, 255, 255, 0.05);
            color: #c8c8c8;
        }

        .date-chip {
            color: #a8a8a8;
            font-size: 0.78rem;
            font-weight: 650;
        }

        .update-title {
            color: #ffffff;
            font-size: 1.13rem;
            font-weight: 800;
            line-height: 1.35;
            margin-bottom: 0.6rem;
        }

        .source-line {
            color: #b8b8b8;
            font-size: 0.82rem;
            margin-bottom: 0.85rem;
            overflow-wrap: anywhere;
        }

        .source-line a {
            color: #ffffff;
            text-decoration: underline;
            text-underline-offset: 3px;
        }

        .analysis-grid {
            display: grid;
            gap: 0.65rem;
            grid-template-columns: repeat(3, minmax(0, 1fr));
        }

        .analysis-block {
            background: rgba(255, 255, 255, 0.025);
            border: 1px solid rgba(255, 255, 255, 0.08);
            border-radius: 8px;
            padding: 0.72rem 0.76rem;
        }

        .analysis-label {
            color: #a8a8a8;
            font-size: 0.78rem;
            font-weight: 800;
            margin-bottom: 0.2rem;
        }

        .analysis-text {
            color: #eeeeee;
            font-size: 0.94rem;
            line-height: 1.65;
        }

        .empty-state {
            background:
                linear-gradient(135deg, rgba(103, 232, 249, 0.08), rgba(124, 247, 202, 0.025)),
                #101722;
            border: 1px solid rgba(103, 232, 249, 0.18);
            border-radius: 8px;
            min-height: 210px;
            padding: 1.15rem;
            color: #cfcfcf;
        }

        .empty-kicker {
            color: #67e8f9;
            font-size: 0.78rem;
            font-weight: 800;
            margin-bottom: 0.35rem;
        }

        .empty-title {
            color: #ffffff;
            font-size: 1.25rem;
            font-weight: 800;
            margin-bottom: 0.5rem;
        }

        .empty-copy {
            color: #bdbdbd;
            line-height: 1.7;
            max-width: 620px;
        }

        .brief-card {
            background: #1a1a1a;
            border: 1px solid rgba(255, 255, 255, 0.22);
            border-radius: 8px;
            padding: 0.85rem;
        }

        div.stButton > button {
            background: rgba(10, 20, 32, 0.96) !important;
            color: #e6fbff !important;
            border: 1px solid rgba(103, 232, 249, 0.36) !important;
            border-radius: 6px;
            box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.06);
            font-weight: 800;
            min-height: 2.6rem;
        }

        div.stButton > button * {
            color: inherit !important;
        }

        div.stButton > button:hover {
            background: rgba(17, 34, 52, 0.98) !important;
            color: #ffffff !important;
            border-color: rgba(103, 232, 249, 0.74) !important;
        }

        div.stButton > button[kind="primary"] {
            background: linear-gradient(135deg, #67e8f9, #7cf7ca) !important;
            border-color: rgba(124, 247, 202, 0.78) !important;
            color: #031015 !important;
        }

        div.stButton > button[kind="primary"] * {
            color: #031015 !important;
        }

        textarea, input {
            border-radius: 6px !important;
        }

        [data-baseweb="input"], [data-baseweb="textarea"], [data-baseweb="select"] {
            background: rgba(8, 15, 26, 0.96) !important;
            border: 1px solid rgba(103, 232, 249, 0.22) !important;
            border-radius: 6px;
        }

        [data-baseweb="input"] > div,
        [data-baseweb="textarea"] > div,
        [data-baseweb="select"] > div,
        [data-baseweb="select"] [role="combobox"] {
            background: rgba(8, 15, 26, 0.96) !important;
            color: #effcff !important;
            border-color: rgba(103, 232, 249, 0.22) !important;
        }

        [data-testid="stTextInput"] div,
        [data-testid="stTextArea"] div {
            background-color: transparent !important;
        }

        [data-testid="stSidebar"] input,
        [data-testid="stSidebar"] textarea {
            background-color: transparent !important;
            color: #effcff !important;
            -webkit-text-fill-color: #effcff !important;
            caret-color: #67e8f9 !important;
            opacity: 1 !important;
        }

        [data-baseweb="input"] input,
        [data-baseweb="textarea"] textarea {
            color: #effcff !important;
            -webkit-text-fill-color: #effcff !important;
            opacity: 1 !important;
        }

        [data-baseweb="input"] input:disabled {
            color: #effcff !important;
            -webkit-text-fill-color: #effcff !important;
            opacity: 1 !important;
        }

        [data-baseweb="input"] input::placeholder,
        [data-baseweb="textarea"] textarea::placeholder {
            color: #8ea4b8 !important;
            -webkit-text-fill-color: #8ea4b8 !important;
        }

        [data-baseweb="select"] > div {
            background: rgba(8, 15, 26, 0.96) !important;
            color: #effcff !important;
        }

        [data-baseweb="select"] span,
        [data-baseweb="select"] div {
            color: #effcff !important;
        }

        [data-baseweb="select"] svg,
        [data-baseweb="input"] svg {
            color: #dffcff !important;
            fill: #dffcff !important;
        }

        [data-baseweb="tag"] {
            background: rgba(103, 232, 249, 0.10) !important;
            border: 1px solid rgba(103, 232, 249, 0.25) !important;
            border-radius: 6px !important;
            color: #effcff !important;
            margin: 0.12rem !important;
        }

        [data-baseweb="tag"] span {
            color: #effcff !important;
        }

        [data-baseweb="tag"] svg {
            fill: #dffcff !important;
        }

        [data-testid="stSidebar"] label p {
            color: #f5fbff !important;
            font-weight: 850;
        }

        [data-testid="stSidebar"] small,
        [data-testid="stSidebar"] .stCaptionContainer {
            color: #a8a8a8 !important;
        }

        @media (max-width: 900px) {
            .hero-grid,
            .analysis-grid {
                grid-template-columns: 1fr;
            }

            .hero-shell .hero-title {
                font-size: 1.55rem !important;
            }

            .block-container {
                padding-top: 1.4rem;
            }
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

    confidence = html.escape(update.get("confidence", "medium"))
    confidence_class = f"confidence-{confidence}" if confidence in {"high", "medium", "low"} else "confidence-medium"

    st.markdown(
        f"""
        <article class="intel-card">
            <div class="intel-card-inner">
                <div class="card-topline">
                    <div class="company-name">{html.escape(company_name)}</div>
                    <div class="card-meta">
                        <span class="date-chip">{html.escape(update.get("date", "unknown"))}</span>
                        <span class="confidence-chip {confidence_class}">{confidence}</span>
                    </div>
                </div>
                <div class="update-title">{html.escape(update.get("title", "未命名动态"))}</div>
                <div class="source-line">{source_html}</div>
                <div class="analysis-grid">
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
                </div>
            </div>
        </article>
        """,
        unsafe_allow_html=True,
    )


def render_copy_widget(markdown_text: str) -> None:
    textarea_value = html.escape(markdown_text)
    js_value = json.dumps(markdown_text)
    components.html(
        f"""
        <div style="background:#1a1a1a;border:1px solid rgba(255,255,255,.22);border-radius:8px;padding:14px;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;">
            <button id="copyBriefing" style="background:#f7f7f7;color:#0f0f0f;border:0;border-radius:6px;font-weight:800;padding:10px 14px;cursor:pointer;margin-bottom:10px;">
                复制简报
            </button>
            <span id="copyStatus" style="color:#b8b8b8;font-size:13px;margin-left:8px;"></span>
            <textarea id="briefingText" style="box-sizing:border-box;width:100%;height:270px;background:#101010;color:#f7f7f7;border:1px solid rgba(255,255,255,.18);border-radius:6px;padding:12px;font-size:14px;line-height:1.6;">{textarea_value}</textarea>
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

env_file_values = dotenv_values(".env")
env_api_key = (env_file_values.get("OPENAI_API_KEY") or "").strip()
env_model = env_file_values.get("OPENAI_MODEL") or DEFAULT_MODEL
env_base_url = env_file_values.get("OPENAI_BASE_URL") or DEFAULT_BASE_URL

with st.sidebar:
    st.markdown(
        """
        <div class="sidebar-brand">
            <div class="sidebar-brand-kicker">SIGNAL CONFIG</div>
            <div class="sidebar-brand-title">追踪设置</div>
            <div class="sidebar-brand-copy">选择公司、验证 API，然后生成本周产品情报。</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    api_key_input = st.text_input(
        "OpenAI API Key",
        value="",
        type="password",
        placeholder="sk-...",
        help="优先使用这里输入的 key；留空时读取 .env 里的 OPENAI_API_KEY。",
    )
    key_source = "手动输入" if api_key_input.strip() else (".env 文件" if env_api_key else "未设置")
    st.markdown(
        f"""
        <div class="sidebar-mini-status">
            <span>KEY SOURCE</span>
            <strong>{html.escape(key_source)}</strong>
        </div>
        """,
        unsafe_allow_html=True,
    )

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
    base_url = st.text_input(
        "Base URL",
        value=env_base_url,
        help="官方 OpenAI 保持默认；如果你用的是中转或代理，填服务商提供的 /v1 地址。",
    )
    search_context_size = st.selectbox(
        "搜索深度",
        options=["low", "medium", "high"],
        index=1,
        format_func={"low": "低：更快", "medium": "中：均衡", "high": "高：更细"}.get,
    )
    test_api_clicked = st.button("测试 API 连接", use_container_width=True)
    generate_clicked = st.button("生成今日情报", type="primary", use_container_width=True)

selected_companies = selected_defaults + parse_custom_companies(custom_companies)
selected_companies = list(dict.fromkeys(selected_companies))
api_key = api_key_input.strip() or env_api_key
active_model = model.strip() or DEFAULT_MODEL
active_base_url = base_url.strip() or DEFAULT_BASE_URL
key_description = describe_api_key(api_key)

with st.sidebar:
    if key_description["has_key"]:
        prefix_status = "格式像 OpenAI key" if key_description["starts_with_sk"] else "格式不像 sk- 开头"
        whitespace_status = "含空白字符" if key_description["has_whitespace"] else "无空白字符"
        st.markdown(
            f"""
            <div class="key-fingerprint">
                <strong>Key 指纹</strong><br>
                长度 {key_description["length"]} · 末 4 位 {html.escape(key_description["last4"])}<br>
                {html.escape(prefix_status)} · {html.escape(whitespace_status)}
            </div>
            """,
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            """
            <div class="key-fingerprint">
                <strong>Key 指纹</strong><br>
                当前没有可用 API Key
            </div>
            """,
            unsafe_allow_html=True,
        )

if test_api_clicked:
    with st.sidebar:
        with st.spinner("正在测试 API 连接..."):
            st.session_state.api_test_result = test_api_connection(
                api_key=api_key,
                model=active_model,
                base_url=active_base_url,
            )

api_test_result = st.session_state.get("api_test_result")
if api_test_result:
    with st.sidebar:
        status_class = "api-status-success" if api_test_result.get("ok") else "api-status-error"
        status_title = "API 连接正常" if api_test_result.get("ok") else "API 连接失败"
        raw_status_message = api_test_result.get("message", "API 连接失败。")
        if not api_test_result.get("ok"):
            raw_status_message = format_api_error_message(raw_status_message)
        status_message = html.escape(raw_status_message)
        st.markdown(
            f"""
            <div class="api-status {status_class}">
                <div class="api-status-title">{status_title}</div>
                <div class="api-status-copy">{status_message}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

st.markdown(
    f"""
    <section class="hero-shell">
        <div class="eyebrow">AI PRODUCT INTELLIGENCE</div>
        <h1 class="hero-title">AI 产品情报站</h1>
        <p class="subtitle">面向 AI 产品经理和行业关注者的本周产品动态、战略意图与竞争信号简报。</p>
        <div class="hero-grid">
            <div class="hero-stat">
                <div class="stat-label">追踪公司</div>
                <div class="stat-value">{len(selected_companies)} 家</div>
            </div>
            <div class="hero-stat">
                <div class="stat-label">时间窗口</div>
                <div class="stat-value">过去 7 天</div>
            </div>
            <div class="hero-stat">
                <div class="stat-label">输出格式</div>
                <div class="stat-value">卡片 + Markdown 简报</div>
            </div>
        </div>
    </section>
    """,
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
                    model=active_model,
                    base_url=active_base_url,
                    search_context_size=search_context_size,
                )
            except Exception as exc:
                st.session_state.pop("report", None)
                st.error(format_api_error_message(exc))

report = st.session_state.get("report")

if not report:
    st.markdown(
        """
        <div class="empty-state">
            <div class="empty-kicker">READY</div>
            <div class="empty-title">等待生成今日情报</div>
            <div class="empty-copy">情报卡片会在这里按公司展开，并把事实、战略推测和竞品信号分层呈现。</div>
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
        st.markdown('<div class="section-title">总览</div>', unsafe_allow_html=True)
        summary_items = "".join(
            f'<div class="summary-item">{html.escape(item)}</div>' for item in summary
        )
        st.markdown(
            f'<section class="summary-panel">{summary_items}</section>',
            unsafe_allow_html=True,
        )

    st.markdown('<div class="section-title">公司动态</div>', unsafe_allow_html=True)
    for company in report.get("companies", []):
        updates = company.get("updates", [])
        if not updates:
            st.markdown(
                f"""
                <article class="intel-card">
                    <div class="intel-card-inner">
                        <div class="card-topline">
                            <div class="company-name">{html.escape(company.get("name", ""))}</div>
                            <span class="confidence-chip confidence-low">no signal</span>
                        </div>
                        <div class="analysis-text">暂无高置信动态。</div>
                    </div>
                </article>
                """,
                unsafe_allow_html=True,
            )
            continue

        for update in updates:
            render_update_card(company.get("name", ""), update)

    st.markdown('<div class="section-title">本周 AI 产品情报简报</div>', unsafe_allow_html=True)
    markdown_text = format_markdown_briefing(report)
    render_copy_widget(markdown_text)
    st.download_button(
        "下载 Markdown",
        data=markdown_text,
        file_name="ai_product_intelligence_briefing.md",
        mime="text/markdown",
        use_container_width=True,
    )
