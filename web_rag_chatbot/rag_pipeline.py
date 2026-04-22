from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import FAISS
from langchain_community.embeddings import HuggingFaceEmbeddings
import google.generativeai as genai

# 🔑 ADD YOUR KEY
genai.configure(api_key="AIzaSyCX9yhfqEjwtXm8MXfYyahZLGcU64sSSyQ")

model = genai.GenerativeModel("gemini-flash-latest")

embedding_model = HuggingFaceEmbeddings()

def create_vector_store(text):
    if not text or len(text.strip()) < 20:
        raise ValueError("No content available")

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=500,
        chunk_overlap=50
    )

    docs = splitter.split_text(text)

    if len(docs) == 0:
        raise ValueError("No text chunks created")

    return FAISS.from_texts(docs, embedding_model)


def ask_question(vectorstore, query):
    docs = vectorstore.similarity_search(query, k=3)

    context = "\n\n".join([doc.page_content for doc in docs])

    prompt = f"""
You are a product information assistant.

Extract and answer clearly using context.

If product info exists, answer confidently.

Context:
{context}

Question:
{query}

Give:
- Product name
- Price (if available)
- Key features
"""

    response = model.generate_content(prompt)
    return response.text