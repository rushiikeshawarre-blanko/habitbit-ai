-- Migration: Add food knowledge columns to food_classifications
ALTER TABLE food_classifications
ADD COLUMN IF NOT EXISTS food_group TEXT,
ADD COLUMN IF NOT EXISTS glycemic_load TEXT,
ADD COLUMN IF NOT EXISTS fat_quality TEXT,
ADD COLUMN IF NOT EXISTS fruit_vegetable_percentage INTEGER DEFAULT 0,
ADD COLUMN IF NOT EXISTS portion_category TEXT,
ADD COLUMN IF NOT EXISTS beverage_type TEXT,
ADD COLUMN IF NOT EXISTS nova_group INTEGER DEFAULT 1,
ADD COLUMN IF NOT EXISTS enrichment_version TEXT,
ADD COLUMN IF NOT EXISTS enriched_at TIMESTAMPTZ;
