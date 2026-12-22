from pathlib import Path
import re

from flask import Flask, jsonify, request, send_from_directory
from pypdf import PdfReader

BASE_DIR = Path(__file__).resolve().parent
PDF_FOLDER = BASE_DIR / "documents"

app = Flask(__name__, static_folder="static")


def search_pdfs(question):
    """Return relevant text passages with their PDF and page references."""
    question_words = {
        word.lower()
        for word in re.findall(r"[a-zA-Z0-9]+", question)
        if len(word) > 2
    }

    results = []

    for pdf_path in PDF_FOLDER.glob("*.pdf"):
        reader = PdfReader(str(pdf_path))

        for page_number, page in enumerate(reader.pages, start=1):
            page_text = " ".join((page.extract_text() or "").split())
            if not page_text:
                continue

            page_words = {
                word.lower()
                for word in re.findall(r"[a-zA-Z0-9]+", page_text)
            }
            score = len(question_words & page_words)

            if score:
                results.append({
                    "score": score,
                    "text": page_text,
                    "file": pdf_path.name,
                    "page": page_number,
                })

    results.sort(key=lambda item: item["score"], reverse=True)
    best_results = results[:3]

    if not best_results:
        return {
            "answer": (
                "I couldn't find a matching passage in the supplied documents. "
                "Please check the source documents or ask a pharmacist or clinician."
            ),
            "sources": [],
        }

    return {
        "answer": "\n\n".join(item["text"] for item in best_results),
        "sources": [
            {"file": item["file"], "page": item["page"]}
            for item in best_results
        ],
    }


@app.get("/")
def home():
    return send_from_directory(app.static_folder, "index.html")


@app.post("/api/chat")
def chat():
    data = request.get_json(silent=True) or {}
    question = str(data.get("question", "")).strip()

    if not question:
        return jsonify({"error": "Please enter a question."}), 400

    if len(question) > 1000:
        return jsonify({"error": "Question must be 1000 characters or fewer."}), 400

    return jsonify(search_pdfs(question))


if __name__ == "__main__":
    print("Website is running at http://127.0.0.1:5000")
    app.run(host="127.0.0.1", port=5000, debug=True)
