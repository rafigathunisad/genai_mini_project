import os
import faiss
import json
import numpy as np
from datetime import datetime
from typing import List, Dict

from sentence_transformers import SentenceTransformer
import google.generativeai as genai
from textblob import TextBlob

INDEX_FILE = "faiss.index"
META_FILE = "metadata.json"
CHAT_FILE = "chat_history.json"

model = SentenceTransformer("all-MiniLM-L6-v2")


# ─── SENTIMENT ─────────────────
def detect_sentiment(text):
    blob = TextBlob(text)
    polarity = blob.sentiment.polarity

    if polarity > 0.3:
        tone = "positive"
    elif polarity < -0.2:
        tone = "negative"
    else:
        tone = "neutral"

    return {"polarity": polarity, "tone": tone}


# ─── PREPARE TEXT ──────────────
def combine_page_content(page: Dict) -> str:
    """Combine title, metadata, main text, and image captions"""
    parts = []

    if page.get("title"):
        parts.append(f"TITLE: {page['title']}")

    if page.get("metadata"):
        desc = page["metadata"].get("description", "")
        if desc:
            parts.append(f"DESCRIPTION: {desc}")

    if page.get("text"):
        parts.append(page["text"])

    if page.get("images"):
        captions = [img["caption"] for img in page["images"] if img.get("caption")]
        if captions:
            parts.append("IMAGES: " + ", ".join(captions))

    return "\n\n".join(parts)


# ─── BUILD INDEX ───────────────
def build_index(pages: List[Dict]):
    texts = [combine_page_content(p) for p in pages if p.get("text")]

    embeddings = model.encode(texts)

    dim = embeddings.shape[1]
    index = faiss.IndexFlatL2(dim)
    index.add(np.array(embeddings))

    faiss.write_index(index, INDEX_FILE)

    with open(META_FILE, "w") as f:
        json.dump(pages, f)


def load_index():
    if not os.path.exists(INDEX_FILE):
        return None
    return faiss.read_index(INDEX_FILE)


# ─── RETRIEVE ─────────────────
def retrieve(query, k=3):
    index = load_index()
    if index is None:
        return []

    with open(META_FILE, "r") as f:
        pages = json.load(f)

    q_emb = model.encode([query])
    D, I = index.search(np.array(q_emb), k)

    return [pages[i] for i in I[0] if i < len(pages)]


# ─── GEMINI ───────────────────
def setup_gemini(api_key):
    genai.configure(api_key=api_key)


def generate_answer(question, context, sources):
    prompt = f"""
You are an AI assistant answering based ONLY on website content.

Context:
{context}

Question: {question}

Instructions:
- Answer clearly
- Use bullet points if needed
- If not found, say "Not found in website"
- Mention sources at end
"""

    model = genai.GenerativeModel("gemini-flash-latest")
    response = model.generate_content(prompt)

    answer = response.text

    if sources:
        answer += "\n\n📌 Sources:\n" + "\n".join(set(sources))

    return answer


# ─── HISTORY ──────────────────
def load_history():
    if os.path.exists(CHAT_FILE):
        return json.load(open(CHAT_FILE))
    return []


def save_history(history):
    json.dump(history, open(CHAT_FILE, "w"), indent=2)


# ─── MAIN ─────────────────────
def ask(question, url, api_key):
    setup_gemini(api_key)

    results = retrieve(question)

    if not results:
        return "No relevant information found."

    context = "\n\n".join([combine_page_content(r) for r in results])
    sources = [r["url"] for r in results]

    answer = generate_answer(question, context, sources)

    history = load_history()
    history.append({
        "time": datetime.now().isoformat(),
        "question": question,
        "answer": answer
    })
    save_history(history)

    return answer