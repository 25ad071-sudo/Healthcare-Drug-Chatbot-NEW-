# Healthcare Drug Information Assistant

A local VS Code prototype that searches two uploaded prescribing-information PDFs:
- HUMIRA (adalimumab)
- SKYRIZI (risankizumab-rzaa)

## Requirements
- macOS, Windows, or Linux
- Python 3.10–3.12 recommended
- Visual Studio Code

## Run on macOS

1. Extract the ZIP file.
2. Open the `Healthcare_Drug_Chatbot` folder in VS Code.
3. Open Terminal > New Terminal.
4. Create a virtual environment:

   ```bash
   python3 -m venv .venv
   ```

5. Activate it:

   ```bash
   source .venv/bin/activate
   ```

6. Install packages:

   ```bash
   python -m pip install --upgrade pip
   pip install -r requirements.txt
   ```

7. Start the prototype:

   ```bash
   python -m streamlit run app.py
   ```

8. A browser tab should open. If it does not, copy the Local URL shown in Terminal (usually http://localhost:8501) into your browser.

## Run on Windows

Activate the environment with:

```powershell
.venv\Scripts\activate
```

Then install requirements and run Streamlit as above.

## Project structure

```text
Healthcare_Drug_Chatbot/
├── app.py
├── requirements.txt
├── README.md
└── data/
    ├── HUMIRA_PI.pdf
    └── SKYRIZI_PI.pdf
```

## How it works
1. PyMuPDF extracts text page by page from the selected PDF.
2. The app splits text into overlapping sections and retains page numbers.
3. TF-IDF and cosine similarity rank sections relevant to the user's question.
4. The interface displays the retrieved passages and their PDF page references.

## Important limitations
This is a document-search prototype, not a medically validated generative AI system. It does not provide personalized treatment advice, diagnose disease, or calculate a patient's dose. It can miss relevant text or retrieve incomplete context. Always verify information in the original prescribing information and consult a qualified healthcare professional.
