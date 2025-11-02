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

from src.evolution import evolve_prompts
from src.main import run_discovery_pipeline
from src.vector_store import load_vector_store, get_embeddings_model, FAISS_INDEX_PATH
from src.evaluation import judge_output
from src.feedback import FEEDBACK_LOG_PATH, record_feedback_llm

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
            results, all_candidates = run_discovery_pipeline(prospect_type.lower(), db_retriever)

            # if results:
            #     st.success(f"Discovery complete! Found {len(results)} potential {prospect_type}.")
            #     df = pd.DataFrame(results)
            #     st.dataframe(df, use_container_width=True, height=35 * (len(df) + 1))
            # else:
            #     st.warning("No suitable prospects were found based on the provided documents. Try refining your documents or checking the agent logs.")
            
            if not results:
                st.warning("No prospects found. Try refining your documents or checking logs.")
                st.stop()

            st.session_state['results'] = results
            st.session_state['all_candidates'] = all_candidates
            
            st.success(f"Discovery complete! Found {len(results)} potential {prospect_type}.")
            df = pd.DataFrame(results)
            st.dataframe(df, use_container_width=True, height=35 * (len(df) + 1))
            # st.subheader("🤖 LLM Judge Evaluation")
            # with st.spinner("LLM Judge reviewing results..."):
            #     judge_feedback = judge_output(all_candidates, prospect_type, db_retriever)
            #     st.json(judge_feedback)
            #     record_feedback_llm(judge_feedback)

            #     with st.spinner("Updating agent prompts based on judge feedback..."):
            #         evolve_prompts()
            #         st.success("Prompts have been evolved for future runs!")

            # st.success(f"LLM feedback saved to {FEEDBACK_LOG_PATH}")
    

            # st.subheader("🧑 Human Feedback")
            # st.write("Rate each company’s relevance and add optional comments to help the AI evolve.")

            # for i, row in df.iterrows():
            #     with st.expander(f"{row['Company Name']} - Provide Feedback"):
            #         # Using forms to prevent page reloads
            #         with st.form(key=f"feedback_form_{i}"):
            #             col1, col2 = st.columns([1, 2])
            #             with col1:
            #                 vote = st.radio(
            #                     f"Your rating for {row['Company Name']}:",
            #                     ["👍 Upvote", "👎 Downvote"]
            #                 )
            #             with col2:
            #                 reason = st.text_area("Reason (optional):")

            #             if st.form_submit_button("Submit Feedback"):
            #                 record_feedback(row, vote, reason, prospect_type)
            #                 st.success("Feedback recorded!")

        except Exception as e:
            st.error(f"An error occurred during the discovery pipeline: {e}")

st.divider()
# Step 2: LLM Judge
if 'all_candidates' in st.session_state and st.button("🧠 Run LLM Judge"):
    with st.spinner("LLM reviewing results..."):
        try:
            judge_feedback = judge_output(st.session_state['all_candidates'], prospect_type, db_retriever)
            st.session_state['feedback'] = judge_feedback
            st.json(judge_feedback)
            record_feedback_llm(judge_feedback)
            st.success(f"LLM feedback saved to {FEEDBACK_LOG_PATH}")
        except Exception as e:
            st.error(f"An error occurred during LLM Judge evaluation: {e}")

st.divider()

# Step 3: Evolution Agent
if 'feedback' in st.session_state and st.button("⚡ Evolve Prompts"):
    with st.spinner("Evolving prompts based on feedback..."):
        try:
            old_prompts, new_prompts = evolve_prompts()
            st.success("Prompts have been evolved for future runs!")

            import difflib, json

            def show_prompt_diff(old_prompts, new_prompts):
                old_text = json.dumps(old_prompts, indent=2).splitlines()
                new_text = json.dumps(new_prompts, indent=2).splitlines()

                diff = difflib.unified_diff(
                    old_text,
                    new_text,
                    fromfile="Before Evolution",
                    tofile="After Evolution",
                    lineterm=""
                )
                diff_output = "\n".join(diff)
                if diff_output.strip():
                    st.subheader("🔍 Prompt Evolution Diff")
                    st.code(diff_output, language="diff")
                else:
                    st.info("No significant changes detected.")

            show_prompt_diff(old_prompts, new_prompts)

            with st.expander("📜 View Full Prompts Before and After"):
                col1, col2 = st.columns(2)
                with col1:
                    st.markdown("**Before Evolution**")
                    st.code(json.dumps(old_prompts, indent=2), language="json")
                with col2:
                    st.markdown("**After Evolution**")
                    st.code(json.dumps(new_prompts, indent=2), language="json")
        except Exception as e:
            st.error(f"An error occurred during prompt evolution: {e}")