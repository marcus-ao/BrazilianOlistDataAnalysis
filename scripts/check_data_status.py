"""
检查数据库中所有表的行数
"""

import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent))

from src.database.connection import db
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def main():
    """检查所有表的行数"""
    tables = [
        'customers',
        'orders', 
        'order_items',
        'order_payments',
        'order_reviews',
        'products',
        'sellers',
        'geolocation',
        'product_category_translation'
    ]
    
    logger.info("=" * 60)
    logger.info("Database Table Row Counts")
    logger.info("=" * 60)
    
    for table in tables:
        try:
            result = db.execute_query(f"SELECT COUNT(*) as count FROM business.{table};")
            count = result['count'][0]
            status = "OK" if count > 0 else "EMPTY"
            logger.info(f"{status:6s} {table:30s}: {count:>10,} rows")
        except Exception as e:
            logger.error(f"ERROR  {table:30s}: {e}")
    
    logger.info("=" * 60)


if __name__ == "__main__":
    main()
