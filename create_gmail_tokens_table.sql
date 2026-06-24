-- HabitBite Schema Setup: gmail_tokens and gmail_oauth_states tables

-- 1. Create gmail_tokens table to persist the long-lived refresh token
CREATE TABLE IF NOT EXISTS gmail_tokens (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    google_email TEXT NOT NULL,
    refresh_token TEXT NOT NULL,
    expires_at TIMESTAMP WITH TIME ZONE,
    gmail_connected BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now()),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now())
);

-- Index for user lookup performance
CREATE INDEX IF NOT EXISTS idx_gmail_tokens_user_id
ON gmail_tokens(user_id);

-- Enforce exactly one Gmail connection record per user
CREATE UNIQUE INDEX IF NOT EXISTS idx_gmail_tokens_unique_user
ON gmail_tokens(user_id);

-- 2. Create gmail_oauth_states table to securely store transient OAuth state values
CREATE TABLE IF NOT EXISTS gmail_oauth_states (
    state TEXT PRIMARY KEY,
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now())
);
