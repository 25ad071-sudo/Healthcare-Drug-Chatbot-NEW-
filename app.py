import re
from pathlib import Path

import fitz
import streamlit as st
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

APP_DIR = Path(__file__).parent
DATA_DIR = APP_DIR / "data"
DRUG_FILES = {
    "HUMIRA": DATA_DIR / "HUMIRA_PI.pdf",
    "SKYRIZI": DATA_DIR / "SKYRIZI_PI.pdf",
}

st.set_page_config(
    page_title="Healthcare Drug Information Assistant",
    page_icon="💊",
    layout="wide",
)

st.markdown("""
<style>
    .main {background-color: #f7f9fc;}
    .block-container {padding-top: 2rem; max-width: 1050px;}
    .hero {padding: 1.4rem; border-radius: 16px; background: linear-gradient(120deg,#e8f2ff,#eefaf5); margin-bottom: 1rem;}
    .source {background:#eef4fb; padding:10px 14px; border-radius:10px; font-size:0.9rem;}
    div[data-testid="stChatMessage"] {border-radius: 12px;}
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="hero">
  <h1>💊 Healthcare Drug Information Assistant</h1>
  <p>Ask questions about the medicines in your uploaded prescribing-information documents.</p>
</div>
""", unsafe_allow_html=True)

st.warning(
    "Educational document assistant only. It does not diagnose conditions or recommend "
    "treatment. Do not use it to decide a dose, start/stop a medicine, or manage an emergency. "
    "Confirm medical decisions with a qualified healthcare professional."
)

@st.cache_data(show_spinner="Reading and indexing the prescribing information...")
def load_chunks(pdf_path_string):
    pdf_path = Path(pdf_path_string)
    if not pdf_path.exists():
        return []

    chunks = []
    doc = fitz.open(pdf_path)
    for page_index, page in enumerate(doc):
        text = page.get_text("text")
        text = re.sub(r"[ \t]+", " ", text)
        text = re.sub(r"\n{3,}", "\n\n", text).strip()
        if not text:
            continue

        # Split each page into overlapping text sections to keep references precise.
        words = text.split()
        chunk_size, overlap = 180, 35
        start = 0
        while start < len(words):
            piece = " ".join(words[start:start + chunk_size]).strip()
            if piece:
                chunks.append({
                    "text": piece,
                    "page": page_index + 1,
                    "drug": pdf_path.stem.replace("_PI", ""),
                })
            if start + chunk_size >= len(words):
                break
            start += chunk_size - overlap
    doc.close()
    return chunks

def retrieve_answer(question, chunks, top_k=4):
    if not chunks:
        return []

    corpus = [item["text"] for item in chunks]
    vectorizer = TfidfVectorizer(
        lowercase=True,
        stop_words="english",
        ngram_range=(1, 2),
        sublinear_tf=True,
    )
    matrix = vectorizer.fit_transform(corpus + [question])
    scores = cosine_similarity(matrix[-1], matrix[:-1]).flatten()
    ranked = scores.argsort()[::-1][:top_k]

    results = []
    for idx in ranked:
        if scores[idx] > 0:
            item = dict(chunks[idx])
            item["score"] = float(scores[idx])
            results.append(item)
    return results

with st.sidebar:
    st.header("Document selection")
    selected_drug = st.selectbox("Choose a medicine", list(DRUG_FILES.keys()))
    st.caption("The chatbot searches only the selected medicine's prescribing information.")
    st.divider()
    st.subheader("Available documents")
    st.write("📄 HUMIRA – prescribing information")
    st.write("📄 SKYRIZI – prescribing information")
    st.divider()
    if st.button("Clear conversation", use_container_width=True):
        st.session_state.messages = []
        st.rerun()

pdf_path = DRUG_FILES[selected_drug]
if not pdf_path.exists():
    st.error(f"Dataset PDF not found: {pdf_path}")
    st.info("Place the original PDF in the project's data folder using the expected filename.")
    st.stop()

chunks = load_chunks(str(pdf_path))
if not chunks:
    st.error("No selectable text was extracted from this PDF. This prototype expects text-based PDFs.")
    st.stop()

st.caption(f"Selected: {selected_drug}  •  Indexed sections: {len(chunks)}")

if "messages" not in st.session_state:
    st.session_state.messages = []

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        if message.get("sources"):
            with st.expander("View document sources"):
                for source in message["sources"]:
                    st.markdown(
                        f"- **{source['drug']} – page {source['page']}**  "
                        f"(retrieval similarity: {source['score']:.3f})"
                    )
                    st.write(source["text"][:900] + ("..." if len(source["text"]) > 900 else ""))

suggestions = [
    "What conditions is this medicine indicated for?",
    "What are the common side effects?",
    "What warnings and precautions are mentioned?",
    "What tests are recommended before treatment?",
]
st.markdown("**Try asking:**")
cols = st.columns(2)
for i, suggestion in enumerate(suggestions):
    if cols[i % 2].button(suggestion, key=f"suggest_{i}", use_container_width=True):
        st.session_state.pending_question = suggestion

question = st.chat_input(f"Ask a question about {selected_drug}...")
if "pending_question" in st.session_state:
    question = st.session_state.pop("pending_question")

if question:
    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.markdown(question)

    matches = retrieve_answer(question, chunks)
    with st.chat_message("assistant"):
        if not matches or matches[0]["score"] < 0.035:
            answer = (
                f"I could not find a sufficiently relevant answer in the {selected_drug} "
                "prescribing-information document. Try using different words or ask about "
                "indications, warnings, precautions, adverse reactions, administration, or storage. "
                "Please consult a healthcare professional for medical decisions."
            )
            st.markdown(answer)
            sources = []
        else:
            answer = (
                f"I found the following relevant information in the **{selected_drug} "
                "prescribing information**. The passages below are retrieved from the document; "
                "they are not an individualized medical recommendation."
            )
            st.markdown(answer)
            sources = matches[:3]
            for n, source in enumerate(sources, start=1):
                with st.expander(f"Source {n}: {selected_drug}, page {source['page']}", expanded=(n == 1)):
                    st.write(source["text"])
            st.info(
                "Please read the cited document section in context. Dosage and treatment "
                "decisions must be made by the prescribing clinician."
            )

    st.session_state.messages.append({
        "role": "assistant",
        "content": answer,
        "sources": sources,
    })

st.divider()
st.caption(
    "Prototype note: This version uses TF-IDF document retrieval. It does not generate "
    "clinically validated answers and may retrieve incomplete passages. Always verify against "
    "the original prescribing information."
)
