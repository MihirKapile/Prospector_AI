"""
ease-proto-groq: Streamlit UI for AI Prospect Discovery Engine

This app orchestrates a multi-agent workflow to find and qualify potential customers or partners for your company.

Workflow:
1. Loads a FAISS vector index of your company context.
2. Lets you select a goal (Customer or Partner).
3. Runs the agent pipeline to generate an ideal profile, search the web, and qualify prospects.
4. Displays deduplicated results in a table.
5. Sidebar explains the process.
"""

import streamlit as st
import pandas as pd
from dotenv import load_dotenv
import os

from src.main import run_discovery_pipeline
from src.vector_store import load_vector_store, get_embeddings_model, FAISS_INDEX_PATH

load_dotenv()

st.set_page_config(
    page_title="AI Prospect Discovery Engine",
    page_icon="🤖",
    layout="wide"
)

st.title("🤖 AI Prospect Discovery Engine")
st.markdown("This prototype uses a multi-agent system to find potential prospects based on your company's documents.")

@st.cache_resource
def initialize_system():
    """
    Loads the pre-built FAISS index and embeddings model.
    This function is cached to ensure it only runs once per session.
    """
    if not os.path.exists(FAISS_INDEX_PATH):
        st.error(f"FAISS index not found!")
        st.stop()
    
    embeddings = get_embeddings_model()
    db = load_vector_store(embeddings)
    return db.as_retriever(search_kwargs={"k": 5})

try:
    db_retriever = initialize_system()
    st.success("System initialized successfully. Ready to find prospects.")
except Exception as e:
    st.error(f"A critical error occurred during initialization: {e}")
    st.stop()

st.header("1. Select Your Goal")
prospect_type = st.radio(
    "Are you looking for Customers or Partners?",
    ("Customers", "Partners"),
    horizontal=True,
    label_visibility="collapsed"
)

st.divider()

if st.button(f"🚀 Discover Potential {prospect_type}", use_container_width=True):
    with st.spinner(f"The AI agents are collaborating to find {prospect_type}... This may take a minute or two."):
        try:
            results = run_discovery_pipeline(prospect_type.lower(), db_retriever)

            if results:
                st.success(f"Discovery complete! Found {len(results)} potential {prospect_type}.")
                df = pd.DataFrame(results)
                st.dataframe(df, use_container_width=True, height=35 * (len(df) + 1))
            else:
                st.warning("No suitable prospects were found based on the provided documents. Try refining your documents or checking the agent logs.")

        except Exception as e:
            st.error(f"An error occurred during the discovery pipeline: {e}")

st.sidebar.header("How It Works")
st.sidebar.info(
    "This application follows a multi-step, agent-driven process:\n"
    "1. **Offline Indexing**: First, run `build_index.py` to process your documents in `/data/docs` into a searchable vector database (FAISS).\n"
    "2. **Real-time Analysis**: When you click discover, the app uses this database to create a profile of your ideal prospect.\n"
    "3. **Web Search**: It then scours the web for companies matching this profile.\n"
    "4. **AI Qualification**: Finally, an AI analyst agent vets each potential prospect, providing a rationale for its selection."
)