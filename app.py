"""
AI Research Paper Assistant
----------------------------
An assistant that helps users understand research papers:
- Upload a paper (PDF)
- Generate an abstract
- Explain the methodology
- Extract contributions
- List future scope
- Explain the paper in simple English (challenge)
- Chapter-wise summaries for long papers (bonus)
- Compare two research papers (bonus)

Tech: Python, Streamlit, Groq (LLM API)
"""

import os
import io
import time
import streamlit as st
from pypdf import PdfReader
from groq import Groq

# --------------------------------------------------------------------------
# Configuration
# --------------------------------------------------------------------------
st.set_page_config(page_title="AI Research Paper Assistant", page_icon="📄", layout="wide")

MODEL = "llama-3.3-70b-versatile"   # fast + strong Groq-hosted model
MAX_CHARS_PER_CHUNK = 12000         # keeps each LLM call comfortably inside context limits
LARGE_PAPER_PAGE_THRESHOLD = 50     # spec requirement: handle PDFs with more than 50 pages


def get_groq_client():
    """Build a Groq client from an API key in the sidebar, env var, or Streamlit secrets."""
    api_key = st.session_state.get("groq_api_key") or os.environ.get("GROQ_API_KEY")
    if not api_key:
        try:
            api_key = st.secrets["GROQ_API_KEY"]
        except Exception:
            api_key = None
    if not api_key:
        return None
    return Groq(api_key=api_key)


# --------------------------------------------------------------------------
# PDF handling
# --------------------------------------------------------------------------
def extract_pages(pdf_bytes: bytes) -> list[str]:
    """Return a list of page texts from a PDF's raw bytes."""
    reader = PdfReader(io.BytesIO(pdf_bytes))
    pages = []
    for page in reader.pages:
        try:
            pages.append(page.extract_text() or "")
        except Exception:
            pages.append("")
    return pages


def chunk_pages(pages: list[str], max_chars: int = MAX_CHARS_PER_CHUNK) -> list[str]:
    """
    Merge page texts into chunks under max_chars, so long papers (50+ pages)
    can be processed with a map-reduce style summarization instead of blowing
    past the model's context window.
    """
    chunks, current, current_len = [], [], 0
    for page_text in pages:
        page_len = len(page_text)
        if current_len + page_len > max_chars and current:
            chunks.append("\n".join(current))
            current, current_len = [], 0
        current.append(page_text)
        current_len += page_len
    if current:
        chunks.append("\n".join(current))
    return chunks or [""]


# --------------------------------------------------------------------------
# LLM helpers
# --------------------------------------------------------------------------
def call_llm(client: Groq, system_prompt: str, user_prompt: str, temperature: float = 0.3) -> str:
    response = client.chat.completions.create(
        model=MODEL,
        temperature=temperature,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    )
    return response.choices[0].message.content


def summarize_long_document(client: Groq, pages: list[str], instruction: str) -> str:
    """
    Map-reduce summarization for papers over the page threshold:
    1. Summarize each chunk independently (map)
    2. Combine chunk summaries into one final answer (reduce)
    """
    chunks = chunk_pages(pages)
    if len(chunks) == 1:
        return call_llm(
            client,
            "You are a precise research-paper analysis assistant.",
            f"{instruction}\n\nPaper text:\n{chunks[0]}",
        )

    partial_summaries = []
    progress = st.progress(0.0, text="Reading paper in sections...")
    for i, chunk in enumerate(chunks):
        partial = call_llm(
            client,
            "You are summarizing one section of a long research paper. Be factual and concise.",
            f"Summarize the key points, methods, and findings in this section:\n\n{chunk}",
        )
        partial_summaries.append(f"Section {i + 1} summary:\n{partial}")
        progress.progress((i + 1) / (len(chunks) + 1), text=f"Read section {i + 1}/{len(chunks)}")

    combined = "\n\n".join(partial_summaries)
    progress.progress(0.95, text="Combining sections...")
    final = call_llm(
        client,
        "You are a precise research-paper analysis assistant.",
        f"{instruction}\n\nBelow are section-by-section summaries of the full paper. "
        f"Use them to answer the instruction as if you had read the whole paper.\n\n{combined}",
    )
    progress.progress(1.0, text="Done")
    time.sleep(0.3)
    progress.empty()
    return final


def chapter_wise_summaries(client: Groq, pages: list[str]) -> str:
    """Bonus feature: produce a chapter/section-wise summary of the paper."""
    chunks = chunk_pages(pages)
    outputs = []
    progress = st.progress(0.0, text="Summarizing chapters...")
    for i, chunk in enumerate(chunks):
        result = call_llm(
            client,
            "You are a research-paper analysis assistant producing chapter-wise summaries.",
            "Identify the section/chapter heading(s) present in this excerpt (e.g. Introduction, "
            "Related Work, Methodology, Results, Discussion, Conclusion) and write a short summary "
            "for each one you find. If headings aren't explicit, infer a reasonable label from content. "
            f"Format as markdown with a heading per section.\n\nExcerpt:\n{chunk}",
        )
        outputs.append(result)
        progress.progress((i + 1) / len(chunks), text=f"Summarizing part {i + 1}/{len(chunks)}")
    progress.empty()
    return "\n\n---\n\n".join(outputs)


# --------------------------------------------------------------------------
# Sidebar: API key + navigation
# --------------------------------------------------------------------------
with st.sidebar:
    st.header("⚙️ Setup")

    if "groq_api_key" not in st.session_state:
        st.session_state.groq_api_key = ""

    st.session_state.groq_api_key = st.text_input(
        "Groq API Key",
        value=st.session_state.groq_api_key,
        type="password",
        help="Get a free key at https://console.groq.com/keys. "
             "You can also set it as the GROQ_API_KEY environment variable instead.",
    )

    st.markdown("---")
    st.header("📑 Navigation")
    mode = st.radio(
        "Choose a task",
        [
            "Upload Paper",
            "Generate Abstract",
            "Explain Methodology",
            "Extract Contributions",
            "List Future Scope",
            "Explain in Simple English",
            "Chapter-wise Summaries (Bonus)",
            "Compare Two Papers (Bonus)",
        ],
    )

st.title("📄 AI Research Paper Assistant")
st.caption("Upload a research paper and let the assistant summarize, explain, and analyze it for you.")

client = get_groq_client()
if not client:
    st.warning(
        "No Groq API key found yet. Add one in the sidebar to enable AI features. "
        "See the README for step-by-step instructions on getting a free key."
    )

# session state for extracted text
if "pages" not in st.session_state:
    st.session_state.pages = None
if "paper_name" not in st.session_state:
    st.session_state.paper_name = None

# --------------------------------------------------------------------------
# Upload Paper
# --------------------------------------------------------------------------
if mode == "Upload Paper":
    st.subheader("Upload your research paper (PDF)")
    uploaded = st.file_uploader("Choose a PDF file", type=["pdf"])

    if uploaded:
        with st.spinner("Extracting text from PDF..."):
            pages = extract_pages(uploaded.read())
        st.session_state.pages = pages
        st.session_state.paper_name = uploaded.name

        num_pages = len(pages)
        st.success(f"Loaded **{uploaded.name}** — {num_pages} pages.")
        if num_pages > LARGE_PAPER_PAGE_THRESHOLD:
            st.info(
                f"This paper has more than {LARGE_PAPER_PAGE_THRESHOLD} pages. "
                "The assistant will automatically process it in sections (map-reduce) "
                "so nothing gets cut off."
            )
        with st.expander("Preview extracted text (first page)"):
            st.text(pages[0][:2000] if pages else "No text found.")
    elif st.session_state.pages:
        st.info(f"Currently loaded: **{st.session_state.paper_name}** ({len(st.session_state.pages)} pages)")

# --------------------------------------------------------------------------
# Shared guard for the analysis tabs
# --------------------------------------------------------------------------
elif mode in [
    "Generate Abstract",
    "Explain Methodology",
    "Extract Contributions",
    "List Future Scope",
    "Explain in Simple English",
    "Chapter-wise Summaries (Bonus)",
]:
    if not st.session_state.pages:
        st.warning("Please upload a paper first (see 'Upload Paper' in the sidebar).")
    elif not client:
        st.warning("Add your Groq API key in the sidebar to run this.")
    else:
        pages = st.session_state.pages
        st.subheader(mode)

        instructions = {
            "Generate Abstract": (
                "Write a concise, well-structured abstract (150-250 words) for this research paper, "
                "covering the problem, approach, and key findings."
            ),
            "Explain Methodology": (
                "Explain the methodology used in this paper in clear terms: what approach/model/technique "
                "was used, the experimental setup, datasets, and evaluation method."
            ),
            "Extract Contributions": (
                "List the main contributions of this paper as clear, numbered bullet points."
            ),
            "List Future Scope": (
                "List the future work / future scope suggested or implied by this paper, as bullet points. "
                "If the paper doesn't explicitly state future work, infer reasonable next steps based on its limitations."
            ),
            "Explain in Simple English": (
                "Explain this entire research paper in simple, plain English, as if to someone with no "
                "technical background. Avoid jargon; use everyday analogies where helpful. Aim for 3-5 short paragraphs."
            ),
        }

        if mode == "Chapter-wise Summaries (Bonus)":
            if st.button("Generate Chapter-wise Summaries", type="primary"):
                with st.spinner("Analyzing paper section by section..."):
                    result = chapter_wise_summaries(client, pages)
                st.markdown(result)
        else:
            button_label = {
                "Generate Abstract": "Generate Abstract",
                "Explain Methodology": "Explain Methodology",
                "Extract Contributions": "Extract Contributions",
                "List Future Scope": "List Future Scope",
                "Explain in Simple English": "Explain in Simple English",
            }[mode]

            if st.button(button_label, type="primary"):
                with st.spinner("Thinking..."):
                    result = summarize_long_document(client, pages, instructions[mode])
                st.markdown(result)

# --------------------------------------------------------------------------
# Compare Two Papers (Bonus)
# --------------------------------------------------------------------------
elif mode == "Compare Two Papers (Bonus)":
    st.subheader("Compare Two Research Papers")
    col1, col2 = st.columns(2)
    with col1:
        file_a = st.file_uploader("Paper A (PDF)", type=["pdf"], key="paper_a")
    with col2:
        file_b = st.file_uploader("Paper B (PDF)", type=["pdf"], key="paper_b")

    if file_a and file_b and client:
        if st.button("Compare Papers", type="primary"):
            with st.spinner("Reading Paper A..."):
                pages_a = extract_pages(file_a.read())
                summary_a = summarize_long_document(
                    client, pages_a,
                    "Summarize this paper's problem, method, and key findings in a short paragraph."
                )
            with st.spinner("Reading Paper B..."):
                pages_b = extract_pages(file_b.read())
                summary_b = summarize_long_document(
                    client, pages_b,
                    "Summarize this paper's problem, method, and key findings in a short paragraph."
                )
            with st.spinner("Comparing..."):
                comparison = call_llm(
                    client,
                    "You are a research-paper analysis assistant that compares papers rigorously.",
                    "Compare these two research papers. Cover: (1) problem/goal similarities & differences, "
                    "(2) methodology differences, (3) key findings, (4) strengths/weaknesses of each, "
                    "(5) which contexts each paper's approach is better suited for. Use markdown headers.\n\n"
                    f"PAPER A ({file_a.name}) summary:\n{summary_a}\n\n"
                    f"PAPER B ({file_b.name}) summary:\n{summary_b}"
                )
            st.markdown(comparison)
    elif not client:
        st.warning("Add your Groq API key in the sidebar to run this.")
    else:
        st.info("Upload both papers to compare them.")
