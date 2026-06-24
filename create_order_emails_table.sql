-- HabitBite Schema Setup: order_emails table to store discovered order confirmation metadata

CREATE TABLE IF NOT EXISTS order_emails (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    gmail_message_id TEXT NOT NULL,
    gmail_thread_id TEXT,
    source TEXT NOT NULL,
    sender TEXT,
    subject TEXT,
    received_at TIMESTAMP WITH TIME ZONE,
    gmail_label_ids JSONB,
    raw_snippet TEXT,
    classification TEXT DEFAULT 'ORDER_RESTAURANT',
    imported BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now())
);

-- Unique index to prevent duplicate imports of the same message ID
CREATE UNIQUE INDEX IF NOT EXISTS idx_order_emails_message_id
ON order_emails(gmail_message_id);

-- Performance index for retrieving user-specific emails
CREATE INDEX IF NOT EXISTS idx_order_emails_user_id
ON order_emails(user_id);

-- Enable Row Level Security (RLS)
ALTER TABLE order_emails ENABLE ROW LEVEL SECURITY;

-- Allow authenticated users to select their own order emails
CREATE POLICY "Users can select their own order emails"
ON order_emails
FOR SELECT
TO authenticated
USING (user_id = auth.uid());

-- Allow authenticated users to insert their own order emails
CREATE POLICY "Users can insert their own order emails"
ON order_emails
FOR INSERT
TO authenticated
WITH CHECK (user_id = auth.uid());

-- Allow authenticated users to update their own order emails
CREATE POLICY "Users can update their own order emails"
ON order_emails
FOR UPDATE
TO authenticated
USING (user_id = auth.uid())
WITH CHECK (user_id = auth.uid());

-- Allow authenticated users to delete their own order emails
CREATE POLICY "Users can delete their own order emails"
ON order_emails
FOR DELETE
TO authenticated
USING (user_id = auth.uid());
