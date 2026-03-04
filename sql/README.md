# SQL脚本说明

本目录包含项目所需的所有SQL脚本。

## 📁 文件说明

### 基础脚本
- `01_create_database.sql` - 创建数据库和Schema
- `02_create_tables.sql` - 创建所有表结构
- `03_import_data.sql` - 数据导入脚本（可选，推荐使用Python）
- `04_data_cleaning.sql` - 数据清洗和质量检查

### 分析脚本
- `05_aarrr_analysis.sql` - AARRR漏斗分析查询
- `06_rfm_analysis.sql` - RFM用户分层查询
- `07_advanced_queries.sql` - 高级SQL查询示例

## 🚀 使用方法

### 方法1: 使用psql命令行
```bash
# 1. 创建数据库
psql -U postgres -f 01_create_database.sql

# 2. 创建表结构
psql -U postgres -d olist_ecommerce_analysis -f 02_create_tables.sql

# 3. 数据清洗
psql -U postgres -d olist_ecommerce_analysis -f 04_data_cleaning.sql

# 4. 运行分析
psql -U postgres -d olist_ecommerce_analysis -f 05_aarrr_analysis.sql
```

### 方法2: 使用pgAdmin
1. 打开pgAdmin
2. 连接到PostgreSQL服务器
3. 右键数据库 → Query Tool
4. 打开SQL文件并执行

### 方法3: 使用Python
```python
from src.database.connection import db

# 执行SQL文件
db.execute_sql_file('sql/04_data_cleaning.sql')
```

## 💡 SQL能力展示

本项目SQL脚本展示了以下技能：

### ✅ 基础能力
- DDL: CREATE, DROP, ALTER
- DML: INSERT, UPDATE, DELETE
- DQL: SELECT, JOIN, WHERE, GROUP BY

### ✅ 高级能力
- 多表JOIN（5表以上）
- 窗口函数（ROW_NUMBER, RANK, LAG, LEAD, NTILE）
- CTE（公共表表达式）
- 子查询（WHERE, FROM, SELECT）
- 聚合函数（GROUP BY, HAVING, ROLLUP）
- 日期时间函数（DATE_TRUNC, EXTRACT, AGE）
- 字符串函数（CONCAT, STRING_AGG）
- 条件逻辑（CASE WHEN, COALESCE）

### ✅ 性能优化
- 索引设计
- EXPLAIN ANALYZE
- 物化视图

## 📊 核心查询示例

### 1. RFM用户分层（展示CTE + 窗口函数）
见 `06_rfm_analysis.sql`

### 2. 队列留存分析（展示复杂时间序列）
见 `05_aarrr_analysis.sql`

### 3. 品类交叉销售（展示自连接）
见 `07_advanced_queries.sql`

## 📝 注意事项

- 所有脚本使用UTF-8编码
- 时间戳使用TIMESTAMP类型
- 金额使用DECIMAL(10,2)类型
- 索引命名规范: idx_表名_字段名
- 注释清晰，便于理解
