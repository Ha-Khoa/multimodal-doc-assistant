
"""
Repository functions for managing chat sessions and messages in PostgreSQL.
"""

from app.database.connection import get_connection


def create_chat_session(document_id, session_name="New conversation"):
    """Create a new chat session linked to a document."""

    query = """
        INSERT INTO chat_sessions (document_id, session_name)
        VALUES (%s, %s)
        RETURNING *;
    """

    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(query, (document_id, session_name))
            chat_session = cursor.fetchone()

    return chat_session


def list_chat_sessions(document_id):
    """Retrieve all chat sessions, newest activity first."""

    query = """
        SELECT *
        FROM chat_sessions
        WHERE document_id = %s
        ORDER BY updated_at DESC;
    """

    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(query, (document_id,))
            sessions = cursor.fetchall()

    return sessions


def save_message(session_id, role, content):
    """Save a chat message and update its session timestamp."""

    insert_query = """
        INSERT INTO chat_history (
            session_id,
            role,
            content
        )
        VALUES (%s, %s, %s)
        RETURNING *;
    """

    update_query = """
        UPDATE chat_sessions
        SET updated_at = NOW()
        WHERE id = %s;
    """

    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                insert_query,
                (str(session_id), role, content)
            )

            message = cursor.fetchone()

            cursor.execute(
                update_query,
                (session_id,)
            )

    return message


def get_chat_history(session_id):
    """Retrieve all messages for a chat session, oldest first."""

    query = """
        SELECT *
        FROM chat_history
        WHERE session_id = %s
        ORDER BY created_at ASC, id ASC;
    """

    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(query, (str(session_id),))
            messages = cursor.fetchall()

    return messages


def rename_chat_session(session_id, new_name):
    """Rename an existing chat session."""

    new_name = new_name.strip()

    if not new_name:
        return None

    query = """
        UPDATE chat_sessions
        SET session_name = %s,
            updated_at = NOW()
        WHERE id = %s
        RETURNING id, session_name, updated_at;
    """

    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                query,
                (new_name, session_id)
            )

            updated_session = cursor.fetchone()

    return updated_session

def delete_chat_session(session_id):
    """Delete a chat session and all its messages."""

    delete_session_query = """
        DELETE FROM chat_sessions
        WHERE id = %s
        RETURNING id;
    """

    delete_history_query = """
        DELETE FROM chat_history
        WHERE session_id = %s;
    """

    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                delete_session_query,
                (session_id,)
            )

            deleted_session = cursor.fetchone()

            if deleted_session is None:
                return False

            cursor.execute(
                delete_history_query,
                (str(session_id),)
            )

    return True

