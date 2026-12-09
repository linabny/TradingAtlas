import streamlit as st

from utils.copilot import (
    DEFAULT_GEMINI_MODEL, MAX_QUESTION_LENGTH, MAX_SAVED_MESSAGES, CopilotError, ask_gemini, gemini_setting,
)
from utils.portfolio_state import copilot_context, describe_history, require_portfolio
from utils.styles_utils import apply_styles

EXAMPLES = (
    "How diversified is my portfolio?",
    "Which holdings contribute most to my portfolio’s concentration?",
    "What do volatility and the Sharpe ratio mean?",
    "How does my portfolio compare with the minimum-volatility allocation?",
    "What assumptions are behind these forecasts?",
)

st.set_page_config(page_title="Ask Copilot", layout="wide")
apply_styles()
st.title("Ask Copilot")
portfolio = require_portfolio()
describe_history(portfolio)
st.caption(
    "Sending a question shares calculated portfolio context and recent messages with Google Gemini. "
    "Use the synthetic demo for public demonstrations and keep personal information out of chat."
)
api_key = gemini_setting("GEMINI_API_KEY")
model = gemini_setting("GEMINI_MODEL") or DEFAULT_GEMINI_MODEL
if not api_key:
    st.info("To enable Gemini, set GEMINI_API_KEY in .env locally or in the Streamlit app secrets.")

if st.button("Clear conversation"):
    st.session_state.pop("copilot_messages", None)

with st.expander("Example questions", expanded=not st.session_state.get("copilot_messages")):
    selected_examples = [question for question in EXAMPLES if st.button(question, disabled=not api_key)]

messages = st.session_state.setdefault("copilot_messages", [])
for message in messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

question = st.chat_input("Ask about your portfolio", disabled=not api_key, max_chars=MAX_QUESTION_LENGTH)
if selected_examples:
    question = selected_examples[0]
if question and question.strip() and api_key:
    user_message = {"role": "user", "content": question.strip().replace(api_key, "[redacted]")[:MAX_QUESTION_LENGTH]}
    with st.chat_message("user"):
        st.markdown(user_message["content"])
    with st.chat_message("assistant"):
        try:
            with st.spinner("Asking Gemini…"):
                answer = ask_gemini(api_key, model, copilot_context(portfolio), [*messages, user_message])
            st.markdown(answer)
            messages.extend([user_message, {"role": "assistant", "content": answer}])
            del messages[:-MAX_SAVED_MESSAGES]
        except CopilotError as error:
            st.error(str(error))
        except Exception:
            st.error("Ask Copilot could not complete this request. Try again or reload the portfolio.")
