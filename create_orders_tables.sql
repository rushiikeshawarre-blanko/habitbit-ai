-- Sprint 3C Schema Migration Setup

-- 1. Extend order_emails table with columns to persist raw content
ALTER TABLE order_emails ADD COLUMN IF NOT EXISTS html_body TEXT;
ALTER TABLE order_emails ADD COLUMN IF NOT EXISTS text_body TEXT;
ALTER TABLE order_emails ADD COLUMN IF NOT EXISTS body_fetched BOOLEAN DEFAULT FALSE;

-- 2. Create orders table to store structured order records
CREATE TABLE IF NOT EXISTS orders (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    gmail_message_id TEXT UNIQUE NOT NULL,
    platform TEXT NOT NULL,
    restaurant_name TEXT,
    order_number TEXT,
    ordered_at TIMESTAMP WITH TIME ZONE,
    subtotal NUMERIC,
    taxes NUMERIC,
    delivery_fee NUMERIC,
    discount NUMERIC,
    total_amount NUMERIC,
    currency TEXT DEFAULT 'INR',
    parsed BOOLEAN DEFAULT FALSE,
    parsed_at TIMESTAMP WITH TIME ZONE,
    parse_error TEXT,
    parser_version TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now())
);

-- Unique and performance indexes
CREATE INDEX IF NOT EXISTS idx_orders_gmail_message_id ON orders(gmail_message_id);
CREATE INDEX IF NOT EXISTS idx_orders_user_id ON orders(user_id);

-- Enable RLS on orders table
ALTER TABLE orders ENABLE ROW LEVEL SECURITY;

-- Allow authenticated users to perform operations on their own orders
CREATE POLICY "Users can select their own orders" ON orders FOR SELECT TO authenticated USING (user_id = auth.uid());
CREATE POLICY "Users can insert their own orders" ON orders FOR INSERT TO authenticated WITH CHECK (user_id = auth.uid());
CREATE POLICY "Users can update their own orders" ON orders FOR UPDATE TO authenticated USING (user_id = auth.uid()) WITH CHECK (user_id = auth.uid());
CREATE POLICY "Users can delete their own orders" ON orders FOR DELETE TO authenticated USING (user_id = auth.uid());


-- 3. Create order_items table to store structured item line details
CREATE TABLE IF NOT EXISTS order_items (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    order_id UUID NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
    item_name TEXT NOT NULL,
    quantity INTEGER NOT NULL DEFAULT 1,
    item_price NUMERIC,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now())
);

-- Performance index
CREATE INDEX IF NOT EXISTS idx_order_items_order_id ON order_items(order_id);

-- Enable RLS on order_items table
ALTER TABLE order_items ENABLE ROW LEVEL SECURITY;

-- Allow authenticated users to perform operations on their own order items
CREATE POLICY "Users can select their own order items" ON order_items FOR SELECT TO authenticated USING (
    EXISTS (SELECT 1 FROM orders WHERE orders.id = order_items.order_id AND orders.user_id = auth.uid())
);
CREATE POLICY "Users can insert their own order items" ON order_items FOR INSERT TO authenticated WITH CHECK (
    EXISTS (SELECT 1 FROM orders WHERE orders.id = order_items.order_id AND orders.user_id = auth.uid())
);
CREATE POLICY "Users can update their own order items" ON order_items FOR UPDATE TO authenticated USING (
    EXISTS (SELECT 1 FROM orders WHERE orders.id = order_items.order_id AND orders.user_id = auth.uid())
) WITH CHECK (
    EXISTS (SELECT 1 FROM orders WHERE orders.id = order_items.order_id AND orders.user_id = auth.uid())
);
CREATE POLICY "Users can delete their own order items" ON order_items FOR DELETE TO authenticated USING (
    EXISTS (SELECT 1 FROM orders WHERE orders.id = order_items.order_id AND orders.user_id = auth.uid())
);
