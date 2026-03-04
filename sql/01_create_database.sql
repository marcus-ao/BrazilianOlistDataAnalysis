-- =====================================================
-- 巴西Olist电商数据分析项目
-- 01_create_database.sql - 创建数据库
-- =====================================================

-- 创建数据库
DROP DATABASE IF EXISTS olist_ecommerce_analysis;
CREATE DATABASE olist_ecommerce_analysis
    WITH 
    ENCODING = 'UTF8'
    LC_COLLATE = 'en_US.UTF-8'
    LC_CTYPE = 'en_US.UTF-8'
    TEMPLATE = template0;

-- 连接到新创建的数据库
\c olist_ecommerce_analysis

-- 创建Schema
CREATE SCHEMA IF NOT EXISTS business;      -- 业务数据
CREATE SCHEMA IF NOT EXISTS analytics;     -- 分析结果
CREATE SCHEMA IF NOT EXISTS staging;       -- 临时数据

-- 设置默认Schema
SET search_path TO business, analytics, staging, public;

-- 创建注释
COMMENT ON SCHEMA business IS '业务数据Schema，存储原始业务表';
COMMENT ON SCHEMA analytics IS '分析结果Schema，存储分析指标和结果表';
COMMENT ON SCHEMA staging IS '临时数据Schema，用于数据导入和清洗';

-- 显示创建结果
SELECT 
    schema_name,
    schema_owner
FROM information_schema.schemata
WHERE schema_name IN ('business', 'analytics', 'staging');

\echo '数据库创建完成！'
