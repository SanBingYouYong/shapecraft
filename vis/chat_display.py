import streamlit as st
import json
import os
from datetime import datetime

st.set_page_config(
    page_title="Chat History Viewer",
    page_icon=":speech_balloon:",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# File for storing chat history
CHAT_HISTORY_FILE = "chat_dump/history.jsonl"
ARCHIVE_FOLDER = "chat_dump/archives"

# Ensure archive folder exists
os.makedirs(ARCHIVE_FOLDER, exist_ok=True)

def load_chat_history(file_path=CHAT_HISTORY_FILE):
    if os.path.exists(file_path):
        with open(file_path, "r", encoding='utf-8') as file:
            return [json.loads(line) for line in file]
    return []

def save_chat_history(history, file_path=CHAT_HISTORY_FILE):
    with open(file_path, "w", encoding='utf-8') as file:
        for chat in history:
            file.write(json.dumps(chat) + "\n")

def clear_chat_history():
    save_chat_history([])

def archive_chat_history():
    if os.path.exists(CHAT_HISTORY_FILE):
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        archive_file = os.path.join(ARCHIVE_FOLDER, f"history_{timestamp}.jsonl")
        os.rename(CHAT_HISTORY_FILE, archive_file)
        save_chat_history([])
        return archive_file
    return None

def vis_chat_history(history, start_idx, end_idx):
    for idx, chat in enumerate(history[start_idx:end_idx]):
        with st.chat_message(chat['role']):
            st.markdown(chat['content'])

# Streamlit UI
st.title("LLM Chat History Viewer")

# Sidebar for loading and checking archive history
st.sidebar.title("Archive and History Ops")

# Button to clear chat history
if st.sidebar.button("Clear All History"):
    clear_chat_history()
    st.sidebar.success("Chat history cleared.")

# Button to archive chat history
if st.sidebar.button("Archive Current History"):
    archived_file = archive_chat_history()
    if archived_file:
        st.sidebar.success(f"Chat history archived to {archived_file}")
    else:
        st.sidebar.warning("No chat history to archive.")

# Load chat history
chat_history = load_chat_history()

# Paging controls
total_messages = len(chat_history)
messages_per_page = st.sidebar.number_input("Messages per page", min_value=1, max_value=100, value=10)
current_page = st.sidebar.slider("Page", min_value=1, max_value=(total_messages // messages_per_page) + 1, value=1)

# Calculate start and end indices for the current page
start_idx = (current_page - 1) * messages_per_page
end_idx = min(start_idx + messages_per_page, total_messages)

# Display chat history for the current page
vis_chat_history(chat_history, start_idx, end_idx)
