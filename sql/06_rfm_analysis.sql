-- =====================================================
-- 巴西Olist电商数据分析项目
-- 06_rfm_analysis.sql - RFM用户分群分析
-- =====================================================

SET search_path TO business, public;

-- =====================================================
-- 1. 创建RFM基础数据视图
-- =====================================================

-- 1.1 计算每个用户的RFM指标
DROP VIEW IF EXISTS analytics.rfm_user_metrics CASCADE;
CREATE VIEW analytics.rfm_user_metrics AS
WITH analysis_date AS (
    -- 使用数据集中的最后日期作为分析基准日期
    SELECT MAX(order_purchase_timestamp) as reference_date
    FROM business.orders
    WHERE order_status = 'delivered'
),
user_rfm AS (
    SELECT 
        c.customer_unique_id,
        c.customer_state,
        c.customer_city,
        -- Recency: 最近一次购买距今天数
        EXTRACT(DAY FROM (ad.reference_date - MAX(o.order_purchase_timestamp))) as recency_days,
        -- Frequency: 购买频次
        COUNT(DISTINCT o.order_id) as frequency,
        -- Monetary: 总消费金额
        SUM(os.total_order_value) as monetary
    FROM business.customers c
    JOIN business.orders o ON c.customer_id = o.customer_id
    JOIN business.vw_order_summary os ON o.order_id = os.order_id
    CROSS JOIN analysis_date ad
    WHERE o.order_status = 'delivered'
    GROUP BY c.customer_unique_id, c.customer_state, c.customer_city, ad.reference_date
)
SELECT 
    customer_unique_id,
    customer_state,
    customer_city,
    recency_days,
    frequency,
    ROUND(monetary, 2) as monetary
FROM user_rfm;

COMMENT ON VIEW analytics.rfm_user_metrics IS 'RFM用户指标：Recency（最近购买）、Frequency（购买频次）、Monetary（消费金额）';

-- 1.2 计算RFM分数（1-5分）
DROP VIEW IF EXISTS analytics.rfm_scores CASCADE;
CREATE VIEW analytics.rfm_scores AS
WITH rfm_percentiles AS (
    SELECT 
        customer_unique_id,
        customer_state,
        customer_city,
        recency_days,
        frequency,
        monetary,
        -- 计算百分位数用于分组
        NTILE(5) OVER (ORDER BY recency_days DESC) as r_score,  -- Recency越小越好，所以DESC
        NTILE(5) OVER (ORDER BY frequency ASC) as f_score,      -- Frequency越大越好
        NTILE(5) OVER (ORDER BY monetary ASC) as m_score        -- Monetary越大越好
    FROM analytics.rfm_user_metrics
)
SELECT 
    customer_unique_id,
    customer_state,
    customer_city,
    recency_days,
    frequency,
    monetary,
    r_score,
    f_score,
    m_score,
    -- RFM综合分数
    (r_score + f_score + m_score) as rfm_total_score,
    -- RFM字符串标识（如"555"表示最优客户）
    CONCAT(r_score, f_score, m_score) as rfm_segment
FROM rfm_percentiles;

COMMENT ON VIEW analytics.rfm_scores IS 'RFM评分：将用户的R、F、M指标转换为1-5分';

-- 1.3 RFM用户分群（经典11分群）
DROP VIEW IF EXISTS analytics.rfm_segments CASCADE;
CREATE VIEW analytics.rfm_segments AS
SELECT 
    customer_unique_id,
    customer_state,
    customer_city,
    recency_days,
    frequency,
    monetary,
    r_score,
    f_score,
    m_score,
    rfm_total_score,
    rfm_segment,
    -- 用户分群标签
    CASE
        -- 重要价值客户（Champions）：RFM都很高
        WHEN r_score >= 4 AND f_score >= 4 AND m_score >= 4 THEN 'Champions'
        
        -- 忠诚客户（Loyal Customers）：频次高，最近有购买
        WHEN r_score >= 3 AND f_score >= 4 THEN 'Loyal Customers'
        
        -- 潜力客户（Potential Loyalists）：最近购买，频次中等
        WHEN r_score >= 4 AND f_score >= 2 AND f_score <= 3 THEN 'Potential Loyalists'
        
        -- 新客户（New Customers）：最近购买，但频次低
        WHEN r_score >= 4 AND f_score = 1 THEN 'New Customers'
        
        -- 需要关注的客户（Needs Attention）：RFM中等
        WHEN r_score = 3 AND f_score >= 2 AND f_score <= 3 THEN 'Needs Attention'
        
        -- 即将流失客户（At Risk）：曾经是好客户，但最近没购买
        WHEN r_score <= 2 AND f_score >= 3 THEN 'At Risk'
        
        -- 不能失去的客户（Cant Lose Them）：消费高但很久没购买
        WHEN r_score <= 2 AND f_score >= 4 AND m_score >= 4 THEN 'Cant Lose Them'
        
        -- 冬眠客户（Hibernating）：很久没购买，频次低
        WHEN r_score <= 2 AND f_score <= 2 THEN 'Hibernating'
        
        -- 有潜力的客户（Promising）：最近购买，金额不错
        WHEN r_score >= 3 AND m_score >= 3 THEN 'Promising'
        
        -- 需要唤醒的客户（About to Sleep）：R分数下降
        WHEN r_score = 2 AND f_score <= 3 THEN 'About to Sleep'
        
        -- 其他
        ELSE 'Others'
    END as segment_label,
    
    -- 分群描述
    CASE
        WHEN r_score >= 4 AND f_score >= 4 AND m_score >= 4 THEN 'Best customers, bought recently, buy often and spend the most'
        WHEN r_score >= 3 AND f_score >= 4 THEN 'Buy regularly, responsive to promotions'
        WHEN r_score >= 4 AND f_score >= 2 AND f_score <= 3 THEN 'Recent customers with average frequency'
        WHEN r_score >= 4 AND f_score = 1 THEN 'Bought recently but not frequently'
        WHEN r_score = 3 AND f_score >= 2 AND f_score <= 3 THEN 'Above average recency, frequency and monetary'
        WHEN r_score <= 2 AND f_score >= 3 THEN 'Spent big money, purchased often but long time ago'
        WHEN r_score <= 2 AND f_score >= 4 AND m_score >= 4 THEN 'Made big purchases and often, but long time ago'
        WHEN r_score <= 2 AND f_score <= 2 THEN 'Low spenders, bought long time ago'
        WHEN r_score >= 3 AND m_score >= 3 THEN 'Recent shoppers with good spending'
        WHEN r_score = 2 AND f_score <= 3 THEN 'Below average recency and frequency'
        ELSE 'Other segments'
    END as segment_description
FROM analytics.rfm_scores;

COMMENT ON VIEW analytics.rfm_segments IS 'RFM用户分群：将用户分为11个经典群组';

-- =====================================================
-- 2. RFM分析统计视图
-- =====================================================

-- 2.1 各分群统计
DROP VIEW IF EXISTS analytics.rfm_segment_summary CASCADE;
CREATE VIEW analytics.rfm_segment_summary AS
SELECT 
    segment_label,
    segment_description,
    COUNT(*) as user_count,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER(), 2) as user_percentage,
    ROUND(AVG(recency_days), 1) as avg_recency,
    ROUND(AVG(frequency), 2) as avg_frequency,
    ROUND(AVG(monetary), 2) as avg_monetary,
    ROUND(SUM(monetary), 2) as total_revenue,
    ROUND(SUM(monetary) * 100.0 / SUM(SUM(monetary)) OVER(), 2) as revenue_percentage,
    ROUND(AVG(r_score), 2) as avg_r_score,
    ROUND(AVG(f_score), 2) as avg_f_score,
    ROUND(AVG(m_score), 2) as avg_m_score
FROM analytics.rfm_segments
GROUP BY segment_label, segment_description
ORDER BY total_revenue DESC;

COMMENT ON VIEW analytics.rfm_segment_summary IS 'RFM分群统计摘要';

-- 2.2 RFM分数分布
DROP VIEW IF EXISTS analytics.rfm_score_distribution CASCADE;
CREATE VIEW analytics.rfm_score_distribution AS
SELECT 
    'R_Score' as metric_type,
    r_score as score,
    COUNT(*) as user_count,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER(), 2) as percentage
FROM analytics.rfm_scores
GROUP BY r_score

UNION ALL

SELECT 
    'F_Score' as metric_type,
    f_score as score,
    COUNT(*) as user_count,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER(), 2) as percentage
FROM analytics.rfm_scores
GROUP BY f_score

UNION ALL

SELECT 
    'M_Score' as metric_type,
    m_score as score,
    COUNT(*) as user_count,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER(), 2) as percentage
FROM analytics.rfm_scores
GROUP BY m_score

ORDER BY metric_type, score;

COMMENT ON VIEW analytics.rfm_score_distribution IS 'RFM各维度分数分布';

-- 2.3 地区分群分布
DROP VIEW IF EXISTS analytics.rfm_segment_by_state CASCADE;
CREATE VIEW analytics.rfm_segment_by_state AS
SELECT 
    customer_state,
    segment_label,
    COUNT(*) as user_count,
    ROUND(SUM(monetary), 2) as total_revenue,
    ROUND(AVG(monetary), 2) as avg_monetary
FROM analytics.rfm_segments
GROUP BY customer_state, segment_label
ORDER BY customer_state, total_revenue DESC;

COMMENT ON VIEW analytics.rfm_segment_by_state IS 'RFM分群按地区分布';

-- 2.4 RFM指标相关性分析
DROP VIEW IF EXISTS analytics.rfm_correlation_data CASCADE;
CREATE VIEW analytics.rfm_correlation_data AS
SELECT 
    recency_days,
    frequency,
    monetary,
    r_score,
    f_score,
    m_score
FROM analytics.rfm_scores;

COMMENT ON VIEW analytics.rfm_correlation_data IS 'RFM指标相关性分析数据';

-- =====================================================
-- 3. 营销策略建议视图
-- =====================================================

DROP VIEW IF EXISTS analytics.rfm_marketing_strategy CASCADE;
CREATE VIEW analytics.rfm_marketing_strategy AS
SELECT 
    segment_label,
    segment_description,
    COUNT(*) as user_count,
    ROUND(SUM(monetary), 2) as total_revenue,
    -- 营销策略
    CASE segment_label
        WHEN 'Champions' THEN 'Reward them. Can be early adopters for new products. Will promote your brand.'
        WHEN 'Loyal Customers' THEN 'Upsell higher value products. Ask for reviews. Engage them.'
        WHEN 'Potential Loyalists' THEN 'Offer membership / loyalty program. Recommend related products.'
        WHEN 'New Customers' THEN 'Provide on-boarding support, start building relationship.'
        WHEN 'Promising' THEN 'Create brand awareness, offer free trials.'
        WHEN 'Needs Attention' THEN 'Make limited time offers. Recommend based on past purchases. Reactivate them.'
        WHEN 'About to Sleep' THEN 'Share valuable resources, recommend popular products at discount.'
        WHEN 'At Risk' THEN 'Send personalized emails, offer renewals, provide helpful resources.'
        WHEN 'Cant Lose Them' THEN 'Win them back via renewals or newer products, dont lose them to competition.'
        WHEN 'Hibernating' THEN 'Offer other relevant products and special discounts. Recreate brand value.'
        ELSE 'General marketing campaigns.'
    END as marketing_strategy,
    -- 优先级
    CASE segment_label
        WHEN 'Champions' THEN 1
        WHEN 'Loyal Customers' THEN 2
        WHEN 'Cant Lose Them' THEN 3
        WHEN 'At Risk' THEN 4
        WHEN 'Potential Loyalists' THEN 5
        WHEN 'Promising' THEN 6
        WHEN 'New Customers' THEN 7
        WHEN 'Needs Attention' THEN 8
        WHEN 'About to Sleep' THEN 9
        WHEN 'Hibernating' THEN 10
        ELSE 11
    END as priority
FROM analytics.rfm_segments
GROUP BY segment_label, segment_description
ORDER BY priority;

COMMENT ON VIEW analytics.rfm_marketing_strategy IS 'RFM分群营销策略建议';

-- =====================================================
-- 4. 数据质量检查
-- =====================================================

-- 检查RFM数据
SELECT 
    'RFM Data Quality Check' as check_type,
    COUNT(*) as total_users,
    COUNT(DISTINCT customer_unique_id) as unique_users,
    MIN(recency_days) as min_recency,
    MAX(recency_days) as max_recency,
    MIN(frequency) as min_frequency,
    MAX(frequency) as max_frequency,
    ROUND(MIN(monetary), 2) as min_monetary,
    ROUND(MAX(monetary), 2) as max_monetary
FROM analytics.rfm_user_metrics;

-- 检查分群分布
SELECT 
    'Segment Distribution' as check_type,
    segment_label,
    COUNT(*) as user_count,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER(), 2) as percentage
FROM analytics.rfm_segments
GROUP BY segment_label
ORDER BY user_count DESC;
