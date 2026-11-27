"""
Streamlit UI - upload PDF, chat with it
"""
import uuid
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import streamlit as st
import tempfile
from dotenv import load_dotenv
load_dotenv()

from app.ingestion.pdf_parser import parse_pdf
from app.ingestion.image_describer import describe_page_image
from app.ingestion.chunker import chunk_text, chunk_image_description, chunk_text_slides
from app.retrieval.vectorstore import get_vectorstore
from app.chat import build_chain, ask

# Database
from app.database.document_repository import (list_documents, insert_document,)
from app.database.chat_repository import (create_chat_session, list_chat_sessions, get_chat_history, rename_chat_session, delete_chat_session,)

st.set_page_config(page_title="Document Assistant", layout="wide")
st.title("Multimodal Document Assistant")
st.caption("Upload a PDF - I understand text, charts, tables and diagrams.")

# --- handle new chat ---
def handle_new_chat(document_id):
    new_session = create_chat_session(
        document_id=document_id,
        session_name="New conversation",
    )

    new_session_id = str(new_session[0])
    selector_key = f"session_selector_{document_id}"

    st.session_state["active_session_id"] = new_session_id
    st.session_state[selector_key] = new_session_id

#----sidebar-----
with st.sidebar:
    st.header("Upload Document")
    doc_type = st.radio("Document Type", ["Report", "Lecture Slide"])
    uploaded = st.file_uploader("Choose a PDF", type=["pdf"])

    if uploaded and st.button("Process Document"):
        with st.spinner("Parsing and indexing..."):
            # # save to temp_file, parse need a real path
            # with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
            #     tmp.write(uploaded.read())
            #     tmp_path = tmp.name
            
            # pages = parse_pdf(tmp_path)
            
            # save PDF permanently
            project_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            upload_dir = os.path.join(project_dir, "data", "uploads")

            os.makedirs(upload_dir, exist_ok=True)

            stored_filename = f"{uuid.uuid4().hex}_{os.path.basename(uploaded.name)}"
            pdf_path = os.path.join(upload_dir, stored_filename)

            with open(pdf_path, "wb") as f:
                f.write(uploaded.getvalue())

            # parse PDF
            pages = parse_pdf(pdf_path)
            all_docs = []

            progress = st.progress(0)
            for i, page in enumerate(pages):
                #use different chunk size base on the type of document
                if doc_type == "Lecture Slide":
                    all_docs.extend(chunk_text_slides(page.text, uploaded.name, page.page_number, subject="General"))
                else:
                    all_docs.extend(chunk_text(page.text, uploaded.name, page.page_number))
                
                desc = describe_page_image(page.image_b64, page.page_number, uploaded.name)
                all_docs.extend(chunk_image_description(desc, uploaded.name, page.page_number))
                progress.progress((i+1)/len(pages))

            # 1. ingest chunks and embedding into pgvector
            store = get_vectorstore()
            store.add_documents(all_docs)
            # os.unlink(tmp_path)

            

            # #track all the uploaded files
            # if "uploaded_files" not in st.session_state:
            #     st.session_state["uploaded_files"] = []
            # if uploaded.name not in st.session_state["uploaded_files"]:
            #     st.session_state["uploaded_files"].append(uploaded.name)

            # init history for new file if not exists
            if "all_messages" not in st.session_state:
                st.session_state["all_messages"] = {}
            st.session_state["all_messages"].setdefault(uploaded.name, [])

            # #save the document and rebuild chain for this file
            # st.session_state["active_doc"] = uploaded.name
            # st.session_state["chain"] = build_chain(source_file=uploaded.name)

            # 2. save document metadata into PostgreSQL
            # save the document and rebuild chain for this file
            document = insert_document(
                filename=uploaded.name,
                file_path=pdf_path,
                subject="General" if doc_type == "Lecture Slide" else None,
                doc_type=doc_type,
            )

            document_id = document[0]

            # create the first chat session for this document
            chat_session = create_chat_session(
                document_id=document_id,
                session_name="New conversation",
            )

            # save active document and session in Streamlit state
            st.session_state["active_doc"] = uploaded.name
            st.session_state["active_session_id"] = str(chat_session[0])

            # build RAG chain for this document
            st.session_state["chain"] = build_chain(source_file=uploaded.name)
            #st.session_state["messages"] = []   #reset for new document
            st.success(f"Index {len(all_docs)} chunks from {len(pages)} pages.")
            st.rerun()

    # #dropdown to choose session
    # if st.session_state.get("uploaded_files"):
    #     selected = st.selectbox(
    #         "Chat with document:",
    #         st.session_state["uploaded_files"]
    #     )
    #     # if user changes file -> rebuild chain + reset chat
    #     if selected != st.session_state.get("active_doc"):
    #         st.session_state["active_doc"] = selected
    #         st.session_state["chain"] = build_chain(source_file=selected)
    #         #st.session_state["messages"] = []
    #         st.rerun()

    # Load documents from PostgreSQL
    documents = list_documents()

    # Extract filenames from database records
    document_names = [doc[1] for doc in documents]

    #----Dropdown document selector----
    if document_names:
        current_active = st.session_state.get("active_doc")

        # Keep the current document selected if it still exists
        default_index = (
            document_names.index(current_active)
            if current_active in document_names
            else 0
        )

        selected = st.selectbox(
            "Chat with document:",
            document_names,
            index=default_index,
        )

        # If user changes document -> rebuild chain
        if selected != st.session_state.get("active_doc"):
            st.session_state["active_doc"] = selected

            # find the selected document's database record
            selected_document = next(doc for doc in documents if doc[1] == selected)
            document_id = selected_document[0]

            # load existing chat sessions for this document
            session = list_chat_sessions(document_id)

            # if no session exists, create the first one
            if session:
                active_session = session[0]
            else:
                active_session = create_chat_session(document_id=document_id, session_name="New conversation",)

            # update active session ID
            active_session_id = str(active_session[0])
            st.session_state["active_session_id"] = active_session_id

            # sync conversation dropdown for this document
            selector_key = f"session_selector_{document_id}"
            st.session_state[selector_key] = active_session_id
            # rebuild RAG chain
            st.session_state["chain"] = build_chain(source_file=selected)
            st.rerun()

        # Get selected documented ID
        selected_document = next(
            doc for doc in documents if doc[1] == selected
        )
        document_id = selected_document[0]

        # --- Chat session selector ---
        sessions = list_chat_sessions(document_id)

        if sessions:
            session_ids = [str(session[0]) for session in sessions]
            session_names = [session[2] for session in sessions]

            selector_key = f"session_selector_{document_id}"

            # Map session ID to its display name
            session_name_by_id = dict(zip(session_ids, session_names))

            # Set default session only if current state is invalid
            if st.session_state.get(selector_key) not in session_ids:
                current_session_id = st.session_state.get("active_session_id")

                if current_session_id in session_ids:
                    st.session_state[selector_key] = current_session_id
                else:
                    st.session_state[selector_key] = session_ids[0]

            # Conversation selector
            selected_session_id = st.selectbox(
                "Conversation:",
                options=session_ids,
                format_func=lambda sid: (
                    f"{session_name_by_id.get(sid, 'New conversation')} "
                    f"({sid[:8]})"
                ),
                key=selector_key,
            )

            # Update active session
            st.session_state["active_session_id"] = selected_session_id

            

        # --- Rename Conversation ---
        with st.expander("✏️ Rename Conversation"):
            current_session_name = session_name_by_id.get(
                selected_session_id,
                "New conversation"
            )

            with st.form(key=f"rename_form_{document_id}_{selected_session_id}"):
                new_session_name = st.text_input(
                    "New conversation name",
                    value=current_session_name,
                )

                rename_submitted = st.form_submit_button("Save name")

                if rename_submitted:
                    updated_session = rename_chat_session(
                        selected_session_id,
                        new_session_name,
                    )

                    if updated_session:
                        st.success("Conversation renamed successfully!")
                        st.rerun()
                    else:
                        st.warning("Name cannot be empty.")

        # --- Delete Conversation ---
        with st.expander("🗑️ Delete Conversation"):
            st.warning(
                f"You are about to delete: "
                f"{session_name_by_id.get(selected_session_id, 'New conversation')}"
            )

            confirm_delete = st.checkbox(
                "I understand that this conversation and its messages will be permanently deleted.",
                key=f"confirm_delete_{selected_session_id}",
            )

            if st.button(
                "🗑️ Delete selected conversation",
                disabled=not confirm_delete,
                use_container_width=True,
                key=f"delete_button_{selected_session_id}",
            ):
                deleted = delete_chat_session(selected_session_id)

                if deleted:
                    remaining_sessions = list_chat_sessions(document_id)

                    # Create a new session if none remain
                    if not remaining_sessions:
                        new_session = create_chat_session(
                            document_id=document_id,
                            session_name="New conversation",
                        )
                        next_session_id = str(new_session[0])
                    else:
                        # Select the most recently active remaining session
                        next_session_id = str(remaining_sessions[0][0])

                    # Update the active session
                    st.session_state["active_session_id"] = next_session_id

                    st.success("Conversation deleted successfully!")
                    st.rerun()

                else:
                    st.error("Could not delete the conversation.")

        # --- New Chat button ---
        st.button(
            "➕ New Chat",
            use_container_width=True,
            on_click=handle_new_chat,
            args=(document_id,),
        )


    #show active document
    # if "active_doc" in st.session_state:
    #     st.info(f"Active: {st.session_state['active_doc']}")
    st.info(f"Active: {selected}")

#---Build chain if not exist---
if "chain" not in st.session_state:
    st.session_state["chain"] = build_chain(
        source_file=st.session_state.get("active_doc")
    )

# #Get massage for active chat
# if "all_messages" not in st.session_state:
#     st.session_state["all_messages"] = {}

# active = st.session_state.get("active_doc", "default")
# messages = st.session_state["all_messages"].setdefault(active, []) 

# get chat history from PostgreSQL
active_session_id = st.session_state.get("active_session_id")

messages = (
        get_chat_history(active_session_id)
        if active_session_id
        else[]
    )

# --- Chat interface---
for msg in messages:
    # with st.chat_message(msg["role"]):
    #     st.write(msg["content"])
    #     if msg.get("sources"):
    #         with st.expander("Sources"):
    #             for s in msg["sources"]:
    #                 st.caption(s)
    role = msg[2]               # role
    content = msg[3]            # content

    role_mapping = {
        "human" : "user",
        "ai" : "assistant",
        "system" : "system",
    }

    # PostgreSQL uses "human", Streamlit uses "user"
    display_role = role_mapping.get(role, "assistant")

    with st.chat_message(display_role):
        st.write(content)

if prompt := st.chat_input("Ask something about the document..."):
    # add user message
    messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.write(prompt)

    # get answer
    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            
            result = ask(
                st.session_state["chain"],
                prompt,
                #session_id=f"streamlit_{active}" 
                session_id=st.session_state["active_session_id"]  # unique session per file
            )
        st.write(result["answer"])
        if result["sources"]:
            with st.expander("Sources"):
                for s in result["sources"]:
                    st.caption(s)

    # save assistant message
    messages.append({
        "role": "assistant",
        "content": result["answer"],
        "sources": result["sources"],
    })
