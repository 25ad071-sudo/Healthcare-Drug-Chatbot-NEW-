from flask import Flask, render_template, request, jsonify
import pymupdf
import os
import re

app = Flask(__name__)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_FOLDER = os.path.join(BASE_DIR, "data")

drug_data = {}


# LOAD PDF DOCUMENTS
def load_pdf_data():

    drug_data.clear()

    if not os.path.exists(DATA_FOLDER):
        print("Data folder not found!")
        return

    for filename in os.listdir(DATA_FOLDER):

        if filename.lower().endswith(".pdf"):

            path = os.path.join(DATA_FOLDER, filename)

            document = pymupdf.open(path)

            pages = []

            for page_number, page in enumerate(document):

                text = page.get_text()

                pages.append({
                    "page": page_number + 1,
                    "text": text
                })

            drug_data[filename] = pages

            print("Loaded:", filename)

    print("All PDF documents loaded!")


# SEARCH DRUG INFORMATION
def search_information(question, selected_drug):

    question = question.lower()

    stopwords = {
        "what", "which", "when", "where",
        "does", "the", "is", "are", "for",
        "can", "how", "about", "with", "and",
        "this", "that", "tell", "me", "please"
    }

    words = set(
        re.findall(r'\b[a-zA-Z]{3,}\b', question)
    )

    words -= stopwords

    # Expand search based on question category

    if any(word in question for word in
           ["use", "uses", "used", "purpose"]):

        words.update([
            "indicated",
            "indication",
            "treatment",
            "approved"
        ])

    if any(word in question for word in
           ["side effect", "effects", "reaction"]):

        words.update([
            "adverse",
            "reactions",
            "safety"
        ])

    if any(word in question for word in
           ["warning", "danger", "risk"]):

        words.update([
            "warning",
            "serious",
            "infection",
            "malignancy"
        ])

    if "precaution" in question:

        words.update([
            "precautions",
            "monitoring",
            "screening"
        ])

    results = []

    for filename, pages in drug_data.items():

        if selected_drug.lower() not in filename.lower():

            continue

        for item in pages:

            text = item["text"]

            clean_text = re.sub(
                r'\s+', ' ', text
            ).strip()

            text_words = set(
                re.findall(
                    r'\b[a-zA-Z]{3,}\b',
                    clean_text.lower()
                )
            )

            score = len(words & text_words)

            if score > 0:

                results.append({
                    "score": score,
                    "text": clean_text,
                    "filename": filename,
                    "page": item["page"]
                })

    results.sort(
        key=lambda x: x["score"],
        reverse=True
    )

    return results[:3]


# HOME PAGE
@app.route("/")
def home():

    return render_template("index.html")


# CHATBOT API
@app.route("/ask", methods=["POST"])
def ask():

    data = request.get_json()

    question = data.get("question", "").strip()

    selected_drug = data.get(
        "drug", ""
    ).lower()

    if not question:

        return jsonify({
            "answer": "Please enter your question."
        })

    if selected_drug not in ["humira", "skyrizi"]:

        return jsonify({
            "answer": "Please select HUMIRA or SKYRIZI first."
        })

    results = search_information(
        question,
        selected_drug
    )

    if not results:

        return jsonify({
            "answer":
            "I could not find relevant information "
            "in the selected drug document. "
            "Try asking your question differently.",
            "sources": []
        })

    response = []

    sources = []

    for result in results:

        text = result["text"]

        # Extract useful sentences

        sentences = re.split(
            r'(?<=[.!?])\s+',
            text
        )

        useful_sentences = []

        for sentence in sentences:

            if len(sentence) > 35:

                useful_sentences.append(sentence)

            if len(useful_sentences) >= 3:

                break

        if useful_sentences:

            response.append(
                " ".join(useful_sentences)
            )

        sources.append({
            "file": result["filename"],
            "page": result["page"]
        })

    return jsonify({

        "answer": "\n\n".join(response),

        "sources": sources

    })


if __name__ == "__main__":

    load_pdf_data()

    app.run(
        debug=True,
        host="127.0.0.1",
        port=5000
    )
