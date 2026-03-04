"""
数据加载模块
负责将CSV数据导入PostgreSQL数据库
"""

import pandas as pd
import logging
from pathlib import Path
from typing import Dict, List
import sys
sys.path.append(str(Path(__file__).parent.parent.parent))

from src.database.connection import db

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class DataLoader:
    """数据加载类"""
    
    def __init__(self, data_dir: str = 'data/raw'):
        """
        初始化数据加载器
        
        Args:
            data_dir: 原始数据目录
        """
        self.data_dir = Path(data_dir)
        self.table_mapping = {
            'olist_customers_dataset.csv': 'customers',
            'olist_orders_dataset.csv': 'orders',
            'olist_order_items_dataset.csv': 'order_items',
            'olist_order_payments_dataset.csv': 'order_payments',
            'olist_order_reviews_dataset.csv': 'order_reviews',
            'olist_products_dataset.csv': 'products',
            'olist_sellers_dataset.csv': 'sellers',
            'olist_geolocation_dataset.csv': 'geolocation',
            'product_category_name_translation.csv': 'product_category_translation'
        }
    
    def load_csv(self, filename: str) -> pd.DataFrame:
        """
        加载CSV文件
        
        Args:
            filename: CSV文件名
            
        Returns:
            pd.DataFrame: 数据框
        """
        filepath = self.data_dir / filename
        if not filepath.exists():
            raise FileNotFoundError(f"文件不存在: {filepath}")
        
        logger.info(f"正在加载: {filename}")
        df = pd.read_csv(filepath)
        logger.info(f"加载完成: {len(df)} 行, {len(df.columns)} 列")
        return df
    
    def clean_dataframe(self, df: pd.DataFrame, table_name: str) -> pd.DataFrame:
        """
        清洗数据框
        
        Args:
            df: 原始数据框
            table_name: 表名
            
        Returns:
            pd.DataFrame: 清洗后的数据框
        """
        logger.info(f"正在清洗表: {table_name}")
        
        # 统一列名（转小写，替换空格）
        df.columns = df.columns.str.lower().str.replace(' ', '_')
        
        # 根据不同表进行特定清洗
        if table_name == 'customers':
            # 删除customer_id为空的行
            df = df.dropna(subset=['customer_id'])
        
        elif table_name == 'orders':
            # 转换时间列
            time_cols = [
                'order_purchase_timestamp',
                'order_approved_at',
                'order_delivered_carrier_date',
                'order_delivered_customer_date',
                'order_estimated_delivery_date'
            ]
            for col in time_cols:
                if col in df.columns:
                    df[col] = pd.to_datetime(df[col], errors='coerce')
        
        elif table_name == 'order_items':
            # 重命名列以匹配数据库
            if 'order_item_id' in df.columns:
                df = df.rename(columns={'order_item_id': 'order_item_seq'})
            # 转换时间列
            if 'shipping_limit_date' in df.columns:
                df['shipping_limit_date'] = pd.to_datetime(df['shipping_limit_date'], errors='coerce')
        
        elif table_name == 'order_reviews':
            # 删除重复的review_id（保留第一条）
            original_count = len(df)
            df = df.drop_duplicates(subset=['review_id'], keep='first')
            if len(df) < original_count:
                logger.info(f"删除了 {original_count - len(df)} 条重复的review记录")
            
            # 转换时间列
            if 'review_creation_date' in df.columns:
                df['review_creation_date'] = pd.to_datetime(df['review_creation_date'], errors='coerce')
            if 'review_answer_timestamp' in df.columns:
                df['review_answer_timestamp'] = pd.to_datetime(df['review_answer_timestamp'], errors='coerce')
        
        elif table_name == 'products':
            # 修正CSV中的拼写错误：lenght -> length
            if 'product_name_lenght' in df.columns:
                df = df.rename(columns={'product_name_lenght': 'product_name_length'})
            if 'product_description_lenght' in df.columns:
                df = df.rename(columns={'product_description_lenght': 'product_description_length'})
        
        elif table_name == 'geolocation':
            # geolocation表不需要geo_id列（数据库会自动生成）
            if 'geo_id' in df.columns:
                df = df.drop(columns=['geo_id'])
        
        logger.info(f"清洗完成: {len(df)} 行保留")
        return df
    
    def import_to_database(self, df: pd.DataFrame, table_name: str, schema: str = 'business') -> None:
        """
        导入数据到数据库
        
        Args:
            df: 数据框
            table_name: 表名
            schema: Schema名称
        """
        try:
            num_columns = len(df.columns)
            
            # 对于列数较多的表，使用psycopg2的execute_values方法
            if num_columns >= 7:
                logger.info(f"表 {table_name} 列数较多({num_columns}列)，使用psycopg2批量插入")
                self._import_with_psycopg2(df, table_name, schema)
            else:
                # 使用SQLAlchemy引擎导入数据
                engine = db.get_engine()
                optimal_chunksize = min(500, max(50, 5000 // num_columns))
                logger.info(f"使用SQLAlchemy导入，chunksize={optimal_chunksize}")
                
                df.to_sql(
                    name=table_name,
                    con=engine,
                    schema=schema,
                    if_exists='append',
                    index=False,
                    method='multi',
                    chunksize=optimal_chunksize
                )
            
            logger.info(f"数据导入成功: {schema}.{table_name} ({len(df)} 行)")
            
        except Exception as e:
            logger.error(f"数据导入失败: {e}")
            raise
            logger.error(f"数据导入失败: {e}")
            raise
    
    def _import_with_psycopg2(self, df: pd.DataFrame, table_name: str, schema: str = 'business') -> None:
        """
        使用psycopg2的execute_values批量插入数据
        
        Args:
            df: 数据框
            table_name: 表名
            schema: Schema名称
        """
        from psycopg2.extras import execute_values
        
        conn = None
        cursor = None
        try:
            conn = db.get_connection()
            cursor = conn.cursor()
            
            # 构建列名列表
            columns = df.columns.tolist()
            columns_str = ', '.join(columns)
            
            # 构建INSERT语句
            insert_sql = f"INSERT INTO {schema}.{table_name} ({columns_str}) VALUES %s"
            
            # 将DataFrame转换为元组列表
            # 处理NaN值，转换为None
            values = [tuple(None if pd.isna(x) else x for x in row) for row in df.values]
            
            # 使用execute_values批量插入，每次插入100行
            batch_size = 100
            total_rows = len(values)
            
            for i in range(0, total_rows, batch_size):
                batch = values[i:i+batch_size]
                execute_values(cursor, insert_sql, batch, page_size=batch_size)
                
                if (i + batch_size) % 1000 == 0:
                    logger.info(f"已插入 {min(i + batch_size, total_rows)}/{total_rows} 行")
            
            conn.commit()
            logger.info(f"psycopg2批量插入完成: {total_rows} 行")
            
        except Exception as e:
            if conn:
                conn.rollback()
            logger.error(f"psycopg2批量插入失败: {e}")
            raise
        finally:
            if cursor:
                cursor.close()
            if conn:
                db.return_connection(conn)
    
    def load_all_data(self) -> Dict[str, int]:
        """
        加载所有数据到数据库
        
        Returns:
            Dict[str, int]: 各表导入的行数
        """
        results = {}
        
        for filename, table_name in self.table_mapping.items():
            try:
                # 加载CSV
                df = self.load_csv(filename)
                
                # 清洗数据
                df = self.clean_dataframe(df, table_name)
                
                # 导入数据库
                self.import_to_database(df, table_name)
                
                results[table_name] = len(df)
                
            except FileNotFoundError as e:
                logger.warning(f"跳过文件: {filename} - {e}")
                results[table_name] = 0
            except Exception as e:
                logger.error(f"处理失败: {filename} - {e}")
                results[table_name] = -1
        
        return results
    
    def verify_import(self) -> pd.DataFrame:
        """
        验证数据导入结果
        
        Returns:
            pd.DataFrame: 各表行数统计
        """
        query = """
        SELECT 
            table_name,
            (xpath('/row/cnt/text()', xml_count))[1]::text::int as row_count
        FROM (
            SELECT 
                table_name, 
                table_schema,
                query_to_xml(
                    format('SELECT COUNT(*) as cnt FROM %I.%I', table_schema, table_name), 
                    false, 
                    true, 
                    ''
                ) as xml_count
            FROM information_schema.tables
            WHERE table_schema = 'business'
        ) t
        ORDER BY table_name;
        """
        
        try:
            result = db.execute_query(query)
            return result
        except Exception as e:
            logger.error(f"验证失败: {e}")
            # 使用简单查询作为备选
            tables = list(self.table_mapping.values())
            results = []
            for table in tables:
                try:
                    count_query = f"SELECT COUNT(*) as count FROM business.{table};"
                    count_df = db.execute_query(count_query)
                    results.append({'table_name': table, 'row_count': count_df['count'][0]})
                except:
                    results.append({'table_name': table, 'row_count': 0})
            return pd.DataFrame(results)


def main():
    """主函数"""
    logger.info("=" * 60)
    logger.info("开始数据导入流程")
    logger.info("=" * 60)
    
    # 创建数据加载器
    loader = DataLoader()
    
    # 加载所有数据
    results = loader.load_all_data()
    
    # 打印结果
    logger.info("\n" + "=" * 60)
    logger.info("数据导入结果:")
    logger.info("=" * 60)
    for table, count in results.items():
        status = "✓" if count > 0 else "✗"
        logger.info(f"{status} {table}: {count} 行")
    
    # 验证导入
    logger.info("\n" + "=" * 60)
    logger.info("验证数据库中的数据:")
    logger.info("=" * 60)
    verification = loader.verify_import()
    print(verification)
    
    logger.info("\n数据导入流程完成！")


if __name__ == "__main__":
    main()
