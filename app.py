from __future__ import annotations

import html
import json
from textwrap import dedent

import streamlit as st
import streamlit.components.v1 as components
from dotenv import dotenv_values

from config_store import write_env_settings
from intelligence import (
    CUSTOM_MODEL_OPTION,
    DEFAULT_BASE_URL,
    DEFAULT_COMPANIES,
    DEFAULT_MODEL,
    DEFAULT_PROVIDER,
    PROVIDER_OPTIONS,
    build_comparison_rows,
    describe_api_key,
    format_api_error_message,
    format_markdown_briefing,
    generate_intelligence,
    get_provider_base_url,
    get_provider_default_model,
    get_provider_models,
    test_api_connection,
)
from skill_radar import (
    TARGET_OPTIONS,
    TREND_OPTIONS,
    build_skill_report,
    fetch_skill_repositories,
    format_github_error_message,
    format_skill_markdown_report,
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

        .importance-reason {
            color: #9fb2c6;
            font-size: 0.82rem;
            line-height: 1.55;
            margin: -0.2rem 0 0.75rem;
        }

        .comparison-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
            gap: 0.72rem;
            margin-bottom: 1.05rem;
        }

        .comparison-card {
            background:
                linear-gradient(135deg, rgba(103, 232, 249, 0.06), rgba(124, 247, 202, 0.018)),
                #111923;
            border: 1px solid rgba(103, 232, 249, 0.16);
            border-radius: 8px;
            min-height: 12.5rem;
            padding: 0.85rem;
        }

        .comparison-company {
            color: #ffffff;
            font-size: 0.86rem;
            font-weight: 850;
            margin-bottom: 0.38rem;
        }

        .comparison-title {
            color: #effcff;
            font-size: 0.96rem;
            font-weight: 800;
            line-height: 1.38;
            margin: 0.45rem 0 0.55rem;
        }

        .comparison-theme {
            border: 1px solid rgba(103, 232, 249, 0.24);
            border-radius: 999px;
            color: #a9f4ff;
            display: inline-block;
            font-size: 0.72rem;
            font-weight: 800;
            padding: 0.14rem 0.5rem;
        }

        .comparison-copy {
            color: #b9c7d6;
            font-size: 0.82rem;
            line-height: 1.58;
            margin-top: 0.55rem;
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

        .empty-preview {
            margin-top: 1rem;
            max-width: 980px;
        }

        .brief-card {
            background: #1a1a1a;
            border: 1px solid rgba(255, 255, 255, 0.22);
            border-radius: 8px;
            padding: 0.85rem;
        }

        .radar-control-panel {
            background:
                linear-gradient(135deg, rgba(103, 232, 249, 0.075), rgba(124, 247, 202, 0.022)),
                #111923;
            border: 1px solid rgba(103, 232, 249, 0.18);
            border-radius: 8px;
            margin-bottom: 1rem;
            padding: 1rem;
        }

        .repo-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
            gap: 0.78rem;
            margin: 0.85rem 0 1.1rem;
        }

        .repo-card {
            background:
                linear-gradient(135deg, rgba(103, 232, 249, 0.055), rgba(124, 247, 202, 0.018)),
                #151515;
            border: 1px solid rgba(255, 255, 255, 0.18);
            border-radius: 8px;
            box-shadow: 0 16px 44px rgba(0, 0, 0, 0.18);
            min-height: 17.5rem;
            padding: 0.95rem;
        }

        .repo-topline {
            align-items: center;
            display: flex;
            gap: 0.5rem;
            justify-content: space-between;
            margin-bottom: 0.55rem;
        }

        .repo-rank {
            background: rgba(103, 232, 249, 0.11);
            border: 1px solid rgba(103, 232, 249, 0.28);
            border-radius: 999px;
            color: #a9f4ff;
            font-size: 0.72rem;
            font-weight: 850;
            padding: 0.15rem 0.52rem;
        }

        .repo-name {
            color: #ffffff;
            font-size: 1rem;
            font-weight: 850;
            line-height: 1.35;
            margin: 0.15rem 0 0.35rem;
            overflow-wrap: anywhere;
        }

        .repo-name a {
            color: #ffffff;
            text-decoration: none;
        }

        .repo-name a:hover {
            color: #a9f4ff;
            text-decoration: underline;
            text-underline-offset: 3px;
        }

        .repo-metrics {
            color: #9fb2c6;
            font-size: 0.78rem;
            font-weight: 750;
            line-height: 1.55;
            margin-bottom: 0.62rem;
        }

        .repo-desc {
            color: #d7dee8;
            font-size: 0.88rem;
            line-height: 1.62;
            margin-bottom: 0.7rem;
        }

        .repo-field {
            border-top: 1px solid rgba(255, 255, 255, 0.08);
            color: #c9d5e1;
            font-size: 0.82rem;
            line-height: 1.58;
            padding-top: 0.55rem;
            margin-top: 0.55rem;
        }

        .repo-field strong {
            color: #ffffff;
        }

        .handoff-loader {
            background:
                radial-gradient(circle at 20% 48%, rgba(103, 232, 249, 0.18), transparent 22%),
                radial-gradient(circle at 80% 52%, rgba(124, 247, 202, 0.16), transparent 22%),
                rgba(9, 14, 22, 0.94);
            border: 1px solid rgba(103, 232, 249, 0.22);
            border-radius: 8px;
            margin: 0.85rem 0 1rem;
            overflow: hidden;
            padding: 1rem;
            position: relative;
        }

        .handoff-title {
            color: #ffffff;
            font-size: 1rem;
            font-weight: 850;
            margin-bottom: 0.18rem;
        }

        .handoff-copy {
            color: #9fb2c6;
            font-size: 0.84rem;
            line-height: 1.55;
            margin-bottom: 0.8rem;
        }

        .search-loader {
            background: #000000;
            border: 1px solid rgba(255, 255, 255, 0.12);
            border-radius: 8px;
            box-shadow:
                0 22px 70px rgba(0, 0, 0, 0.44),
                inset 0 0 0 1px rgba(255, 255, 255, 0.035);
            margin: 0.85rem 0 1rem;
            overflow: hidden;
            padding: 1rem;
            position: relative;
        }

        .search-loader::before {
            background:
                radial-gradient(circle at 50% 50%, rgba(223, 252, 255, 0.26), transparent 11%),
                radial-gradient(circle at 50% 50%, rgba(103, 232, 249, 0.20), transparent 28%),
                radial-gradient(circle at 50% 50%, rgba(124, 247, 202, 0.13), transparent 48%);
            content: "";
            inset: -28%;
            opacity: 0;
            position: absolute;
            transform: scale(0.45);
            animation: black-screen-bloom 2.7s cubic-bezier(.2, .8, .2, 1) infinite;
        }

        .search-loader::after {
            background: linear-gradient(90deg, transparent, rgba(103, 232, 249, 0.64), rgba(124, 247, 202, 0.58), transparent);
            content: "";
            height: 1px;
            left: -35%;
            opacity: 0;
            position: absolute;
            right: -35%;
            top: 0;
            animation: marquee-sweep 2.2s ease-in-out infinite;
        }

        .search-screen {
            background:
                linear-gradient(135deg, rgba(255, 255, 255, 0.055), rgba(255, 255, 255, 0.012)),
                #030506;
            border: 1px solid rgba(223, 252, 255, 0.16);
            border-radius: 8px;
            min-height: 168px;
            overflow: hidden;
            position: relative;
        }

        .search-screen::before {
            background:
                linear-gradient(90deg, transparent, rgba(103, 232, 249, 0.92), rgba(124, 247, 202, 0.76), transparent);
            border-radius: 999px;
            box-shadow: 0 0 30px rgba(103, 232, 249, 0.42);
            content: "";
            height: 3px;
            left: -30%;
            position: absolute;
            right: auto;
            top: 0;
            width: 34%;
            animation: screen-edge-run 2.15s ease-in-out infinite;
        }

        .search-screen::after {
            background:
                radial-gradient(circle at 50% 50%, rgba(223, 252, 255, 0.34), transparent 6%),
                radial-gradient(circle at 50% 50%, rgba(103, 232, 249, 0.28), transparent 24%),
                radial-gradient(circle at 50% 50%, rgba(124, 247, 202, 0.13), transparent 42%);
            content: "";
            inset: 0;
            opacity: 0;
            position: absolute;
            transform: scale(0.28);
            animation: screen-bloom 2.7s cubic-bezier(.2, .8, .2, 1) infinite;
        }

        .search-grid {
            background:
                linear-gradient(rgba(103, 232, 249, 0.07) 1px, transparent 1px),
                linear-gradient(90deg, rgba(103, 232, 249, 0.05) 1px, transparent 1px);
            background-size: 28px 28px;
            inset: 0;
            opacity: 0.18;
            position: absolute;
        }

        .search-loader-content {
            position: relative;
            z-index: 1;
        }

        .search-loader .handoff-title,
        .search-loader .handoff-copy,
        .search-loader .loading-steps {
            position: relative;
            z-index: 1;
        }

        .radar-loader {
            background:
                radial-gradient(circle at 50% 42%, rgba(103, 232, 249, 0.14), transparent 34%),
                radial-gradient(circle at 50% 50%, rgba(124, 247, 202, 0.08), transparent 48%),
                #020607;
            border: 1px solid rgba(103, 232, 249, 0.24);
            border-radius: 8px;
            box-shadow:
                0 22px 70px rgba(0, 0, 0, 0.42),
                inset 0 0 42px rgba(103, 232, 249, 0.06);
            margin: 0.85rem 0 1rem;
            overflow: hidden;
            padding: 1rem;
            position: relative;
        }

        .radar-stage {
            align-items: center;
            display: flex;
            justify-content: center;
            min-height: 230px;
            position: relative;
        }

        .radar-dish {
            aspect-ratio: 1;
            background:
                radial-gradient(circle, rgba(223, 252, 255, 0.12) 0 3px, transparent 4px),
                repeating-radial-gradient(circle, rgba(103, 232, 249, 0.22) 0 1px, transparent 1px 34px),
                linear-gradient(rgba(103, 232, 249, 0.10) 1px, transparent 1px),
                linear-gradient(90deg, rgba(103, 232, 249, 0.10) 1px, transparent 1px),
                #031017;
            background-size: auto, auto, 100% 50%, 50% 100%, auto;
            border: 1px solid rgba(103, 232, 249, 0.34);
            border-radius: 999px;
            box-shadow:
                0 0 44px rgba(103, 232, 249, 0.18),
                inset 0 0 42px rgba(103, 232, 249, 0.08);
            max-width: 230px;
            overflow: hidden;
            position: relative;
            width: 58%;
        }

        .radar-dish::before {
            background: conic-gradient(from 0deg, rgba(124, 247, 202, 0.58), rgba(103, 232, 249, 0.18) 28deg, transparent 58deg, transparent 360deg);
            content: "";
            inset: 0;
            opacity: 0.92;
            position: absolute;
            transform-origin: 50% 50%;
            animation: radar-sweep 2.2s linear infinite;
        }

        .radar-dish::after {
            background: radial-gradient(circle, rgba(223, 252, 255, 0.35), transparent 58%);
            border-radius: 999px;
            content: "";
            height: 12px;
            left: calc(50% - 6px);
            position: absolute;
            top: calc(50% - 6px);
            width: 12px;
        }

        .radar-ping {
            background: #dffcff;
            border-radius: 999px;
            box-shadow: 0 0 18px rgba(124, 247, 202, 0.95);
            height: 7px;
            position: absolute;
            width: 7px;
            z-index: 1;
        }

        .radar-ping::after {
            border: 1px solid rgba(124, 247, 202, 0.65);
            border-radius: 999px;
            content: "";
            inset: -8px;
            opacity: 0;
            position: absolute;
            animation: radar-ping 1.9s ease-out infinite;
        }

        .radar-ping-one {
            left: 63%;
            top: 28%;
        }

        .radar-ping-two {
            animation-delay: 0.35s;
            left: 31%;
            top: 62%;
        }

        .radar-ping-three {
            animation-delay: 0.7s;
            left: 71%;
            top: 68%;
        }

        .handoff-stage {
            align-items: center;
            display: grid;
            gap: 1rem;
            grid-template-columns: 128px 1fr 128px;
            min-height: 138px;
        }

        .mac-node {
            background:
                linear-gradient(180deg, rgba(255, 255, 255, 0.10), rgba(255, 255, 255, 0.025)),
                #07101a;
            border: 2px solid rgba(212, 252, 255, 0.42);
            border-radius: 12px;
            box-shadow:
                0 0 28px rgba(103, 232, 249, 0.20),
                inset 0 0 20px rgba(103, 232, 249, 0.06);
            height: 82px;
            position: relative;
        }

        .mac-node::before {
            background: rgba(103, 232, 249, 0.16);
            border: 1px solid rgba(103, 232, 249, 0.24);
            border-radius: 8px;
            content: "";
            inset: 10px 10px 14px;
            position: absolute;
        }

        .mac-node::after {
            background:
                linear-gradient(90deg, transparent, rgba(212, 252, 255, 0.46), transparent),
                rgba(212, 252, 255, 0.12);
            border-radius: 0 0 999px 999px;
            bottom: -18px;
            content: "";
            height: 10px;
            left: 18px;
            position: absolute;
            right: 18px;
        }

        .mac-node-left {
            animation: phone-left-glow 2.1s ease-in-out infinite;
        }

        .mac-node-right {
            animation: phone-right-glow 2.1s ease-in-out infinite;
        }

        .transfer-lane {
            height: 70px;
            position: relative;
        }

        .transfer-lane::before {
            background: linear-gradient(90deg, transparent, rgba(103, 232, 249, 0.5), rgba(124, 247, 202, 0.5), transparent);
            content: "";
            height: 1px;
            left: 0;
            position: absolute;
            right: 0;
            top: 50%;
        }

        .transfer-wave {
            background: linear-gradient(90deg, transparent, #67e8f9, #7cf7ca, transparent);
            border-radius: 999px;
            filter: drop-shadow(0 0 12px rgba(103, 232, 249, 0.8));
            height: 4px;
            left: 0;
            position: absolute;
            top: calc(50% - 2px);
            width: 28%;
            animation: transfer-wave 1.55s cubic-bezier(.4, 0, .2, 1) infinite;
        }

        .transfer-dot {
            background: #dffcff;
            border-radius: 999px;
            box-shadow: 0 0 18px rgba(103, 232, 249, 0.9);
            height: 8px;
            left: 0;
            position: absolute;
            top: calc(50% - 4px);
            width: 8px;
            animation: transfer-dot 1.55s cubic-bezier(.4, 0, .2, 1) infinite;
        }

        .transfer-dot:nth-child(3) {
            animation-delay: 0.25s;
            opacity: 0.74;
        }

        .transfer-dot:nth-child(4) {
            animation-delay: 0.5s;
            opacity: 0.48;
        }

        .loading-steps {
            display: grid;
            gap: 0.45rem;
            grid-template-columns: repeat(3, minmax(0, 1fr));
            margin-top: 0.8rem;
        }

        .loading-step {
            background: rgba(255, 255, 255, 0.035);
            border: 1px solid rgba(255, 255, 255, 0.08);
            border-radius: 6px;
            color: #c8d7e6;
            font-size: 0.76rem;
            font-weight: 750;
            padding: 0.45rem 0.55rem;
        }

        @keyframes transfer-wave {
            0% { left: -26%; opacity: 0; }
            16% { opacity: 1; }
            84% { opacity: 1; }
            100% { left: 98%; opacity: 0; }
        }

        @keyframes transfer-dot {
            0% { left: 1%; transform: scale(0.7); opacity: 0; }
            18% { opacity: 1; }
            72% { opacity: 1; }
            100% { left: 95%; transform: scale(1.16); opacity: 0; }
        }

        @keyframes phone-left-glow {
            0%, 100% { box-shadow: 0 0 24px rgba(103, 232, 249, 0.16), inset 0 0 20px rgba(103, 232, 249, 0.06); }
            45% { box-shadow: 0 0 42px rgba(103, 232, 249, 0.34), inset 0 0 22px rgba(103, 232, 249, 0.12); }
        }

        @keyframes phone-right-glow {
            0%, 100% { box-shadow: 0 0 24px rgba(124, 247, 202, 0.15), inset 0 0 20px rgba(124, 247, 202, 0.05); }
            65% { box-shadow: 0 0 42px rgba(124, 247, 202, 0.32), inset 0 0 22px rgba(124, 247, 202, 0.11); }
        }

        @keyframes black-screen-bloom {
            0% { opacity: 0; transform: scale(0.42); filter: blur(4px); }
            22% { opacity: 0.9; transform: scale(0.85); filter: blur(0); }
            54% { opacity: 0.42; transform: scale(1.18); }
            100% { opacity: 0; transform: scale(1.42); filter: blur(8px); }
        }

        @keyframes screen-bloom {
            0% { opacity: 0; transform: scale(0.28); }
            20% { opacity: 1; transform: scale(0.72); }
            58% { opacity: 0.38; transform: scale(1.08); }
            100% { opacity: 0; transform: scale(1.34); }
        }

        @keyframes screen-edge-run {
            0% { left: -34%; top: 0; width: 30%; opacity: 0; }
            12% { opacity: 1; }
            25% { left: 82%; top: 0; width: 24%; opacity: 1; }
            26% { left: auto; right: 0; top: -20%; width: 3px; height: 34%; }
            48% { right: 0; top: 86%; width: 3px; height: 28%; }
            49% { right: auto; left: 78%; top: auto; bottom: 0; height: 3px; width: 28%; }
            72% { left: -28%; bottom: 0; height: 3px; width: 30%; }
            73% { left: 0; bottom: auto; top: 78%; width: 3px; height: 28%; }
            94% { left: 0; top: -24%; width: 3px; height: 30%; opacity: 1; }
            100% { left: 0; top: -34%; opacity: 0; }
        }

        @keyframes marquee-sweep {
            0% { transform: translateX(-40%); opacity: 0; }
            18% { opacity: 1; }
            82% { opacity: 1; }
            100% { transform: translateX(40%); opacity: 0; }
        }

        @keyframes radar-sweep {
            to { transform: rotate(360deg); }
        }

        @keyframes radar-ping {
            0% { opacity: 0.95; transform: scale(0.4); }
            70% { opacity: 0.18; transform: scale(1.6); }
            100% { opacity: 0; transform: scale(2.1); }
        }

        .briefing-paper {
            background:
                linear-gradient(135deg, rgba(103, 232, 249, 0.075), rgba(124, 247, 202, 0.025)),
                #111923;
            border: 1px solid rgba(103, 232, 249, 0.18);
            border-radius: 8px;
            box-shadow: 0 18px 52px rgba(0, 0, 0, 0.18);
            margin-bottom: 0.85rem;
            padding: 1rem;
        }

        .briefing-paper-header {
            align-items: flex-start;
            border-bottom: 1px solid rgba(255, 255, 255, 0.08);
            display: flex;
            gap: 1rem;
            justify-content: space-between;
            margin-bottom: 0.9rem;
            padding-bottom: 0.8rem;
        }

        .briefing-kicker {
            color: #67e8f9;
            font-size: 0.72rem;
            font-weight: 850;
            margin-bottom: 0.2rem;
        }

        .briefing-title {
            color: #ffffff;
            font-size: 1.28rem;
            font-weight: 850;
            line-height: 1.25;
        }

        .briefing-meta {
            color: #9fb2c6;
            font-size: 0.78rem;
            font-weight: 750;
            line-height: 1.55;
            text-align: right;
            min-width: 160px;
        }

        .briefing-summary {
            display: grid;
            gap: 0.55rem;
            margin-bottom: 0.9rem;
        }

        .briefing-summary-item {
            background: rgba(255, 255, 255, 0.035);
            border-left: 2px solid #67e8f9;
            border-radius: 6px;
            color: #dde8f3;
            line-height: 1.6;
            padding: 0.65rem 0.75rem;
        }

        .briefing-company {
            background: rgba(3, 10, 18, 0.44);
            border: 1px solid rgba(255, 255, 255, 0.08);
            border-radius: 8px;
            margin-top: 0.72rem;
            padding: 0.82rem;
        }

        .briefing-company-title {
            color: #ffffff;
            font-size: 0.98rem;
            font-weight: 850;
            margin-bottom: 0.55rem;
        }

        .briefing-update {
            border-top: 1px solid rgba(255, 255, 255, 0.08);
            padding: 0.65rem 0 0.15rem;
        }

        .briefing-update:first-of-type {
            border-top: 0;
            padding-top: 0;
        }

        .briefing-update-title {
            color: #effcff;
            font-size: 0.95rem;
            font-weight: 850;
            line-height: 1.42;
            margin-bottom: 0.35rem;
        }

        .briefing-update-meta {
            color: #9fb2c6;
            font-size: 0.74rem;
            font-weight: 750;
            margin-bottom: 0.45rem;
        }

        .briefing-triad {
            display: grid;
            gap: 0.45rem;
            grid-template-columns: repeat(3, minmax(0, 1fr));
        }

        .briefing-note {
            background: rgba(255, 255, 255, 0.028);
            border: 1px solid rgba(255, 255, 255, 0.07);
            border-radius: 6px;
            color: #cfdae7;
            font-size: 0.82rem;
            line-height: 1.55;
            padding: 0.55rem;
        }

        .briefing-note strong {
            color: #ffffff;
            display: block;
            font-size: 0.72rem;
            margin-bottom: 0.18rem;
        }

        .briefing-actions {
            background: rgba(255, 255, 255, 0.028);
            border: 1px solid rgba(255, 255, 255, 0.10);
            border-radius: 8px;
            margin-top: 0.85rem;
            padding: 0.75rem;
        }

        .copy-panel {
            align-items: center;
            background: #111923;
            border: 1px solid rgba(103, 232, 249, 0.20);
            border-radius: 8px;
            display: flex;
            gap: 0.7rem;
            padding: 0.75rem;
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
        }

        .copy-panel button {
            background: linear-gradient(135deg, #67e8f9, #7cf7ca);
            border: 0;
            border-radius: 6px;
            color: #031015;
            cursor: pointer;
            font-weight: 850;
            padding: 0.62rem 0.85rem;
        }

        .copy-panel span {
            color: #b8c7d6;
            font-size: 0.82rem;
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

        [data-baseweb="popover"] [role="listbox"],
        [data-baseweb="popover"] ul,
        [data-baseweb="menu"] {
            background: #08101a !important;
            border: 1px solid rgba(103, 232, 249, 0.24) !important;
            color: #effcff !important;
        }

        [data-baseweb="option"],
        [role="option"] {
            background: #08101a !important;
            color: #effcff !important;
        }

        [data-baseweb="option"]:hover,
        [role="option"]:hover {
            background: #112234 !important;
            color: #ffffff !important;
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

        div[role="radiogroup"] {
            background: rgba(8, 15, 26, 0.74);
            border: 1px solid rgba(103, 232, 249, 0.18);
            border-radius: 8px;
            gap: 0.5rem;
            padding: 0.45rem;
        }

        div[role="radiogroup"] label {
            background: rgba(255, 255, 255, 0.035);
            border: 1px solid rgba(255, 255, 255, 0.09);
            border-radius: 6px;
            margin: 0 !important;
            padding: 0.48rem 0.65rem;
        }

        div[role="radiogroup"] label p {
            color: #effcff !important;
            font-weight: 850;
        }

        /* ── Importance accent borders ── */
        .intel-card-importance-high { border-left: 4px solid #6ee7b7; }
        .intel-card-importance-medium { border-left: 4px solid #f5c542; }
        .intel-card-importance-low { border-left: 4px solid rgba(255,255,255,0.15); }

        .comparison-card-importance-high { border-left: 4px solid #6ee7b7; }
        .comparison-card-importance-medium { border-left: 4px solid #f5c542; }
        .comparison-card-importance-low { border-left: 4px solid rgba(255,255,255,0.12); }

        .briefing-update-high { border-left: 3px solid #6ee7b7; padding-left: 0.72rem; }
        .briefing-update-medium { border-left: 3px solid #f5c542; padding-left: 0.72rem; }
        .briefing-update-low { border-left: 3px solid rgba(255,255,255,0.12); padding-left: 0.72rem; }

        /* ── Step indicators for usage guides ── */
        .usage-steps { display: grid; gap: 0.35rem; margin-top: 0.3rem; }
        .usage-step { display: flex; gap: 0.55rem; align-items: flex-start; padding: 0.3rem 0; }
        .usage-step + .usage-step { border-top: 1px solid rgba(255,255,255,0.05); }
        .usage-step-num { flex-shrink: 0; width: 1.35rem; height: 1.35rem; border-radius: 999px;
                          background: rgba(103,232,249,0.14); color: #67e8f9; font-weight: 800;
                          font-size: 0.68rem; display: flex; align-items: center; justify-content: center;
                          line-height: 1; }
        .usage-step-text { color: #c9d5e1; font-size: 0.8rem; line-height: 1.55; padding-top: 0.08rem; }

        /* ── Numbered summary markers ── */
        .summary-marker { display: inline-flex; align-items: center; justify-content: center;
                          width: 1.35rem; height: 1.35rem; min-width: 1.35rem; border-radius: 999px;
                          background: rgba(103,232,249,0.16); color: #a9f4ff;
                          font-weight: 800; font-size: 0.7rem; margin-right: 0.5rem; }

        .summary-item-numbered { display: flex; align-items: flex-start; gap: 0.15rem;
                                 color: #eeeeee; line-height: 1.65; margin: 0.45rem 0;
                                 padding-left: 0.15rem; }

        /* ── Methodology note ── */
        .methodology-note { background: rgba(103,232,249,0.055); border: 1px solid rgba(103,232,249,0.14);
                            border-radius: 8px; padding: 0.7rem 0.85rem; color: #b8c7d6;
                            font-size: 0.82rem; line-height: 1.6; margin-top: 0.6rem; }
        .methodology-note::before { content: "💡 "; }

        /* ── Fit badges ── */
        .fit-badge { display: inline-block; padding: 0.12rem 0.5rem; border-radius: 999px;
                     font-size: 0.68rem; font-weight: 800; }
        .fit-codex { background: rgba(139,92,246,0.14); color: #c4b5fd; border: 1px solid rgba(139,92,246,0.28); }
        .fit-claude { background: rgba(103,232,249,0.10); color: #67e8f9; border: 1px solid rgba(103,232,249,0.24); }
        .fit-general { background: rgba(255,255,255,0.05); color: #a8b7c7; border: 1px solid rgba(255,255,255,0.10); }

        /* ── Section icon ── */
        .section-icon { font-size: 0.95rem; line-height: 1; }

        /* ═══════════════════════════════════════════
           Radar Scatter Chart
           ═══════════════════════════════════════════ */
        .radar-chart-shell {
            background: linear-gradient(135deg, rgba(103,232,249,0.04), rgba(124,247,202,0.012)), #0c1219;
            border: 1px solid rgba(103,232,249,0.16);
            border-radius: 10px;
            padding: 1rem 1.2rem 0.6rem;
            margin-bottom: 1rem;
            position: relative;
            overflow: hidden;
        }
        .radar-chart-shell::before {
            content: "";
            position: absolute; inset: 0;
            background:
                linear-gradient(rgba(103,232,249,0.04) 1px, transparent 1px),
                linear-gradient(90deg, rgba(103,232,249,0.04) 1px, transparent 1px);
            background-size: 40px 40px;
            pointer-events: none;
        }
        .radar-chart-area {
            position: relative; width: 100%; height: 360px;
            margin: 0.5rem 0 0.25rem;
            overflow: visible;
        }
        .radar-axis-label {
            position: absolute; color: #8ea4b8; font-size: 0.7rem; font-weight: 700;
        }
        .radar-axis-x { bottom: -4px; left: 50%; transform: translateX(-50%); }
        .radar-axis-y { top: 50%; left: -8px; transform: translateY(-50%) rotate(-90deg); writing-mode: vertical-lr; }
        .radar-dot {
            position: absolute; border-radius: 999px; cursor: pointer;
            transition: transform 0.2s, box-shadow 0.2s;
            z-index: 2;
        }
        .radar-dot:hover {
            transform: scale(1.6); z-index: 10;
            box-shadow: 0 0 18px currentColor;
        }
        .radar-dot-tooltip {
            display: none; position: absolute; z-index: 20;
            background: #0d1520; border: 1px solid rgba(103,232,249,0.45);
            border-radius: 6px; padding: 0.45rem 0.6rem;
            color: #effcff; font-size: 0.74rem; line-height: 1.45;
            white-space: nowrap; pointer-events: none;
            box-shadow: 0 8px 28px rgba(0,0,0,0.55);
        }
        .radar-dot:hover .radar-dot-tooltip { display: block; }
        .radar-legend {
            display: flex; flex-wrap: wrap; gap: 0.55rem; justify-content: center;
            margin-top: 0.4rem; position: relative; z-index: 1;
        }
        .radar-legend-item {
            display: flex; align-items: center; gap: 0.3rem;
            color: #9fb2c6; font-size: 0.7rem; font-weight: 700;
        }
        .radar-legend-dot {
            width: 0.55rem; height: 0.55rem; border-radius: 999px; flex-shrink: 0;
        }

        /* ═══════════════════════════════════════════
           Timeline
           ═══════════════════════════════════════════ */
        .timeline {
            position: relative; padding-left: 2rem; margin: 0.5rem 0 1rem;
        }
        .timeline::before {
            content: ""; position: absolute; left: 0.55rem; top: 0; bottom: 0;
            width: 2px; background: linear-gradient(180deg, rgba(103,232,249,0.45), rgba(103,232,249,0.08));
            border-radius: 1px;
        }
        .timeline-day {
            position: relative; margin-bottom: 1.2rem;
        }
        .timeline-day:last-child { margin-bottom: 0; }
        .timeline-node {
            position: absolute; left: -2rem; top: 0.35rem;
            width: 1.1rem; height: 1.1rem; border-radius: 999px;
            background: #0c1219; border: 2px solid #67e8f9;
            box-shadow: 0 0 10px rgba(103,232,249,0.35);
            z-index: 2;
        }
        .timeline-node-empty {
            border-color: rgba(255,255,255,0.2);
            box-shadow: none;
        }
        .timeline-date-label {
            color: #a9f4ff; font-size: 0.82rem; font-weight: 800;
            margin-bottom: 0.5rem; padding-top: 0.12rem;
        }
        .timeline-events {
            display: grid; gap: 0.45rem;
        }
        .timeline-event {
            background: #1a1a1a; border: 1px solid rgba(255,255,255,0.16);
            border-radius: 8px; overflow: hidden;
        }
        .timeline-event[open] {
            border-color: rgba(103,232,249,0.35);
            box-shadow: 0 0 24px rgba(103,232,249,0.08);
        }
        .timeline-event-importance-high { border-left: 4px solid #6ee7b7; }
        .timeline-event-importance-medium { border-left: 4px solid #f5c542; }
        .timeline-event-importance-low { border-left: 4px solid rgba(255,255,255,0.15); }
        .timeline-summary {
            display: flex; align-items: center; gap: 0.6rem; padding: 0.55rem 0.75rem;
            cursor: pointer; user-select: none;
            list-style: none !important;
        }
        .timeline-summary::-webkit-details-marker { display: none; }
        .timeline-summary::before {
            content: "▶"; font-size: 0.6rem; color: #67e8f9;
            transition: transform 0.2s; flex-shrink: 0;
        }
        .timeline-event[open] > .timeline-summary::before {
            transform: rotate(90deg);
        }
        .timeline-company {
            color: #ffffff; font-size: 0.8rem; font-weight: 850;
            white-space: nowrap; min-width: 0; flex-shrink: 0;
        }
        .timeline-title {
            color: #dde8f3; font-size: 0.86rem; font-weight: 700;
            overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
        }
        .timeline-detail {
            padding: 0.5rem 0.85rem 0.85rem; border-top: 1px solid rgba(255,255,255,0.06);
        }
        .timeline-detail-row {
            display: grid; grid-template-columns: repeat(3, minmax(0, 1fr));
            gap: 0.5rem; margin-bottom: 0.5rem;
        }
        .timeline-detail-block {
            background: rgba(255,255,255,0.025);
            border: 1px solid rgba(255,255,255,0.07);
            border-radius: 6px; padding: 0.5rem 0.6rem;
        }
        .timeline-detail-label {
            color: #9fb2c6; font-size: 0.7rem; font-weight: 800; margin-bottom: 0.15rem;
        }
        .timeline-detail-text {
            color: #eeeeee; font-size: 0.82rem; line-height: 1.55;
        }
        .timeline-empty {
            color: #8ea4b8; font-size: 0.82rem; padding: 0.3rem 0 0.3rem 0.2rem;
        }
        .timeline-meta {
            display: flex; flex-wrap: wrap; gap: 0.4rem; align-items: center;
            margin-bottom: 0.55rem;
        }
        .timeline-source a {
            color: #67e8f9; text-decoration: none; font-size: 0.76rem;
        }
        .timeline-source a:hover { text-decoration: underline; }

        /* ═══════════════════════════════════════════
           Skill Detail Card (expandable)
           ═══════════════════════════════════════════ */
        .skill-detail {
            background: linear-gradient(135deg, rgba(103,232,249,0.06), rgba(124,247,202,0.018)), #0f1823;
            border: 1px solid rgba(103,232,249,0.22); border-radius: 10px;
            padding: 1rem; margin-bottom: 0.8rem;
            scroll-margin-top: 1rem;
        }
        .skill-detail-header {
            display: flex; align-items: center; justify-content: space-between;
            flex-wrap: wrap; gap: 0.5rem; margin-bottom: 0.7rem;
        }
        .skill-detail-name {
            color: #ffffff; font-size: 1.05rem; font-weight: 850;
        }
        .skill-detail-name a { color: #ffffff; text-decoration: none; }
        .skill-detail-name a:hover { color: #a9f4ff; text-decoration: underline; }
        .skill-detail-metrics {
            display: flex; gap: 0.8rem; flex-wrap: wrap;
        }
        .skill-metric {
            color: #9fb2c6; font-size: 0.78rem; font-weight: 700;
        }
        .skill-metric strong { color: #effcff; }
        .skill-detail-grid {
            display: grid; grid-template-columns: 1fr 1fr;
            gap: 0.6rem; margin-top: 0.6rem;
        }
        .skill-detail-section {
            background: rgba(255,255,255,0.025);
            border: 1px solid rgba(255,255,255,0.07);
            border-radius: 6px; padding: 0.6rem 0.7rem;
        }
        .skill-detail-section.full { grid-column: 1 / -1; }
        .skill-detail-section-title {
            color: #67e8f9; font-size: 0.74rem; font-weight: 850; margin-bottom: 0.3rem;
        }
        .skill-detail-section-text {
            color: #c9d5e1; font-size: 0.82rem; line-height: 1.6;
        }
        .risk-warning {
            background: rgba(245,197,66,0.06); border: 1px solid rgba(245,197,66,0.22);
            border-radius: 6px; padding: 0.5rem 0.7rem; color: #f6dfa0;
            font-size: 0.78rem; line-height: 1.55; margin-top: 0.5rem;
        }
        .risk-warning::before { content: "⚠️ "; }

        @media (max-width: 900px) {
            .hero-grid,
            .analysis-grid,
            .briefing-triad,
            .loading-steps {
                grid-template-columns: 1fr;
            }

            .hero-shell .hero-title {
                font-size: 1.55rem !important;
            }

            .block-container {
                padding-top: 1.4rem;
            }

            .handoff-stage {
                grid-template-columns: 86px 1fr 86px;
            }

            .mac-node {
                height: 64px;
            }

            .briefing-paper-header {
                display: block;
            }

            .briefing-meta {
                margin-top: 0.45rem;
                text-align: left;
            }

            .radar-chart-area { height: 260px; }
            .timeline { padding-left: 1.5rem; }
            .timeline-node { left: -1.5rem; width: 0.9rem; height: 0.9rem; }
            .timeline-detail-row {
                grid-template-columns: 1fr;
            }
            .skill-detail-grid {
                grid-template-columns: 1fr;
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


def compact_html(markup: str) -> str:
    """Remove Markdown-triggering indentation from HTML snippets."""
    return "\n".join(line.strip() for line in dedent(markup).strip().splitlines())


def render_card_columns(cards: list[str], *, columns: int = 2) -> None:
    """Render HTML cards one by one so Streamlit never treats later cards as code."""
    if not cards:
        return
    column_count = min(columns, len(cards))
    for start_index in range(0, len(cards), column_count):
        row_cards = cards[start_index : start_index + column_count]
        layout_columns = st.columns(len(row_cards))
        for column, card in zip(layout_columns, row_cards):
            with column:
                st.markdown(card, unsafe_allow_html=True)


def render_update_card(company_name: str, update: dict[str, str]) -> None:
    source_title = html.escape(update.get("source_title") or "来源")
    source_url = html.escape(update.get("source_url") or "")
    source_html = (
        f'<a href="{source_url}" target="_blank" rel="noopener noreferrer">{source_title}</a>'
        if source_url
        else source_title
    )

    importance = html.escape(update.get("importance", "medium"))
    importance_score = html.escape(update.get("importance_score", "3"))
    importance_class = f"confidence-{importance}" if importance in {"high", "medium", "low"} else "confidence-medium"
    importance_reason = html.escape(update.get("importance_reason", ""))

    importance_border_class = f"intel-card-importance-{importance}" if importance in {"high", "medium", "low"} else "intel-card-importance-medium"
    st.markdown(
        f"""
        <article class="intel-card {importance_border_class}">
            <div class="intel-card-inner">
                <div class="card-topline">
                    <div class="company-name">{html.escape(company_name)}</div>
                    <div class="card-meta">
                        <span class="date-chip">{html.escape(update.get("date", "unknown"))}</span>
                        <span class="confidence-chip {importance_class}">重要度 {importance.upper()} · {importance_score}/5</span>
                    </div>
                </div>
                <div class="update-title">{html.escape(update.get("title", "未命名动态"))}</div>
                <div class="source-line">{source_html}</div>
                <div class="importance-reason">{importance_reason}</div>
                <div class="analysis-grid">
                    <section class="analysis-block">
                        <div class="analysis-label">💡 发生了什么</div>
                        <div class="analysis-text">{html.escape(update.get("what_happened", ""))}</div>
                    </section>
                    <section class="analysis-block">
                        <div class="analysis-label">🎯 为什么现在做</div>
                        <div class="analysis-text">{html.escape(update.get("why_now", ""))}</div>
                    </section>
                    <section class="analysis-block">
                        <div class="analysis-label">⚡ 对竞品意味着什么</div>
                        <div class="analysis-text">{html.escape(update.get("competitive_signal", ""))}</div>
                    </section>
                </div>
            </div>
        </article>
        """,
        unsafe_allow_html=True,
    )


def render_comparison_view(report: dict[str, object]) -> None:
    rows = build_comparison_rows(report)
    cards = []
    for row in rows:
        importance = html.escape(row.get("importance", "medium"))
        importance_class = f"confidence-{importance}" if importance in {"high", "medium", "low"} else "confidence-medium"
        importance_border_class = f"comparison-card-importance-{importance}" if importance in {"high", "medium", "low"} else "comparison-card-importance-low"
        cards.append(
            compact_html(
                f"""
            <article class="comparison-card {importance_border_class}">
                <div class="comparison-company">{html.escape(row.get("company", ""))}</div>
                <span class="comparison-theme">{html.escape(row.get("strategic_theme", "未分类"))}</span>
                <div class="comparison-title">{html.escape(row.get("title", ""))}</div>
                <span class="confidence-chip {importance_class}">重要度 {importance.upper()} · {html.escape(row.get("importance_score", "3"))}/5</span>
                <div class="comparison-copy"><strong>🎯 为什么现在做：</strong>{html.escape(row.get("why_now", ""))}</div>
                <div class="comparison-copy"><strong>⚡ 竞争信号：</strong>{html.escape(row.get("competitive_signal", ""))}</div>
            </article>
            """
            )
        )

    render_card_columns(cards, columns=3)


def render_transfer_loader(title: str, subtitle: str) -> str:
    return compact_html(
        f"""
        <section class="handoff-loader">
            <div class="handoff-title">{html.escape(title)}</div>
            <div class="handoff-copy">{html.escape(subtitle)}</div>
            <div class="handoff-stage">
                <div class="mac-node mac-node-left"></div>
                <div class="transfer-lane">
                    <span class="transfer-wave"></span>
                    <span class="transfer-dot"></span>
                    <span class="transfer-dot"></span>
                    <span class="transfer-dot"></span>
                </div>
                <div class="mac-node mac-node-right"></div>
            </div>
            <div class="loading-steps">
                <div class="loading-step">检索公开信号</div>
                <div class="loading-step">压缩产品动作</div>
                <div class="loading-step">生成竞争判断</div>
            </div>
        </section>
        """
    )


def render_search_loader(title: str, subtitle: str) -> str:
    return compact_html(
        f"""
        <section class="search-loader">
            <div class="handoff-title">{html.escape(title)}</div>
            <div class="handoff-copy">{html.escape(subtitle)}</div>
            <div class="search-screen">
                <div class="search-grid"></div>
            </div>
            <div class="loading-steps">
                <div class="loading-step">点亮搜索窗口</div>
                <div class="loading-step">捕捉产品信号</div>
                <div class="loading-step">展开战略光晕</div>
            </div>
        </section>
        """
    )


def render_radar_loader(title: str, subtitle: str) -> str:
    return compact_html(
        f"""
        <section class="radar-loader">
            <div class="handoff-title">{html.escape(title)}</div>
            <div class="handoff-copy">{html.escape(subtitle)}</div>
            <div class="radar-stage">
                <div class="radar-dish">
                    <span class="radar-ping radar-ping-one"></span>
                    <span class="radar-ping radar-ping-two"></span>
                    <span class="radar-ping radar-ping-three"></span>
                </div>
            </div>
            <div class="loading-steps">
                <div class="loading-step">扫描 GitHub 信号</div>
                <div class="loading-step">锁定增长仓库</div>
                <div class="loading-step">生成使用场景</div>
            </div>
        </section>
        """
    )


def render_copy_widget(markdown_text: str, button_label: str = "复制简报") -> None:
    js_value = json.dumps(markdown_text)
    safe_button_label = html.escape(button_label)
    components.html(
        f"""
        <div class="copy-panel">
            <button id="copyBriefing">{safe_button_label}</button>
            <span id="copyStatus">复制的是 Markdown 版本，适合粘贴到 Notion、飞书或 GitHub。</span>
            <textarea id="briefingText" style="position:absolute;left:-9999px;top:-9999px;">{html.escape(markdown_text)}</textarea>
        </div>
        <style>
            .copy-panel {{
                align-items:center;background:#111923;border:1px solid rgba(103,232,249,.20);
                border-radius:8px;display:flex;gap:.7rem;padding:.75rem;
                font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;
            }}
            .copy-panel button {{
                background:linear-gradient(135deg,#67e8f9,#7cf7ca);border:0;border-radius:6px;
                color:#031015;cursor:pointer;font-weight:850;padding:.62rem .85rem;
            }}
            .copy-panel span {{ color:#b8c7d6;font-size:.82rem; }}
        </style>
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
        height=82,
    )


def render_product_report_sheet(report: dict[str, object]) -> None:
    summary = report.get("executive_summary", []) or []
    st.markdown(
        compact_html(
            f"""
            <section class="briefing-paper">
                <div class="briefing-paper-header">
                    <div>
                        <div class="briefing-kicker">📰 WEEKLY BRIEFING</div>
                        <div class="briefing-title">本周 AI 产品情报简报</div>
                    </div>
                    <div class="briefing-meta">
                        📅 生成日期：{html.escape(str(report.get("generated_at", "")))}<br>
                        📡 追踪窗口：{html.escape(str(report.get("period", "过去 7 天")))}
                    </div>
                </div>
            </section>
            """
        ),
        unsafe_allow_html=True,
    )
    if summary:
        summary_items = "".join(
            f'<div class="summary-item-numbered"><span class="summary-marker">{i}</span>{html.escape(str(item))}</div>'
            for i, item in enumerate(summary, start=1)
        )
        st.markdown(
            compact_html(
                f"""
                <section class="briefing-paper">
                    <div class="briefing-kicker">📊 EXECUTIVE SUMMARY</div>
                    <div class="briefing-summary">{summary_items}</div>
                </section>
                """
            ),
            unsafe_allow_html=True,
        )

    for company in report.get("companies", []):
        updates = company.get("updates", []) or []
        update_blocks = []
        if updates:
            for update in updates:
                importance = str(update.get("importance", "medium")).lower()
                importance = importance if importance in {"high", "medium", "low"} else "medium"
                update_blocks.append(
                    compact_html(
                        f"""
                        <div class="briefing-update briefing-update-{importance}">
                            <div class="briefing-update-title">{html.escape(str(update.get("title", "未命名动态")))}</div>
                            <div class="briefing-update-meta">
                                📅 {html.escape(str(update.get("date", "unknown")))} · 重要度 {html.escape(importance.upper())} · {html.escape(str(update.get("importance_score", "3")))}/5
                            </div>
                            <div class="briefing-triad">
                                <div class="briefing-note"><strong>💡 发生了什么</strong>{html.escape(str(update.get("what_happened", "")))}</div>
                                <div class="briefing-note"><strong>🎯 为什么现在做</strong>{html.escape(str(update.get("why_now", "")))}</div>
                                <div class="briefing-note"><strong>⚡ 竞争信号</strong>{html.escape(str(update.get("competitive_signal", "")))}</div>
                            </div>
                        </div>
                        """
                    )
                )
        else:
            update_blocks.append(
                '<div class="briefing-note">📭 过去 7 天暂无高置信产品动态。</div>'
            )

        st.markdown(
            compact_html(
                f"""
                <section class="briefing-company">
                    <div class="briefing-company-title">🏢 {html.escape(str(company.get("name", "Unknown")))}</div>
                    {"".join(update_blocks)}
                </section>
                """
            ),
            unsafe_allow_html=True,
        )


def render_skill_report_sheet(report: dict[str, object]) -> None:
    summary_items = "".join(
        f'<div class="summary-item-numbered"><span class="summary-marker">{i}</span>{html.escape(str(item))}</div>'
        for i, item in enumerate(report.get("summary", []), start=1)
    )
    st.markdown(
        compact_html(
            f"""
            <section class="briefing-paper">
                <div class="briefing-paper-header">
                    <div>
                        <div class="briefing-kicker">📡 SKILL RADAR REPORT</div>
                        <div class="briefing-title">Codex / Claude Code Skill 雷达报告</div>
                    </div>
                    <div class="briefing-meta">
                        🎯 {html.escape(str(report.get("target", "")))}<br>
                        📊 {html.escape(str(report.get("trend", "")))} · {html.escape(str(report.get("period", "")))}
                    </div>
                </div>
                <div class="briefing-summary">{summary_items}</div>
            </section>
            """
        ),
        unsafe_allow_html=True,
    )


# ═══════════════════════════════════════════════════════════
#  Radar Scatter + Skill Detail
# ═══════════════════════════════════════════════════════════

CATEGORY_COLORS = {
    "Commands": ("#67e8f9", "rgba(103,232,249,0.55)"),
    "Skills": ("#c4b5fd", "rgba(196,181,253,0.55)"),
    "Agent Workflow": ("#6ee7b7", "rgba(110,231,183,0.55)"),
    "MCP Server": ("#f5c542", "rgba(245,197,66,0.55)"),
    "Tool Template": ("#60a5fa", "rgba(96,165,250,0.55)"),
    "Prompt Library": ("#f472b6", "rgba(244,114,182,0.55)"),
    "Other": ("#a8b7c7", "rgba(168,183,199,0.45)"),
}
DEFAULT_CAT_COLOR = ("#a8b7c7", "rgba(168,183,199,0.45)")


def _parse_days_ago(updated_at: str, today: str = "") -> int:
    """Estimate days since last update from ISO timestamp."""
    try:
        from datetime import date, datetime
        if today:
            ref = datetime.strptime(today, "%Y-%m-%d").date()
        else:
            ref = date.today()
        dt = datetime.strptime(str(updated_at)[:10], "%Y-%m-%d").date()
        return max(0, (ref - dt).days)
    except Exception:
        return 15


def render_radar_scatter(
    repositories: list[dict[str, object]],
    generated_at: str = "",
) -> str:
    """Render a CSS-positioned scatter chart of skill repositories."""
    if not repositories:
        return '<div class="radar-chart-shell" style="text-align:center;color:#8ea4b8;padding:3rem;">📡 暂无数据点，请调整雷达设置后重新生成。</div>'

    max_stars = max(int(r.get("stars", 0)) for r in repositories) or 1
    min_stars = min(int(r.get("stars", 0)) for r in repositories)
    star_range = max_stars - min_stars or 1
    max_days = max(_parse_days_ago(str(r.get("updated_at", "")), generated_at) for r in repositories) or 30

    dots = []
    for i, repo in enumerate(repositories):
        stars = int(repo.get("stars", 0))
        days_ago = _parse_days_ago(str(repo.get("updated_at", "")), generated_at)
        # X: recency -> more recent = further right. 0 days = 90%, max_days = 8%
        x_pct = 8 + (1 - min(days_ago / max(max_days, 1), 1)) * 82
        # Y: log-scale feel. higher stars = higher on chart (smaller Y%)
        log_stars = __import__("math").log(max(stars, 1))
        log_max = __import__("math").log(max(max_stars, 2))
        y_pct = 8 + (1 - log_stars / max(log_max, 0.1)) * 78
        # Size from forks
        forks = int(repo.get("forks", 0))
        size = 8 + min(forks / 50, 1) * 14

        category = str(repo.get("category", "Other"))
        color, glow = CATEGORY_COLORS.get(category, DEFAULT_CAT_COLOR)
        name = html.escape(str(repo.get("full_name", "?")))
        desc = html.escape((str(repo.get("description", "")) or "暂无描述")[:60])
        dots.append(f"""<a href="#skill-{i}" style="text-decoration:none;">
            <div class="radar-dot" style="left:{x_pct:.1f}%;top:{y_pct:.1f}%;width:{size:.0f}px;height:{size:.0f}px;background:{color};box-shadow:0 0 {size/2:.0f}px {glow};">
                <div class="radar-dot-tooltip" style="left:{size+6:.0f}px;top:50%;transform:translateY(-50%);">
                    <strong>{name}</strong><br>
                    ⭐{stars} · 🕐{days_ago}天前<br>
                    {desc}
                </div>
            </div>
        </a>""")

    # Legend
    categories_seen = set()
    for repo in repositories:
        categories_seen.add(str(repo.get("category", "Other")))
    legend_items = []
    for cat in categories_seen:
        color, _ = CATEGORY_COLORS.get(cat, DEFAULT_CAT_COLOR)
        legend_items.append(f'<span class="radar-legend-item"><span class="radar-legend-dot" style="background:{color};"></span>{html.escape(cat)}</span>')

    return f"""<div class="radar-chart-shell">
        <div style="display:flex;justify-content:space-between;align-items:center;padding:0 0.3rem;">
            <span style="color:#8ea4b8;font-size:0.72rem;font-weight:700;">📡 雷达扫描 — {len(repositories)} 个信号点</span>
            <div class="radar-legend">{''.join(legend_items)}</div>
        </div>
        <div class="radar-chart-area">
            <span class="radar-axis-label radar-axis-y">Stars →</span>
            <span class="radar-axis-label radar-axis-x">← 近期更新 &nbsp;|&nbsp; 较早更新 →</span>
            {''.join(dots)}
        </div>
    </div>"""


def render_skill_detail(repo: dict[str, object], index: int) -> str:
    """Render an expandable skill detail card targeted by radar dot clicks."""
    fit_text = str(repo.get("fit", ""))
    fit_class = _fit_badge_class(fit_text)
    usage_html = _format_usage_steps(str(repo.get("usage", "")))
    risk = html.escape(str(repo.get("risk_notes", "")))
    return f"""<div class="skill-detail" id="skill-{index}">
        <div class="skill-detail-header">
            <div class="skill-detail-name">
                <a href="{html.escape(str(repo.get('html_url', '')))}" target="_blank" rel="noopener noreferrer">
                    {html.escape(str(repo.get('full_name', '?')))}
                </a>
            </div>
            <span class="fit-badge {fit_class}">{html.escape(fit_text)}</span>
        </div>
        <div class="skill-detail-metrics">
            <span class="skill-metric">⭐ <strong>{html.escape(str(repo.get('stars', 0)))}</strong></span>
            <span class="skill-metric">🍴 <strong>{html.escape(str(repo.get('forks', 0)))}</strong></span>
            <span class="skill-metric">📝 <strong>{html.escape(str(repo.get('language', '?')))}</strong></span>
            <span class="skill-metric">🕐 <strong>{html.escape(str(repo.get('updated_at', '?')))}</strong></span>
        </div>
        <div style="color:#c9d5e1;font-size:0.88rem;line-height:1.6;margin-bottom:0.6rem;">
            {html.escape(str(repo.get('description', '暂无描述')))}
        </div>
        <div class="skill-detail-grid">
            <div class="skill-detail-section">
                <div class="skill-detail-section-title">📖 使用方法</div>
                <div class="usage-steps">{usage_html}</div>
            </div>
            <div class="skill-detail-section">
                <div class="skill-detail-section-title">🎯 适用场景</div>
                <div class="skill-detail-section-text">{html.escape(str(repo.get('use_cases', '')))}</div>
                <div class="skill-detail-section-title" style="margin-top:0.55rem;">🏷️ Topics</div>
                <div class="skill-detail-section-text">{html.escape(' · '.join(str(t) for t in repo.get('topics', [])[:6]) or '无')}</div>
            </div>
        </div>
        <div class="risk-warning">{risk}</div>
    </div>"""


# ═══════════════════════════════════════════════════════════
#  Timeline View
# ═══════════════════════════════════════════════════════════

def _build_timeline(report: dict[str, object]) -> list[dict[str, object]]:
    """Collect all updates from all companies, group by date, sort desc."""
    from collections import defaultdict
    by_date: dict[str, list[dict[str, object]]] = defaultdict(list)
    for company in report.get("companies", []) or []:
        company_name = str(company.get("name", "Unknown"))
        for update in company.get("updates", []) or []:
            date_key = str(update.get("date", "unknown"))
            by_date[date_key].append({
                "company": company_name,
                "update": update,
            })
    # Sort dates descending, with "unknown" at the end
    sorted_dates = sorted(
        (d for d in by_date if d != "unknown"),
        reverse=True,
    )
    if "unknown" in by_date:
        sorted_dates.append("unknown")
    return [{"date": d, "events": by_date[d]} for d in sorted_dates]


def render_timeline_view(report: dict[str, object]) -> None:
    """Render product intelligence company updates as an interactive timeline."""
    days = _build_timeline(report)
    if not days:
        st.markdown(
            '<div class="timeline-empty">📭 暂无时间线数据。</div>',
            unsafe_allow_html=True,
        )
        return

    st.markdown('<div class="timeline">', unsafe_allow_html=True)
    for day in days:
        date_str = html.escape(str(day["date"]))
        events = day["events"]
        has_known_date = date_str != "unknown"
        node_class = "timeline-node" if has_known_date else "timeline-node timeline-node-empty"
        st.markdown(
            f"""<div class="timeline-day">
                <div class="{node_class}"></div>
                <div class="timeline-date-label">{'📅 ' if has_known_date else ''}{date_str}</div>
                <div class="timeline-events">""",
            unsafe_allow_html=True,
        )
        for event in events:
            company_name = html.escape(str(event["company"]))
            update = event["update"]
            importance = str(update.get("importance", "medium")).lower()
            importance = importance if importance in {"high", "medium", "low"} else "medium"
            title = html.escape(str(update.get("title", "未命名动态")))
            source_title = html.escape(str(update.get("source_title", "") or "来源"))
            source_url = html.escape(str(update.get("source_url", "") or ""))
            source_html = f'<a href="{source_url}" target="_blank" rel="noopener noreferrer">{source_title}</a>' if source_url else source_title
            importance_display = importance.upper()
            score = html.escape(str(update.get("importance_score", "3")))
            reason = html.escape(str(update.get("importance_reason", "")))
            what = html.escape(str(update.get("what_happened", "")))
            why = html.escape(str(update.get("why_now", "")))
            signal = html.escape(str(update.get("competitive_signal", "")))

            st.markdown(
                f"""<details class="timeline-event timeline-event-importance-{importance}">
                    <summary class="timeline-summary">
                        <span class="timeline-company">{company_name}</span>
                        <span class="timeline-title">{title}</span>
                        <span class="confidence-chip confidence-{importance}" style="margin-left:auto;flex-shrink:0;">{importance_display} · {score}/5</span>
                    </summary>
                    <div class="timeline-detail">
                        <div class="timeline-meta">
                            <span class="timeline-source">{source_html}</span>
                            <span class="confidence-chip confidence-{importance}" style="font-size:0.68rem;">重要度 {importance_display} · {score}/5</span>
                        </div>
                        <div style="color:#9fb2c6;font-size:0.78rem;margin-bottom:0.55rem;">{reason}</div>
                        <div class="timeline-detail-row">
                            <div class="timeline-detail-block">
                                <div class="timeline-detail-label">💡 发生了什么</div>
                                <div class="timeline-detail-text">{what}</div>
                            </div>
                            <div class="timeline-detail-block">
                                <div class="timeline-detail-label">🎯 为什么现在做</div>
                                <div class="timeline-detail-text">{why}</div>
                            </div>
                            <div class="timeline-detail-block">
                                <div class="timeline-detail-label">⚡ 竞争信号</div>
                                <div class="timeline-detail-text">{signal}</div>
                            </div>
                        </div>
                    </div>
                </details>""",
                unsafe_allow_html=True,
            )
        st.markdown('</div></div>', unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)


def render_product_intelligence_view(
    *,
    report: dict[str, object] | None,
    selected_companies: list[str],
) -> None:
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

    if not report:
        st.markdown(
            """
            <div class="empty-state">
                <div class="empty-kicker">READY</div>
                <div class="empty-title">等待生成今日情报</div>
                <div class="empty-copy">情报卡片会在这里按公司展开，并把事实、战略推测和竞品信号分层呈现。</div>
                <div class="empty-preview analysis-grid">
                    <section class="analysis-block">
                        <div class="analysis-label">发生了什么</div>
                        <div class="analysis-text">一句话压缩产品动作和来源事实。</div>
                    </section>
                    <section class="analysis-block">
                        <div class="analysis-label">为什么现在做</div>
                        <div class="analysis-text">推测公司当前的战略窗口和产品动机。</div>
                    </section>
                    <section class="analysis-block">
                        <div class="analysis-label">对竞品意味着什么</div>
                        <div class="analysis-text">判断这个动作会挤压谁、强化什么战场。</div>
                    </section>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        return

    st.markdown(
        f"""
        <div class="meta-row">
            <span class="pill">生成日期：{html.escape(str(report.get("generated_at", "")))}</span>
            <span class="pill">追踪窗口：{html.escape(str(report.get("period", "过去 7 天")))}</span>
            <span class="pill">公司数：{len(report.get("companies", []))}</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    summary = report.get("executive_summary", [])
    if summary:
        st.markdown('<div class="section-title">📊 总览</div>', unsafe_allow_html=True)
        summary_items = "".join(
            f'<div class="summary-item">{html.escape(str(item))}</div>' for item in summary
        )
        st.markdown(
            f'<section class="summary-panel">{summary_items}</section>',
            unsafe_allow_html=True,
        )

    st.markdown('<div class="section-title">🔍 对比视图</div>', unsafe_allow_html=True)
    render_comparison_view(report)

    st.markdown('<div class="section-title">🏢 公司动态</div>', unsafe_allow_html=True)

    # View mode toggle for company updates
    view_mode = st.radio(
        "展示方式",
        options=["卡片视图", "时间线视图"],
        horizontal=True,
        label_visibility="collapsed",
        key="intel_view_mode",
        index=0,
    )

    if view_mode == "时间线视图":
        render_timeline_view(report)
    else:
        for company in report.get("companies", []):
            updates = company.get("updates", [])
            if not updates:
                st.markdown(
                    f"""
                    <article class="intel-card">
                        <div class="intel-card-inner">
                            <div class="card-topline">
                                <div class="company-name">{html.escape(str(company.get("name", "")))}</div>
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
                render_update_card(str(company.get("name", "")), update)

    st.markdown('<div class="section-title">📰 本周 AI 产品情报简报</div>', unsafe_allow_html=True)
    render_product_report_sheet(report)
    markdown_text = format_markdown_briefing(report)
    render_copy_widget(markdown_text)
    st.download_button(
        "下载 Markdown",
        data=markdown_text,
        file_name="ai_product_intelligence_briefing.md",
        mime="text/markdown",
        use_container_width=True,
    )


def _format_usage_steps(usage_text: str) -> str:
    """Convert a paragraph-style usage string into numbered step HTML."""
    cleaned = str(usage_text or "").strip()
    if not cleaned:
        return '<div class="usage-step"><span class="usage-step-num">1</span><span class="usage-step-text">阅读 README 后引入项目工作流。</span></div>'
    sentences = [s.strip() for s in cleaned.replace("；", "。").replace("，", "。").split("。") if s.strip()]
    if len(sentences) <= 1:
        return f'<div class="usage-step"><span class="usage-step-num">1</span><span class="usage-step-text">{html.escape(cleaned)}</span></div>'
    return "\n".join(
        f'<div class="usage-step"><span class="usage-step-num">{i}</span><span class="usage-step-text">{html.escape(s)}。</span></div>'
        for i, s in enumerate(sentences, start=1)
    )


def _fit_badge_class(fit_text: str) -> str:
    """Map a fit label to a CSS badge class."""
    lowered = str(fit_text or "").lower()
    if "codex" in lowered and "claude" in lowered:
        return "fit-general"
    if "codex" in lowered:
        return "fit-codex"
    if "claude" in lowered:
        return "fit-claude"
    return "fit-general"


def render_skill_repo_card(index: int, repo: dict[str, object]) -> str:
    topics = " · ".join(str(topic) for topic in repo.get("topics", [])[:5]) or "无"
    fit_text = str(repo.get("fit", "Agent Workflow"))
    fit_class = _fit_badge_class(fit_text)
    usage_html = _format_usage_steps(str(repo.get("usage", "")))
    return compact_html(
        f"""
        <article class="repo-card">
            <div class="repo-topline">
                <span class="repo-rank">NO. {index}</span>
                <span class="fit-badge {fit_class}">{html.escape(fit_text)}</span>
            </div>
            <div class="repo-name">
                <a href="{html.escape(str(repo.get("html_url", "")))}" target="_blank" rel="noopener noreferrer">
                    {html.escape(str(repo.get("full_name", "unknown/repo")))}
                </a>
            </div>
            <div class="repo-metrics">
                ⭐ {html.escape(str(repo.get("stars", 0)))} · 🍴 {html.escape(str(repo.get("forks", 0)))} · {html.escape(str(repo.get("language", "Unknown")))}<br>
                🕐 最近更新 {html.escape(str(repo.get("updated_at", "")))}
            </div>
            <div class="repo-desc">{html.escape(str(repo.get("description", "暂无描述")))}</div>
            <div class="repo-field"><strong>🎯 适用场景：</strong>{html.escape(str(repo.get("use_cases", "")))}</div>
            <div class="repo-field"><strong>📖 使用方法：</strong></div>
            <div class="usage-steps">{usage_html}</div>
            <div class="repo-field"><strong>🏷️ Topics：</strong>{html.escape(topics)}</div>
        </article>
    """
    )


def render_skill_radar_view() -> None:
    st.markdown(
        """
        <section class="hero-shell">
            <div class="eyebrow">GITHUB SKILL RADAR</div>
            <h1 class="hero-title">Codex / Claude Code Skill 雷达</h1>
            <p class="subtitle">从 GitHub 公开仓库里找最热或近期增长明显的 Codex、Claude Code skill/commands/agent workflow，并整理使用场景和接入方法。</p>
            <div class="hero-grid">
                <div class="hero-stat">
                    <div class="stat-label">数据源</div>
                    <div class="stat-value">GitHub Search</div>
                </div>
                <div class="hero-stat">
                    <div class="stat-label">关注对象</div>
                    <div class="stat-value">Codex / Claude Code</div>
                </div>
                <div class="hero-stat">
                    <div class="stat-label">输出格式</div>
                    <div class="stat-value">雷达卡片 + Markdown 报告</div>
                </div>
            </div>
        </section>
        """,
        unsafe_allow_html=True,
    )

    st.markdown('<div class="section-title">🎛️ 雷达设置</div>', unsafe_allow_html=True)
    column_target, column_trend, column_days, column_limit = st.columns([1.1, 1, 1, 1])
    with column_target:
        target_labels = {label: key for key, label in TARGET_OPTIONS.items()}
        target_label = st.selectbox(
            "追踪对象",
            options=list(target_labels),
            index=0,
            key="skill_target_label",
        )
        target = target_labels[target_label]
    with column_trend:
        trend_labels = {label: key for key, label in TREND_OPTIONS.items()}
        trend_label = st.selectbox(
            "榜单类型",
            options=list(trend_labels),
            index=list(trend_labels).index("Star 飙升"),
            key="skill_trend_label",
        )
        trend = trend_labels[trend_label]
    with column_days:
        days = st.slider("时间窗口", min_value=7, max_value=90, value=30, step=7)
    with column_limit:
        limit = st.slider("报告数量", min_value=3, max_value=12, value=8, step=1)

    with st.expander("GitHub 连接设置", expanded=False):
        github_token_input = st.text_input(
            "GitHub Token（可选）",
            value="",
            type="password",
            placeholder="ghp_... 或 github_pat_...",
            help="用于提高 GitHub Search API 稳定性；留空则使用公共额度。",
            key="github_token_input",
        )
        github_token = github_token_input.strip() or env_github_token
        st.session_state.github_token = github_token
        if github_token:
            st.caption("已启用 GitHub Token，请求会使用认证额度。")
        else:
            st.caption("未填写 Token 时使用 GitHub 公共搜索额度；如果遇到 403，可稍后重试或填写 Token。")

    generate_skill_report = st.button(
        "生成 Skill 雷达报告",
        type="primary",
        use_container_width=True,
    )

    if generate_skill_report:
        loading_placeholder = st.empty()
        skill_error_message = ""
        with loading_placeholder.container():
            with st.status("正在扫描 GitHub Skill 信号...", expanded=True) as status:
                st.markdown(
                    render_radar_loader(
                        "正在扫描 GitHub Skill 信号",
                        "雷达正在扫过 Codex / Claude Code 相关仓库，锁定热度、增长和可复用场景。",
                    ),
                    unsafe_allow_html=True,
                )
                try:
                    repositories = fetch_skill_repositories(
                        target=target,
                        trend=trend,
                        days=days,
                        limit=limit,
                        github_token=github_token,
                    )
                    st.session_state.skill_report = build_skill_report(
                        repositories=repositories,
                        target=target,
                        trend=trend,
                        days=days,
                    )
                    status.update(label="Skill 雷达扫描完成", state="complete", expanded=False)
                except Exception as exc:
                    st.session_state.pop("skill_report", None)
                    status.update(label="GitHub 检索失败", state="error", expanded=True)
                    skill_error_message = format_github_error_message(exc)
        if skill_error_message:
            st.error(skill_error_message)
        else:
            loading_placeholder.empty()

    report = st.session_state.get("skill_report")
    if not report:
        st.markdown(
            """
            <div class="empty-state">
                <div class="empty-kicker">READY</div>
                <div class="empty-title">等待生成 Skill 雷达</div>
                <div class="empty-copy">这里会输出 GitHub 上值得关注的 Codex / Claude Code skill、commands 和 agent workflow，并说明适用场景、使用方法和风险边界。</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        return

    st.markdown(
        f"""
        <div class="meta-row">
            <span class="pill">生成日期：{html.escape(str(report.get("generated_at", "")))}</span>
            <span class="pill">范围：{html.escape(str(report.get("target", "")))}</span>
            <span class="pill">榜单：{html.escape(str(report.get("trend", "")))} · {html.escape(str(report.get("period", "")))}</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown('<div class="section-title">📈 趋势摘要</div>', unsafe_allow_html=True)
    summary_items = "".join(
        f'<div class="summary-item-numbered"><span class="summary-marker">{i}</span>{html.escape(str(item))}</div>'
        for i, item in enumerate(report.get("summary", []), start=1)
    )
    st.markdown(
        f'<section class="summary-panel">{summary_items}</section>',
        unsafe_allow_html=True,
    )

    # ── Filters for repositories ──
    all_repos = report.get("repositories", []) or []
    all_categories = sorted({str(r.get("category", "Other")) for r in all_repos})
    all_languages = sorted({str(r.get("language", "Unknown")) for r in all_repos if r.get("language")})
    all_use_cases_raw: set[str] = set()
    for r in all_repos:
        for case in str(r.get("use_cases", "")).split("、"):
            case = case.strip()
            if case:
                all_use_cases_raw.add(case)
    all_use_cases = sorted(all_use_cases_raw)

    filter_col1, filter_col2, filter_col3 = st.columns(3)
    with filter_col1:
        selected_category = st.selectbox(
            "内容类型", options=["全部"] + all_categories,
            key="skill_filter_category",
        )
    with filter_col2:
        selected_usecase = st.selectbox(
            "使用场景", options=["全部"] + all_use_cases,
            key="skill_filter_usecase",
        )
    with filter_col3:
        selected_lang = st.selectbox(
            "语言", options=["全部"] + all_languages,
            key="skill_filter_lang",
        )

    # Apply filters
    filtered_repos = all_repos
    if selected_category != "全部":
        filtered_repos = [r for r in filtered_repos if str(r.get("category", "")) == selected_category]
    if selected_usecase != "全部":
        filtered_repos = [r for r in filtered_repos if selected_usecase in str(r.get("use_cases", ""))]
    if selected_lang != "全部":
        filtered_repos = [r for r in filtered_repos if str(r.get("language", "")) == selected_lang]

    st.markdown('<div class="section-title">📦 候选项目</div>', unsafe_allow_html=True)

    # View mode toggle
    skill_view_mode = st.radio(
        "展示方式",
        options=["网格视图", "雷达视图"],
        horizontal=True,
        label_visibility="collapsed",
        key="skill_view_mode",
        index=0,
    )

    if skill_view_mode == "雷达视图" and filtered_repos:
        # Render radar scatter chart
        st.markdown(
            render_radar_scatter(filtered_repos, str(report.get("generated_at", ""))),
            unsafe_allow_html=True,
        )
        # Render detail cards below radar
        st.markdown('<div style="margin-top:0.5rem;">', unsafe_allow_html=True)
        for i, repo in enumerate(filtered_repos):
            st.markdown(render_skill_detail(repo, i), unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)
    else:
        # Original grid view
        repo_cards = [
            render_skill_repo_card(index, repo)
            for index, repo in enumerate(filtered_repos, start=1)
        ]
        if repo_cards:
            render_card_columns(repo_cards, columns=2)
        else:
            st.markdown(
                '<div class="timeline-empty">📭 当前筛选条件下没有匹配的项目。</div>',
                unsafe_allow_html=True,
            )

    if report.get("methodology"):
        st.markdown(
            f"""
            <div style="margin-bottom:0.85rem;">
                <div class="methodology-note">{html.escape(str(report.get("methodology", "")))}</div>
                <div class="methodology-note" style="margin-top:0.4rem;">⚠️ Star 和搜索结果只代表公开 GitHub 信号，引入任何 skill/command 前建议先审查 README、脚本内容和权限边界。</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown('<div class="section-title">📡 最新 Skill 雷达报告</div>', unsafe_allow_html=True)
    render_skill_report_sheet(report)
    markdown_text = format_skill_markdown_report(report)
    render_copy_widget(markdown_text, button_label="复制报告")
    st.download_button(
        "下载 Skill 报告",
        data=markdown_text,
        file_name="codex_claude_skill_radar.md",
        mime="text/markdown",
        use_container_width=True,
    )


inject_css()

env_file_values = dotenv_values(".env")
env_provider = env_file_values.get("API_PROVIDER") or DEFAULT_PROVIDER
env_api_key = (env_file_values.get("API_KEY") or env_file_values.get("OPENAI_API_KEY") or "").strip()
env_model = env_file_values.get("API_MODEL") or env_file_values.get("OPENAI_MODEL")
env_base_url = env_file_values.get("API_BASE_URL") or env_file_values.get("OPENAI_BASE_URL")
env_github_token = (env_file_values.get("GITHUB_TOKEN") or "").strip()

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
    provider_labels = {
        config["label"]: provider_key for provider_key, config in PROVIDER_OPTIONS.items()
    }
    provider_label_options = list(provider_labels)
    provider_default_label = PROVIDER_OPTIONS.get(env_provider, PROVIDER_OPTIONS[DEFAULT_PROVIDER])["label"]
    provider_label = st.selectbox(
        "API 服务商",
        options=provider_label_options,
        index=provider_label_options.index(provider_default_label),
    )
    provider = provider_labels[provider_label]
    provider_config = PROVIDER_OPTIONS[provider]
    provider_default_model = get_provider_default_model(provider)
    provider_models = get_provider_models(provider)
    provider_env_matches = env_provider == provider
    initial_model = env_model if provider_env_matches and env_model else provider_default_model

    api_key_input = st.text_input(
        "API Key",
        value="",
        type="password",
        placeholder="sk-...",
        help="粘贴当前服务商提供的 API Key。",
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
    model_default_choice = (
        initial_model if initial_model in provider_models else CUSTOM_MODEL_OPTION
    )
    model_choice = st.selectbox(
        "模型",
        options=provider_models,
        index=provider_models.index(model_default_choice),
        key=f"model_choice_{provider}",
    )
    if model_choice == CUSTOM_MODEL_OPTION:
        custom_model_default = "" if initial_model in provider_models else initial_model
        model = st.text_input(
            "自定义模型名",
            value=custom_model_default,
            placeholder="填服务商控制台里的模型 ID",
            key=f"custom_model_{provider}",
        )
    else:
        model = model_choice
    with st.expander("高级连接设置", expanded=False):
        provider_base_url = get_provider_base_url(provider)
        initial_base_url = env_base_url if provider_env_matches and env_base_url else provider_base_url
        base_url = st.text_input(
            "Base URL",
            value=initial_base_url,
            help="一般不用改；只有服务商要求自定义 /v1 地址时再填写。",
            key=f"base_url_{provider}",
        )
        st.caption(str(provider_config.get("note", "")))
    if provider_config.get("supports_web_search"):
        search_context_size = st.selectbox(
            "搜索深度",
            options=["low", "medium", "high"],
            index=1,
            format_func={"low": "低：更快", "medium": "中：均衡", "high": "高：更细"}.get,
        )
    else:
        search_context_size = "medium"
        st.caption("当前服务商预设不提供内置 web search；会要求模型只输出可确认内容，不编造动态。")
    test_api_clicked = st.button("测试 API 连接", use_container_width=True)
    generate_clicked = st.button("生成今日情报", type="primary", use_container_width=True)
    save_api_clicked = st.button("保存 API 设置", use_container_width=True)

selected_companies = selected_defaults + parse_custom_companies(custom_companies)
selected_companies = list(dict.fromkeys(selected_companies))
api_key = api_key_input.strip() or env_api_key
active_model = model.strip() or DEFAULT_MODEL
active_base_url = base_url.strip() or get_provider_base_url(provider)
active_provider = provider
key_description = describe_api_key(api_key)

if save_api_clicked:
    github_token_to_save = (
        st.session_state.get("github_token_input", "").strip()
        or st.session_state.get("github_token", "")
        or env_github_token
    )
    if not api_key and not github_token_to_save:
        st.session_state.api_save_result = {
            "ok": False,
            "message": "请先输入 API Key 或 GitHub Token，再保存到本地配置。",
        }
    else:
        try:
            write_env_settings(
                ".env",
                {
                    "API_PROVIDER": active_provider,
                    "API_KEY": api_key,
                    "API_MODEL": active_model,
                    "API_BASE_URL": active_base_url,
                    "GITHUB_TOKEN": github_token_to_save,
                },
            )
            st.session_state.api_save_result = {
                "ok": True,
                "message": "已保存到本地配置，下次打开会自动读取。",
            }
        except Exception as exc:
            st.session_state.api_save_result = {
                "ok": False,
                "message": f"保存失败：{exc}",
            }

with st.sidebar:
    api_save_result = st.session_state.get("api_save_result")
    if api_save_result:
        save_status_class = "api-status-success" if api_save_result.get("ok") else "api-status-error"
        st.markdown(
            f"""
            <div class="api-status {save_status_class}">
                <div class="api-status-title">本地保存</div>
                <div class="api-status-copy">{html.escape(str(api_save_result.get("message", "")))}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with st.expander("连接诊断", expanded=False):
        if key_description["has_key"]:
            whitespace_status = "含空白字符" if key_description["has_whitespace"] else "无空白字符"
            st.markdown(
                f"""
                <div class="key-fingerprint">
                    <strong>Key 指纹</strong><br>
                    长度 {key_description["length"]} · 末 4 位 {html.escape(key_description["last4"])}<br>
                    {html.escape(whitespace_status)}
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
                provider=active_provider,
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

if generate_clicked:
    if not api_key:
        st.error("请在侧边栏输入 API Key，或在 .env 中配置 API_KEY。")
    elif not selected_companies:
        st.warning("请至少选择或输入一家公司。")
    else:
        loading_placeholder = st.empty()
        generation_error_message = ""
        with loading_placeholder.container():
            with st.status("正在点亮今日产品情报...", expanded=True) as status:
                st.markdown(
                    render_search_loader(
                        "正在点亮今日产品情报",
                        "黑屏进入检索态，光晕展开后捕捉过去 7 天的产品信号、战略动机和竞品含义。",
                    ),
                    unsafe_allow_html=True,
                )
                try:
                    st.session_state.report = generate_intelligence(
                        api_key=api_key,
                        companies=selected_companies,
                        model=active_model,
                        base_url=active_base_url,
                        provider=active_provider,
                        search_context_size=search_context_size,
                    )
                    status.update(label="今日产品情报已同步", state="complete", expanded=False)
                except Exception as exc:
                    st.session_state.pop("report", None)
                    status.update(label="情报生成失败", state="error", expanded=True)
                    generation_error_message = format_api_error_message(exc)
        if generation_error_message:
            st.error(generation_error_message)
        else:
            loading_placeholder.empty()

report = st.session_state.get("report")

active_feature = st.radio(
    "功能入口",
    options=["AI 产品情报", "GitHub Skill 雷达"],
    horizontal=True,
    label_visibility="collapsed",
)

if active_feature == "AI 产品情报":
    render_product_intelligence_view(
        report=report,
        selected_companies=selected_companies,
    )
else:
    render_skill_radar_view()
