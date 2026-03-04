-- =====================================================
-- 巴西Olist电商数据分析项目
-- 04_data_cleaning.sql - 数据清洗（优化版）
-- =====================================================

SET search_path TO business, public;

-- =====================================================
-- 1. 数据质量检查报告
-- =====================================================

-- 检查订单表重复
SELECT 
    '订单表重复检查' as check_type,
    COUNT(*) as total_rows,
    COUNT(DISTINCT order_id) as unique_orders,
    COUNT(*) - COUNT(DISTINCT order_id) as duplicates
FROM business.orders;

-- 检查缺失值情况
SELECT 
    'orders' as table_name,
    COUNT(*) as total_rows,
    SUM(CASE WHEN order_approved_at IS NULL THEN 1 ELSE 0 END) as null_approved,
    SUM(CASE WHEN order_delivered_carrier_date IS NULL THEN 1 ELSE 0 END) as null_carrier,
    SUM(CASE WHEN order_delivered_customer_date IS NULL THEN 1 ELSE 0 END) as null_delivered
FROM business.orders;

-- 检查异常价格
SELECT 
    '异常价格检查' as check_type,
    COUNT(*) as total_count,
    SUM(CASE WHEN price < 0 THEN 1 ELSE 0 END) as negative_price,
    SUM(CASE WHEN price > 10000 THEN 1 ELSE 0 END) as too_high_price,
    MAX(price) as max_price,
    MIN(price) as min_price,
    AVG(price) as avg_price
FROM business.order_items;

-- 检查异常评分
SELECT 
    '异常评分检查' as check_type,
    COUNT(*) as total_count,
    SUM(CASE WHEN review_score < 1 OR review_score > 5 THEN 1 ELSE 0 END) as invalid_score,
    MIN(review_score) as min_score,
    MAX(review_score) as max_score
FROM business.order_reviews;

-- =====================================================
-- 2. 创建分析视图
-- =====================================================

-- 创建订单全景视图（已完成订单）
DROP VIEW IF EXISTS business.vw_orders_full CASCADE;
CREATE VIEW business.vw_orders_full AS
SELECT 
    o.order_id,
    o.customer_id,
    c.customer_unique_id,
    c.customer_state,
    c.customer_city,
    c.customer_zip_code_prefix,
    o.order_status,
    o.order_purchase_timestamp,
    o.order_approved_at,
    o.order_delivered_carrier_date,
    o.order_delivered_customer_date,
    o.order_estimated_delivery_date,
    -- 计算时间差（天）
    EXTRACT(EPOCH FROM (o.order_delivered_customer_date - o.order_purchase_timestamp))/86400 as delivery_days,
    EXTRACT(EPOCH FROM (o.order_delivered_customer_date - o.order_estimated_delivery_date))/86400 as delay_days,
    -- 是否延迟
    CASE WHEN o.order_delivered_customer_date > o.order_estimated_delivery_date THEN 1 ELSE 0 END as is_delayed
FROM business.orders o
JOIN business.customers c ON o.customer_id = c.customer_id
WHERE o.order_status = 'delivered'
  AND o.order_purchase_timestamp IS NOT NULL
  AND o.order_delivered_customer_date IS NOT NULL;

COMMENT ON VIEW business.vw_orders_full IS '订单全景视图（仅已完成订单，包含配送时效）';

-- 创建订单明细视图（包含商品和支付信息）
DROP VIEW IF EXISTS business.vw_order_details CASCADE;
CREATE VIEW business.vw_order_details AS
SELECT 
    o.order_id,
    o.customer_id,
    c.customer_unique_id,
    c.customer_state,
    o.order_status,
    o.order_purchase_timestamp,
    oi.order_item_seq,
    oi.product_id,
    p.product_category_name,
    oi.seller_id,
    s.seller_state,
    oi.price,
    oi.freight_value,
    oi.price + oi.freight_value as total_item_value
FROM business.orders o
JOIN business.customers c ON o.customer_id = c.customer_id
JOIN business.order_items oi ON o.order_id = oi.order_id
LEFT JOIN business.products p ON oi.product_id = p.product_id
LEFT JOIN business.sellers s ON oi.seller_id = s.seller_id;

COMMENT ON VIEW business.vw_order_details IS '订单明细视图（包含商品和卖家信息）';

-- 创建订单汇总视图（每个订单的汇总指标）
DROP VIEW IF EXISTS business.vw_order_summary CASCADE;
CREATE VIEW business.vw_order_summary AS
SELECT 
    o.order_id,
    o.customer_id,
    c.customer_unique_id,
    c.customer_state,
    o.order_status,
    o.order_purchase_timestamp,
    o.order_delivered_customer_date,
    -- 订单商品数量
    COUNT(DISTINCT oi.order_item_seq) as item_count,
    -- 订单总金额
    SUM(oi.price) as total_price,
    SUM(oi.freight_value) as total_freight,
    SUM(oi.price + oi.freight_value) as total_order_value,
    -- 支付信息
    SUM(op.payment_value) as total_payment,
    COUNT(DISTINCT op.payment_sequential) as payment_count,
    -- 评价信息
    MAX(r.review_score) as review_score
FROM business.orders o
JOIN business.customers c ON o.customer_id = c.customer_id
LEFT JOIN business.order_items oi ON o.order_id = oi.order_id
LEFT JOIN business.order_payments op ON o.order_id = op.order_id
LEFT JOIN business.order_reviews r ON o.order_id = r.order_id
GROUP BY o.order_id, o.customer_id, c.customer_unique_id, c.customer_state, 
         o.order_status, o.order_purchase_timestamp, o.order_delivered_customer_date;

COMMENT ON VIEW business.vw_order_summary IS '订单汇总视图（每个订单的汇总指标）';

-- =====================================================
-- 3. 数据质量报告
-- =====================================================

SELECT 
    '数据质量报告' as report_title,
    (SELECT COUNT(*) FROM business.customers) as total_customers,
    (SELECT COUNT(DISTINCT customer_unique_id) FROM business.customers) as unique_customers,
    (SELECT COUNT(*) FROM business.orders) as total_orders,
    (SELECT COUNT(*) FROM business.orders WHERE order_status = 'delivered') as delivered_orders,
    (SELECT COUNT(*) FROM business.order_items) as total_order_items,
    (SELECT COUNT(*) FROM business.order_payments) as total_payments,
    (SELECT COUNT(*) FROM business.order_reviews) as total_reviews,
    (SELECT COUNT(*) FROM business.products) as total_products,
    (SELECT COUNT(*) FROM business.sellers) as total_sellers;

-- 订单状态分布
SELECT 
    '订单状态分布' as report_section,
    order_status,
    COUNT(*) as count,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER(), 2) as percentage
FROM business.orders
GROUP BY order_status
ORDER BY count DESC;

-- 支付方式分布
SELECT 
    '支付方式分布' as report_section,
    payment_type,
    COUNT(*) as count,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER(), 2) as percentage
FROM business.order_payments
GROUP BY payment_type
ORDER BY count DESC;

-- 评分分布
SELECT 
    '评分分布' as report_section,
    review_score,
    COUNT(*) as count,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER(), 2) as percentage
FROM business.order_reviews
GROUP BY review_score
ORDER BY review_score DESC;
