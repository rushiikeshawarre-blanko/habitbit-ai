-- Migration: Add health classification columns to food_classifications
ALTER TABLE food_classifications
ADD COLUMN IF NOT EXISTS health_category TEXT,
ADD COLUMN IF NOT EXISTS health_score INTEGER,
ADD COLUMN IF NOT EXISTS health_reason JSONB,
ADD COLUMN IF NOT EXISTS positive_factors JSONB,
ADD COLUMN IF NOT EXISTS negative_factors JSONB,
ADD COLUMN IF NOT EXISTS rule_version TEXT,
ADD COLUMN IF NOT EXISTS scoring_version TEXT,
ADD COLUMN IF NOT EXISTS health_classified_at TIMESTAMPTZ;
