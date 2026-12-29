import uuid

import streamlit as st
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage

from langgraph_rag_backend import (chatbot,
                                   ingest_pdf,
                                   retrieve_all_threads,
                                   thread_document_metadata)

# =========================== Utilities ===========================

def generate_thread_id():
    return str(uuid.uuid4())  # string, to match the IDs stored in SQLite

def reset_chat():
    thread_id = generate_thread_id()
    st.session_state['thread_id'] = thread_id
    add_thread(thread_id)
    st.session_state['message_history'] = []

def add_thread(thread_id):
    if thread_id not in st.session_state['chat_threads']:
        st.session_state['chat_threads'].append(thread_id)

def load_conversation(thread_id):
    state = chatbot.get_state(config={"configurable": {"thread_id": thread_id}})
    return state.values.get("messages", [])

def extract_text(content):
    """Return plain text whether content is a string or a list of blocks."""
    if isinstance(content, str):
        return content
    return "".join(
        block.get("text", "")
        for block in content
        if isinstance(block, dict) and block.get("type") == "text"
    )

def make_title(text):
    text = " ".join(text.split())
    return text[:30] + "..." if len(text) > 30 else text

def get_title(thread_id):
    titles = st.session_state["chat_titles"]
    if thread_id not in titles:
        for msg in load_conversation(thread_id):
            if isinstance(msg, HumanMessage):
                titles[thread_id] = make_title(extract_text(msg.content))
                break
    return titles.get(thread_id, "New chat")

# ======================= Session Initialization ===================
if "message_history" not in st.session_state:
    st.session_state["message_history"] = []

if "thread_id" not in st.session_state:
    st.session_state["thread_id"] = generate_thread_id()

if "chat_threads" not in st.session_state:
    st.session_state["chat_threads"] = retrieve_all_threads()

if "chat_titles" not in st.session_state:
    st.session_state["chat_titles"] = {}

if "ingested_docs" not in st.session_state:
    st.session_state["ingested_docs"] = {}

add_thread(st.session_state["thread_id"])

thread_key = st.session_state["thread_id"]
thread_docs = st.session_state["ingested_docs"].setdefault(thread_key, {})
selected_thread = None

# ============================ Sidebar ============================

st.sidebar.title("Langgraph PDF Chatbot with RAG")

if st.sidebar.button("New Chat", use_container_width=True):
    reset_chat()
    st.rerun()

if thread_docs:
    latest_doc = list(thread_docs.values())[-1]
    st.sidebar.success(
        f"Using `{latest_doc.get('filename')}` "
        f"({latest_doc.get('chunks')} chunks from {latest_doc.get('documents')} pages)"
    )
else:
    st.sidebar.info("No PDF indexed yet!")

uploaded_pdf = st.sidebar.file_uploader(
    "Upload a PDF file for this chat",
    type=["pdf"],
    key=f"pdf-{thread_key}",  # stops a PDF carrying over into a new chat
)
if uploaded_pdf:
    if uploaded_pdf.name in thread_docs:
        st.sidebar.info(f"{uploaded_pdf.name} is already processed for this chat.")
    else:
        with st.sidebar.status("Indexing PDF...", expanded=True) as status_box:
            summary = ingest_pdf(
                uploaded_pdf.getvalue(),
                thread_id=thread_key,
                filename=uploaded_pdf.name,
            )
            thread_docs[uploaded_pdf.name] = summary
            status_box.update(label="PDF indexed", state="complete", expanded=False)

# ============================ Main Layout ========================
st.title("Multi Utility Chatbot")

for message in st.session_state["message_history"]:
    with st.chat_message(message["role"]):
        st.text(message["content"])

user_input = st.chat_input("Whatever you need to know about your document or Use tools")

if user_input:
    st.session_state["message_history"].append({"role": "user", "content": user_input})
    st.session_state["chat_titles"].setdefault(thread_key, make_title(user_input))

    with st.chat_message("user"):
        st.text(user_input)

    CONFIG = {
        "configurable": {"thread_id": thread_key},
        "metadata": {"thread_id": thread_key},
        "run_name": "chat_turn",
    }

    with st.chat_message("assistant"):
        status_holder = {"box": None}

        def ai_only_stream():
            for message_chunk, _ in chatbot.stream(
                {"messages": [HumanMessage(content=user_input)]},
                config=CONFIG,
                stream_mode="messages",
            ):
                if isinstance(message_chunk, ToolMessage):
                    tool_name = getattr(message_chunk, "name", "tool")
                    if status_holder["box"] is None:
                        status_holder["box"] = st.status(
                            f"🔧 Using `{tool_name}` …", expanded=True
                        )
                    else:
                        status_holder["box"].update(
                            label=f"🔧 Using `{tool_name}` …",
                            state="running",
                            expanded=True,
                        )
                if isinstance(message_chunk, AIMessage):
                    text = extract_text(message_chunk.content)
                    if text:
                        yield text

        ai_message = st.write_stream(ai_only_stream())

        if status_holder["box"] is not None:
            status_holder["box"].update(
                label="✅ Tool finished", state="complete", expanded=False
            )

    st.session_state["message_history"].append(
        {"role": "assistant", "content": ai_message}
    )

    doc_meta = thread_document_metadata(thread_key)
    if doc_meta:
        st.caption(
            f"Document indexed: {doc_meta.get('filename')} "
            f"(chunks: {doc_meta.get('chunks')}, pages: {doc_meta.get('documents')})"
        )

st.divider()

# ======================= Past Conversations ======================
# Drawn after the chat handling so a new chat's title appears immediately.
st.sidebar.subheader("Past Conversations")
for thread_id in st.session_state["chat_threads"][::-1]:
    title = get_title(thread_id)
    if title == "New chat":  # no messages yet
        continue
    if st.sidebar.button(title, key=f"side-thread-{thread_id}", use_container_width=True):
        selected_thread = thread_id

if selected_thread:
    st.session_state["thread_id"] = selected_thread

    temp_messages = []
    for msg in load_conversation(selected_thread):
        if not isinstance(msg, (HumanMessage, AIMessage)):
            continue  # hide raw tool output
        text = extract_text(msg.content)
        if not text:
            continue  # AI messages that only request a tool
        role = "user" if isinstance(msg, HumanMessage) else "assistant"
        temp_messages.append({"role": role, "content": text})

    st.session_state["message_history"] = temp_messages
    st.rerun()