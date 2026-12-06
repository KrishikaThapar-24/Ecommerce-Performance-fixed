-- Run AFTER loading data. A PK or FK statement fails if duplicates or orphans exist (that is the check).
ALTER TABLE raw.orders ADD PRIMARY KEY (order_id);
ALTER TABLE raw.customers ADD PRIMARY KEY (customer_id);
ALTER TABLE raw.order_items ADD PRIMARY KEY (order_id, order_item_id);
ALTER TABLE raw.order_payments ADD PRIMARY KEY (order_id, payment_sequential);
ALTER TABLE raw.products ADD PRIMARY KEY (product_id);
ALTER TABLE raw.sellers ADD PRIMARY KEY (seller_id);
ALTER TABLE raw.category_translation ADD PRIMARY KEY (product_category_name);
-- order_reviews has repeated review_id / multiple reviews per order in the source, so no PK:
-- reviews are averaged per order in the views instead.

-- Foreign keys (will fail if orphans exist -> check 04_validation.sql first)
ALTER TABLE raw.orders ADD CONSTRAINT fk_orders_customer FOREIGN KEY (customer_id) REFERENCES raw.customers(customer_id);
ALTER TABLE raw.order_items ADD CONSTRAINT fk_items_order FOREIGN KEY (order_id) REFERENCES raw.orders(order_id);
ALTER TABLE raw.order_items ADD CONSTRAINT fk_items_product FOREIGN KEY (product_id) REFERENCES raw.products(product_id);
ALTER TABLE raw.order_items ADD CONSTRAINT fk_items_seller FOREIGN KEY (seller_id) REFERENCES raw.sellers(seller_id);
ALTER TABLE raw.order_payments ADD CONSTRAINT fk_payments_order FOREIGN KEY (order_id) REFERENCES raw.orders(order_id);

-- Indexes (primary keys already index their own columns)
CREATE INDEX IF NOT EXISTS ix_orders_customer ON raw.orders(customer_id);
CREATE INDEX IF NOT EXISTS ix_orders_purchase_ts ON raw.orders(order_purchase_timestamp);
CREATE INDEX IF NOT EXISTS ix_items_product ON raw.order_items(product_id);
CREATE INDEX IF NOT EXISTS ix_items_seller ON raw.order_items(seller_id);
CREATE INDEX IF NOT EXISTS ix_reviews_order ON raw.order_reviews(order_id);
CREATE INDEX IF NOT EXISTS ix_customers_state ON raw.customers(customer_state);
CREATE INDEX IF NOT EXISTS ix_sellers_state ON raw.sellers(seller_state);
