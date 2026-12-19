import json
import os
import re
import nltk
from nltk.corpus import stopwords
from nltk.stem import PorterStemmer
from nltk.tokenize import word_tokenize
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from flask import Flask, render_template, request, jsonify

# Download required NLTK resources only if not already installed
REQUIRED_NLTK = {
    "punkt": "tokenizers/punkt",
    "punkt_tab": "tokenizers/punkt_tab",
    "stopwords": "corpora/stopwords",
}
for resource, path in REQUIRED_NLTK.items():
    try:
        nltk.data.find(path)
    except LookupError:
        nltk.download(resource, quiet=True)

app = Flask(__name__)
stemmer = PorterStemmer()
stop_words = set(stopwords.words("english"))


def preprocess(text: str) -> str:
    """Clean, tokenize, remove stopwords, and stem input text."""
    text = text.lower()
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    tokens = word_tokenize(text)
    cleaned = [
        stemmer.stem(tok)
        for tok in tokens
        if tok not in stop_words and len(tok) > 1
    ]
    return " ".join(cleaned)


FAQ_PATH = os.path.join(os.path.dirname(__file__), "faqs.json")
with open(FAQ_PATH, "r", encoding="utf-8") as f:
    FAQS = json.load(f)

processed_questions = [preprocess(item["question"]) for item in FAQS]
vectorizer = TfidfVectorizer()
faq_vectors = vectorizer.fit_transform(processed_questions)


@app.route("/")
def index():
    """Render the FAQ chatbot website."""
    return render_template("index.html")


@app.route("/chat", methods=["POST"])
def chat():
    """Match user question against FAQs using TF-IDF cosine similarity."""
    data = request.get_json() or {}
    user_message = (data.get("message") or "").strip()

    if not user_message:
        return jsonify({"reply": "Please type a question."})

    processed_input = preprocess(user_message)
    if not processed_input:
        return jsonify({
            "reply": "Could you please rephrase your question with a few more details?"
        })

    user_vector = vectorizer.transform([processed_input])
    similarities = cosine_similarity(user_vector, faq_vectors)[0]
    best_idx = int(similarities.argmax())
    best_score = float(similarities[best_idx])

    if best_score < 0.15:
        return jsonify({
            "reply": "Sorry, I couldn't find a matching FAQ. Please contact support@example.com.",
            "confidence": round(best_score, 2)
        })

    return jsonify({
        "reply": FAQS[best_idx]["answer"],
        "matched_question": FAQS[best_idx]["question"],
        "confidence": round(best_score, 2)
    })


if __name__ == "__main__":
    app.run(debug=True, use_reloader=False, port=5002)
