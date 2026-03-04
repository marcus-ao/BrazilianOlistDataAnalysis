"""数据库连接模块"""
import psycopg2
from psycopg2 import pool
import pandas as pd
from typing import Optional
import logging
from pathlib import Path
import configparser
from sqlalchemy import create_engine

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class DatabaseConnection:
    def __init__(self, config_file='config/database.ini'):
        self.config_file = config_file
        self.connection_pool = None
        self.engine = None
        self._load_config()
        self._create_pool()
        self._create_engine()
    
    def _load_config(self):
        config = configparser.ConfigParser()
        paths = [
            Path(self.config_file),
            Path(__file__).parent.parent.parent / self.config_file,
            Path(__file__).parent.parent.parent / 'config' / 'database.ini'
        ]
        config_path = None
        for p in paths:
            if p.exists():
                config_path = p
                break
        if config_path:
            config.read(config_path)
            self.db_config = dict(config['postgresql'])
        else:
            self.db_config = {
            'host': 'localhost',
            'port': 5432,
            'database': 'olist_ecommerce_analysis',
            'user': 'postgres',
            'password': 'your_password'
            }
    
    def _create_pool(self):
        self.connection_pool = psycopg2.pool.SimpleConnectionPool(
            1, 20,
            host=self.db_config['host'],
            port=self.db_config['port'],
            database=self.db_config['database'],
            user=self.db_config['user'],
            password=self.db_config['password']
            )
    
    def _create_engine(self):
        conn_str = f"postgresql://{self.db_config['user']}:{self.db_config['password']}@{self.db_config['host']}:{self.db_config['port']}/{self.db_config['database']}"
        self.engine = create_engine(conn_str, pool_pre_ping=True)
    
    def get_engine(self):
        return self.engine
    
    def get_connection(self):
        return self.connection_pool.getconn()
    
    def return_connection(self, conn):
        self.connection_pool.putconn(conn)
    
    def execute_query(self, query, params=None):
        conn = self.get_connection()
        try:
            return pd.read_sql_query(query, conn, params=params)
        finally:
            self.return_connection(conn)
    
    def execute_sql(self, sql, params=None):
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(sql, params)
            conn.commit()
            cursor.close()
        finally:
            self.return_connection(conn)
    
    def close(self):
        if self.connection_pool:
            self.connection_pool.closeall()
        if self.engine:
            self.engine.dispose()

db = DatabaseConnection()
