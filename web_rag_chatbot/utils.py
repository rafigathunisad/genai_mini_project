import streamlit as st
from rag_pipeline import create_vector_store

@st.cache_resource
def load_vectorstore(text):
    return create_vector_store(text)