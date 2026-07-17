"""
components/results.py
----------------------
Renders the analysis results produced by chains.build_analysis_chain
as an interactive Streamlit UI: tabbed sections, a live-scored quiz,
sentiment badge, keyword chips, and a summary download button.
"""

from __future__ import annotations

from typing import Any

import streamlit as st


def _sentiment_badge(sentiment: dict[str, Any]) -> str:
    """Return an emoji matching the detected sentiment for a quick visual cue."""
    label = str(sentiment.get("sentiment", "")).lower()
    return {
        "positive": "🟢",
        "negative": "🔴",
        "neutral": "🟡",
        "mixed": "🟠",
    }.get(label, "⚪")


def render_title(title: str) -> None:
    st.markdown(f"<div class='result-title'>🏷️ {title.strip()}</div>", unsafe_allow_html=True)


def render_stats(stats: dict[str, int]) -> None:
    """Show word/character/reading-time metrics as Streamlit metric cards."""
    col1, col2, col3 = st.columns(3)
    col1.metric("Word count", f"{stats.get('word_count', 0):,}")
    col2.metric("Character count", f"{stats.get('char_count', 0):,}")
    col3.metric("Est. reading time", f"{stats.get('reading_time_minutes', 0)} min")


def render_summary(summary: str) -> None:
    st.write(summary.strip())
    st.download_button(
        "⬇️ Download summary (.txt)",
        data=summary.strip(),
        file_name="summary.txt",
        mime="text/plain",
        key="download_summary",
    )


def render_key_points(key_points: str) -> None:
    st.markdown(key_points.strip())


def render_keywords(keywords: list[str]) -> None:
    if not keywords:
        st.info("No keywords were extracted.")
        return
    chips_html = "".join(f"<span class='keyword-chip'>{kw}</span>" for kw in keywords)
    st.markdown(f"<div class='keyword-chip-row'>{chips_html}</div>", unsafe_allow_html=True)


def render_sentiment(sentiment: dict[str, Any]) -> None:
    badge = _sentiment_badge(sentiment)
    st.markdown(
        f"""
        <div class="sentiment-card">
            <div class="sentiment-line"><strong>{badge} Sentiment:</strong> {sentiment.get('sentiment', 'Unknown')}</div>
            <div class="sentiment-line"><strong>Confidence:</strong> {sentiment.get('confidence', 'Unknown')}</div>
            <div class="sentiment-line"><strong>Explanation:</strong> {sentiment.get('explanation', '')}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_quiz(quiz: dict[str, Any]) -> None:
    """Render an interactive, self-scoring multiple-choice quiz.

    Each question is a radio button that starts unselected. A live
    progress bar tracks how many questions have been answered so far.
    'Check answers' reveals per-question correctness inline (colored,
    with the right answer + explanation), plus an overall score bar
    and a one-click 'Retry quiz' that clears every selection.
    """
    questions = quiz.get("questions", [])
    if not questions:
        st.warning(quiz.get("error", "No quiz questions were generated for this document."))
        return

    total = len(questions)
    submitted_key = "quiz_submitted"
    attempt_key = "quiz_attempt"
    st.session_state.setdefault(submitted_key, False)
    st.session_state.setdefault(attempt_key, 0)

    # Bump 'attempt' -> fresh widget keys -> radios reset to unselected.
    attempt = st.session_state[attempt_key]

    user_answers: dict[int, str] = {}
    answered_count = 0
    for idx, q in enumerate(questions):
        st.markdown(f"**Q{idx + 1}. {q['question']}**")
        options = q.get("options", {})
        labels = [f"{key}) {value}" for key, value in options.items()]
        choice = st.radio(
            f"quiz_q_{idx}",
            options=labels,
            index=None,
            key=f"quiz_radio_{attempt}_{idx}",
            label_visibility="collapsed",
        )
        if choice:
            answered_count += 1
            user_answers[idx] = choice.split(")")[0].strip()

        if st.session_state[submitted_key]:
            correct = q.get("correct_answer", "")
            given = user_answers.get(idx)
            if given == correct:
                st.success(f"✅ Correct! {q.get('explanation', '')}")
            elif given is None:
                st.warning(f"⚪ Skipped — correct answer: **{correct}**. {q.get('explanation', '')}")
            else:
                st.error(f"❌ Incorrect — correct answer: **{correct}**. {q.get('explanation', '')}")
        st.markdown("---")

    # Live progress toward finishing the quiz, before it's checked.
    if not st.session_state[submitted_key]:
        st.progress(
            answered_count / total if total else 0,
            text=f"Answered {answered_count} / {total} questions",
        )

    col_check, col_retry = st.columns(2)
    with col_check:
        if st.button(
            "✅ Check answers",
            key="check_quiz_answers",
            use_container_width=True,
            disabled=st.session_state[submitted_key],
        ):
            st.session_state[submitted_key] = True
            st.rerun()
    with col_retry:
        if st.button("🔄 Retry quiz", key="retry_quiz", use_container_width=True):
            st.session_state[submitted_key] = False
            st.session_state[attempt_key] = attempt + 1
            st.rerun()

    if st.session_state[submitted_key]:
        score = sum(
            1
            for idx, q in enumerate(questions)
            if user_answers.get(idx) == q.get("correct_answer", "")
        )
        pct = score / total if total else 0
        st.progress(pct, text=f"Score: {score} / {total}")
        if score == total:
            st.balloons()
            st.success(f"🏆 Perfect score! {score} / {total}")
        elif pct >= 0.6:
            st.info(f"👍 Good job — {score} / {total}")
        else:
            st.warning(f"📚 Keep studying — {score} / {total}")


def render_results(results: dict[str, Any]) -> None:
    """Top-level entry point: render every section as tabs inside the
    assistant's chat bubble, Claude-style, instead of a stack of
    expanders."""
    render_title(results.get("title", "Untitled Document"))
    render_stats(results.get("stats", {}))
    st.markdown("<div class='result-divider'></div>", unsafe_allow_html=True)

    tabs = st.tabs(["📝 Summary", "🔑 Key points", "🏷️ Keywords", "💭 Sentiment", "🧠 Quiz"])
    with tabs[0]:
        render_summary(results.get("summary", ""))
    with tabs[1]:
        render_key_points(results.get("key_points", ""))
    with tabs[2]:
        render_keywords(results.get("keywords", []))
    with tabs[3]:
        render_sentiment(results.get("sentiment", {}))
    with tabs[4]:
        render_quiz(results.get("quiz", {}))
