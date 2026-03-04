# RFM模型用户分层分析技术文档

## 目录

1. [概述](#概述)
2. [RFM模型介绍](#rfm模型介绍)
3. [数据库设计](#数据库设计)
4. [分析模块使用](#分析模块使用)
5. [K-Means聚类](#k-means聚类)
6. [可视化图表](#可视化图表)
7. [营销策略应用](#营销策略应用)
8. [常见问题](#常见问题)

---

## 概述

RFM模型是一种经典的客户价值分析方法，通过三个维度评估客户价值：
- **R (Recency)**: 最近一次购买距今天数
- **F (Frequency)**: 购买频次
- **M (Monetary)**: 购买金额

本项目实现了完整的RFM分析流程，包括：
- PostgreSQL数据库视图
- Python分析模块
- K-Means聚类算法
- 交互式可视化
- 营销策略建议

---

## RFM模型介绍

### 核心概念

#### Recency (最近性)
- **定义**: 客户最后一次购买距今的天数
- **计算**: `分析日期 - 最后购买日期`
- **评分**: 天数越小，评分越高（5分最好）
- **业务意义**: 最近购买的客户更可能再次购买

#### Frequency (频率)
- **定义**: 客户在分析期间的购买次数
- **计算**: `COUNT(DISTINCT order_id)`
- **评分**: 次数越多，评分越高（5分最好）
- **业务意义**: 高频客户忠诚度更高

#### Monetary (金额)
- **定义**: 客户在分析期间的总消费金额
- **计算**: `SUM(order_value)`
- **评分**: 金额越大，评分越高（5分最好）
- **业务意义**: 高消费客户贡献更多收入

### 评分方法

本项目使用**五分位数法**进行评分：

```sql
-- R评分：使用NTILE函数分成5组，越小越好所以反转
6 - NTILE(5) OVER (ORDER BY recency_days) as r_score

-- F评分：越大越好
NTILE(5) OVER (ORDER BY frequency) as f_score

-- M评分：越大越好
NTILE(5) OVER (ORDER BY monetary) as m_score
```

评分含义：
- **5分**: Top 20% (最优)
- **4分**: 20%-40% (优秀)
- **3分**: 40%-60% (良好)
- **2分**: 60%-80% (一般)
- **1分**: Bottom 20% (较差)

### 客户分层

基于RFM评分组合，将客户分为9个主要群组（实际分析结果）：

| 分层 | RFM特征 | 描述 | 占比 |
|------|---------|------|------|
| At Risk | R≤2, F≥2 | 风险客户，曾经是好客户但很久没购买 | 23.6% |
| Champions | R≥4, F≥4, M≥4 | 最佳客户，最近购买、高频、高消费 | 15.7% |
| Hibernating | R≤2, F≤2 | 休眠客户，很久没购买且频次低 | 16.4% |
| Potential Loyalists | R≥4, F=2-3 | 潜力客户，最近购买，频次中等 | 15.7% |
| Loyal Customers | R≥3, F≥4 | 忠诚客户，购买频繁 | 8.7% |
| Cant Lose Them | R≤2, F≥4, M≥4 | 不能失去的客户，高价值但很久没购买 | 8.1% |
| About to Sleep | R=2, F≤3 | 即将流失，R分数下降 | 5.9% |
| Promising | R≥3, M≥3 | 有潜力客户，最近购买且消费不错 | 3.4% |
| Need Attention | R=3, F=2-3 | 需要关注，各指标中等 | 2.4% |

---

## 数据库设计

### 视图结构

#### 1. rfm_user_metrics
**用途**: 计算每个客户的RFM原始指标

```sql
CREATE VIEW analytics.rfm_user_metrics AS
WITH analysis_date AS (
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
SELECT * FROM user_rfm;
```

**字段说明**:
- `customer_unique_id`: 客户唯一标识
- `customer_state`: 客户所在州
- `customer_city`: 客户所在城市
- `recency_days`: 距离最后购买天数
- `frequency`: 购买次数
- `monetary`: 总消费金额

#### 2. rfm_scores
**用途**: 将RFM指标转换为1-5分评分

```sql
CREATE VIEW analytics.rfm_scores AS
WITH rfm_percentiles AS (
    SELECT 
        customer_unique_id,
        recency_days,
        frequency,
        monetary,
        -- 使用NTILE函数分成5组
        NTILE(5) OVER (ORDER BY recency_days DESC) as r_score,
        NTILE(5) OVER (ORDER BY frequency ASC) as f_score,
        NTILE(5) OVER (ORDER BY monetary ASC) as m_score
    FROM analytics.rfm_user_metrics
)
SELECT 
    *,
    (r_score + f_score + m_score) as rfm_total_score,
    CONCAT(r_score, f_score, m_score) as rfm_segment
FROM rfm_percentiles;
```

**字段说明**:
- `r_score`: Recency评分 (1-5)
- `f_score`: Frequency评分 (1-5)
- `m_score`: Monetary评分 (1-5)
- `rfm_total_score`: RFM总分 (3-15)
- `rfm_segment`: RFM组合标识 (如"555")

#### 3. rfm_segments
**用途**: 基于RFM评分进行客户分层

```sql
CREATE VIEW analytics.rfm_segments AS
SELECT 
    *,
    CASE
        WHEN r_score >= 4 AND f_score >= 4 AND m_score >= 4 THEN 'Champions'
        WHEN r_score >= 3 AND f_score >= 4 THEN 'Loyal Customers'
        WHEN r_score >= 4 AND f_score >= 2 AND f_score <= 3 THEN 'Potential Loyalists'
        WHEN r_score >= 4 AND f_score = 1 THEN 'New Customers'
        WHEN r_score = 3 AND f_score >= 2 AND f_score <= 3 THEN 'Needs Attention'
        WHEN r_score <= 2 AND f_score >= 3 THEN 'At Risk'
        WHEN r_score <= 2 AND f_score >= 4 AND m_score >= 4 THEN 'Cant Lose Them'
        WHEN r_score <= 2 AND f_score <= 2 THEN 'Hibernating'
        WHEN r_score >= 3 AND m_score >= 3 THEN 'Promising'
        WHEN r_score = 2 AND f_score <= 3 THEN 'About to Sleep'
        ELSE 'Others'
    END as segment_label
FROM analytics.rfm_scores;
```

#### 4. rfm_segment_summary
**用途**: 各客户分层的统计摘要

```sql
CREATE VIEW analytics.rfm_segment_summary AS
SELECT 
    segment_label,
    COUNT(*) as user_count,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER(), 2) as user_percentage,
    ROUND(AVG(recency_days), 1) as avg_recency,
    ROUND(AVG(frequency), 2) as avg_frequency,
    ROUND(AVG(monetary), 2) as avg_monetary,
    ROUND(SUM(monetary), 2) as total_revenue,
    ROUND(SUM(monetary) * 100.0 / SUM(SUM(monetary)) OVER(), 2) as revenue_percentage
FROM analytics.rfm_segments
GROUP BY segment_label
ORDER BY total_revenue DESC;
```

### 数据库执行

```bash
# 连接数据库
psql -U your_username -d olist_ecommerce

# 执行RFM分析脚本
\i sql/06_rfm_analysis.sql

# 验证视图创建
\dv analytics.rfm*
```

---

## 分析模块使用

### 安装依赖

```bash
pip install pandas numpy scikit-learn plotly psycopg2-binary sqlalchemy
```

### 基本使用

#### 1. 初始化分析模块

```python
from src.analysis.rfm_analysis import RFMAnalysis

# 初始化
rfm = RFMAnalysis()
```

#### 2. 获取RFM数据

```python
# 获取RFM原始指标
rfm_metrics = rfm.get_rfm_metrics()
print(rfm_metrics.head())

# 获取RFM评分
rfm_scores = rfm.get_rfm_scores()
print(rfm_scores.head())

# 获取客户分层
rfm_segments = rfm.get_rfm_segments()
print(rfm_segments.head())

# 获取分层摘要
segment_summary = rfm.get_segment_summary()
print(segment_summary)
```

#### 3. 获取所有数据

```python
# 一次性获取所有RFM分析数据
all_data = rfm.get_all_data()

# 包含以下数据集：
# - rfm_metrics: RFM原始指标
# - rfm_scores: RFM评分
# - rfm_segments: 客户分层
# - segment_summary: 分层摘要
# - score_distribution: 评分分布
# - segment_by_state: 按地区分层
# - marketing_strategy: 营销策略
```

#### 4. 生成摘要报告

```python
# 生成JSON格式的摘要报告
summary = rfm.generate_summary_report()

print(f"总客户数: {summary['overview']['total_users']}")
print(f"平均Recency: {summary['overview']['avg_recency']:.1f} 天")
print(f"平均Frequency: {summary['overview']['avg_frequency']:.2f} 次")
print(f"平均Monetary: R$ {summary['overview']['avg_monetary']:.2f}")
```

#### 5. 导出数据

```python
# 导出所有RFM数据到CSV
rfm.export_to_csv(output_dir='data/exports/rfm')

# 导出的文件包括：
# - rfm_metrics.csv
# - rfm_scores.csv
# - rfm_segments.csv
# - segment_summary.csv
# - score_distribution.csv
# - segment_by_state.csv
# - marketing_strategy.csv
```

---

## K-Means聚类

### 聚类流程

#### 1. 准备数据

```python
# 准备聚类数据（自动标准化）
rfm_scaled, rfm_df = rfm.prepare_clustering_data()

print(f"数据形状: {rfm_scaled.shape}")
# 输出: 数据形状: (93358, 3)
```

#### 2. 确定最优K值

```python
# 使用肘部法则和轮廓系数确定最优K值
optimal_k_results = rfm.find_optimal_k(rfm_scaled, k_range=range(2, 11))

# 查看各K值的评估指标
import pandas as pd
results_df = pd.DataFrame(optimal_k_results)
print(results_df)
```

评估指标说明：
- **Inertia**: 簇内平方和，越小越好（肘部法则）
- **Silhouette Score**: 轮廓系数，范围[-1, 1]，越大越好
- **Davies-Bouldin Index**: DB指数，越小越好

#### 3. 执行聚类

```python
# 执行K-Means聚类（使用5个聚类）
n_clusters = 5
rfm_with_clusters = rfm.perform_kmeans_clustering(
    rfm_scaled, 
    rfm_df, 
    n_clusters=n_clusters
)

# 查看聚类结果
print(rfm_with_clusters[['customer_unique_id', 'recency_days', 
                         'frequency', 'monetary', 'kmeans_cluster']].head())
```

#### 4. 分析聚类

```python
# 生成聚类画像
cluster_analysis = rfm.analyze_clusters(rfm_with_clusters)

print(cluster_analysis)
# 输出各聚类的统计信息：
# - user_count: 客户数量
# - recency_days_mean: 平均Recency
# - frequency_mean: 平均Frequency
# - monetary_mean: 平均Monetary
# - user_percentage: 客户占比
# - revenue_percentage: 收入占比
```

#### 5. 完整分析流程

```python
# 一键执行完整RFM+K-Means分析
results = rfm.perform_full_analysis(n_clusters=5)

# 返回结果包括：
# - rfm_data: 所有RFM基础数据
# - optimal_k_results: 最优K值分析
