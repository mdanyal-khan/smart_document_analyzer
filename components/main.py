"""
components/main.py
-------------------
Renders the main-screen upload experience. Unlike the original layout
(file uploader tucked in the sidebar), the document drop zone is now
the centerpiece of the main content area — the same way Claude's own
interface puts the composer/attachment front and center rather than
off to the side.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import streamlit as st

from config import SUPPORTED_EXTENSIONS


@dataclass
class UploadState:
    uploaded_file: Any
    analyze_clicked: bool


def render_hero() -> None:
    """Welcome header shown above the drop zone on a fresh session."""
    st.markdown(
        """
        <div class="hero">
            <div class="hero-title">What document should we dig into today?</div>
            <div class="hero-subtitle">
                Drop a PDF or text file below and get a summary, key points,
                keywords, sentiment, and a quiz — all generated in parallel
                with LangChain Runnables, powered by Groq.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_upload_panel(compact: bool = False) -> UploadState:
    """Render the main-screen upload card.

    Args:
        compact: when True, renders a slimmer variant used once results
            already exist on screen (so the panel doesn't dominate).
    """
    wrapper_class = "upload-card upload-card-compact" if compact else "upload-card"
    st.markdown(f"<div class='{wrapper_class}'>", unsafe_allow_html=True)

    if not compact:
        st.markdown(
            "<div class='upload-card-label'>📎 Drop your document here, "
            "or click to browse</div>",
            unsafe_allow_html=True,
        )

    uploaded_file = st.file_uploader(
        "Upload a document",
        type=SUPPORTED_EXTENSIONS,
        help="Supported formats: " + ", ".join(SUPPORTED_EXTENSIONS).upper(),
        label_visibility="collapsed",
        key="main_uploader",
    )

    col_spacer, col_button = st.columns([3, 1])
    with col_button:
        analyze_clicked = st.button(
            "Analyze ↗",
            use_container_width=True,
            type="primary",
            disabled=uploaded_file is None,
            key="main_analyze_btn",
        )

    st.markdown("</div>", unsafe_allow_html=True)

    return UploadState(uploaded_file=uploaded_file, analyze_clicked=analyze_clicked)
