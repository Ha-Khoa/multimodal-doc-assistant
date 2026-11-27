"""
Repository functions for managing documents in PostgreSQL.

This module provides CRUD operations for document metadata,
including inserting and retrieving documents.
"""
from app.database.connection import get_connection


def insert_document(
    filename: str,
    file_path: str,
    subject: str | None = None,
    doc_type: str | None = None,
    file_hash: str | None = None,
):
    """Insert a document record into PostgreSQL."""

    query = """
        INSERT INTO documents (
            filename,
            file_path,
            subject,
            doc_type,
            file_hash
        )
        VALUES (%s, %s, %s, %s, %s)
        RETURNING *;
    """

    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                query,
                (filename, file_path, subject, doc_type, file_hash),
            )

            document = cursor.fetchone()

    return document


def get_document(document_id):
    """Retrieve a document by its ID from PostgreSQL."""

    query = """
        SELECT *
        FROM documents
        WHERE id = %s;
    """

    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(query, (document_id,))
            document = cursor.fetchone()

    return document


def list_documents():
    """Retrieve all documents from PostgreSQL, newest first."""

    query = """
        SELECT *
        FROM documents
        ORDER BY created_at DESC;
    """

    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(query)
            documents = cursor.fetchall()

    return documents


def delete_document(document_id):
    """Delete a document record by its ID."""

    query = """
        DELETE FROM documents
        WHERE id = %s
        RETURNING id;
    """

    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(query, (document_id,))
            deleted_document = cursor.fetchone()

    return deleted_document is not None

