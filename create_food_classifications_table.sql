-- Sprint 4A Database Migration: create_food_classifications_table.sql
-- Table to store cached food classifications mapped by normalized food name

CREATE TABLE IF NOT EXISTS food_classifications (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    raw_food_name TEXT NOT NULL,
    normalized_food_name TEXT UNIQUE NOT NULL,
    canonical_name TEXT,
    protein_level TEXT,
    carb_level TEXT,
    fat_level TEXT,
    fiber_level TEXT,
    sugar_level TEXT,
    sodium_level TEXT,
    cooking_method TEXT,
    processing_level TEXT,
    protein_source TEXT,
    meal_type TEXT,
    cuisine TEXT,
    confidence_level TEXT NOT NULL,
    confidence_score NUMERIC,
    classification_reason TEXT,
    status TEXT NOT NULL DEFAULT 'Pending',
    schema_version TEXT,
    provider_version TEXT,
    prompt_version TEXT,
    model TEXT,
    classified_at TIMESTAMP WITH TIME ZONE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now()),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now())
);

-- Index for normalized food name queries
CREATE INDEX IF NOT EXISTS idx_food_classifications_normalized ON food_classifications(normalized_food_name);

-- Performance index for canonical food name lookups
CREATE INDEX IF NOT EXISTS idx_food_classifications_canonical ON food_classifications(canonical_name);

-- Enable Row Level Security (RLS)
ALTER TABLE food_classifications ENABLE ROW LEVEL SECURITY;

-- Allow authenticated users to view classifications
CREATE POLICY "Users can select food classifications" 
ON food_classifications 
FOR SELECT 
TO authenticated 
USING (true);
