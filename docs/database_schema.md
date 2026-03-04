# 数据库设计文档

## 📊 数据库概览

**数据库名称**: `olist_ecommerce_analysis`  
**数据库类型**: PostgreSQL 12+  
**字符集**: UTF8  
**Schema设计**: 三层架构（business, analytics, staging）

---

## 🏗️ Schema架构

### 1. business Schema（业务数据层）
存储原始业务数据，对应CSV文件的表结构

### 2. analytics Schema（分析结果层）
存储分析结果、指标数据、用户分层等

### 3. staging Schema（临时数据层）
用于数据导入、清洗的临时表

---

## 📋 表结构详细设计

### Business Schema

#### 1. customers（客户表）
```sql
CREATE TABLE business.customers (
    customer_id VARCHAR(32) PRIMARY KEY,           -- 客户ID（订单级别）
    customer_unique_id VARCHAR(32) NOT NULL,       -- 客户唯一ID（用户级别）
    customer_zip_code_prefix INTEGER,              -- 邮编前缀
    customer_city VARCHAR(100),                    -- 城市
    customer_state VARCHAR(2),                     -- 州（两位代码）
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP -- 创建时间
);
```

**索引**:
- `idx_customers_unique_id` ON (customer_unique_id)
- `idx_customers_zip_code` ON (customer_zip_code_prefix)
- `idx_customers_state` ON (customer_state)

**业务说明**:
- 一个用户(customer_unique_id)可能有多个customer_id
- customer_id与订单一对一关联
- 用于用户分析时使用customer_unique_id去重

---

#### 2. orders（订单表）
```sql
CREATE TABLE business.orders (
    order_id VARCHAR(32) PRIMARY KEY,                    -- 订单ID
    customer_id VARCHAR(32) NOT NULL,                    -- 客户ID
    order_status VARCHAR(20),                            -- 订单状态
    order_purchase_timestamp TIMESTAMP,                  -- 下单时间
    order_approved_at TIMESTAMP,                         -- 审核通过时间
    order_delivered_carrier_date TIMESTAMP,              -- 发货时间
    order_delivered_customer_date TIMESTAMP,             -- 送达时间
    order_estimated_delivery_date TIMESTAMP,             -- 预计送达时间
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (customer_id) REFERENCES business.customers(customer_id)
);
```

**索引**:
- `idx_orders_customer` ON (customer_id)
- `idx_orders_purchase_time` ON (order_purchase_timestamp)
- `idx_orders_status` ON (order_status)
- `idx_orders_customer_purchase` ON (customer_id, order_purchase_timestamp)

**订单状态枚举**:
- `delivered` - 已送达
- `shipped` - 已发货
- `canceled` - 已取消
- `processing` - 处理中
- `unavailable` - 不可用
- `invoiced` - 已开票

**业务说明**:
- 核心业务表，记录订单全生命周期
- 时间戳用于计算物流效率、留存分析
- order_status用于过滤有效订单

---

#### 3. order_items（订单明细表）
```sql
CREATE TABLE business.order_items (
    order_item_id SERIAL PRIMARY KEY,              -- 自增主键
    order_id VARCHAR(32) NOT NULL,                 -- 订单ID
    order_item_seq INTEGER,                        -- 订单内商品序号
    product_id VARCHAR(32),                        -- 商品ID
    seller_id VARCHAR(32),                         -- 卖家ID
    shipping_limit_date TIMESTAMP,                 -- 发货截止时间
    price DECIMAL(10,2),                           -- 商品价格
    freight_value DECIMAL(10,2),                   -- 运费
    FOREIGN KEY (order_id) REFERENCES business.orders(order_id)
);
```

**索引**:
- `idx_order_items_order` ON (order_id)
- `idx_order_items_product` ON (product_id)
- `idx_order_items_seller` ON (seller_id)

**业务说明**:
- 一个订单可包含多个商品
- price + freight_value = 单个商品总价
- 用于GMV计算、品类分析

---

#### 4. order_payments（支付表）
```sql
CREATE TABLE business.order_payments (
    payment_id SERIAL PRIMARY KEY,                 -- 自增主键
    order_id VARCHAR(32) NOT NULL,                 -- 订单ID
    payment_sequential INTEGER,                    -- 支付序号
    payment_type VARCHAR(20),                      -- 支付方式
    payment_installments INTEGER,                  -- 分期期数
    payment_value DECIMAL(10,2),                   -- 支付金额
    FOREIGN KEY (order_id) REFERENCES business.orders(order_id)
);
```

**索引**:
- `idx_payments_order` ON (order_id)
- `idx_payments_type` ON (payment_type)

**支付方式枚举**:
- `credit_card` - 信用卡
- `boleto` - 银行转账
- `voucher` - 代金券
- `debit_card` - 借记卡

**业务说明**:
- 一个订单可能有多次支付
- payment_installments表示分期数（1表示一次性付款）
- 用于支付方式分析、分期影响分析

---

#### 5. order_reviews（评价表）
```sql
CREATE TABLE business.order_reviews (
    review_id VARCHAR(32) PRIMARY KEY,             -- 评价ID
    order_id VARCHAR(32) NOT NULL,                 -- 订单ID
    review_score INTEGER CHECK (review_score BETWEEN 1 AND 5), -- 评分1-5
    review_comment_title TEXT,                     -- 评价标题
    review_comment_message TEXT,                   -- 评价内容
    review_creation_date TIMESTAMP,                -- 评价创建时间
    review_answer_timestamp TIMESTAMP,             -- 回复时间
    FOREIGN KEY (order_id) REFERENCES business.orders(order_id)
);
```

**索引**:
- `idx_reviews_order` ON (order_id)
- `idx_reviews_score` ON (review_score)
- `idx_reviews_creation_date` ON (review_creation_date)

**业务说明**:
- 评分1-5分，5分最高
- 用于NPS计算、满意度分析
- review_answer_timestamp用于客服响应速度分析

---

#### 6. products（商品表）
```sql
CREATE TABLE business.products (
    product_id VARCHAR(32) PRIMARY KEY,            -- 商品ID
    product_category_name VARCHAR(100),            -- 品类名（葡萄牙语）
    product_name_length INTEGER,                   -- 商品名长度
    product_description_length INTEGER,            -- 描述长度
    product_photos_qty INTEGER,                    -- 图片数量
    product_weight_g INTEGER,                      -- 重量（克）
    product_length_cm INTEGER,                     -- 长度（厘米）
    product_height_cm INTEGER,                     -- 高度（厘米）
    product_width_cm INTEGER                       -- 宽度（厘米）
);
```

**索引**:
- `idx_products_category` ON (product_category_name)

**业务说明**:
- 商品维度信息
- 尺寸重量用于物流成本分析
- 品类用于品类分析

---

#### 7. sellers（卖家表）
```sql
CREATE TABLE business.sellers (
    seller_id VARCHAR(32) PRIMARY KEY,             -- 卖家ID
    seller_zip_code_prefix INTEGER,                -- 邮编前缀
    seller_city VARCHAR(100),                      -- 城市
    seller_state VARCHAR(2)                        -- 州
);
```

**索引**:
- `idx_sellers_zip_code` ON (seller_zip_code_prefix)
- `idx_sellers_state` ON (seller_state)

---

#### 8. geolocation（地理位置表）
```sql
CREATE TABLE business.geolocation (
    geo_id SERIAL PRIMARY KEY,                     -- 自增主键
    geolocation_zip_code_prefix INTEGER,           -- 邮编前缀
    geolocation_lat DECIMAL(10,8),                 -- 纬度
    geolocation_lng DECIMAL(11,8),                 -- 经度
    geolocation_city VARCHAR(100),                 -- 城市
    geolocation_state VARCHAR(2)                   -- 州
);
```

**索引**:
- `idx_geolocation_zip_code` ON (geolocation_zip_code_prefix)

**业务说明**:
- 一个邮编可能有多条记录（不同位置）
- 用于地图可视化、地域分析

---

#### 9. product_category_translation（品类翻译表）
```sql
CREATE TABLE business.product_category_translation (
    category_id SERIAL PRIMARY KEY,                -- 自增主键
    product_category_name VARCHAR(100) UNIQUE,     -- 葡萄牙语品类名
    product_category_name_english VARCHAR(100)     -- 英语品类名
);
```

**业务说明**:
- 品类名翻译对照表
- 用于国际化展示

---

### Analytics Schema

#### 1. user_rfm（RFM用户分层表）
```sql
CREATE TABLE analytics.user_rfm (
    customer_unique_id VARCHAR(32) PRIMARY KEY,    -- 用户唯一ID
    recency INTEGER,                               -- 最近购买天数
    frequency INTEGER,                             -- 购买频次
    monetary DECIMAL(10,2),                        -- 累计消费金额
    r_score INTEGER,                               -- R分数(1-5)
    f_score INTEGER,                               -- F分数(1-5)
    m_score INTEGER,                               -- M分数(1-5)
    rfm_score INTEGER,                             -- RFM总分(3-15)
    customer_segment VARCHAR(50),                  -- 客户分层
    ltv_predicted DECIMAL(10,2),                   -- 预测LTV
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

**客户分层枚举**:
- 重要价值客户
- 重要发展客户
- 重要保持客户
- 重要挽留客户
- 一般价值客户
- 一般发展客户
- 一般保持客户
- 一般挽留客户

---

#### 2. aarrr_metrics（AARRR指标表）
```sql
CREATE TABLE analytics.aarrr_metrics (
    metric_id SERIAL PRIMARY KEY,                  -- 自增主键
    metric_date DATE,                              -- 指标日期
    metric_type VARCHAR(20),                       -- 指标类型
    metric_name VARCHAR(100),                      -- 指标名称
    metric_value DECIMAL(15,2),                    -- 指标值
    dimension_1 VARCHAR(100),                      -- 维度1
    dimension_2 VARCHAR(100),                      -- 维度2
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

**指标类型枚举**:
- acquisition - 获客
- activation - 激活
- retention - 留存
- revenue - 收入
- referral - 推荐

---

#### 3. cohort_an

alysis（队列分析表）
```sql
CREATE TABLE analytics.cohort_analysis (
    cohort_id SERIAL PRIMARY KEY,                  -- 自增主键
    cohort_month DATE,                             -- 队列月份
    period_number INTEGER,                         -- 时期编号
    user_count INTEGER,                            -- 用户数量
    retention_rate DECIMAL(5,2),                   -- 留存率
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

**业务说明**:
- 用于队列留存分析
- cohort_month表示用户首次购买的月份
- period_number表示距离首次购买的月数（0=当月，1=次月...）
- retention_rate为该时期的留存率百分比

---

## 🔗 表关系图

### ER图（实体关系图）

```
┌─────────────┐         ┌─────────────┐         ┌─────────────┐
│  customers  │1      N │   orders    │1      N │ order_items │
│             ├─────────┤             ├─────────┤             │
│customer_id  │         │customer_id  │         │  order_id   │
│unique_id    │         │  order_id   │         │ product_id  │
│zip_code     │         │order_status │         │  seller_id  │
│city, state  │         │timestamps   │         │price, freight│
└─────────────┘         └──────┬──────┘         └──────┬──────┘
                               │                        │
                               │1                       │N
                               │                        │
                        ┌──────┴──────┐         ┌──────┴──────┐
                        │   N         │         │   1         │
                  ┌─────┴─────┐ ┌─────┴─────┐ ┌┴─────────────┴┐
                  │order_     │ │order_     │ │   products    │
                  │payments   │ │reviews    │ │               │
                  │           │ │           │ │  product_id   │
                  │payment_   │ │review_    │ │  category     │
                  │type, value│ │score, msg │ │  dimensions   │
                  └───────────┘ └───────────┘ └───────┬───────┘
                                                       │
                                                       │N
                                                       │
                                                ┌──────┴──────┐
                                                │   1         │
                                          ┌─────┴─────────────┴┐
                                          │product_category_   │
                                          │translation         │
                                          │                    │
                                          │category_name (PT)  │
                                          │category_name (EN)  │
                                          └────────────────────┘

┌─────────────┐         ┌─────────────┐
│order_items  │N      1 │   sellers   │
│             ├─────────┤             │
│  seller_id  │         │  seller_id  │
│             │         │  zip_code   │
│             │         │  city, state│
└─────────────┘         └─────────────┘

┌─────────────┐         ┌─────────────┐
│  customers  │N      1 │ geolocation │
│             ├─────────┤             │
│  zip_code   │         │  zip_code   │
│             │         │  lat, lng   │
└─────────────┘         └─────────────┘

┌─────────────┐         ┌─────────────┐
│   sellers   │N      1 │ geolocation │
│             ├─────────┤             │
│  zip_code   │         │  zip_code   │
│             │         │  lat, lng   │
└─────────────┘         └─────────────┘
```

### 关系说明

| 主表 | 从表 | 关系类型 | 关联字段 | 说明 |
|-----|------|---------|---------|------|
| customers | orders | 1:N | customer_id | 一个客户可以有多个订单 |
| orders | order_items | 1:N | order_id | 一个订单可以有多个商品 |
| orders | order_payments | 1:N | order_id | 一个订单可以有多次支付 |
| orders | order_reviews | 1:1 | order_id | 一个订单对应一条评价 |
| products | order_items | 1:N | product_id | 一个商品可以在多个订单中 |
| sellers | order_items | 1:N | seller_id | 一个卖家可以卖多个商品 |
| product_category_translation | products | 1:N | product_category_name | 品类翻译 |
| geolocation | customers | 1:N | zip_code_prefix | 地理位置关联 |
| geolocation | sellers | 1:N | zip_code_prefix | 地理位置关联 |

---

## 📊 数据量统计

### 业务表数据量

| 表名 | 行数 | 大小(估算) | 说明 |
|-----|------|-----------|------|
| customers | 99,441 | ~5MB | 客户数据 |
| orders | 99,441 | ~8MB | 订单数据 |
| order_items | 112,650 | ~7MB | 订单明细 |
| order_payments | 103,886 | ~4MB | 支付记录 |
| order_reviews | 99,224 | ~30MB | 评价记录（含文本） |
| products | 32,951 | ~2MB | 商品信息 |
| sellers | 3,095 | ~100KB | 卖家信息 |
| geolocation | 1,000,163 | ~50MB | 地理位置 |
| product_category_translation | 71 | ~5KB | 品类翻译 |
| **总计** | **1,550,922** | **~106MB** | 9张表 |

### 分析表数据量（预估）

| 表名 | 预估行数 | 说明 |
|-----|---------|------|
| user_rfm | ~96,000 | 去重后的用户数 |
| aarrr_metrics | ~1,000 | 按日期和维度聚合的指标 |
| cohort_analysis | ~500 | 队列×时期的组合 |

---

## 🎯 查询优化建议

### 1. 常用查询模式

#### 模式1: 用户维度聚合
```sql
-- 按用户聚合订单和消费
SELECT 
    c.customer_unique_id,
    COUNT(DISTINCT o.order_id) as order_count,
    SUM(op.payment_value) as total_spent
FROM business.customers c
JOIN business.orders o ON c.customer_id = o.customer_id
JOIN business.order_payments op ON o.order_id = op.order_id
WHERE o.order_status = 'delivered'
GROUP BY c.customer_unique_id;
```

**优化建议**:
- 使用 `idx_orders_customer` 索引
- 使用 `idx_payments_order` 索引
- 考虑创建物化视图缓存结果

#### 模式2: 时间序列分析
```sql
-- 按月统计GMV
SELECT 
    DATE_TRUNC('month', o.order_purchase_timestamp) as month,
    COUNT(DISTINCT o.order_id) as order_count,
    SUM(op.payment_value) as gmv
FROM business.orders o
JOIN business.order_payments op ON o.order_id = op.order_id
WHERE o.order_status = 'delivered'
GROUP BY DATE_TRUNC('month', o.order_purchase_timestamp)
ORDER BY month;
```

**优化建议**:
- 使用 `idx_orders_purchase_time` 索引
- 使用 `idx_orders_status` 索引
- 考虑按月分区表

#### 模式3: 多表关联查询
```sql
-- 订单全景视图
SELECT 
    o.order_id,
    c.customer_unique_id,
    oi.product_id,
    p.product_category_name,
    pct.product_category_name_english,
    op.payment_value,
    or.review_score
FROM business.orders o
JOIN business.customers c ON o.customer_id = c.customer_id
JOIN business.order_items oi ON o.order_id = oi.order_id
LEFT JOIN business.products p ON oi.product_id = p.product_id
LEFT JOIN business.product_category_translation pct 
    ON p.product_category_name = pct.product_category_name
LEFT JOIN business.order_payments op ON o.order_id = op.order_id
LEFT JOIN business.order_reviews or ON o.order_id = or.order_id
WHERE o.order_status = 'delivered';
```

**优化建议**:
- 所有JOIN字段都已建立索引
- 使用LEFT JOIN避免数据丢失
- 考虑创建视图简化查询

### 2. 索引设计原则

#### 已创建的索引

**customers表**:
- PRIMARY KEY: customer_id
- INDEX: customer_unique_id（用户分析）
- INDEX: customer_zip_code_prefix（地域分析）
- INDEX: customer_state（州级分析）

**orders表**:
- PRIMARY KEY: order_id
- INDEX: customer_id（关联查询）
- INDEX: order_purchase_timestamp（时间序列）
- INDEX: order_status（状态过滤）
- COMPOSITE INDEX: (customer_id, order_purchase_timestamp)（用户时间序列）

**order_items表**:
- PRIMARY KEY: order_item_id
- INDEX: order_id（关联查询）
- INDEX: product_id（商品分析）
- INDEX: seller_id（卖家分析）

**order_payments表**:
- PRIMARY KEY: payment_id
- INDEX: order_id（关联查询）
- INDEX: payment_type（支付方式分析）

**order_reviews表**:
- PRIMARY KEY: review_id
- INDEX: order_id（关联查询）
- INDEX: review_score（评分分析）
- INDEX: review_creation_date（时间分析）

#### 索引使用建议

1. **WHERE子句字段**: 为常用过滤字段创建索引
2. **JOIN字段**: 所有外键都应有索引
3. **ORDER BY字段**: 排序字段考虑创建索引
4. **GROUP BY字段**: 聚合字段考虑创建索引
5. **复合索引**: 多字段组合查询创建复合索引

### 3. 性能优化技巧

#### 技巧1: 使用EXPLAIN ANALYZE
```sql
EXPLAIN ANALYZE
SELECT ...;
```

查看执行计划，识别性能瓶颈。

#### 技巧2: 创建物化视图
```sql
-- 用户汇总视图
CREATE MATERIALIZED VIEW analytics.mv_user_summary AS
SELECT 
    c.customer_unique_id,
    COUNT(DISTINCT o.order_id) as total_orders,
    SUM(op.payment_value) as total_spent,
    MAX(o.order_purchase_timestamp) as last_order_date,
    AVG(or.review_score) as avg_review_score
FROM business.customers c
JOIN business.orders o ON c.customer_id = o.customer_id
JOIN business.order_payments op ON o.order_id = op.order_id
LEFT JOIN business.order_reviews or ON o.order_id = or.order_id
WHERE o.order_status = 'delivered'
GROUP BY c.customer_unique_id;

-- 创建索引
CREATE INDEX idx_mv_user_summary_unique_id 
ON analytics.mv_user_summary(customer_unique_id);

-- 刷新视图
REFRESH MATERIALIZED VIEW analytics.mv_user_summary;
```

#### 技巧3: 分区表（大表优化）
```

sql
-- 按月分区orders表（示例）
CREATE TABLE business.orders_partitioned (
    LIKE business.orders INCLUDING ALL
) PARTITION BY RANGE (order_purchase_timestamp);

-- 创建分区
CREATE TABLE business.orders_2016 
PARTITION OF business.orders_partitioned
FOR VALUES FROM ('2016-01-01') TO ('2017-01-01');

CREATE TABLE business.orders_2017 
PARTITION OF business.orders_partitioned
FOR VALUES FROM ('2017-01-01') TO ('2018-01-01');

CREATE TABLE business.orders_2018 
PARTITION OF business.orders_partitioned
FOR VALUES FROM ('2018-01-01') TO ('2019-01-01');
```

#### 技巧4: 查询优化
```sql
-- 避免SELECT *
-- 不推荐
SELECT * FROM business.orders;

-- 推荐
SELECT order_id, customer_id, order_status FROM business.orders;

-- 使用LIMIT限制返回行数
SELECT * FROM business.orders LIMIT 1000;

-- 使用EXISTS代替IN（大数据集）
-- 不推荐
SELECT * FROM business.customers 
WHERE customer_id IN (SELECT customer_id FROM business.orders);

-- 推荐
SELECT * FROM business.customers c
WHERE EXISTS (SELECT 1 FROM business.orders o WHERE o.customer_id = c.customer_id);
```

### 4. 维护建议

#### 定期维护任务

```sql
-- 1. 更新统计信息
ANALYZE business.orders;
ANALYZE business.order_items;
ANALYZE business.order_payments;

-- 2. 清理死元组
VACUUM business.orders;
VACUUM business.order_items;

-- 3. 重建索引（可选）
REINDEX TABLE business.orders;

-- 4. 刷新物化视图
REFRESH MATERIALIZED VIEW analytics.mv_user_summary;
```

#### 监控查询

```sql
-- 查看慢查询
SELECT 
    query,
    calls,
    total_time,
    mean_time,
    max_time
FROM pg_stat_statements
ORDER BY mean_time DESC
LIMIT 10;

-- 查看表大小
SELECT 
    schemaname,
    tablename,
    pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) AS size
FROM pg_tables
WHERE schemaname IN ('business', 'analytics')
ORDER BY pg_total_relation_size(schemaname||'.'||tablename) DESC;

-- 查看索引使用情况
SELECT 
    schemaname,
    tablename,
    indexname,
    idx_scan,
    idx_tup_read,
    idx_tup_fetch
FROM pg_stat_user_indexes
WHERE schemaname = 'business'
ORDER BY idx_scan DESC;
```

---

## 🔒 数据安全与权限

### 用户权限设计

```sql
-- 创建只读用户（用于分析）
CREATE USER analyst_readonly WITH PASSWORD 'secure_password';
GRANT CONNECT ON DATABASE olist_ecommerce_analysis TO analyst_readonly;
GRANT USAGE ON SCHEMA business, analytics TO analyst_readonly;
GRANT SELECT ON ALL TABLES IN SCHEMA business, analytics TO analyst_readonly;

-- 创建读写用户（用于ETL）
CREATE USER etl_user WITH PASSWORD 'secure_password';
GRANT CONNECT ON DATABASE olist_ecommerce_analysis TO etl_user;
GRANT USAGE ON SCHEMA business, analytics, staging TO etl_user;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA business TO etl_user;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA staging TO etl_user;

-- 创建管理员用户
CREATE USER admin_user WITH PASSWORD 'secure_password';
GRANT ALL PRIVILEGES ON DATABASE olist_ecommerce_analysis TO admin_user;
```

### 数据备份策略

```bash
# 全量备份
pg_dump -U postgres -d olist_ecommerce_analysis -F c -f backup_$(date +%Y%m%d).dump

# 仅备份Schema
pg_dump -U postgres -d olist_ecommerce_analysis -s -f schema_backup.sql

# 仅备份数据
pg_dump -U postgres -d olist_ecommerce_analysis -a -f data_backup.sql

# 恢复数据库
pg_restore -U postgres -d olist_ecommerce_analysis backup_20260302.dump
```

---

## 📚 参考资料

- [PostgreSQL官方文档](https://www.postgresql.org/docs/)
- [PostgreSQL索引优化](https://www.postgresql.org/docs/current/indexes.html)
- [PostgreSQL分区表](https://www.postgresql.org/docs/current/ddl-partitioning.html)
- [PostgreSQL性能调优](https://wiki.postgresql.org/wiki/Performance_Optimization)

---
