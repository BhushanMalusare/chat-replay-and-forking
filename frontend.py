import streamlit as st
import requests
import uuid

# -----------------------------
# Session Initialization
# -----------------------------
if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())

if "messages" not in st.session_state:
    st.session_state.messages = []

if "edit_index" not in st.session_state:
    st.session_state.edit_index = None


# -----------------------------
# Sidebar
# -----------------------------
with st.sidebar:
    st.write("### Session Info")
    st.text(f"Session ID:\n{st.session_state.session_id}")


# -----------------------------
# API Call Function
# -----------------------------
def generate_response(prompt=None, checkpoint_id=None):
    try:
        payload = {
            "session_id": st.session_state.session_id
        }

        if prompt:
            payload["user_query"] = prompt

        if checkpoint_id:
            payload["checkpoint_id"] = checkpoint_id

        response = requests.post(
            "http://127.0.0.1:8000/chat/",
            json=payload,
            timeout=30
        )

        if response.status_code == 200:
            data = response.json()
            return data["ai_message"], data["checkpoint_id"]
        else:
            return f"Error: {response.text}", None

    except Exception as e:
        return f"API Error: {str(e)}", None


# -----------------------------
# Display Chat Messages
# -----------------------------
for i, msg in enumerate(st.session_state.messages):
    col1, col2, col3 = st.columns([8, 1, 1])

    with col1:
        # Edit Mode (only for user messages)
        if st.session_state.edit_index == i:
            new_text = st.text_input(
                "Edit message",
                value=msg["content"],
                key=f"edit_{i}"
            )

            if st.button("Save", key=f"save_{i}"):

                # Grab checkpoint_id stored on this user message
                checkpoint_id = st.session_state.messages[i].get("checkpoint_id")

                # Update content
                st.session_state.messages[i]["content"] = new_text

                # Trim everything after this message
                st.session_state.messages = st.session_state.messages[:i + 1]
                st.session_state.edit_index = None

                # ✅ Edit flow — send updated text + checkpoint_id
                ai_msg, new_checkpoint_id = generate_response(
                    prompt=new_text,
                    checkpoint_id=checkpoint_id
                )

                # Update checkpoint on user message after fork
                st.session_state.messages[i]["checkpoint_id"] = new_checkpoint_id

                st.session_state.messages.append({
                    "role": "assistant",
                    "content": ai_msg,
                    "checkpoint_id": new_checkpoint_id  # ← for regenerating this reply
                })

                st.rerun()

        else:
            st.write(f"**{msg['role']}**: {msg['content']}")

    # ✏️ Edit Button (only for user messages)
    with col2:
        if msg["role"] == "user" and st.session_state.edit_index != i:
            if st.button("✏️", key=f"edit_btn_{i}"):
                st.session_state.edit_index = i
                st.rerun()

    # 🔁 Regenerate Button (only for assistant messages)
    with col3:
        if msg["role"] == "assistant":
            if st.button("🔁", key=f"regen_btn_{i}"):

                # Grab checkpoint_id stored on this assistant message
                checkpoint_id = msg.get("checkpoint_id")

                # Trim this assistant message and everything after
                st.session_state.messages = st.session_state.messages[:i]

                # ✅ Replay flow — send only checkpoint_id, no user_query
                ai_msg, new_checkpoint_id = generate_response(
                    checkpoint_id=checkpoint_id
                )

                st.session_state.messages.append({
                    "role": "assistant",
                    "content": ai_msg,
                    "checkpoint_id": new_checkpoint_id
                })

                st.rerun()


# -----------------------------
# Chat Input
# -----------------------------
user_input = st.chat_input("Type your message...")

if user_input:

    ai_msg, checkpoint_id = generate_response(prompt=user_input)

    # ✅ checkpoint_id on USER message → used when editing this message later
    st.session_state.messages.append({
        "role": "user",
        "content": user_input,
        "checkpoint_id": checkpoint_id
    })

    # ✅ checkpoint_id on ASSISTANT message → used when regenerating this reply
    st.session_state.messages.append({
        "role": "assistant",
        "content": ai_msg,
        "checkpoint_id": checkpoint_id
    })

    st.rerun()