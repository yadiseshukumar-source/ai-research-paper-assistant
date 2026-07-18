# AI Research Paper Assistant

An assistant that helps you understand research papers: upload a PDF and get an
abstract, methodology explanation, extracted contributions, future scope, a
plain-English explanation, chapter-wise summaries, and paper-to-paper comparison.

Built with **Python + Streamlit + Groq**.

## Features

- Upload Paper (PDF)
- Generate Abstract
- Explain Methodology
- Extract Contributions
- List Future Scope
- Explain the paper in simple English (challenge)
- Handles PDFs with more than 50 pages (auto-chunked, section-by-section processing)
- Bonus: Chapter-wise summaries
- Bonus: Compare two research papers

---

## Step 1 — Get a free Groq API key

Groq is the LLM provider this app uses (it's fast and has a free tier).

1. Go to **https://console.groq.com/keys** in your browser.
2. Sign up / log in (you can use Google or GitHub to sign in — takes under a minute).
3. Once logged in, click **"Create API Key"**.
4. Give it any name (e.g. "research-assistant") and click **Create**.
5. Copy the key that appears — it starts with `gsk_...`.
   **Copy it now**, Groq only shows it once.

You now have your API key. You'll paste it into the app in Step 3, or save it as
shown below.

---

## Step 2 — Install the project

You need Python 3.9+ installed. Then, in a terminal, from this project folder:

```bash
pip install -r requirements.txt
```

---

## Step 3 — Add your API key

Pick **one** of these options:

**Option A — paste it into the app (easiest for trying it out)**
Just run the app (Step 4) and paste the key into the "Groq API Key" box in the
sidebar. Nothing to configure.

**Option B — environment variable (recommended if you'll use it regularly)**
```bash
# Mac/Linux
export GROQ_API_KEY=gsk_your_key_here

# Windows (PowerShell)
$env:GROQ_API_KEY="gsk_your_key_here"
```

**Option C — `.env` style via Streamlit secrets**
Create a folder `.streamlit` in the project directory, and inside it a file
called `secrets.toml` with:
```toml
GROQ_API_KEY = "gsk_your_key_here"
```

---

## Step 4 — Run the app

```bash
streamlit run app.py
```

This opens the app in your browser (usually at `http://localhost:8501`).

---

## Step 5 — Use it

1. Go to **Upload Paper** in the sidebar and upload a PDF.
2. Switch to any task in the sidebar (Generate Abstract, Explain Methodology, etc.)
   and click the button — the assistant reads the paper and responds.
3. For **Compare Two Papers**, upload two PDFs directly in that tab.

For long papers (50+ pages), the app automatically splits the paper into
sections, summarizes each, then combines them — so nothing gets cut off by
context limits.

---

## Notes

- Your API key is only stored in your local Streamlit session (or your own
  environment variable) — it isn't sent anywhere except directly to Groq's API.
- Scanned/image-only PDFs (no selectable text) won't extract text correctly;
  this version expects text-based PDFs.
