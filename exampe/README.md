# 🌐 WebMind — AI-Powered Web Scraper Chatbot
### GenAI Mini Project · LangChain + FAISS + HuggingFace + Gemini

---

## 📌 Project Overview

WebMind accepts any website URL, intelligently scrapes its content across pages,
indexes it using vector embeddings, and exposes a conversational chatbot where
users can ask natural-language questions and receive structured, cited answers.

---

## 🏗️ Architecture & Approach

```
User Input (URL + Question)
        │
        ▼
┌─────────────────────────────────────────────┐
│  SCRAPER  (scraper.py)                       │
│                                             │
│  • requests + trafilatura (clean text)      │
│  • BeautifulSoup4 fallback                  │
│  • Pagination detection (rel=next / ?page=N)│
│  • Image caption extraction (alt/title)     │
│  • Metadata (OG tags, title, description)   │
└──────────────────┬──────────────────────────┘
                   │  List[{url, title, text, images}]
                   ▼
┌─────────────────────────────────────────────┐
│  CHUNKING  (LangChain)                       │
│  RecursiveCharacterTextSplitter             │
│  chunk_size=800, overlap=150                │
│  Preserves source URL per chunk             │
└──────────────────┬──────────────────────────┘
                   │
                   ▼
┌─────────────────────────────────────────────┐
│  EMBEDDINGS  (HuggingFace — FREE)            │
│  sentence-transformers/all-MiniLM-L6-v2     │
│  Runs locally on CPU — no API cost          │
└──────────────────┬──────────────────────────┘
                   │  Dense vectors
                   ▼
┌─────────────────────────────────────────────┐
│  VECTOR STORE  (FAISS — Facebook AI)         │
│  Persisted to disk (faiss_index/)           │
│  Similarity search, k=5 top chunks         │
└──────────────────┬──────────────────────────┘
                   │
                   ▼
┌─────────────────────────────────────────────┐
│  SENTIMENT & EMOTION DETECTION               │
│  TextBlob → polarity + subjectivity         │
│  Keyword rules → emotion label              │
│  → Adapts system prompt dynamically         │
└──────────────────┬──────────────────────────┘
                   │  Augmented question
                   ▼
┌─────────────────────────────────────────────┐
│  LLM  (Google Gemini 1.5 Flash — FREE tier)  │
│  ConversationalRetrievalChain               │
│  ConversationBufferWindowMemory (k=6 turns) │
│  Structured prompt → structured output     │
└──────────────────┬──────────────────────────┘
                   │
                   ▼
┌─────────────────────────────────────────────┐
│  CHAT UI  (Streamlit)                        │
│  Dark luxury theme, sentiment badges        │
│  Source citations, chat history panel      │
│  JSON history persisted to disk            │
└─────────────────────────────────────────────┘
```

---

## 🤔 Why This Approach? (Evaluator Explanation)

### ✅ Why RAG (Retrieval-Augmented Generation)?
RAG is chosen because:
1. **No fine-tuning needed** — we can't fine-tune a model per website.
2. **Real-time knowledge** — LLM has no knowledge of arbitrary websites; RAG injects it.
3. **Grounded answers** — model can only answer from retrieved context → prevents hallucination.
4. **Scalable** — works for any website type: ecommerce, education, news, docs.

### ✅ Why Gemini 1.5 Flash?
- **Free tier** available via Google AI Studio (no credit card needed)
- Very large context window (1M tokens) — handles long retrieved chunks well
- Faster than GPT-4, comparable quality for Q&A tasks
- Alternative: Groq (free Llama-3), HuggingFace Inference API (Mistral)

### ✅ Why FAISS over ChromaDB / Pinecone?
- Runs **100% locally** — no external DB service needed
- Persisted to disk → reloads fast without re-scraping
- Facebook AI's battle-tested similarity search — extremely fast even at 10k chunks

### ✅ Why sentence-transformers/all-MiniLM-L6-v2?
- Runs on **CPU** — no GPU needed for a mini project
- 80MB model, fast inference, excellent semantic similarity for English
- Free, no API calls, no quota limits

### ✅ Why trafilatura over just BeautifulSoup?
- Trafilatura is purpose-built for web article/content extraction
- Removes ads, navbars, footers, cookie banners automatically
- Falls back to BS4 for pages with very little article structure

---

## 🔄 Other Approaches Considered

| Approach | What it is | Why NOT chosen |
|---|---|---|
| **Direct LLM prompting** | Send raw HTML to LLM | Context window too small, expensive per request |
| **OpenAI Assistants API** | File-based RAG via OpenAI | Paid API, not free |
| **Pinecone + OpenAI** | Cloud vector DB + GPT | Both paid services |
| **LlamaIndex** | Alternative to LangChain | More complex setup, same result |
| **ChromaDB** | Local vector DB | Slightly heavier than FAISS; FAISS is simpler for this scope |
| **Scrapy** | Full crawl framework | Overkill; async complexity unnecessary here |
| **Selenium / Playwright** | JS-rendered scraping | Heavy setup; not needed unless site requires JS rendering |
| **Fine-tuning** | Train model on site content | Very expensive, impractical per-website |
| **GraphRAG (Microsoft)** | Graph-based knowledge retrieval | Complex setup; better for huge corpora |

---

## 🚀 Setup & Run

### 1. Clone and install
```bash
git clone <your-repo>
cd web_scraper_chatbot
pip install -r requirements.txt
```

### 2. Get free Gemini API key
Go to https://aistudio.google.com/ → Get API Key (free, no card needed)

### 3. Set environment
```bash
cp .env.example .env
# Edit .env and add your GOOGLE_API_KEY
```

### 4. Run
```bash
streamlit run app.py
```

---

## 📂 Project Structure

```
web_scraper_chatbot/
│
├── app.py              # Streamlit UI (main entry point)
├── scraper.py          # Smart multi-page web scraper
├── rag_pipeline.py     # Chunking, embedding, FAISS, LLM, memory, sentiment
├── requirements.txt    # All dependencies
├── .env.example        # API key template
├── faiss_index/        # Auto-created: persisted vector store
└── chat_history.json   # Auto-created: full conversation log
```

---

## ✨ Key Features Implemented

| Feature | Implementation |
|---|---|
| Any website type | trafilatura + BS4 fallback handles all HTML structures |
| Pagination | `rel=next`, `?page=N`, link-text patterns |
| Image parsing | `alt` + `title` attributes extracted, added to context |
| Contextual Q&A | ConversationalRetrievalChain with 6-turn memory |
| Sentiment detection | TextBlob polarity + keyword emotion rules |
| Structured prompts | Dynamic system prompt adapts per emotion detected |
| Historical data | JSON log: every Q&A, URL, timestamp, sentiment saved |
| Structured output | Bold headings, bullets, source citation in every answer |
| Pretty UI | Dark luxury Streamlit theme, chat bubbles, sentiment badges |

---

## 🛠️ Tech Stack (All Free / Open-Source)

- **LangChain** — orchestration framework
- **FAISS** — local vector similarity search
- **sentence-transformers** — local CPU embeddings
- **Gemini 1.5 Flash** — free LLM (Google AI Studio)
- **trafilatura** — clean text extraction from web pages
- **BeautifulSoup4** — HTML parsing fallback
- **TextBlob** — sentiment analysis
- **Streamlit** — web UI framework
