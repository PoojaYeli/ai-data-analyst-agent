import sqlite3
import streamlit as st
from pathlib import Path
import openai
import re
from agent import Agent

db_path = Path(__file__).resolve().parent / "chinook.db"


def escape_all_markdown(text):
    """For text typed by the visitor: show it exactly as written."""
    special_chars = r"\`*_{}[]()#+-.!|>$"
    return re.sub(f"([{re.escape(special_chars)}])", r"\\\1", str(text))


def escape_dollars(text):
    """For the model's answer: keep its formatting, but stop $ starting a formula."""
    return str(text).replace("$", "\\$")


st.set_page_config(
    page_title="AI Data Analyst",
    layout="wide",
    initial_sidebar_state="collapsed"
)
st.header("AI Data Analyst")
st.divider()

if "results" not in st.session_state:
    st.session_state.results = []

main_col1, main_col2 = st.columns([200,350])

with main_col1:
    st.subheader("Ask a question")

    with st.form(key="query_form", clear_on_submit=True):
        user_input = st.text_area(
            "Enter your question",
            placeholder="e.g. Show me the top 10 customers by sales...",
            height=150,
            label_visibility="collapsed"
        )

        submit = st.form_submit_button(
            "",
            icon=":material/send:",
            use_container_width=True
        )

with main_col2:

    if submit:
        if not user_input.strip():
            st.warning("input cannot be empty, please ask a question!")
        else:
            agent = None
            try:
                agent = Agent(db_path)
                with st.spinner("Analysing the data..."):
                    final_result = agent.run_agent(user_input)
                    # print(final_result)

                st.session_state.results.append({
                    "question": user_input,
                    "answer": final_result
                })


            except (RuntimeError, openai.OpenAIError, sqlite3.Error) as error:
                st.error("Something went wrong while answering. Please try again.")
                print(error)

            finally:
                if agent is not None:
                    agent.close_database_connection()

    total = len(st.session_state.results)
    if total > 0:
        st.subheader("Results")
        st.write("")

        with st.container(height=500, border=False):
            for index, item in enumerate(reversed(st.session_state.results)):
                question_number = total - index
                st.markdown(
                    f"**Question {question_number}:** {escape_all_markdown(item['question'])}"
                )
                st.markdown(
                    f"**Result:** {escape_dollars(item['answer'])}"
                )
                st.divider()