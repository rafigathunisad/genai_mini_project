import streamlit as st
from scraper import scrape_website
from utils import load_vectorstore
from rag_pipeline import ask_question

st.set_page_config(page_title="AI Website Chatbot", layout="wide")

st.title("🌐 AI Website Chatbot")

# Session state
if "vectorstore" not in st.session_state:
    st.session_state.vectorstore = None

if "chat" not in st.session_state:
    st.session_state.chat = []

# Sidebar
st.sidebar.header("Load Website")
url = st.sidebar.text_input("Enter URL")

if st.sidebar.button("Load Website"):
    with st.spinner("Scraping..."):
        text = scrape_website(url)

        try:
            st.session_state.vectorstore = load_vectorstore(text)
            st.sidebar.success("Website loaded!")
        except Exception as e:
            st.sidebar.error(f"Error: {e}")

# Chat
query = st.text_input("Ask a question")

if st.button("Ask"):
    if st.session_state.vectorstore is None:
        st.warning("Load website first!")
    else:
        with st.spinner("Thinking..."):
            answer = ask_question(st.session_state.vectorstore, query)

        st.session_state.chat.append(("You", query))
        st.session_state.chat.append(("Bot", answer))

# Display chat
for role, msg in st.session_state.chat:
    if role == "You":
        st.markdown(f"**🧑 You:** {msg}")
    else:
        st.markdown(f"**🤖 Bot:** {msg}")