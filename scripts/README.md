# 脚本目录

本目录包含项目的辅助脚本。

## 📁 脚本列表

### download_data.py - 数据下载脚本

自动从Kaggle下载巴西Olist电商数据集。

**功能**:
- 自动下载数据集
- 复制到项目data/raw/目录
- 验证文件完整性

**使用方法**:

```bash
# 1. 安装依赖
pip install kagglehub

# 2. 配置Kaggle API凭证
# 访问 https://www.kaggle.com/settings
# 点击 "Create New API Token"
# 下载 kaggle.json 到:
#   - Linux/Mac: ~/.kaggle/
#   - Windows: C:\Users\<username>\.kaggle\

# 3. 运行下载脚本
python scripts/download_data.py
```

**前置要求**:
1. 已安装 kagglehub: `pip install kagglehub`、`pip install kaggle`
2. 已配置Kaggle API凭证（kaggle.json）
3. 有Kaggle账号并已登录

**输出**:
- 下载9个CSV文件到 data/raw/ 目录
- 验证文件完整性
- 显示文件大小

---

## 🔧 Kaggle API配置指南

### Step 1: 获取API Token

1. 登录 Kaggle: https://www.kaggle.com
2. 点击右上角头像 → Settings
3. 滚动到 "API" 部分
4. 点击 "Create New API Token"
5. 下载 `kaggle.json` 文件

### Step 2: 放置凭证文件

**Linux/Mac**:
```bash
mkdir -p ~/.kaggle
mv ~/Downloads/kaggle.json ~/.kaggle/
chmod 600 ~/.kaggle/kaggle.json
```

**Windows**:
```cmd
mkdir %USERPROFILE%\.kaggle
move %USERPROFILE%\Downloads\kaggle.json %USERPROFILE%\.kaggle\
```

### Step 3: 验证配置

```bash
# 测试API连接
kaggle datasets list

# 如果看到数据集列表，说明配置成功
```

---

## 📊 数据集信息

**数据集名称**: Brazilian E-Commerce Public Dataset by Olist  
**Kaggle链接**: https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce  
**数据大小**: ~100MB  
**文件数量**: 9个CSV文件

**包含文件**:
1. olist_customers_dataset.csv (99,441行)
2. olist_orders_dataset.csv (99,441行)
3. olist_order_items_dataset.csv (112,650行)
4. olist_order_payments_dataset.csv (103,886行)
5. olist_order_reviews_dataset.csv (99,224行)
6. olist_products_dataset.csv (32,951行)
7. olist_sellers_dataset.csv (3,095行)
8. olist_geolocation_dataset.csv (1,000,163行)
9. product_category_name_translation.csv (71行)

---

## 🐛 常见问题

### Q1: 提示 "kagglehub not found"
**解决**: 
```bash
pip install kagglehub
```

### Q2: 提示 "Unauthorized"
**解决**: 检查kaggle.json是否正确放置在~/.kaggle/目录

### Q3: 下载速度慢
**解决**: 
- 使用VPN
- 或手动下载后放到data/raw/目录

### Q4: 文件验证失败
**解决**: 
- 检查data/raw/目录权限
- 重新运行下载脚本

---

## 💡 提示

- 首次下载需要5-10分钟（取决于网络速度）
- 脚本会自动检测已存在的文件，避免重复下载
- 如需重新下载，删除data/raw/目录下的CSV文件即可
