-- =====================================================
-- 巴西Olist电商数据分析项目
-- 02_create_tables.sql - 创建表结构
-- =====================================================

-- 设置Schema
SET search_path TO business, public;

-- =====================================================
-- 1. 客户表 (customers)
-- =====================================================
DROP TABLE IF EXISTS business.customers CASCADE;
CREATE TABLE business.customers (
    customer_id VARCHAR(32) PRIMARY KEY,
    customer_unique_id VARCHAR(32) NOT NULL,
    customer_zip_code_prefix INTEGER,
    customer_city VARCHAR(100),
    customer_state VARCHAR(2),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_customers_unique_id ON business.customers(customer_unique_id);
CREATE INDEX idx_customers_zip_code ON business.customers(customer_zip_code_prefix);
CREATE INDEX idx_customers_state ON business.customers(customer_state);

COMMENT ON TABLE business.customers IS '客户表';
COMMENT ON COLUMN business.customers.customer_id IS '客户ID（订单级别，一个用户可能有多个）';
COMMENT ON COLUMN business.customers.customer_unique_id IS '客户唯一ID（用户级别）';

-- =====================================================
-- 2. 订单表 (orders)
-- =====================================================
DROP TABLE IF EXISTS business.orders CASCADE;
CREATE TABLE business.orders (
    order_id VARCHAR(32) PRIMARY KEY,
    customer_id VARCHAR(32) NOT NULL,
    order_status VARCHAR(20),
    order_purchase_timestamp TIMESTAMP,
    order_approved_at TIMESTAMP,
    order_delivered_carrier_date TIMESTAMP,
    order_delivered_customer_date TIMESTAMP,
    order_estimated_delivery_date TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (customer_id) REFERENCES business.customers(customer_id)
);

CREATE INDEX idx_orders_customer ON business.orders(customer_id);
CREATE INDEX idx_orders_purchase_time ON business.orders(order_purchase_timestamp);
CREATE INDEX idx_orders_status ON business.orders(order_status);
CREATE INDEX idx_orders_customer_purchase ON business.orders(customer_id, order_purchase_timestamp);

COMMENT ON TABLE business.orders IS '订单表';
COMMENT ON COLUMN business.orders.order_status IS '订单状态: delivered, shipped, canceled等';

-- =====================================================
-- 3. 订单明细表 (order_items)
-- =====================================================
DROP TABLE IF EXISTS business.order_items CASCADE;
CREATE TABLE business.order_items (
    order_item_id SERIAL PRIMARY KEY,
    order_id VARCHAR(32) NOT NULL,
    order_item_seq INTEGER,
    product_id VARCHAR(32),
    seller_id VARCHAR(32),
    shipping_limit_date TIMESTAMP,
    price DECIMAL(10,2),
    freight_value DECIMAL(10,2),
    FOREIGN KEY (order_id) REFERENCES business.orders(order_id)
);

CREATE INDEX idx_order_items_order ON business.order_items(order_id);
CREATE INDEX idx_order_items_product ON business.order_items(product_id);
CREATE INDEX idx_order_items_seller ON business.order_items(seller_id);

COMMENT ON TABLE business.order_items IS '订单明细表';

-- =====================================================
-- 4. 支付表 (order_payments)
-- =====================================================
DROP TABLE IF EXISTS business.order_payments CASCADE;
CREATE TABLE business.order_payments (
    payment_id SERIAL PRIMARY KEY,
    order_id VARCHAR(32) NOT NULL,
    payment_sequential INTEGER,
    payment_type VARCHAR(20),
    payment_installments INTEGER,
    payment_value DECIMAL(10,2),
    FOREIGN KEY (order_id) REFERENCES business.orders(order_id)
);

CREATE INDEX idx_payments_order ON business.order_payments(order_id);
CREATE INDEX idx_payments_type ON business.order_payments(payment_type);

COMMENT ON TABLE business.order_payments IS '支付表';
COMMENT ON COLUMN business.order_payments.payment_type IS '支付方式: credit_card, boleto, voucher等';

-- =====================================================
-- 5. 评价表 (order_reviews)
-- =====================================================
DROP TABLE IF EXISTS business.order_reviews CASCADE;
CREATE TABLE business.order_reviews (
    review_id VARCHAR(32) PRIMARY KEY,
    order_id VARCHAR(32) NOT NULL,
    review_score INTEGER CHECK (review_score BETWEEN 1 AND 5),
    review_comment_title TEXT,
    review_comment_message TEXT,
    review_creation_date TIMESTAMP,
    review_answer_timestamp TIMESTAMP,
    FOREIGN KEY (order_id) REFERENCES business.orders(order_id)
);

CREATE INDEX idx_reviews_order ON business.order_reviews(order_id);
CREATE INDEX idx_reviews_score ON business.order_reviews(review_score);
CREATE INDEX idx_reviews_creation_date ON business.order_reviews(review_creation_date);

COMMENT ON TABLE business.order_reviews IS '评价表';

-- =====================================================
-- 6. 商品表 (products)
-- =====================================================
DROP TABLE IF EXISTS business.products CASCADE;
CREATE TABLE business.products (
    product_id VARCHAR(32) PRIMARY KEY,
    product_category_name VARCHAR(100),
    product_name_length INTEGER,
    product_description_length INTEGER,
    product_photos_qty INTEGER,
    product_weight_g INTEGER,
    product_length_cm INTEGER,
    product_height_cm INTEGER,
    product_width_cm INTEGER
);

CREATE INDEX idx_products_category ON business.products(product_category_name);

COMMENT ON TABLE business.products IS '商品表';

-- =====================================================
-- 7. 卖家表 (sellers)
-- =====================================================
DROP TABLE IF EXISTS business.sellers CASCADE;
CREATE TABLE business.sellers (
    seller_id VARCHAR(32) PRIMARY KEY,
    seller_zip_code_prefix INTEGER,
    seller_city VARCHAR(100),
    seller_state VARCHAR(2)
);

CREATE INDEX idx_sellers_zip_code ON business.sellers(seller_zip_code_prefix);
CREATE INDEX idx_sellers_state ON business.sellers(seller_state);

COMMENT ON TABLE business.sellers IS '卖家表';

-- =====================================================
-- 8. 地理位置表 (geolocation)
-- =====================================================
DROP TABLE IF EXISTS business.geolocation CASCADE;
CREATE TABLE business.geolocation (
    geo_id SERIAL PRIMARY KEY,
    geolocation_zip_code_prefix INTEGER,
    geolocation_lat DECIMAL(10,8),
    geolocation_lng DECIMAL(11,8),
    geolocation_city VARCHAR(100),
    geolocation_state VARCHAR(2)
);

CREATE INDEX idx_geolocation_zip_code ON business.geolocation(geolocation_zip_code_prefix);

COMMENT ON TABLE business.geolocation IS '地理位置表';

-- =====================================================
-- 9. 品类翻译表 (product_category_translation)
-- =====================================================
DROP TABLE IF EXISTS business.product_category_translation CASCADE;
CREATE TABLE business.product_category_translation (
    category_id SERIAL PRIMARY KEY,
    product_category_name VARCHAR(100) UNIQUE,
    product_category_name_english VARCHAR(100)
);

COMMENT ON TABLE business.product_category_translation IS '品类翻译表（葡萄牙语->英语）';

-- =====================================================
-- 分析表 (analytics schema)
-- =====================================================
SET search_path TO analytics, public;

-- RFM用户分层表
DROP TABLE IF EXISTS analytics.user_rfm CASCADE;
CREATE TABLE analytics.user_rfm (
    customer_unique_id VARCHAR(32) PRIMARY KEY,
    recency INTEGER,
    frequency INTEGER,
    monetary DECIMAL(10,2),
    r_score INTEGER,
    f_score INTEGER,
    m_score INTEGER,
    rfm_score INTEGER,
    customer_segment VARCHAR(50),
    ltv_predicted DECIMAL(10,2),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_rfm_segment ON analytics.user_rfm(customer_segment);
CREATE INDEX idx_rfm_score ON analytics.user_rfm(rfm_score);

COMMENT ON TABLE analytics.user_rfm IS 'RFM用户分层结果表';

-- AARRR指标表
DROP TABLE IF EXISTS analytics.aarrr_metrics CASCADE;
CREATE TABLE analytics.aarrr_metrics (
    metric_id SERIAL PRIMARY KEY,
    metric_date DATE,
    metric_type VARCHAR(20),
    metric_name VARCHAR(100),
    metric_value DECIMAL(15,2),
    dimension_1 VARCHAR(100),
    dimension_2 VARCHAR(100),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_aarrr_date ON analytics.aarrr_metrics(metric_date);
CREATE INDEX idx_aarrr_type ON analytics.aarrr_metrics(metric_type);

COMMENT ON TABLE analytics.aarrr_metrics IS 'AARRR漏斗指标表';

-- 队列分析表
DROP TABLE IF EXISTS analytics.cohort_analysis CASCADE;
CREATE TABLE analytics.cohort_analysis (
    cohort_id SERIAL PRIMARY KEY,
    cohort_month DATE,
    period_number INTEGER,
    user_count INTEGER,
    retention_rate DECIMAL(5,2),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_cohort_month ON analytics.cohort_analysis(cohort_month);

COMMENT ON TABLE analytics.cohort_analysis IS '队列留存分析表';

-- 显示所有表
\dt business.*
\dt analytics.*

\echo '表结构创建完成！'
