"""
app.py
Day 23 - AI with Web Search Tool (DuckDuckGo)

Exact same 4-step loop as Day 22's calculator project:
1. Send user's question + available tools to Groq
2. Groq decides: answer directly, OR call the web_search tool
3. If it wants the tool, WE actually run the real search
4. We send the real results back to Groq, which writes the final answer
"""

import os
import json
import streamlit as st
from groq import Groq, BadRequestError
from dotenv import load_dotenv

from web_search import search_web

load_dotenv()

client = Groq(api_key=os.getenv("GROQ_API_KEY"))

# Describes our web search function to the AI - same pattern as Day 22's calculator
tools = [
    {
        "type": "function",
        "function": {
            "name": "search_web",
            "description": (
                "Searches the live internet for current information. "
                "Use this for recent events, news, current facts, prices, "
                "or anything that may have changed after your training data, "
                "or anything you are not confident about. "
                "Do NOT use this for general knowledge you already know well "
                "(e.g. historical facts, basic definitions, math)."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "The search query, e.g. 'latest AI news' or 'current weather in Pune'",
                    }
                },
                "required": ["query"],
            },
        },
    }
]

# Maps tool name -> actual Python function to run
available_functions = {
    "search_web": search_web,
}


def ask_ai(user_question: str) -> str:
    """Runs the full tool-calling loop and returns the AI's final answer."""

    messages = [{"role": "user", "content": user_question}]

    # Step 1: Send question + available tools to Groq
    try:
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=messages,
            tools=tools,
            tool_choice="auto",
        )
    except BadRequestError as e:
        # Sometimes the model generates a malformed tool call (a model-side
        # glitch, not a code bug). When this happens, retry once WITHOUT
        # tools - but tell the model explicitly that live search failed,
        # so it doesn't confidently assert outdated "knowledge cutoff" facts
        # as if they were still true.
        if "tool_use_failed" in str(e):
            fallback_messages = messages + [{
                "role": "user",
                "content": (
                    "(System note: a live web search was attempted but failed "
                    "to execute due to a technical error. You do NOT have access "
                    "to current information right now. If this question depends "
                    "on anything that could have happened or changed after your "
                    "training data, you MUST say clearly that you cannot confirm "
                    "the current answer, rather than assuming your training data "
                    "is still accurate or that the event hasn't happened yet.)"
                )
            }]
            fallback_response = client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=fallback_messages,
            )
            return (
                fallback_response.choices[0].message.content
                + "\n\n*(Note: the search tool call failed to generate correctly, "
                "so this answer is from the model's own knowledge, not a live search.)*"
            )
        else:
            raise  # some other error - don't hide it, let it surface

    response_message = response.choices[0].message
    tool_calls = response_message.tool_calls

    # Step 2: Check if the model wants to search
    if not tool_calls:
        return response_message.content

    # Step 3: Model wants to call the search tool - actually run it
    messages.append(response_message)

    for tool_call in tool_calls:
        function_name = tool_call.function.name
        function_args = json.loads(tool_call.function.arguments)

        function_to_call = available_functions[function_name]
        function_result = function_to_call(**function_args)

        messages.append({
            "role": "tool",
            "tool_call_id": tool_call.id,
            "name": function_name,
            "content": function_result,
        })

    # Step 4: Send the real search results back so Groq can write the final answer
    try:
        final_response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=messages,
        )
    except BadRequestError as e:
        return f"The model received the search results but failed to generate a final answer. Error: {e}"

    return final_response.choices[0].message.content


# --- Streamlit UI ---
st.set_page_config(page_title="Day 23 - Web Search Tool", page_icon="🔎")
st.title("🔎 Day 23 — AI with Web Search Tool")
st.caption("Ask about current events, recent news, or anything that needs live information.")

st.info(
    "⚠️ Heads up: this uses an unofficial DuckDuckGo search library. "
    "If you see a 'search unavailable' message, it's likely rate-limited - "
    "wait a bit and try again. This is a known limitation, not a bug in code.",
    icon="⚠️"
)

user_input = st.text_input("Ask something:", placeholder="What's the latest news about AI today?")

if st.button("Ask"):
    if user_input.strip() == "":
        st.warning("Please type a question first.")
    else:
        with st.spinner("Thinking (and maybe searching)..."):
            answer = ask_ai(user_input)
        st.write("**Answer:**")
        st.write(answer)