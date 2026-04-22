import streamlit as st
import time
import os
from scraper import scrape_website
from rag_pipeline import build_index, ask, detect_sentiment, load_history

st.set_page_config(page_title="WebMind", layout="wide")

# Session
if "messages" not in st.session_state:
    st.session_state.messages = []
if "scraped" not in st.session_state:
    st.session_state.scraped = False

# Sidebar
st.sidebar.title("🌐 WebMind")
api_key = st.sidebar.text_input("Gemini API Key", type="password")

url = st.sidebar.text_input("Enter URL")
scrape_btn = st.sidebar.button("Scrape Website")

# Scrape
if scrape_btn:
    pages = scrape_website(url)

    if not pages:
        st.error("Failed to scrape website")
    else:
        build_index(pages)
        st.session_state.scraped = True
        st.success("Website indexed!")

# Chat UI
st.title("💬 Chat with Website")

for msg in st.session_state.messages:
    st.chat_message(msg["role"]).write(msg["content"])

if st.session_state.scraped:
    user_input = st.chat_input("Ask something...")

    if user_input:
        st.session_state.messages.append({"role": "user", "content": user_input})

        with st.spinner("Thinking..."):
            answer = ask(user_input, url, api_key)

        st.session_state.messages.append({"role": "assistant", "content": answer})

        st.rerun()
else:
    st.info("Enter URL and scrape first")