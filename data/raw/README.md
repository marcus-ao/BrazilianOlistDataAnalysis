# 原始数据目录

## 📥 数据下载

请从Kaggle下载巴西Olist电商数据集：
https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce

## 📁 所需文件

将以下CSV文件放置在本目录：

1. `olist_customers_dataset.csv` - 客户数据（99,441行）
2. `olist_orders_dataset.csv` - 订单数据（99,441行）
3. `olist_order_items_dataset.csv` - 订单明细（112,650行）
4. `olist_order_payments_dataset.csv` - 支付数据（103,886行）
5. `olist_order_reviews_dataset.csv` - 评价数据（99,224行）
6. `olist_products_dataset.csv` - 商品数据（32,951行）
7. `olist_sellers_dataset.csv` - 卖家数据（3,095行）
8. `olist_geolocation_dataset.csv` - 地理位置数据（1,000,163行）
9. `product_category_name_translation.csv` - 品类翻译（71行）

## 🔒 数据安全

- 本目录已添加到 `.gitignore`
- CSV文件不会被提交到Git仓库
- 请勿上传包含真实用户数据的文件

## ✅ 验证数据

下载完成后，运行以下命令验证：

```bash
# Windows
dir /b *.csv

# Linux/Mac
ls -lh *.csv
```

应该看到9个CSV文件。

## 📊 数据概览

| 文件名 | 行数 | 大小 | 说明 |
|-------|------|------|------|
| customers | 99,441 | ~5MB | 客户信息 |
| orders | 99,441 | ~5MB | 订单信息 |
| order_items | 112,650 | ~7MB | 订单明细 |
| payments | 103,886 | ~3MB | 支付信息 |
| reviews | 99,224 | ~30MB | 评价信息 |
| products | 32,951 | ~2MB | 商品信息 |
| sellers | 3,095 | ~100KB | 卖家信息 |
| geolocation | 1,000,163 | ~50MB | 地理位置 |
| translation | 71 | ~2KB | 品类翻译 |

总大小约：~100MB

