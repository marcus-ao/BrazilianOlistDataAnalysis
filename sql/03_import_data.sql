-- =====================================================
-- 03_import_data.sql
-- 数据导入脚本
-- =====================================================
-- 说明：本脚本提供使用COPY命令导入CSV数据的方法
-- 推荐使用Python脚本 (src/data_processing/data_loader.py) 进行数据导入
-- 该方法更灵活，支持数据验证和错误处理
-- =====================================================

-- 设置客户端编码
SET client_encoding = 'UTF8';

-- =====================================================
-- 方法1: 使用COPY命令直接导入（需要超级用户权限）
-- =====================================================

-- 注意：需要将 /path/to/data/ 替换为实际的数据文件路径

-- 1. 导入客户数据
COPY business.customers(
    customer_id,
    customer_unique_id,
    customer_zip_code_prefix,
    customer_city,
    customer_state
)
FROM '/path/to/data/olist_customers_dataset.csv'
DELIMITER ','
CSV HEADER
ENCODING 'UTF8';

-- 2. 导入订单数据
COPY business.orders(
    order_id,
    customer_id,
    order_status,
    order_purchase_timestamp,
    order_approved_at,
    order_delivered_carrier_date,
    order_delivered_customer_date,
    order_estimated_delivery_date
)
FROM '/path/to/data/olist_orders_dataset.csv'
DELIMITER ','
CSV HEADER
ENCODING 'UTF8';

-- 3. 导入订单明细数据
COPY business.order_items(
    order_id,
    order_item_id,
    product_id,
    seller_id,
    shipping_limit_date,
    price,
    freight_value
)
FROM '/path/to/data/olist_order_items_dataset.csv'
DELIMITER ','
CSV HEADER
ENCODING 'UTF8';

-- 4. 导入支付数据
COPY business.order_payments(
    order_id,
    payment_sequential,
    payment_type,
    payment_installments,
    payment_value
)
FROM '/path/to/data/olist_order_payments_dataset.csv'
DELIMITER ','
CSV HEADER
ENCODING 'UTF8';

-- 5. 导入评价数据
COPY business.order_reviews(
    review_id,
    order_id,
    review_score,
    review_comment_title,
    review_comment_message,
    review_creation_date,
    review_answer_timestamp
)
FROM '/path/to/data/olist_order_reviews_dataset.csv'
DELIMITER ','
CSV HEADER
ENCODING 'UTF8';

-- 6. 导入商品数据
COPY business.products(
    product_id,
    product_category_name,
    product_name_lenght,
    product_description_lenght,
    product_photos_qty,
    product_weight_g,
    product_length_cm,
    product_height_cm,
    product_width_cm
)
FROM '/path/to/data/olist_products_dataset.csv'
DELIMITER ','
CSV HEADER
ENCODING 'UTF8';

-- 7. 导入卖家数据
COPY business.sellers(
    seller_id,
    seller_zip_code_prefix,
    seller_city,
    seller_state
)
FROM '/path/to/data/olist_sellers_dataset.csv'
DELIMITER ','
CSV HEADER
ENCODING 'UTF8';

-- 8. 导入品类翻译数据
COPY business.product_category_translation(
    product_category_name,
    product_category_name_english
)
FROM '/path/to/data/product_category_name_translation.csv'
DELIMITER ','
CSV HEADER
ENCODING 'UTF8';

-- 9. 导入地理位置数据（可选，数据量大）
-- 注意：此表数据量较大（1M+行），可根据需要选择性导入
COPY business.geolocation(
    geolocation_zip_code_prefix,
    geolocation_lat,
    geolocation_lng,
    geolocation_city,
    geolocation_state
)
FROM '/path/to/data/olist_geolocation_dataset.csv'
DELIMITER ','
CSV HEADER
ENCODING 'UTF8';

-- =====================================================
-- 方法2: 使用\copy命令（普通用户可用）
-- =====================================================

-- 在psql命令行中使用以下命令：
-- \copy business.customers FROM 'data/raw/olist_customers_dataset.csv' DELIMITER ',' CSV HEADER;
-- \copy business.orders FROM 'data/raw/olist_orders_dataset.csv' DELIMITER ',' CSV HEADER;
-- ... 其他表类似

-- =====================================================
-- 验证数据导入
-- =====================================================

-- 检查各表的记录数
SELECT 'customers' as table_name, COUNT(*) as row_count FROM business.customers
UNION ALL
SELECT 'orders', COUNT(*) FROM business.orders
UNION ALL
SELECT 'order_items', COUNT(*) FROM business.order_items
UNION ALL
SELECT 'order_payments', COUNT(*) FROM business.order_payments
UNION ALL
SELECT 'order_reviews', COUNT(*) FROM business.order_reviews
UNION ALL
SELECT 'products', COUNT(*) FROM business.products
UNION ALL
SELECT 'sellers', COUNT(*) FROM business.sellers
UNION ALL
SELECT 'product_category_translation', COUNT(*) FROM business.product_category_translation
UNION ALL
SELECT 'geolocation', COUNT(*) FROM business.geolocation
ORDER BY table_name;

-- 预期结果：
-- customers: ~99,441
-- orders: ~99,441
-- order_items: ~112,650
-- order_payments: ~103,886
-- order_reviews: ~99,224
-- products: ~32,951
-- sellers: ~3,095
-- product_category_translation: 71
-- geolocation: ~1,000,000

-- =====================================================
-- 数据质量检查
-- =====================================================

-- 检查NULL值
SELECT 
    'customers' as table_name,
    COUNT(*) FILTER (WHERE customer_id IS NULL) as null_customer_id,
    COUNT(*) FILTER (WHERE customer_unique_id IS NULL) as null_unique_id
FROM business.customers;

-- 检查订单状态分布
SELECT 
    order_status,
    COUNT(*) as count,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER(), 2) as percentage
FROM business.orders
GROUP BY order_status
ORDER BY count DESC;

-- 检查日期范围
SELECT 
    MIN(order_purchase_timestamp) as earliest_order,
    MAX(order_purchase_timestamp) as latest_order,
    MAX(order_purchase_timestamp) - MIN(order_purchase_timestamp) as date_range
FROM business.orders;

-- =====================================================
-- 推荐方法：使用Python脚本导入
-- =====================================================

-- 使用以下Python命令导入数据（推荐）：
-- python src/data_processing/data_loader.py

-- Python脚本的优势：
-- 1. 自动处理数据类型转换
-- 2. 支持数据验证和清洗
-- 3. 更好的错误处理
-- 4. 支持批量导入（避免内存问题）
-- 5. 自动记录导入日志

-- =====================================================
-- 完成
-- =====================================================

COMMENT ON SCHEMA business IS '业务数据Schema，存储原始业务表';

-- 显示导入完成信息
DO $$
BEGIN
    RAISE NOTICE '数据导入脚本执行完成！';
    RAISE NOTICE '请检查上述验证查询的结果，确保数据导入正确。';
    RAISE NOTICE '推荐使用: python src/data_processing/data_loader.py';
END $$;
