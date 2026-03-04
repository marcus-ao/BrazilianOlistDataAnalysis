"""
AARRR漏斗分析模块
提供获客、激活、留存、收入、推荐五个维度的分析功能
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Tuple
import logging
from pathlib import Path
import sys

# 添加项目根目录到路径
sys.path.append(str(Path(__file__).parent.parent.parent))
from src.database.connection import db

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class AARRRAnalysis:
    """AARRR漏斗分析类"""
    
    def __init__(self):
        """初始化分析类"""
        self.db = db
        logger.info("AARRR分析模块初始化完成")
    
    # =====================================================
    # Acquisition（获客分析）
    # =====================================================
    
    def get_acquisition_monthly(self) -> pd.DataFrame:
        """
        获取每月新用户数量趋势
        
        Returns:
            pd.DataFrame: 包含月份、新用户数、累计用户数
        """
        query = "SELECT * FROM analytics.aarrr_acquisition_monthly ORDER BY month;"
        return self.db.execute_query(query)
    
    def get_acquisition_by_state(self) -> pd.DataFrame:
        """
        获取新用户地区分布（Top 10）
        
        Returns:
            pd.DataFrame: 包含州、新用户数、占比
        """
        query = "SELECT * FROM analytics.aarrr_acquisition_by_state;"
        return self.db.execute_query(query)
    
    def get_acquisition_by_hour(self) -> pd.DataFrame:
        """
        获取按小时的获客分布
        
        Returns:
            pd.DataFrame: 包含小时、新用户数、占比
        """
        query = "SELECT * FROM analytics.aarrr_acquisition_by_hour ORDER BY hour_of_day;"
        return self.db.execute_query(query)
    
    # =====================================================
    # Activation（激活分析）
    # =====================================================
    
    def get_activation_first_order(self) -> pd.DataFrame:
        """
        获取首单转化分析
        
        Returns:
            pd.DataFrame: 包含月份、激活用户数、平均首单金额等
        """
        query = "SELECT * FROM analytics.aarrr_activation_first_order ORDER BY month;"
        return self.db.execute_query(query)
    
    def get_activation_value_distribution(self) -> pd.DataFrame:
        """
        获取首单金额分布
        
        Returns:
            pd.DataFrame: 包含金额区间、用户数、占比
        """
        query = "SELECT * FROM analytics.aarrr_activation_value_distribution;"
        return self.db.execute_query(query)
    
    # =====================================================
    # Retention（留存分析）
    # =====================================================
    
    def get_retention_cohort(self) -> pd.DataFrame:
        """
        获取用户留存率分析（按月cohort）
        
        Returns:
            pd.DataFrame: 包含cohort月份、距首次购买月数、留存用户数、留存率
        """
        query = "SELECT * FROM analytics.aarrr_retention_cohort ORDER BY cohort_month, months_since_first;"
        return self.db.execute_query(query)
    
    def get_retention_repurchase(self) -> pd.DataFrame:
        """
        获取复购率分析
        
        Returns:
            pd.DataFrame: 包含购买频次、用户数、占比、平均生命周期天数
        """
        query = "SELECT * FROM analytics.aarrr_retention_repurchase;"
        return self.db.execute_query(query)
    
    def get_retention_lifecycle(self) -> pd.DataFrame:
        """
        获取用户生命周期分析
        
        Returns:
            pd.DataFrame: 包含生命周期阶段、用户数、平均订单数、平均消费等
        """
        query = "SELECT * FROM analytics.aarrr_retention_lifecycle;"
        return self.db.execute_query(query)
    
    # =====================================================
    # Revenue（收入分析）
    # =====================================================
    
    def get_revenue_monthly_gmv(self) -> pd.DataFrame:
        """
        获取每月GMV趋势
        
        Returns:
            pd.DataFrame: 包含月份、订单数、客户数、GMV、客单价、ARPU
        """
        query = "SELECT * FROM analytics.aarrr_revenue_monthly_gmv ORDER BY month;"
        return self.db.execute_query(query)
    
    def get_revenue_aov_distribution(self) -> pd.DataFrame:
        """
        获取客单价分布
        
        Returns:
            pd.DataFrame: 包含客单价区间、订单数、总收入、订单占比、收入占比
        """
        query = "SELECT * FROM analytics.aarrr_revenue_aov_distribution;"
        return self.db.execute_query(query)
    
    def get_revenue_ltv(self) -> pd.DataFrame:
        """
        获取用户LTV分析
        
        Returns:
            pd.DataFrame: 包含LTV区间、用户数、平均LTV、平均订单数等
        """
        query = "SELECT * FROM analytics.aarrr_revenue_ltv;"
        return self.db.execute_query(query)
    
    # =====================================================
    # Referral（推荐分析）
    # =====================================================
    
    def get_referral_satisfaction(self) -> pd.DataFrame:
        """
        获取用户满意度分析（评分分布）
        
        Returns:
            pd.DataFrame: 包含月份、评分、评价数、占比
        """
        query = "SELECT * FROM analytics.aarrr_referral_satisfaction ORDER BY month, review_score DESC;"
        return self.db.execute_query(query)
    
    def get_referral_nps(self) -> pd.DataFrame:
        """
        获取NPS分析
        
        Returns:
            pd.DataFrame: 包含月份、推荐者数、中立者数、贬损者数、NPS分数
        """
        query = "SELECT * FROM analytics.aarrr_referral_nps ORDER BY month;"
        return self.db.execute_query(query)
    
    # =====================================================
    # 综合分析
    # =====================================================
    
    def get_funnel_overview(self) -> pd.DataFrame:
        """
        获取AARRR漏斗整体概览
        
        Returns:
            pd.DataFrame: 包含各阶段名称、用户数/金额、转化率
        """
        query = "SELECT * FROM analytics.aarrr_funnel_overview ORDER BY stage_order;"
        return self.db.execute_query(query)
    
    def get_all_metrics(self) -> Dict[str, pd.DataFrame]:
        """
        获取所有AARRR指标数据
        
        Returns:
            Dict[str, pd.DataFrame]: 包含所有分析结果的字典
        """
        logger.info("开始提取所有AARRR指标数据...")
        
        metrics = {
            # Acquisition
            'acquisition_monthly': self.get_acquisition_monthly(),
            'acquisition_by_state': self.get_acquisition_by_state(),
            'acquisition_by_hour': self.get_acquisition_by_hour(),
            
            # Activation
            'activation_first_order': self.get_activation_first_order(),
            'activation_value_distribution': self.get_activation_value_distribution(),
            
            # Retention
            'retention_cohort': self.get_retention_cohort(),
            'retention_repurchase': self.get_retention_repurchase(),
            'retention_lifecycle': self.get_retention_lifecycle(),
            
            # Revenue
            'revenue_monthly_gmv': self.get_revenue_monthly_gmv(),
            'revenue_aov_distribution': self.get_revenue_aov_distribution(),
            'revenue_ltv': self.get_revenue_ltv(),
            
            # Referral
            'referral_satisfaction': self.get_referral_satisfaction(),
            'referral_nps': self.get_referral_nps(),
            
            # Overview
            'funnel_overview': self.get_funnel_overview()
        }
        
        logger.info(f"成功提取 {len(metrics)} 个指标数据集")
        return metrics
    
    def export_to_csv(self, output_dir: str = 'data/exports/aarrr') -> None:
        """
        导出所有指标数据到CSV文件
        
        Args:
            output_dir: 输出目录
        """
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)
        
        logger.info(f"开始导出AARRR分析数据到 {output_dir}...")
        
        metrics = self.get_all_metrics()
        
        for name, df in metrics.items():
            file_path = output_path / f"{name}.csv"
            df.to_csv(file_path, index=False, encoding='utf-8-sig')
            logger.info(f"已导出: {file_path} ({len(df)} 行)")
        
        logger.info("所有数据导出完成！")
    
    def generate_summary_report(self) -> Dict[str, any]:
        """
        生成AARRR分析摘要报告
        
        Returns:
            Dict: 包含关键指标的摘要
        """
        logger.info("生成AARRR分析摘要报告...")
        
        # 获取漏斗概览
        funnel = self.get_funnel_overview()
        
        # 获取关键指标
        acquisition = self.get_acquisition_monthly()
        revenue = self.get_revenue_monthly_gmv()
        retention = self.get_retention_repurchase()
        nps = self.get_referral_nps()
        
        summary = {
            'funnel': {
                'total_users': int(funnel[funnel['stage'] == 'Acquisition']['user_count'].values[0]),
                'activated_users': int(funnel[funnel['stage'] == 'Activation']['user_count'].values[0]),
                'retained_users': int(funnel[funnel['stage'] == 'Retention']['user_count'].values[0]),
                'total_revenue': float(funnel[funnel['stage'] == 'Revenue']['user_count'].values[0]),
                'satisfied_orders': int(funnel[funnel['stage'] == 'Referral']['user_count'].values[0])
            },
            'acquisition': {
                'total_months': len(acquisition),
                'avg_monthly_new_users': float(acquisition['new_customers'].mean()),
                'peak_month': acquisition.loc[acquisition['new_customers'].idxmax(), 'month'].strftime('%Y-%m')
            },
            'revenue': {
                'total_gmv': float(revenue['gmv'].sum()),
                'avg_monthly_gmv': float(revenue['gmv'].mean()),
                'avg_order_value': float(revenue['avg_order_value'].mean()),
                'avg_arpu': float(revenue['arpu'].mean())
            },
            'retention': {
                'repurchase_rate': float(retention[retention['order_frequency'] != '1次（新客）']['percentage'].sum()),
                'one_time_buyers': float(retention[retention['order_frequency'] == '1次（新客）']['percentage'].values[0])
            },
            'referral': {
                'avg_nps': float(nps['nps_score'].mean()) if len(nps) > 0 else 0,
                'latest_nps': float(nps['nps_score'].iloc[-1]) if len(nps) > 0 else 0
            }
        }
        
        logger.info("摘要报告生成完成")
        return summary


if __name__ == "__main__":
    # 测试代码
    analysis = AARRRAnalysis()
    
    # 获取漏斗概览
    logger.info("=== AARRR Funnel Overview ===")
    funnel = analysis.get_funnel_overview()
    logger.info(f"\n{funnel.to_string()}")
    
    # 生成摘要报告
    logger.info("=== Summary Report ===")
    summary = analysis.generate_summary_report()
    import json
    logger.info(f"\n{json.dumps(summary, indent=2, ensure_ascii=False)}")
    
    # 导出所有数据
    logger.info("=== Exporting Data ===")
    analysis.export_to_csv()
