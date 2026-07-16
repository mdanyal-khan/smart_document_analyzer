"""
components/sidebar.py
----------------------
Renders the Streamlit sidebar: file upload, model selection, generation
parameters, and utility buttons. Kept separate from app.py so the main
file only orchestrates, rather than mixing layout code with chain logic.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import streamlit as st

from config import (
    APP_TAGLINE,
    DEFAULT_MAX_NEW_TOKENS,
    DEFAULT_TEMPERATURE,
    DEFAULT_TOP_P,
    SUPPORTED_EXTENSIONS,
)


@dataclass
class SidebarState:
    """Everything the sidebar collected on this run, handed back to app.py."""

    uploaded_file: Any
    temperature: float
    max_new_tokens: int
    top_p: float
    clear_clicked: bool
    analyze_clicked: bool


def render_sidebar() -> SidebarState:
    """Draw the full sidebar and return the user's current selections."""
    with st.sidebar:
        st.markdown("## 📄 Document")
        uploaded_file = st.file_uploader(
            "Upload a document",
            type=SUPPORTED_EXTENSIONS,
            help="Supported formats: " + ", ".join(SUPPORTED_EXTENSIONS).upper(),
        )

        analyze_clicked = st.button(
            "🚀 Analyze Document", use_container_width=True, type="primary"
        )

        st.divider()

        st.markdown("## ⚙️ Generation Settings")
        st.caption("🤖 Model: **Qwen2.5-7B-Instruct** (fixed)")
        temperature = st.slider(
            "Temperature",
            min_value=0.0,
            max_value=1.5,
            value=DEFAULT_TEMPERATURE,
            step=0.05,
            help="Higher = more creative/random. Lower = more focused/deterministic.",
        )
        max_new_tokens = st.slider(
            "Max Tokens",
            min_value=128,
            max_value=2048,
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

        st.divider()

        clear_clicked = st.button("🗑️ Clear Results", use_container_width=True)

        st.divider()

        with st.expander("ℹ️ About this Project"):
            st.markdown(APP_TAGLINE)
            st.markdown(
                "\n**Built with:**\n"
                "- LangChain Expression Language (LCEL)\n"
                "- RunnableParallel, RunnableAssign, RunnableLambda\n"
                "- Hugging Face Inference API\n"
                "- Streamlit\n"
            )

    return SidebarState(
        uploaded_file=uploaded_file,
        temperature=temperature,
        max_new_tokens=max_new_tokens,
        top_p=top_p,
        clear_clicked=clear_clicked,
        analyze_clicked=analyze_clicked,
    )
