import json, os
from html import escape
import streamlit as st
from google.genai import errors
import rag

st.set_page_config(page_title="Finance Doc Agent", page_icon="📄", layout="wide")
st.markdown("""
<style>
.stApp {
    background:
        radial-gradient(ellipse at 75% -10%, rgba(191, 219, 254, .34), transparent 34%),
        #f4f7fb;
    color: #17243b;
    font-family: "Segoe UI", sans-serif;
}
[data-testid="stHeader"] { background: transparent; }
[data-testid="stMainBlockContainer"] {
    max-width: 1180px;
    padding: 2rem 2.5rem 6rem;
}
[data-testid="stSidebar"] {
    background: #fff;
    border-right: 1px solid #e8edf4;
}
[data-testid="stSidebar"] [data-testid="stSidebarContent"] {
    padding: 1.35rem 1.1rem;
}
[data-testid="stSidebar"] h2, [data-testid="stSidebar"] h3 {
    color: #1d2b45;
    font-family: "Segoe UI", sans-serif;
    font-weight: 700;
    letter-spacing: -.02em;
}
[data-testid="stSidebar"] label,
[data-testid="stSidebar"] a,
[data-testid="stSidebar"] [data-testid="stWidgetLabel"] p {
    color: #42536d !important;
}
[data-testid="stSidebar"] input {
    background: #fff !important;
    color: #17243b !important;
    border: 0 !important;
    border-radius: 9px !important;
    box-shadow: none !important;
}
[data-testid="stSidebar"] input::placeholder {
    color: #8693a8 !important;
    opacity: 1;
}
[data-testid="stSidebar"] [data-testid="stTextInputRootElement"] {
    background: #fff !important;
    border: 1px solid #dfe6ef !important;
    border-radius: 10px !important;
}
[data-testid="stSidebar"] [data-testid="stTextInputRootElement"]:focus-within {
    border-color: #7aa0ed !important;
    box-shadow: 0 0 0 3px rgba(37, 99, 235, .1) !important;
}
[data-testid="stSidebar"] [data-testid="stTextInputRootElement"] button {
    color: #738198 !important;
    background: #fff !important;
    border: 0 !important;
}
.brand-row { display: flex; align-items: center; gap: 11px; margin: 0 0 1.5rem; }
.brand-mark {
    display: grid; place-items: center; width: 40px; height: 40px;
    border-radius: 13px; background: linear-gradient(145deg, #2563eb, #1647b8);
    box-shadow: 0 7px 16px rgba(37, 99, 235, .2); color: #fff;
    font: 800 13px "Segoe UI", sans-serif; letter-spacing: .04em;
}
.brand-name { color: #17243b; font: 800 14px "Segoe UI", sans-serif; }
.brand-subtitle { color: #8793a7; font-size: 11px; margin-top: 2px; }
.section-kicker {
    color: #8793a7; font: 700 10px "Segoe UI", sans-serif;
    letter-spacing: .12em; margin: 1.3rem 0 .65rem;
}
.hero {
    position: relative; overflow: hidden; padding: 2.2rem 2.35rem;
    border: 1px solid rgba(255,255,255,.1); border-radius: 24px;
    background: linear-gradient(115deg, #101c34 0%, #14294c 62%, #183b68 100%);
    box-shadow: 0 18px 42px rgba(20, 41, 76, .13);
}
.hero:after {
    position: absolute; content: ''; width: 360px; height: 360px;
    right: -85px; top: -220px; border-radius: 50%;
    border: 1px solid rgba(147,197,253,.16);
    box-shadow: 0 0 0 35px rgba(147,197,253,.035), 0 0 0 72px rgba(147,197,253,.025);
}
.hero-eyebrow {
    color: #a9c5f3; font: 700 10px "Segoe UI", sans-serif;
    letter-spacing: .15em; text-transform: uppercase;
}
.hero h1 {
    position: relative; z-index: 1; margin: .85rem 0 .55rem;
    color: #fff; font: 800 clamp(30px, 4vw, 43px)/1.12 "Segoe UI", sans-serif;
    letter-spacing: -.045em;
    font-weight: 900 !important;
}
.hero p {
    position: relative; z-index: 1; max-width: 640px; margin: 0;
    color: #c3d0e3; font-size: 14px; line-height: 1.7;
}
.hero-tags { display: flex; gap: 8px; flex-wrap: wrap; margin-top: 1.25rem; }
.hero-tag {
    border: 1px solid rgba(191,219,254,.18); border-radius: 99px;
    background: rgba(255,255,255,.07); color: #d8e6fa;
    padding: 5px 10px; font-size: 11px; font-weight: 600;
}
.status-card {
    min-height: 94px; margin-top: 1.1rem; padding: 16px 18px;
    border: 1px solid #e6ebf2; border-radius: 16px; background: #fff;
    box-shadow: 0 5px 16px rgba(26, 45, 77, .035);
}
.status-label {
    color: #8995a8; font-size: 10px; font-weight: 700;
    letter-spacing: .1em; text-transform: uppercase;
}
.status-value {
    display: flex; align-items: center; gap: 8px; margin-top: 8px;
    color: #1b2b47; font: 700 15px "Segoe UI", sans-serif;
}
.status-note { color: #8793a7; font-size: 11px; margin-top: 3px; }
.status-dot {
    width: 8px; height: 8px; flex: 0 0 8px; border-radius: 50%;
    background: #e2a53b; box-shadow: 0 0 0 3px #fff5df;
}
.status-dot.ready { background: #19a77a; box-shadow: 0 0 0 3px #e3f7ef; }
[data-testid="stFileUploaderDropzone"] {
    border: 1px dashed #cbd6e5; border-radius: 13px; background: #f8faff;
    color: #738198 !important;
}
[data-testid="stFileUploaderDropzone"]:hover { border-color: #6b93e7; }
[data-testid="stFileUploaderDropzone"] button {
    color: #34445f !important;
    background: #eef3fb !important;
    border: 1px solid #dce5f1 !important;
}
[data-testid="stFileUploaderDropzone"] p,
[data-testid="stFileUploaderDropzone"] small {
    color: #738198 !important;
}
.stButton > button {
    border-radius: 10px; font-weight: 700; min-height: 42px;
    transition: transform .15s ease, box-shadow .15s ease;
}
.stButton > button[kind="primary"] {
    border: 0; background: linear-gradient(135deg, #2864df, #1d4fba);
    box-shadow: 0 7px 15px rgba(37, 99, 235, .17);
}
.stButton > button:hover { transform: translateY(-1px); }
[data-testid="stChatMessage"] {
    border: 1px solid #e7edf4; border-radius: 17px;
    background: rgba(255,255,255,.92); box-shadow: 0 5px 18px rgba(26,45,77,.035);
    padding: 1rem 1.15rem;
}
[data-testid="stChatMessageContent"][aria-label="Chat message from user"] p {
    color: #101827 !important;
    font-weight: 800 !important;
}
[data-testid="stChatMessageContent"][aria-label="Chat message from assistant"] p,
[data-testid="stChatMessageContent"][aria-label="Chat message from assistant"] li {
    color: #26364f !important;
    font-weight: 400 !important;
}
[data-testid="stChatMessageContent"][aria-label="Chat message from assistant"] strong,
[data-testid="stChatMessageContent"][aria-label="Chat message from assistant"] b,
[data-testid="stChatMessageContent"][aria-label="Chat message from assistant"] h1,
[data-testid="stChatMessageContent"][aria-label="Chat message from assistant"] h2,
[data-testid="stChatMessageContent"][aria-label="Chat message from assistant"] h3 {
    color: #101827 !important;
    font-weight: 800 !important;
}
[data-testid="stChatInput"] {
    border: 1px solid #dfe6ef; border-radius: 15px;
    background: #fff; box-shadow: 0 8px 26px rgba(26,45,77,.08);
}
[data-testid="stBottom"],
[data-testid="stBottom"] > div {
    background: #f4f7fb !important;
}
[data-testid="stChatInput"] textarea {
    background: #fff !important;
    color: #17243b !important;
    caret-color: #2563eb;
}
[data-testid="stChatInput"] textarea::placeholder {
    color: #8693a8 !important;
    opacity: 1;
}
[data-testid="stChatInput"]:focus-within {
    border-color: #7aa0ed !important;
    box-shadow: 0 0 0 3px rgba(37, 99, 235, .12), 0 8px 26px rgba(26,45,77,.08) !important;
}
.empty-state {
    margin: 1.4rem 0 1rem; padding: 1.5rem 1.65rem;
    border: 1px solid #e4eaf2; border-radius: 18px; background: #fff;
}
.empty-title { color: #243652; font: 700 16px "Segoe UI", sans-serif; }
.empty-copy { color: #718097; font-size: 13px; line-height: 1.65; margin-top: 5px; }
@media (max-width: 760px) {
    [data-testid="stMainBlockContainer"] { padding: 1rem 1rem 5rem; }
    .hero { padding: 1.5rem; border-radius: 19px; }
}
</style>
""", unsafe_allow_html=True)

with st.sidebar:
    st.markdown("""
    <div class="brand-row">
      <div class="brand-mark">FD</div>
      <div><div class="brand-name">Finance Desk</div>
      <div class="brand-subtitle">Document intelligence</div></div>
    </div>
    <div class="section-kicker">MODEL CONNECTION</div>
    """, unsafe_allow_html=True)
    api_key = st.text_input(
        "Gemini API key",
        value=os.getenv("GEMINI_API_KEY", ""),
        placeholder="Paste your Gemini API key",
        type="password",
        help="Create a free-tier key in Google AI Studio.",
    )
    st.caption("[Get a Gemini API key](https://aistudio.google.com/apikey)")
    st.markdown('<div class="section-kicker">SOURCE DOCUMENT</div>', unsafe_allow_html=True)
    f = st.file_uploader("Upload a PDF", type="pdf")
    if f and st.button("Index document"):
        with st.spinner("Indexing…"):
            n = rag.ingest(f, f.name)
        st.success(f"{f.name}: {n} pages indexed")
    if os.path.exists("eval_results.json"):
        ev = json.load(open("eval_results.json"))
        st.markdown('<div class="section-kicker">LATEST EVALUATION</div>', unsafe_allow_html=True)
        st.metric("Test accuracy", f"{ev['accuracy']}%", f"{ev['correct']} of {ev['total']} correct")
        st.metric("Avg. response", f"{ev['avg_seconds']}s")

indexed_chunks = rag.col.count()
status = "READY TO ASK" if indexed_chunks else "INDEX A PDF FIRST"
status_class = "ready" if indexed_chunks else ""
status_note = f"{indexed_chunks:,} searchable passages ready" if indexed_chunks else "Upload and index a PDF to get started"
st.markdown("""
<div class="hero">
  <div class="hero-eyebrow">Finance document intelligence</div>
  <h1>Ask with confidence.</h1>
  <p>Explore financial reports with answers grounded in your documents, page citations, and a calculator for the numbers that matter.</p>
  <div class="hero-tags">
    <span class="hero-tag">Document-grounded</span>
    <span class="hero-tag">Page citations</span>
    <span class="hero-tag">Built for financial PDFs</span>
  </div>
</div>
""", unsafe_allow_html=True)

status_col, chunks_col, model_col = st.columns(3)
with status_col:
    st.markdown(f"""
    <div class="status-card">
      <div class="status-label">Workspace</div>
      <div class="status-value"><span class="status-dot {status_class}"></span>{status}</div>
      <div class="status-note">{status_note}</div>
    </div>
    """, unsafe_allow_html=True)
with chunks_col:
    st.markdown(f"""
    <div class="status-card">
      <div class="status-label">Indexed passages</div>
      <div class="status-value">{indexed_chunks:,}</div>
      <div class="status-note">Searchable text chunks</div>
    </div>
    """, unsafe_allow_html=True)
with model_col:
    st.markdown(f"""
    <div class="status-card">
      <div class="status-label">Answer engine</div>
      <div class="status-value">Gemini</div>
      <div class="status-note">{escape(rag.MODEL)}</div>
    </div>
    """, unsafe_allow_html=True)

if not indexed_chunks:
    st.markdown("""
    <div class="empty-state">
      <div class="empty-title">Your research workspace is ready</div>
      <div class="empty-copy">Add a text-based PDF from the sidebar, then select <b>Index document</b>. Ask a question once indexing is complete. For your privacy, use public or dummy documents only.</div>
    </div>
    """, unsafe_allow_html=True)

if "chat" not in st.session_state:
    st.session_state.chat = []

def show(m):
    with st.chat_message(m["role"]):
        if m["role"] == "user":
            st.write(m["text"]); return
        r = m["data"]
        if r["not_found"]:
            st.warning("Not found in this document. Try rephrasing, or upload another file.")
            return
        st.write(r["answer"])
        st.caption(" · ".join([f"Page {p}" for p in r["pages"]] + [f"{r['confidence']} confidence", f"{r['seconds']}s"]))
        if r["trace"]:
            with st.expander("Tools used"):
                for t in r["trace"]:
                    st.code(f"{t['tool']}({t['input']})\n→ {t['output']}")

for m in st.session_state.chat: show(m)

if q := st.chat_input("Ask about this document"):
    st.session_state.chat.append({"role": "user", "text": q}); show(st.session_state.chat[-1])
    if rag.col.count() == 0:
        st.error("No document text is indexed yet. Upload a text-based PDF and click “Index document” in the sidebar first.")
    elif not api_key:
        st.error("Enter a Gemini API key in the sidebar to ask questions.")
    else:
        try:
            with st.spinner("Thinking…"):
                res = rag.ask(q, api_key=api_key)
        except errors.APIError as exc:
            st.error(f"Gemini API request failed: {exc}")
        else:
            st.session_state.chat.append({"role": "assistant", "data": res}); show(st.session_state.chat[-1])
