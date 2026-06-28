-- Migration: Add principal knowledge resolver columns
ALTER TABLE food_classifications
ADD COLUMN IF NOT EXISTS knowledge_source TEXT,
ADD COLUMN IF NOT EXISTS knowledge_confidence NUMERIC DEFAULT 0.30,
ADD COLUMN IF NOT EXISTS dietary_tags JSONB DEFAULT '[]'::jsonb,
ADD COLUMN IF NOT EXISTS primary_ingredient TEXT,
ADD COLUMN IF NOT EXISTS secondary_ingredients JSONB DEFAULT '[]'::jsonb,
ADD COLUMN IF NOT EXISTS knowledge_version TEXT;
