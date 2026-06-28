-- Migration: Add unique constraint to prevent duplicate platform orders
ALTER TABLE orders DROP CONSTRAINT IF EXISTS unique_user_platform_order;
ALTER TABLE orders ADD CONSTRAINT unique_user_platform_order UNIQUE (user_id, platform, order_number);
