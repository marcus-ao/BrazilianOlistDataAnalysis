-- =====================================================
-- 巴西Olist电商数据分析项目
-- 05_aarrr_analysis.sql - AARRR漏斗分析
-- =====================================================

SET search_path TO business, public;

-- =====================================================
-- A1: Acquisition（获客分析）
-- =====================================================

-- 1.1 每月新用户数量趋势
DROP VIEW IF EXISTS analytics.aarrr_acquisition_monthly CASCADE;
CREATE VIEW analytics.aarrr_acquisition_monthly AS
WITH first_order AS (
    SELECT 
        customer_unique_id,
        MIN(order_purchase_timestamp) as first_order_date
    FROM business.vw_order_summary
    WHERE order_status = 'delivered'
    GROUP BY customer_unique_id
)
SELECT 
    DATE_TRUNC('month', first_order_date) as month,
    COUNT(DISTINCT customer_unique_id) as new_customers,
    SUM(COUNT(DISTINCT customer_unique_id)) OVER (ORDER BY DATE_TRUNC('month', first_order_date)) as cumulative_customers
FROM first_order
GROUP BY DATE_TRUNC('month', first_order_date)
ORDER BY month;

COMMENT ON VIEW analytics.aarrr_acquisition_monthly IS 'AARRR-获客：每月新用户数量趋势';

-- 1.2 新用户地区分布（Top 10州）
DROP VIEW IF EXISTS analytics.aarrr_acquisition_by_state CASCADE;
CREATE VIEW analytics.aarrr_acquisition_by_state AS
WITH first_order AS (
    SELECT 
        customer_unique_id,
        customer_state,
        MIN(order_purchase_timestamp) as first_order_date
    FROM business.vw_order_summary
    WHERE order_status = 'delivered'
    GROUP BY customer_unique_id, customer_state
)
SELECT 
    customer_state,
    COUNT(DISTINCT customer_unique_id) as new_customers,
    ROUND(COUNT(DISTINCT customer_unique_id) * 100.0 / SUM(COUNT(DISTINCT customer_unique_id)) OVER(), 2) as percentage
FROM first_order
GROUP BY customer_state
ORDER BY new_customers DESC
LIMIT 10;

COMMENT ON VIEW analytics.aarrr_acquisition_by_state IS 'AARRR-获客：新用户地区分布Top10';

-- 1.3 获客渠道分析（按时段）
DROP VIEW IF EXISTS analytics.aarrr_acquisition_by_hour CASCADE;
CREATE VIEW analytics.aarrr_acquisition_by_hour AS
WITH first_order AS (
    SELECT 
        customer_unique_id,
        MIN(order_purchase_timestamp) as first_order_date
    FROM business.vw_order_summary
    WHERE order_status = 'delivered'
    GROUP BY customer_unique_id
)
SELECT 
    EXTRACT(HOUR FROM first_order_date) as hour_of_day,
    COUNT(DISTINCT customer_unique_id) as new_customers,
    ROUND(COUNT(DISTINCT customer_unique_id) * 100.0 / SUM(COUNT(DISTINCT customer_unique_id)) OVER(), 2) as percentage
FROM first_order
GROUP BY EXTRACT(HOUR FROM first_order_date)
ORDER BY hour_of_day;

COMMENT ON VIEW analytics.aarrr_acquisition_by_hour IS 'AARRR-获客：按小时分布';

-- =====================================================
-- A2: Activation（激活分析）
-- =====================================================

-- 2.1 首单转化分析
DROP VIEW IF EXISTS analytics.aarrr_activation_first_order CASCADE;
CREATE VIEW analytics.aarrr_activation_first_order AS
WITH first_order AS (
    SELECT 
        customer_unique_id,
        MIN(order_purchase_timestamp) as first_order_date,
        COUNT(*) as first_order_count
    FROM business.vw_order_summary
    WHERE order_status = 'delivered'
    GROUP BY customer_unique_id
),
first_order_detail AS (
    SELECT 
        fo.customer_unique_id,
        fo.first_order_date,
        os.total_order_value,
        os.item_count,
        os.review_score
    FROM first_order fo
    JOIN business.vw_order_summary os 
        ON fo.customer_unique_id = os.customer_unique_id
        AND fo.first_order_date = os.order_purchase_timestamp
)
SELECT 
    DATE_TRUNC('month', first_order_date) as month,
    COUNT(DISTINCT customer_unique_id) as activated_users,
    ROUND(AVG(total_order_value), 2) as avg_first_order_value,
    ROUND(AVG(item_count), 2) as avg_first_order_items,
    ROUND(AVG(review_score), 2) as avg_first_order_rating
FROM first_order_detail
GROUP BY DATE_TRUNC('month', first_order_date)
ORDER BY month;

COMMENT ON VIEW analytics.aarrr_activation_first_order IS 'AARRR-激活：首单转化分析';

-- 2.2 首单金额分布
DROP VIEW IF EXISTS analytics.aarrr_activation_value_distribution CASCADE;
CREATE VIEW analytics.aarrr_activation_value_distribution AS
WITH first_order AS (
    SELECT 
        customer_unique_id,
        MIN(order_purchase_timestamp) as first_order_date
    FROM business.vw_order_summary
    WHERE order_status = 'delivered'
    GROUP BY customer_unique_id
),
first_order_detail AS (
    SELECT 
        fo.customer_unique_id,
        os.total_order_value
    FROM first_order fo
    JOIN business.vw_order_summary os 
        ON fo.customer_unique_id = os.customer_unique_id
        AND fo.first_order_date = os.order_purchase_timestamp
)
SELECT 
    CASE 
        WHEN total_order_value < 50 THEN '0-50'
        WHEN total_order_value < 100 THEN '50-100'
        WHEN total_order_value < 200 THEN '100-200'
        WHEN total_order_value < 500 THEN '200-500'
        WHEN total_order_value < 1000 THEN '500-1000'
        ELSE '1000+'
    END as value_range,
    COUNT(*) as user_count,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER(), 2) as percentage
FROM first_order_detail
GROUP BY 
    CASE 
        WHEN total_order_value < 50 THEN '0-50'
        WHEN total_order_value < 100 THEN '50-100'
        WHEN total_order_value < 200 THEN '100-200'
        WHEN total_order_value < 500 THEN '200-500'
        WHEN total_order_value < 1000 THEN '500-1000'
        ELSE '1000+'
    END
ORDER BY 
    CASE value_range
        WHEN '0-50' THEN 1
        WHEN '50-100' THEN 2
        WHEN '100-200' THEN 3
        WHEN '200-500' THEN 4
        WHEN '500-1000' THEN 5
        ELSE 6
    END;

COMMENT ON VIEW analytics.aarrr_activation_value_distribution IS 'AARRR-激活：首单金额分布';

-- =====================================================
-- A3: Retention（留存分析）
-- =====================================================

-- 3.1 用户留存率分析（按月cohort）
DROP VIEW IF EXISTS analytics.aarrr_retention_cohort CASCADE;
CREATE VIEW analytics.aarrr_retention_cohort AS
WITH first_order AS (
    SELECT 
        customer_unique_id,
        DATE_TRUNC('month', MIN(order_purchase_timestamp)) as cohort_month
    FROM business.vw_order_summary
    WHERE order_status = 'delivered'
    GROUP BY customer_unique_id
),
user_orders AS (
    SELECT 
        fo.customer_unique_id,
        fo.cohort_month,
        DATE_TRUNC('month', os.order_purchase_timestamp) as order_month,
        EXTRACT(MONTH FROM AGE(DATE_TRUNC('month', os.order_purchase_timestamp), fo.cohort_month)) as months_since_first
    FROM first_order fo
    JOIN business.vw_order_summary os ON fo.customer_unique_id = os.customer_unique_id
    WHERE os.order_status = 'delivered'
)
SELECT 
    cohort_month,
    months_since_first,
    COUNT(DISTINCT customer_unique_id) as retained_users,
    ROUND(COUNT(DISTINCT customer_unique_id) * 100.0 / 
          FIRST_VALUE(COUNT(DISTINCT customer_unique_id)) OVER (
              PARTITION BY cohort_month ORDER BY months_since_first
          ), 2) as retention_rate
FROM user_orders
WHERE months_since_first <= 12
GROUP BY cohort_month, months_since_first
ORDER BY cohort_month, months_since_first;

COMMENT ON VIEW analytics.aarrr_retention_cohort IS 'AARRR-留存：用户留存率分析（按月cohort）';

-- 3.2 复购率分析
DROP VIEW IF EXISTS analytics.aarrr_retention_repurchase CASCADE;
CREATE VIEW analytics.aarrr_retention_repurchase AS
WITH user_order_count AS (
    SELECT 
        customer_unique_id,
        COUNT(DISTINCT order_id) as order_count,
        MIN(order_purchase_timestamp) as first_order_date,
        MAX(order_purchase_timestamp) as last_order_date,
        EXTRACT(DAY FROM (MAX(order_purchase_timestamp) - MIN(order_purchase_timestamp))) as customer_lifetime_days
    FROM business.vw_order_summary
    WHERE order_status = 'delivered'
    GROUP BY customer_unique_id
)
SELECT 
    CASE 
        WHEN order_count = 1 THEN '1次（新客）'
        WHEN order_count = 2 THEN '2次'
        WHEN order_count BETWEEN 3 AND 5 THEN '3-5次'
        WHEN order_count BETWEEN 6 AND 10 THEN '6-10次'
        ELSE '10次以上'
    END as order_frequency,
    COUNT(*) as user_count,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER(), 2) as percentage,
    ROUND(AVG(customer_lifetime_days), 0) as avg_lifetime_days
FROM user_order_count
GROUP BY 
    CASE 
        WHEN order_count = 1 THEN '1次（新客）'
        WHEN order_count = 2 THEN '2次'
        WHEN order_count BETWEEN 3 AND 5 THEN '3-5次'
        WHEN order_count BETWEEN 6 AND 10 THEN '6-10次'
        ELSE '10次以上'
    END
ORDER BY 
    CASE order_frequency
        WHEN '1次（新客）' THEN 1
        WHEN '2次' THEN 2
        WHEN '3-5次' THEN 3
        WHEN '6-10次' THEN 4
        ELSE 5
    END;

COMMENT ON VIEW analytics.aarrr_retention_repurchase IS 'AARRR-留存：复购率分析';

-- 3.3 用户生命周期分析
DROP VIEW IF EXISTS analytics.aarrr_retention_lifecycle CASCADE;
CREATE VIEW analytics.aarrr_retention_lifecycle AS
WITH user_metrics AS (
    SELECT 
        customer_unique_id,
        COUNT(DISTINCT order_id) as order_count,
        MIN(order_purchase_timestamp) as first_order_date,
        MAX(order_purchase_timestamp) as last_order_date,
        EXTRACT(DAY FROM (MAX(order_purchase_timestamp) - MIN(order_purchase_timestamp))) as lifetime_days,
        SUM(total_order_value) as total_spent
    FROM business.vw_order_summary
    WHERE order_status = 'delivered'
    GROUP BY customer_unique_id
)
SELECT 
    CASE 
        WHEN lifetime_days = 0 THEN '0天（单次购买）'
        WHEN lifetime_days <= 30 THEN '1-30天'
        WHEN lifetime_days <= 90 THEN '31-90天'
        WHEN lifetime_days <= 180 THEN '91-180天'
        WHEN lifetime_days <= 365 THEN '181-365天'
        ELSE '365天以上'
    END as lifecycle_stage,
    COUNT(*) as user_count,
    ROUND(AVG(order_count), 2) as avg_orders,
    ROUND(AVG(total_spent), 2) as avg_total_spent,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER(), 2) as percentage
FROM user_metrics
GROUP BY 
    CASE 
        WHEN lifetime_days = 0 THEN '0天（单次购买）'
        WHEN lifetime_days <= 30 THEN '1-30天'
        WHEN lifetime_days <= 90 THEN '31-90天'
        WHEN lifetime_days <= 180 THEN '91-180天'
        WHEN lifetime_days <= 365 THEN '181-365天'
        ELSE '365天以上'
    END
ORDER BY 
    CASE lifecycle_stage
        WHEN '0天（单次购买）' THEN 1
        WHEN '1-30天' THEN 2
        WHEN '31-90天' THEN 3
        WHEN '91-180天' THEN 4
        WHEN '181-365天' THEN 5
        ELSE 6
    END;

COMMENT ON VIEW analytics.aarrr_retention_lifecycle IS 'AARRR-留存：用户生命周期分析';

-- =====================================================
-- A4: Revenue（收入分析）
-- =====================================================

-- 4.1 每月GMV趋势
DROP VIEW IF EXISTS analytics.aarrr_revenue_monthly_gmv CASCADE;
CREATE VIEW analytics.aarrr_revenue_monthly_gmv AS
SELECT 
    DATE_TRUNC('month', order_purchase_timestamp) as month,
    COUNT(DISTINCT order_id) as order_count,
    COUNT(DISTINCT customer_unique_id) as customer_count,
    ROUND(SUM(total_order_value), 2) as gmv,
    ROUND(AVG(total_order_value), 2) as avg_order_value,
    ROUND(SUM(total_order_value) / COUNT(DISTINCT customer_unique_id), 2) as arpu
FROM business.vw_order_summary
WHERE order_status = 'delivered'
GROUP BY DATE_TRUNC('month', order_purchase_timestamp)
ORDER BY month;

COMMENT ON VIEW analytics.aarrr_revenue_monthly_gmv IS 'AARRR-收入：每月GMV趋势';

-- 4.2 客单价分布
DROP VIEW IF EXISTS analytics.aarrr_revenue_aov_distribution CASCADE;
CREATE VIEW analytics.aarrr_revenue_aov_distribution AS
SELECT 
    CASE 
        WHEN total_order_value < 50 THEN '0-50'
        WHEN total_order_value < 100 THEN '50-100'
        WHEN total_order_value < 200 THEN '100-200'
        WHEN total_order_value < 500 THEN '200-500'
        WHEN total_order_value < 1000 THEN '500-1000'
        ELSE '1000+'
    END as aov_range,
    COUNT(*) as order_count,
    ROUND(SUM(total_order_value), 2) as total_revenue,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER(), 2) as order_percentage,
    ROUND(SUM(total_order_value) * 100.0 / SUM(SUM(total_order_value)) OVER(), 2) as revenue_percentage
FROM business.vw_order_summary
WHERE order_status = 'delivered'
GROUP BY 
    CASE 
        WHEN total_order_value < 50 THEN '0-50'
        WHEN total_order_value < 100 THEN '50-100'
        WHEN total_order_value < 200 THEN '100-200'
        WHEN total_order_value < 500 THEN '200-500'
        WHEN total_order_value < 1000 THEN '500-1000'
        ELSE '1000+'
    END
ORDER BY 
    CASE aov_range
        WHEN '0-50' THEN 1
        WHEN '50-100' THEN 2
        WHEN '100-200' THEN 3
        WHEN '200-500' THEN 4
        WHEN '500-1000' THEN 5
        ELSE 6
    END;

COMMENT ON VIEW analytics.aarrr_revenue_aov_distribution IS 'AARRR-收入：客单价分布';

-- 4.3 用户LTV分析
DROP VIEW IF EXISTS analytics.aarrr_revenue_ltv CASCADE;
CREATE VIEW analytics.aarrr_revenue_ltv AS
WITH user_ltv AS (
    SELECT 
        customer_unique_id,
        COUNT(DISTINCT order_id) as total_orders,
        SUM(total_order_value) as ltv,
        MIN(order_purchase_timestamp) as first_order_date,
        MAX(order_purchase_timestamp) as last_order_date,
        EXTRACT(DAY FROM (MAX(order_purchase_timestamp) - MIN(order_purchase_timestamp))) + 1 as lifetime_days
    FROM business.vw_order_summary
    WHERE order_status = 'delivered'
    GROUP BY customer_unique_id
)
SELECT 
    CASE 
        WHEN ltv < 100 THEN '0-100'
        WHEN ltv < 200 THEN '100-200'
        WHEN ltv < 500 THEN '200-500'
        WHEN ltv < 1000 THEN '500-1000'
        WHEN ltv < 2000 THEN '1000-2000'
        ELSE '2000+'
    END as ltv_range,
    COUNT(*) as user_count,
    ROUND(AVG(ltv), 2) as avg_ltv,
    ROUND(AVG(total_orders), 2) as avg_orders,
    ROUND(AVG(lifetime_days), 0) as avg_lifetime_days,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER(), 2) as percentage
FROM user_ltv
GROUP BY 
    CASE 
        WHEN ltv < 100 THEN '0-100'
        WHEN ltv < 200 THEN '100-200'
        WHEN ltv < 500 THEN '200-500'
        WHEN ltv < 1000 THEN '500-1000'
        WHEN ltv < 2000 THEN '1000-2000'
        ELSE '2000+'
    END
ORDER BY 
    CASE ltv_range
        WHEN '0-100' THEN 1
        WHEN '100-200' THEN 2
        WHEN '200-500' THEN 3
        WHEN '500-1000' THEN 4
        WHEN '1000-2000' THEN 5
        ELSE 6
    END;

COMMENT ON VIEW analytics.aarrr_revenue_ltv IS 'AARRR-收入：用户LTV分析';

-- =====================================================
-- A5: Referral（推荐分析 - 使用评价作为替代指标）
-- =====================================================

-- 5.1 用户满意度分析（评分分布）
DROP VIEW IF EXISTS analytics.aarrr_referral_satisfaction CASCADE;
CREATE VIEW analytics.aarrr_referral_satisfaction AS
SELECT 
    DATE_TRUNC('month', os.order_purchase_timestamp) as month,
    r.review_score,
    COUNT(*) as review_count,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (PARTITION BY DATE_TRUNC('month', os.order_purchase_timestamp)), 2) as percentage
FROM business.order_reviews r
JOIN business.orders os ON r.order_id = os.order_id
WHERE os.order_status = 'delivered'
GROUP BY DATE_TRUNC('month', os.order_purchase_timestamp), r.review_score
ORDER BY month, r.review_score DESC;

COMMENT ON VIEW analytics.aarrr_referral_satisfaction IS 'AARRR-推荐：用户满意度分析';

-- 5.2 NPS分析（Net Promoter Score）
DROP VIEW IF EXISTS analytics.aarrr_referral_nps CASCADE;
CREATE VIEW analytics.aarrr_referral_nps AS
WITH nps_classification AS (
    SELECT 
        DATE_TRUNC('month', os.order_purchase_timestamp) as month,
        CASE 
            WHEN r.review_score >= 5 THEN 'Promoter'
            WHEN r.review_score >= 3 THEN 'Passive'
            ELSE 'Detractor'
        END as nps_category,
        COUNT(*) as count
    FROM business.order_reviews r
    JOIN business.orders os ON r.order_id = os.order_id
    WHERE os.order_status = 'delivered'
    GROUP BY DATE_TRUNC('month', os.order_purchase_timestamp),
        CASE 
            WHEN r.review_score >= 5 THEN 'Promoter'
            WHEN r.review_score >= 3 THEN 'Passive'
            ELSE 'Detractor'
        END
)
SELECT 
    month,
    SUM(CASE WHEN nps_category = 'Promoter' THEN count ELSE 0 END) as promoters,
    SUM(CASE WHEN nps_category = 'Passive' THEN count ELSE 0 END) as passives,
    SUM(CASE WHEN nps_category = 'Detractor' THEN count ELSE 0 END) as detractors,
    ROUND(
        (SUM(CASE WHEN nps_category = 'Promoter' THEN count ELSE 0 END) * 100.0 / SUM(count)) -
        (SUM(CASE WHEN nps_category = 'Detractor' THEN count ELSE 0 END) * 100.0 / SUM(count)),
        2
    ) as nps_score
FROM nps_classification
GROUP BY month
ORDER BY month;

COMMENT ON VIEW analytics.aarrr_referral_nps IS 'AARRR-推荐：NPS分析';

-- =====================================================
-- 综合漏斗视图
-- =====================================================

-- 整体AARRR漏斗指标
DROP VIEW IF EXISTS analytics.aarrr_funnel_overview CASCADE;
CREATE VIEW analytics.aarrr_funnel_overview AS
WITH metrics AS (
    SELECT 
        -- Acquisition: 总用户数
        (SELECT COUNT(DISTINCT customer_unique_id) FROM business.vw_order_summary WHERE order_status = 'delivered') as total_users,
        
        -- Activation: 完成首单的用户数（这里等同于total_users，因为我们只统计已完成订单）
        (SELECT COUNT(DISTINCT customer_unique_id) FROM business.vw_order_summary WHERE order_status = 'delivered') as activated_users,
        
        -- Retention: 有复购的用户数
        (SELECT COUNT(DISTINCT customer_unique_id) 
         FROM business.vw_order_summary 
         WHERE order_status = 'delivered'
         GROUP BY customer_unique_id
         HAVING COUNT(DISTINCT order_id) > 1) as retained_users,
        
        -- Revenue: 总GMV
        (SELECT SUM(total_order_value) FROM business.vw_order_summary WHERE order_status = 'delivered') as total_revenue,
        
        -- Referral: 高评分用户数（4-5分）
        (SELECT COUNT(DISTINCT r.order_id)
         FROM business.order_reviews r
         JOIN business.orders o ON r.order_id = o.order_id
         WHERE o.order_status = 'delivered' AND r.review_score >= 4) as satisfied_orders
)
SELECT 
    'Acquisition' as stage,
    total_users as user_count,
    100.0 as conversion_rate,
    1 as stage_order
FROM metrics

UNION ALL

SELECT 
    'Activation' as stage,
    activated_users as user_count,
    ROUND(activated_users * 100.0 / total_users, 2) as conversion_rate,
    2 as stage_order
FROM metrics

UNION ALL

SELECT 
    'Retention' as stage,
    retained_users as user_count,
    ROUND(retained_users * 100.0 / total_users, 2) as conversion_rate,
    3 as stage_order
FROM metrics

UNION ALL

SELECT 
    'Revenue' as stage,
    total_revenue::BIGINT as user_count,
    ROUND(total_revenue / total_users, 2) as conversion_rate,
    4 as stage_order
FROM metrics

UNION ALL

SELECT 
    'Referral' as stage,
    satisfied_orders as user_count,
    ROUND(satisfied_orders * 100.0 / (SELECT COUNT(*) FROM business.order_reviews), 2) as conversion_rate,
    5 as stage_order
FROM metrics

ORDER BY stage_order;

COMMENT ON VIEW analytics.aarrr_funnel_overview IS 'AARRR漏斗整体概览';
