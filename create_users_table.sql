-- HabitBite Schema Setup: users table
CREATE TABLE IF NOT EXISTS users (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  email TEXT UNIQUE NOT NULL,
  name TEXT,
  image_url TEXT,
  google_id TEXT,
  created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now()),
  last_login TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now())
);
