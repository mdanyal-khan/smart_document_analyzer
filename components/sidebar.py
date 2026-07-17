"""
components/sidebar.py
----------------------
Renders the slim left-hand rail: brand mark, a "New chat" action,
collapsible generation settings, and connection status for the Groq
API key. The document upload itself now lives on the main screen (see
components/main.py) to mirror a Claude-style layout, so this sidebar
stays intentionally light — the way Claude's own sidebar is mostly
navigation, not the primary work surface.
"""

from __future__ import annotations

from dataclasses import dataclass

import streamlit as st

from config import (
    APP_ICON,
    APP_TITLE,
    DEFAULT_MAX_NEW_TOKENS,
    DEFAULT_MODEL,
    DEFAULT_TEMPERATURE,
    DEFAULT_TOP_P,
    GROQ_API_KEY,
)


@dataclass
class SidebarState:
    """Everything the sidebar collected on this run, handed back to app.py."""

    temperature: float
    max_new_tokens: int
    top_p: float
    new_chat_clicked: bool


def render_sidebar() -> SidebarState:
    """Draw the sidebar rail and return the user's current selections."""
    with st.sidebar:
        st.markdown(
            f"""
            <div class="brand-mark">
                <span class="brand-icon">{APP_ICON}</span>
                <span class="brand-name">{APP_TITLE}</span>
            </div>
            """,
            unsafe_allow_html=True,
        )

        new_chat_clicked = st.button(
            "＋  New analysis", use_container_width=True, key="new_chat_btn"
        )

        st.markdown("<div class='sidebar-spacer'></div>", unsafe_allow_html=True)

        connected = bool(GROQ_API_KEY)
        status_class = "status-dot-on" if connected else "status-dot-off"
        status_text = "Connected to Groq" if connected else "GROQ_API_KEY missing"
        st.markdown(
            f"""
            <div class="status-row">
                <span class="status-dot {status_class}"></span>
                <span class="status-text">{status_text}</span>
            </div>
            <div class="model-chip">⚡ {DEFAULT_MODEL}</div>
            """,
            unsafe_allow_html=True,
        )

        with st.expander("⚙️  Generation settings", expanded=False):
            temperature = st.slider(
                "Temperature",
                min_value=0.0,
                max_value=1.5,
                value=DEFAULT_TEMPERATURE,
                step=0.05,
                help="Higher = more creative/random. Lower = more focused/deterministic.",
            )
            max_new_tokens = st.slider(
                "Max tokens",
                min_value=128,
                max_value=4096,
                value=DEFAULT_MAX_NEW_TOKENS,
                step=64,
                help="Maximum number of tokens the model may generate per task.",
            )
            top_p = st.slider(
                "Top-p",
                min_value=0.1,
                max_value=1.0,
                value=DEFAULT_TOP_P,
                step=0.05,
                help="Nucleus sampling threshold.",
            )

        with st.expander("ℹ️  About this project", expanded=False):
            st.markdown(
                "Built with **LangChain Expression Language (LCEL)** — "
                "`RunnableParallel`, `RunnableAssign`, `RunnableLambda` — "
                "served by **Groq** and **Llama 3.3 70B Versatile**, "
                "wrapped in a Streamlit UI."
            )

    return SidebarState(
        temperature=temperature,
        max_new_tokens=max_new_tokens,
        top_p=top_p,
        new_chat_clicked=new_chat_clicked,
    )
