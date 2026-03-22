import streamlit as st
import os
import re

st.set_page_config(page_title="LegalEase AI", page_icon="⚖️", layout="centered")
st.title("⚖️ LegalEase AI")
st.caption("Upload any contract — AI explains it in plain language and flags risky clauses.")

GEMINI_KEY = os.getenv("GEMINI_API_KEY","")

RISKY_PATTERNS = [
    (r'(perpetual|irrevocable|unlimited).{0,30}(licen|right|access)', "Unlimited/perpetual rights granted"),
    (r'(non.compete|not.compet).{0,50}(year|month)', "Non-compete restriction — check duration"),
    (r'(automatic.renew|auto.renew)', "Auto-renewal clause — could lock you in"),
    (r'(sole.discret|absolute.discret)', "Unilateral decision-making by other party"),
    (r'(waive.{0,20}(right|claim)|indemnif)', "Rights waiver or indemnification clause"),
    (r'(arbitrat).{0,50}(only|exclusive)', "Mandatory arbitration — limits legal options"),
    (r'(liquidated.damage|penalty.clause)', "Financial penalty clause"),
    (r'(terminate.{0,20}(any|no).{0,10}reason|at.will)', "Termination without cause allowed"),
]

def extract_pdf_text(file):
    try:
        import PyPDF2
        reader = PyPDF2.PdfReader(file)
        return " ".join(page.extract_text() or "" for page in reader.pages)
    except:
        return ""

def find_risk_flags(text):
    flags = []
    for pattern, description in RISKY_PATTERNS:
        if re.search(pattern, text, re.IGNORECASE):
            match = re.search(pattern, text, re.IGNORECASE)
            context = text[max(0,match.start()-50):match.end()+100].strip()
            flags.append({'issue': description, 'context': context[:200]})
    return flags

def analyze_with_ai(text, gemini_key):
    if not gemini_key:
        return None
    try:
        import google.generativeai as genai
        genai.configure(api_key=gemini_key)
        model = genai.GenerativeModel('gemini-2.0-flash')
        snippet = text[:3000]
        prompt = f"""Analyze this legal document and provide:

1. **Document Type** — What kind of agreement is this?
2. **Plain English Summary** — 3-4 sentences a non-lawyer would understand
3. **Key Obligations** — What must each party do?
4. **Top 3 Risks** for the person signing
5. **Fairness Rating** — 1-10 (10 = perfectly fair)
6. **Recommended Changes** — 2-3 specific improvements

Document:
{snippet}"""
        resp = model.generate_content(prompt)
        return resp.text
    except Exception as e:
        return f"AI analysis error: {e}"

uploaded = st.file_uploader("Upload contract (PDF)", type=["pdf"])
text_input = st.text_area("Or paste contract text directly", height=200)
gemini_key = st.text_input("Gemini API Key (for AI analysis)", type="password", placeholder="AIza...")
if gemini_key:
    os.environ["GEMINI_API_KEY"] = gemini_key

text = ""
if uploaded:
    with st.spinner("Extracting text from PDF..."):
        text = extract_pdf_text(uploaded)
    if text:
        st.success(f"Extracted {len(text.split())} words from PDF")
    else:
        st.warning("Could not extract PDF text. Paste text below.")
if text_input:
    text = text_input

if text and len(text.split()) > 30:
    flags = find_risk_flags(text)

    col1, col2 = st.columns(2)
    col1.metric("Words Analyzed", len(text.split()))
    col2.metric("Risk Flags Found", len(flags), delta_color="inverse")

    if flags:
        st.subheader("🚨 Risk Flags")
        for f in flags:
            with st.expander(f"⚠️ {f['issue']}"):
                st.write("**Context:**")
                st.info(f['context'])
    else:
        st.success("✅ No major risk patterns detected")

    ai_key = os.getenv("GEMINI_API_KEY","")
    if ai_key:
        with st.spinner("AI analyzing full document..."):
            ai_result = analyze_with_ai(text, ai_key)
        if ai_result:
            st.subheader("🤖 AI Analysis")
            st.markdown(ai_result)
    else:
        st.info("Add a Gemini API key above for full AI-powered analysis including summary, obligations, and fairness rating.")

st.divider()
st.caption("Built by Puru Mehra | github.com/purumehra1/legalease-ai | Not a substitute for professional legal advice.")
