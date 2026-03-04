"""
数据下载脚本
自动从Kaggle下载巴西Olist电商数据集
"""

import os
import shutil
import logging
from pathlib import Path

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def download_dataset():
    """
    从Kaggle下载数据集
    
    前置要求:
    1. 安装 kagglehub: pip install kagglehub
    2. 配置Kaggle API凭证:
       - 访问 https://www.kaggle.com/settings
       - 点击 "Create New API Token"
       - 下载 kaggle.json 到 ~/.kaggle/ (Linux/Mac) 或 C:\\Users\\<username>\\.kaggle\\ (Windows)
    """
    try:
        import kagglehub
        logger.info("开始下载数据集...")
        
        # 下载最新版本的数据集
        path = kagglehub.dataset_download("olistbr/brazilian-ecommerce")
        
        logger.info(f"数据集下载完成！路径: {path}")
        return path
        
    except ImportError:
        logger.error("未安装 kagglehub，请运行: pip install kagglehub")
        return None
    except Exception as e:
        logger.error(f"下载失败: {e}")
        logger.info("\n请确保已配置Kaggle API凭证:")
        logger.info("1. 访问 https://www.kaggle.com/settings")
        logger.info("2. 点击 'Create New API Token'")
        logger.info("3. 将下载的 kaggle.json 放到:")
        logger.info("   - Linux/Mac: ~/.kaggle/")
        logger.info("   - Windows: C:\\Users\\<username>\\.kaggle\\")
        return None


def copy_to_project(source_path):
    """
    将下载的数据复制到项目的 data/raw/ 目录
    
    Args:
        source_path: 数据集下载路径
    """
    if not source_path:
        return False
    
    try:
        # 项目数据目录
        project_data_dir = Path("data/raw")
        project_data_dir.mkdir(parents=True, exist_ok=True)
        
        source_dir = Path(source_path)
        
        # 查找所有CSV文件
        csv_files = list(source_dir.glob("*.csv"))
        
        if not csv_files:
            # 如果当前目录没有CSV，尝试在子目录中查找
            csv_files = list(source_dir.rglob("*.csv"))
        
        if not csv_files:
            logger.error(f"在 {source_path} 中未找到CSV文件")
            return False
        
        logger.info(f"找到 {len(csv_files)} 个CSV文件")
        
        # 复制文件
        copied_count = 0
        for csv_file in csv_files:
            dest_file = project_data_dir / csv_file.name
            logger.info(f"复制: {csv_file.name}")
            shutil.copy2(csv_file, dest_file)
            copied_count += 1
        
        logger.info(f"成功复制 {copied_count} 个文件到 {project_data_dir}")
        return True
        
    except Exception as e:
        logger.error(f"复制文件失败: {e}")
        return False


def verify_files():
    """
    验证所有必需的CSV文件是否存在
    """
    required_files = [
        "olist_customers_dataset.csv",
        "olist_orders_dataset.csv",
        "olist_order_items_dataset.csv",
        "olist_order_payments_dataset.csv",
        "olist_order_reviews_dataset.csv",
        "olist_products_dataset.csv",
        "olist_sellers_dataset.csv",
        "olist_geolocation_dataset.csv",
        "product_category_name_translation.csv"
    ]
    
    data_dir = Path("data/raw")
    missing_files = []
    
    logger.info("\n验证数据文件...")
    for filename in required_files:
        filepath = data_dir / filename
        if filepath.exists():
            size = filepath.stat().st_size / (1024 * 1024)  # MB
            logger.info(f"✓ {filename} ({size:.2f} MB)")
        else:
            logger.warning(f"✗ {filename} - 缺失")
            missing_files.append(filename)
    
    if missing_files:
        logger.warning(f"\n缺失 {len(missing_files)} 个文件")
        return False
    else:
        logger.info("\n✓ 所有文件验证通过！")
        return True


def main():
    """主函数"""
    logger.info("=" * 60)
    logger.info("巴西Olist电商数据集下载工具")
    logger.info("=" * 60)
    
    # 检查是否已有数据
    if verify_files():
        logger.info("\n数据文件已存在，无需重新下载")
        response = input("是否重新下载？(y/N): ").strip().lower()
        if response != 'y':
            logger.info("跳过下载")
            return
    
    # 下载数据集
    logger.info("\n步骤 1/3: 下载数据集")
    download_path = download_dataset()
    
    if not download_path:
        logger.error("下载失败，请检查错误信息")
        return
    
    # 复制到项目目录
    logger.info("\n步骤 2/3: 复制文件到项目目录")
    if not copy_to_project(download_path):
        logger.error("复制失败")
        return
    
    # 验证文件
    logger.info("\n步骤 3/3: 验证文件")
    if verify_files():
        logger.info("\n" + "=" * 60)
        logger.info("✓ 数据下载完成！")
        logger.info("=" * 60)
        logger.info("\n下一步:")
        logger.info("1. 初始化数据库: psql -U postgres -f sql/01_create_database.sql")
        logger.info("2. 创建表结构: psql -U postgres -d olist_ecommerce_analysis -f sql/02_create_tables.sql")
        logger.info("3. 导入数据: python src/data_processing/data_loader.py")
    else:
        logger.error("文件验证失败")


if __name__ == "__main__":
    main()
