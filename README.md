# 巴西Olist电商数据分析项目

[![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)](https://www.python.org/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-13+-336791.svg)](https://www.postgresql.org/)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

## 📊 项目简介

基于巴西Olist电商平台的真实交易数据，实现完整的用户行为分析和客户价值分析，通过数据驱动的方式优化营销策略、提升用户留存和增加收入。

**数据规模**: 93,358名客户 | 96,478个订单 | R$ 16.1M GMV | 2016-2018

**核心分析**:
- **AARRR漏斗分析**: 用户生命周期各阶段的转化和流失
- **RFM模型**: 基于客户价值的11层分层体系
- **K-Means聚类**: 无监督学习识别客户群体特征

## 🎯 核心发现

### AARRR分析
- ❌ 复购率仅3.0% - 最大的业务痛点
- ✅ NPS从42.94提升至54.79 - 客户满意度改善
- 📍 SP州贡献42%新客户 - 地域集中度高
- 🚚 物流时效是关键 - 影响满意度的核心因素

### RFM分析
- 💎 24%客户(Champions+Loyal)贡献43%收入 - 价值分布不均
- ⚠️ 24%客户处于流失风险(At Risk) - 需要紧急召回
- 🆕 16%为潜力客户(Potential Loyalists) - 巨大的转化机会
- 📈 预期ROI 14:1 - 精准营销的价值

## 🚀 快速开始

### 环境要求
- Python 3.8+
- PostgreSQL 13+

### 安装步骤

```bash
# 1. 克隆项目
git clone https://github.com/marcus-ao/BrazilianOlistDataAnalysis.git
cd BrazilianOlistDataAnalysis

# 2. 安装依赖
pip install -r requirements.txt

# 3. 配置数据库
cp config/database.ini.example config/database.ini
# 编辑database.ini填入数据库连接信息

# 4. 下载数据
python scripts/download_data.py

# 5. 初始化数据库
psql -U username -d postgres -f sql/01_create_database.sql
psql -U username -d olist_ecommerce -f sql/02_create_tables.sql

# 6. 导入数据
python src/data_processing/data_loader.py

# 7. 执行分析
psql -U username -d olist_ecommerce -f sql/05_aarrr_analysis.sql
psql -U username -d olist_ecommerce -f sql/06_rfm_analysis.sql

# 8. 查看分析报告
jupyter notebook notebooks/aarrr_analysis.ipynb
jupyter notebook notebooks/rfm_analysis.ipynb
```

详细步骤请参考 [project_documentation.md](docs/project_documentation.md)

## 📁 项目结构

```
BrazilianOlistDataAnalysis/
├── sql/                          # SQL分析脚本 
│   ├── 01_create_database.sql    # 数据库创建
│   ├── 02_create_tables.sql      # 表结构定义
│   ├── 03_import_data.sql        # 数据导入
│   ├── 04_data_cleaning.sql      # 数据清洗
│   ├── 05_aarrr_analysis.sql     # AARRR漏斗分析 
│   └── 06_rfm_analysis.sql       # RFM用户分层 
├── src/                          # Python源代码 
│   ├── analysis/
│   │   ├── aarrr_analysis.py     # AARRR分析模块 
│   │   └── rfm_analysis.py       # RFM分析 + K-Means 
│   ├── database/
│   │   └── connection.py         # 数据库连接 
│   ├── data_processing/
│   │   └── data_loader.py        # 数据加载 
│   └── visualization/
│       └── charts.py             # 可视化模块 
├── notebooks/                    # Jupyter交互式报告 
│   ├── aarrr_analysis.ipynb      # AARRR分析报告
│   └── rfm_analysis.ipynb        # RFM分析报告
├── docs/                         # 技术文档
│   ├── aarrr_analysis_guide.md   # AARRR使用指南
│   ├── rfm_analysis_guide.md     # RFM使用指南
│   ├── database_schema.md        # 数据库设计文档
│   └── project_documentation.md  # 项目综合文档
├── reports/                      # 分析报告和图表
│   ├── aarrr_report.md           # AARRR总结报告
│   ├── rfm_report.md             # RFM总结报告
│   └── figures/                  # 可视化图表 
├── scripts/                      # 辅助脚本
│   ├── download_data.py          # 数据下载脚本
│   └── check_data_status.py      # 数据状态检查
└── data/                         # 数据文件
    ├── raw/                      # 原始数据 
    └── exports/                  # 分析结果导出
        ├── aarrr/                # AARRR导出 
        └── rfm/                  # RFM导出
```

## 📈 分析模块

### 1. AARRR漏斗分析

**分析维度**:
- **Acquisition**: 新用户趋势、地域分布
- **Activation**: 首单转化、金额分布
- **Retention**: Cohort留存率、复购分析
- **Revenue**: GMV趋势、客单价、LTV
- **Referral**: NPS、满意度分析

**使用示例**:
```python
from src.analysis.aarrr_analysis import AARRRAnalysis
from src.visualization.charts import AARRRCharts

aarrr = AARRRAnalysis()
charts = AARRRCharts()

# 获取所有指标
metrics = aarrr.get_all_metrics()

# 生成可视化仪表板
charts.create_dashboard(metrics)
```

### 2. RFM模型用户分层

**分析维度**:
- **Recency**: 最近购买天数
- **Frequency**: 购买频次
- **Monetary**: 消费金额

**客户分层** (11个群组):
Champions | Loyal Customers | Potential Loyalists | New Customers | At Risk | Cant Lose Them | Hibernating | 等

**使用示例**:
```python
from src.analysis.rfm_analysis import RFMAnalysis
from src.visualization.charts import RFMCharts

rfm = RFMAnalysis()
charts = RFMCharts()

# 执行完整分析 (包括K-Means聚类)
results = rfm.perform_full_analysis(n_clusters=5)

# 生成可视化
charts.create_rfm_dashboard(results['rfm_data'])
charts.create_kmeans_dashboard(results)
```

### 3. K-Means聚类分析

**功能**:
- 自动标准化RFM特征
- 肘部法则确定最优K值
- 轮廓系数评估聚类质量
- 聚类画像分析
- 3D可视化

## 💡 业务价值

### 问题识别
1. 复购率仅3%，远低于行业平均
2. 客户价值分布不均，需要差异化运营
3. 20%客户处于流失风险

### 解决方案
1. **Champions客户**: VIP计划，提升终身价值
2. **At Risk客户**: 召回活动，挽回流失 (预期挽回率15-20%)
3. **New Customers**: 激活策略，提升复购 (目标从3%到10%)

### 预期效果 (12个月)
- 复购率: 3.0% → 10% (+233%)
- 月均GMV: R$ 702K → R$ 950K (+35%)
- 客单价: R$ 161.90 → R$ 185 (+14%)
- 客户终身价值: R$ 164.27 → R$ 250 (+52%)
- ROI: 14:1

## 🛠️ 技术栈

### 数据库
- PostgreSQL 13+ (三层架构: business/analytics/staging)
- 22个分析视图

### Python
- Pandas: 数据处理
- Scikit-learn: K-Means聚类
- Plotly: 交互式可视化
- SQLAlchemy: 数据库连接
- Jupyter: 交互式报告

### SQL技能
- 复杂CTE (WITH子句)
- 窗口函数 (NTILE, ROW_NUMBER, LAG, LEAD)
- 多表JOIN (5-6张表关联)
- 时间序列分析
- 百分位数计算

## 📚 文档索引

### 核心文档
- **[project_documentation.md](docs/project_documentation.md)** - 项目综合文档

### 技术文档
- [AARRR分析指南](docs/aarrr_analysis_guide.md) - AARRR模块使用指南
- [RFM分析指南](docs/rfm_analysis_guide.md) - RFM模块使用指南

### 分析报告
- [AARRR分析报告](reports/aarrr_report.md) - AARRR分析总结
- [RFM分析报告](reports/rfm_report.md) - RFM分析总结

## 📝 许可证

本项目仅用于学习和作品集展示目的。

数据来源: [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce)

## 🙏 致谢

- Olist提供的真实电商数据集
- Kaggle社区的数据分析灵感
- 开源社区的优秀工具和库

---

⭐ 如果这个项目对你有帮助，请给个Star！
