-- ============================================================================
-- Text Editor System (Folio Notepad) — 4-Table Supabase (PostgreSQL) Schema
-- Deletes previous schema tables and creates ONLY:
--   1. users
--   2. registration
--   3. user_texts
--   4. images
-- ============================================================================

CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- Drop previous schema tables if present
DROP TABLE IF EXISTS
    benchmark_runs,
    document_links,
    edit_history,
    document_lines,
    documents,
    folders,
    workspaces,
    user_sessions,
    images,
    user_texts,
    registration,
    users
CASCADE;

-- 1. Users (Login accounts & active session tokens)
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    phone_number TEXT NOT NULL,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'editor',
    session_token TEXT,
    remember_me BOOLEAN NOT NULL DEFAULT FALSE,
    session_expires_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_users_email ON users (email);
CREATE INDEX idx_users_session_token ON users (session_token);

-- 2. Registration (Audit/records of every registered user)
CREATE TABLE registration (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    phone_number TEXT NOT NULL,
    password_hash TEXT NOT NULL,
    registered_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_registration_email ON registration (email);

-- 3. Text of the User (Notes title, plain text content & line snapshots)
CREATE TABLE user_texts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    content TEXT NOT NULL DEFAULT '',
    lines_json JSONB NOT NULL DEFAULT '[]'::jsonb,
    access_count INTEGER NOT NULL DEFAULT 1,
    word_count INTEGER NOT NULL DEFAULT 0,
    char_count INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_user_texts_user ON user_texts (user_id, updated_at DESC);

-- 4. Images (Uploaded / OCR & Screen Snap images)
CREATE TABLE images (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    text_id UUID REFERENCES user_texts(id) ON DELETE SET NULL,
    name TEXT NOT NULL,
    mime_type TEXT NOT NULL,
    size_bytes INTEGER NOT NULL,
    data_base64 TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_images_user ON images (user_id, created_at DESC);

-- Disable RLS & grant access so sb_publishable_... / anon key works from backend
ALTER TABLE users DISABLE ROW LEVEL SECURITY;
ALTER TABLE registration DISABLE ROW LEVEL SECURITY;
ALTER TABLE user_texts DISABLE ROW LEVEL SECURITY;
ALTER TABLE images DISABLE ROW LEVEL SECURITY;

GRANT USAGE ON SCHEMA public TO anon, authenticated, service_role;
GRANT ALL ON TABLE users, registration, user_texts, images TO anon, authenticated, service_role;

-- 5. Supabase Storage Bucket for Uploaded / OCR Snapped Images
INSERT INTO storage.buckets (id, name, public)
VALUES ('images', 'images', TRUE)
ON CONFLICT (id) DO NOTHING;

DROP POLICY IF EXISTS "Allow public access to images bucket" ON storage.objects;
CREATE POLICY "Allow public access to images bucket"
ON storage.objects FOR ALL
TO anon, authenticated, service_role
USING (bucket_id = 'images')
WITH CHECK (bucket_id = 'images');
