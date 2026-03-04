# AARRR漏斗分析 - 技术文档

## 目录

1. [概述](#概述)
2. [AARRR模型介绍](#aarrr模型介绍)
3. [数据库设计](#数据库设计)
4. [分析模块使用](#分析模块使用)
5. [可视化图表](#可视化图表)
6. [业务洞察](#业务洞察)
7. [常见问题](#常见问题)

---

## 概述

AARRR模型（海盗指标）是一种用户生命周期分析框架，通过五个维度评估用户行为：

- **A (Acquisition)**: 获客 - 用户如何发现产品
- **A (Activation)**: 激活 - 用户首次体验
- **R (Retention)**: 留存 - 用户是否回访
- **R (Revenue)**: 收入 - 用户是否付费
- **R (Referral)**: 推荐 - 用户是否推荐

本项目实现了完整的AARRR分析流程，包括：
- PostgreSQL数据库视图（14个分析视图）
- Python分析模块（14个数据提取方法）
- 交互式可视化（13个图表）
- 业务洞察和建议

**数据来源**: 巴西Olist电商平台数据集  
**分析周期**: 2016-09 至 2018-08  
**数据规模**: 93,358名客户，96,478个订单，R$ 16.1M GMV

---

## AARRR模型介绍

### 1. Acquisition（获客）

**定义**: 用户通过各种渠道发现并访问平台

**核心指标**:
- 新增用户数
- 新增用户增长率
- 地域分布
- 时段分布

**业务意义**: 评估营销渠道效果，优化获客策略

### 2. Activation（激活）

**定义**: 用户完成首次购买，体验核心价值

**核心指标**:
- 首单转化率
- 平均首单金额
- 首单品类分布
- 首单支付方式

**业务意义**: 评估新用户体验，优化激活流程

### 3. Retention（留存）

**定义**: 用户持续使用产品，产生复购

**核心指标**:
- 复购率
- Cohort留存率
- 用户生命周期
- 平均复购周期

**业务意义**: 评估用户粘性，制定留存策略

### 4. Revenue（收入）

**定义**: 用户为产品付费，产生收入

**核心指标**:
- GMV（总交易额）
- 客单价（AOV）
- 用户平均价值（ARPU）
- 用户生命周期价值（LTV）

**业务意义**: 评估商业价值，优化收入结构

### 5. Referral（推荐）

**定义**: 用户推荐产品给他人，形成口碑传播

**核心指标**:
- NPS（净推荐值）
- 平均评分
- 好评率/差评率
- 评价率

**业务意义**: 评估用户满意度，优化产品和服务

---

## 数据库设计

### 视图结构

所有AARRR分析视图位于 `analytics` schema 中。

#### Acquisition（获客）视图

**1. aarrr_acquisition_monthly**
```sql
CREATE VIEW analytics.aarrr_acquisition_monthly AS
SELECT 
    DATE_TRUNC('month', first_order_date) as month,
    COUNT(DISTINCT customer_unique_id) as new_users,
    SUM(COUNT(DISTINCT customer_unique_id)) OVER (ORDER BY DATE_TRUNC('month', first_order_date)) as cumulative_users
FROM (
    SELECT 
        c.customer_unique_id,
        MIN(o.order_purchase_timestamp) as first_order_date
    FROM business.customers c
    JOIN business.orders o ON c.customer_id = o.customer_id
    WHERE o.order_status = 'delivered'
    GROUP BY c.customer_unique_id
) first_orders
GROUP BY DATE_TRUNC('month', first_order_date)
ORDER BY month;
```

**字段说明**:
- `month`: 月份
- `new_users`: 当月新增用户数
- `cumulative_users`: 累计用户数

**2. aarrr_acquisition_by_state**
```sql
CREATE VIEW analytics.aarrr_acquisition_by_state AS
SELECT 
    c.customer_state,
    COUNT(DISTINCT c.customer_unique_id) as user_count,
    ROUND(COUNT(DISTINCT c.customer_unique_id) * 100.0 / 
          SUM(COUNT(DISTINCT c.customer_unique_id)) OVER(), 2) as percentage
FROM business.customers c
JOIN business.orders o ON c.customer_id = o.customer_id
WHERE o.order_status = 'delivered'
GROUP BY c.customer_state
ORDER BY user_count DESC
LIMIT 10;
```

**3. aarrr_acquisition_by_hour**
- 按小时统计新用户分布
- 用于分析用户活跃时段

#### Activation（激活）视图

**4. aarrr_activation_first_order**
```sql
CREATE VIEW analytics.aarrr_activation_first_order AS
WITH first_orders AS (
    SELECT 
        c.customer_unique_id,
        MIN(o.order_purchase_timestamp) as first_order_date,
        MIN(o.order_id) as first_order_id
    FROM business.customers c
    JOIN business.orders o ON c.customer_id = o.customer_id
    WHERE o.order_status = 'delivered'
    GROUP BY c.customer_unique_id
)
SELECT 
    DATE_TRUNC('month', fo.first_order_date) as month,
    COUNT(DISTINCT fo.customer_unique_id) as first_order_users,
    ROUND(AVG(os.total_order_value), 2) as avg_first_order_value
FROM first_orders fo
JOIN business.vw_order_summary os ON fo.first_order_id = os.order_id
GROUP BY DATE_TRUNC('month', fo.first_order_date)
ORDER BY month;
```

**5. aarrr_activation_value_distribution**
- 首单金额分布
- 分段统计（<50, 50-100, 100-200, 200-500, >500）

#### Retention（留存）视图

**6. aarrr_retention_cohort**
```sql
CREATE VIEW analytics.aarrr_retention_cohort AS
WITH first_purchase AS (
    SELECT 
        c.customer_unique_id,
        DATE_TRUNC('month', MIN(o.order_purchase_timestamp)) as cohort_month
    FROM business.customers c
    JOIN business.orders o ON c.customer_id = o.customer_id
    WHERE o.order_status = 'delivered'
    GROUP BY c.customer_unique_id
),
user_activities AS (
    SELECT 
        fp.customer_unique_id,
        fp.cohort_month,
        DATE_TRUNC('month', o.order_purchase_timestamp) as activity_month
    FROM first_purchase fp
    JOIN business.customers c ON fp.customer_unique_id = c.customer_unique_id
    JOIN business.orders o ON c.customer_id = o.customer_id
    WHERE o.order_status = 'delivered'
)
SELECT 
    cohort_month,
    EXTRACT(MONTH FROM AGE(activity_month, cohort_month)) as months_since_first,
    COUNT(DISTINCT customer_unique_id) as active_users
FROM user_activities
GROUP BY cohort_month, months_since_first
ORDER BY cohort_month, months_since_first;
```

**7. aarrr_retention_repurchase**
- 复购率分析
- 按购买次数分组统计

**8. aarrr_retention_lifecycle**
- 用户生命周期分析
- 统计用户活跃天数分布

#### Revenue（收入）视图

**9. aarrr_revenue_monthly_gmv**
```sql
CREATE VIEW analytics.aarrr_revenue_monthly_gmv AS
SELECT 
    DATE_TRUNC('month', o.order_purchase_timestamp) as month,
    COUNT(DISTINCT o.order_id) as order_count,
    COUNT(DISTINCT c.customer_unique_id) as active_users,
    ROUND(SUM(os.total_order_value), 2) as gmv,
    ROUND(AVG(os.total_order_value), 2) as aov,
    ROUND(SUM(os.total_order_value) / COUNT(DISTINCT c.customer_unique_id), 2) as arpu
FROM business.orders o
JOIN business.customers c ON o.customer_id = c.customer_id
JOIN business.vw_order_summary os ON o.order_id = os.order_id
WHERE o.order_status = 'delivered'
GROUP BY DATE_TRUNC('month', o.order_purchase_timestamp)
ORDER BY month;
```

**10. aarrr_revenue_aov_distribution**
- 客单价分布
- 分段统计

**11. aarrr_revenue_ltv**
- 用户LTV分析
- 按LTV分段统计

#### Referral（推荐）视图

**12. aarrr_referral_satisfaction**
```sql
CREATE VIEW analytics.aarrr_referral_satisfaction AS
SELECT 
    DATE_TRUNC('month', r.review_creation_date) as month,
    COUNT(*) as review_count,
    ROUND(AVG(r.review_score), 2) as avg_score,
    ROUND(SUM(CASE WHEN r.review_score >= 4 THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2) as positive_rate,
    ROUND(SUM(CASE WHEN r.review_score <= 2 THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2) as negative_rate
FROM business.order_reviews r
GROUP BY DATE_TRUNC('month', r.review_creation_date)
ORDER BY month;
```

**13. aarrr_referral_nps**
- NPS趋势分析
- 推荐者、中立者、贬损者占比

#### 综合视图

**14. aarrr_funnel_overview**
```sql
CREATE VIEW analytics.aarrr_funnel_overview AS
SELECT 
    'Total Users' as stage,
    COUNT(DISTINCT c.customer_unique_id) as user_count,
    100.0 as conversion_rate
FROM business.customers c
JOIN business.orders o ON c.customer_id = o.customer_id
WHERE o.order_status = 'delivered'

UNION ALL

SELECT 
    'Activated (First Order)' as stage,
    COUNT(DISTINCT c.customer_unique_id) as user_count,
    ROUND(COUNT(DISTINCT c.customer_unique_id) * 100.0 / 
          (SELECT COUNT(DISTINCT customer_unique_id) FROM business.customers), 2) as conversion_rate
FROM business.customers c
JOIN business.orders o ON c.customer_id = o.customer_id
WHERE o.order_status = 'delivered'

UNION ALL

SELECT 
    'Retained (Repurchase)' as stage,
    COUNT(DISTINCT customer_unique_id) as user_count,
    ROUND(COUNT(DISTINCT customer_unique_id) * 100.0 / 
          (SELECT COUNT(DISTINCT customer_unique_id) FROM business.customers), 2) as conversion_rate
FROM (
    SELECT c.customer_unique_id
    FROM business.customers c
    JOIN business.orders o ON c.customer_id = o.customer_id
    WHERE o.order_status = 'delivered'
    GROUP BY c.customer_unique_id
    HAVING COUNT(DISTINCT o.order_id) >= 2
) repurchase_users;
```

### 数据库执行

```bash
# 连接数据库
psql -U your_username -d olist_ecommerce

# 执行AARRR分析脚本
\i sql/05_aarrr_analysis.sql

# 验证视图创建
\dv analytics.aarrr*
```

---

## 分析模块使用

### 安装依赖

```bash
pip install pandas numpy plotly psycopg2-binary sqlalchemy
```

### 基本使用

#### 1. 初始化分析模块

```python
from src.analysis.aarrr_analysis import AARRRAnalysis

# 初始化
aarrr = AARRRAnalysis()
```

#### 2. 获取Acquisition数据

```python
# 获取每月新用户趋势
acquisition_monthly = aarrr.get_acquisition_monthly()
print(acquisition_monthly.head())

# 获取地区分布
acquisition_by_state = aarrr.get_acquisition_by_state()
print(acquisition_by_state)

# 获取时段分布
acquisition_by_hour = aarrr.get_acquisition_by_hour()
print(acquisition_by_hour)
