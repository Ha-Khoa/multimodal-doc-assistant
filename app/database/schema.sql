
-- 1. DOCUMENTS
-- Stores uploaded document metadata


CREATE TABLE IF NOT EXISTS documents (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    filename TEXT NOT NULL,
    file_path TEXT NOT NULL,

    subject TEXT,
    doc_type TEXT,

    file_hash TEXT UNIQUE,

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);


-- 2. CHAT SESSIONS
-- One document can have multiple conversations

CREATE TABLE IF NOT EXISTS chat_sessions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    document_id UUID
        REFERENCES documents(id)
        ON DELETE CASCADE,

    session_name TEXT NOT NULL DEFAULT 'New conversation',

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);



-- 3. INDEXES

CREATE INDEX IF NOT EXISTS idx_documents_filename
    ON documents(filename);

CREATE INDEX IF NOT EXISTS idx_chat_sessions_document_id
    ON chat_sessions(document_id);
