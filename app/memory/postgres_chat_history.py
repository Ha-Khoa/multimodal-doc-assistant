"""
Persistent LangChain chat history backed by PostgreSQL.
"""

from langchain_core.chat_history import BaseChatMessageHistory
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage

from app.database.connection import get_connection
from app.database.chat_repository import save_message, get_chat_history


class PostgresChatMessageHistory(BaseChatMessageHistory):
    """Chat message history stored in PostgreSQL."""

    def __init__(self, session_id: str):
        self.session_id = str(session_id)

    @property               # history.message instead of history.message()
    def messages(self):             
        """Retrieve all messages from PostgreSQL."""

        # Take data from database
        rows = get_chat_history(self.session_id)

        message_mapping = {
            "human": HumanMessage,
            "ai": AIMessage,
            "system": SystemMessage,
        }

        result = []

        for row in rows:
            role = row[2]
            content = row[3]

            # Define the role of message (AI or Human)
            message_class = message_mapping.get(role)
            # Create corresponing LangChain Object
            if message_class:
                result.append(message_class(content=content))

        return result

    def add_message(self, message):
        """Save a new message to PostgreSQL."""


        # Instead of saving to RAM, we call:
        save_message(
            session_id=self.session_id,
            role=message.type,
            content=message.content,
        )

    def clear(self):
        """Delete all messages belonging to this session."""

        query = """
            DELETE FROM chat_history
            WHERE session_id = %s;
        """

        with get_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute(query, (self.session_id,))