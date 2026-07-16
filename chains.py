"""
chains.py
---------
Where all the LangChain Expression Language (LCEL) wiring happens.

This module is the educational core of the project: it shows how each
Runnable primitive composes into a single pipeline using the `|`
operator.

Runnable concepts demonstrated here
------------------------------------
- PromptTemplate / ChatPromptTemplate  -> prompts.py, used as the first
  link of every chain.
- RunnableLambda   -> wraps plain Python functions (truncation, JSON
  parsing, stats calculation) so they compose with `|`.
- RunnableParallel  -> runs the 6 analysis tasks (summary, key points,
  keywords, title, sentiment, quiz) concurrently against the same
  input.
- RunnablePassthrough -> forwards the original (untruncated) document
  text unchanged through the pipeline so it is still available later
  for word/character counting.
- RunnableAssign   -> adds a new "stats" key onto the parallel results
  dict without discarding the existing keys.
- RunnableSequence -> the overall pipeline itself (built implicitly by
  chaining steps with `|`) is a RunnableSequence.
- StrOutputParser  -> extracts plain text from the LLM's message output
  for every text-based task.
"""

from __future__ import annotations

from operator import itemgetter

from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import (
    Runnable,
    RunnableLambda,
    RunnableParallel,
    RunnablePassthrough,
)
from langchain_huggingface import ChatHuggingFace, HuggingFaceEndpoint

from config import GenerationConfig, HF_TOKEN
from parser import parse_keywords, parse_quiz_json, parse_sentiment
from prompts import (
    keywords_prompt,
    key_points_prompt,
    quiz_prompt,
    sentiment_prompt,
    summary_prompt,
    title_prompt,
)
from utils import format_stats, truncate_for_llm


def get_llm(gen_config: GenerationConfig) -> ChatHuggingFace:
    """Build a chat-compatible Hugging Face LLM from a GenerationConfig.

    Wrapping HuggingFaceEndpoint in ChatHuggingFace lets the same LLM
    object accept both PromptTemplate (string) output and
    ChatPromptTemplate (message list) output, which is why both prompt
    styles can be demonstrated in this project without needing two
    separate model objects.
    """
    if not HF_TOKEN:
        raise EnvironmentError(
            "HF_TOKEN is not set. Create a .env file (see .env.example) "
            "with your Hugging Face API token before running the app."
        )

    endpoint = HuggingFaceEndpoint(
        repo_id=gen_config.model,
        huggingfacehub_api_token=HF_TOKEN,
        temperature=gen_config.temperature,
        max_new_tokens=gen_config.max_new_tokens,
        top_p=gen_config.top_p,
        task="text-generation",
    )
    return ChatHuggingFace(llm=endpoint)


def _make_text_chain(prompt, llm) -> Runnable:
    """Build a simple RunnableSequence: prompt | llm | StrOutputParser.

    Every one of the plain-text analysis tasks (summary, key points,
    title, and the raw sentiment text) shares this exact shape.
    """
    return prompt | llm | StrOutputParser()


def build_analysis_chain(gen_config: GenerationConfig) -> Runnable:
    """Build the full end-to-end document analysis pipeline.

    Expected input:  {"document": "<full extracted text>"}
    Returned output: {
        "title": str,
        "summary": str,
        "key_points": str,
        "keywords": list[str],
        "sentiment": dict,
        "quiz": dict,
        "stats": {"word_count", "char_count", "reading_time_minutes"},
    }
    """
    llm = get_llm(gen_config)

    # --- Individual task chains (RunnableSequence via `|`) -----------------
    summary_chain = _make_text_chain(summary_prompt, llm)
    key_points_chain = _make_text_chain(key_points_prompt, llm)
    title_chain = _make_text_chain(title_prompt, llm)

    keywords_chain = keywords_prompt | llm | StrOutputParser() | RunnableLambda(parse_keywords)
    sentiment_chain = sentiment_prompt | llm | StrOutputParser() | RunnableLambda(parse_sentiment)
    quiz_chain = quiz_prompt | llm | StrOutputParser() | RunnableLambda(parse_quiz_json)

    # --- Step 1: normalise input, truncate for the LLM, keep the original --
    # RunnablePassthrough.assign lets us add a "document" (truncated) key
    # while the original "raw_document" flows through untouched, which is
    # exactly what RunnablePassthrough is for: carrying data forward
    # unchanged alongside newly computed values.
    prepare_input = RunnablePassthrough.assign(
        raw_document=itemgetter("document"),
        document=RunnableLambda(lambda x: truncate_for_llm(x["document"])),
    )

    # --- Step 2: run all 6 analysis tasks simultaneously -------------------
    # RunnableParallel fans the same input dict out to every branch and
    # collects the results into a single dict keyed by branch name.
    parallel_analysis = RunnableParallel(
        title=itemgetter("document") | title_chain,
        summary=itemgetter("document") | summary_chain,
        key_points=itemgetter("document") | key_points_chain,
        keywords=itemgetter("document") | keywords_chain,
        sentiment=itemgetter("document") | sentiment_chain,
        quiz=itemgetter("document") | quiz_chain,
        raw_document=itemgetter("raw_document"),
    )

    # --- Step 3: compute statistics and attach them to the results ---------
    # RunnableAssign adds the "stats" key on top of whatever dict flows
    # into it, without dropping the keys already produced upstream.
    add_stats = RunnablePassthrough.assign(
        stats=RunnableLambda(lambda x: format_stats(x["raw_document"]))
    )

    # --- Final pipeline: a RunnableSequence built from `|` -----------------
    full_chain: Runnable = prepare_input | parallel_analysis | add_stats

    return full_chain
