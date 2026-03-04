"""
RFM用户分群分析模块
提供RFM分析和K-Means聚类功能
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Tuple, Optional
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import silhouette_score, davies_bouldin_score
import logging
from pathlib import Path
import sys

# 添加项目根目录到路径
sys.path.append(str(Path(__file__).parent.parent.parent))
from src.database.connection import db

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class RFMAnalysis:
    """RFM分析类"""
    
    def __init__(self):
        """初始化RFM分析类"""
        self.db = db
        self.scaler = StandardScaler()
        logger.info("RFM分析模块初始化完成")
    
    # =====================================================
    # 1. 数据提取方法
    # =====================================================
    
    def get_rfm_metrics(self) -> pd.DataFrame:
        """
        获取RFM原始指标数据
        
        Returns:
            pd.DataFrame: 包含customer_unique_id, recency_days, frequency, monetary
        """
        query = "SELECT * FROM analytics.rfm_user_metrics ORDER BY customer_unique_id;"
        return self.db.execute_query(query)
    
    def get_rfm_scores(self) -> pd.DataFrame:
        """
        获取RFM评分数据
        
        Returns:
            pd.DataFrame: 包含RFM分数（1-5分）
        """
        query = "SELECT * FROM analytics.rfm_scores ORDER BY customer_unique_id;"
        return self.db.execute_query(query)
    
    def get_rfm_segments(self) -> pd.DataFrame:
        """
        获取RFM分群数据（经典11分群）
        
        Returns:
            pd.DataFrame: 包含分群标签和描述
        """
        query = "SELECT * FROM analytics.rfm_segments ORDER BY customer_unique_id;"
        return self.db.execute_query(query)
    
    def get_segment_summary(self) -> pd.DataFrame:
        """
        获取RFM分群统计摘要
        
        Returns:
            pd.DataFrame: 各分群的统计信息
        """
        query = "SELECT * FROM analytics.rfm_segment_summary ORDER BY total_revenue DESC;"
        return self.db.execute_query(query)
    
    def get_score_distribution(self) -> pd.DataFrame:
        """
        获取RFM分数分布
        
        Returns:
            pd.DataFrame: R、F、M各维度的分数分布
        """
        query = "SELECT * FROM analytics.rfm_score_distribution ORDER BY metric_type, score;"
        return self.db.execute_query(query)
    
    def get_segment_by_state(self) -> pd.DataFrame:
        """
        获取按地区的分群分布
        
        Returns:
            pd.DataFrame: 各地区的分群分布
        """
        query = "SELECT * FROM analytics.rfm_segment_by_state ORDER BY customer_state, total_revenue DESC;"
        return self.db.execute_query(query)
    
    def get_marketing_strategy(self) -> pd.DataFrame:
        """
        获取营销策略建议
        
        Returns:
            pd.DataFrame: 各分群的营销策略
        """
        query = "SELECT * FROM analytics.rfm_marketing_strategy ORDER BY priority;"
        return self.db.execute_query(query)
    
    # =====================================================
    # 2. K-Means聚类方法
    # =====================================================
    
    def prepare_clustering_data(self, df: pd.DataFrame = None) -> Tuple[np.ndarray, pd.DataFrame]:
        """
        准备聚类数据（标准化）
        
        Args:
            df: RFM数据，如果为None则自动获取
            
        Returns:
            Tuple[np.ndarray, pd.DataFrame]: 标准化后的数据和原始数据
        """
        if df is None:
            df = self.get_rfm_metrics()
        
        # 提取RFM特征
        rfm_features = df[['recency_days', 'frequency', 'monetary']].values
        
        # 标准化
        rfm_scaled = self.scaler.fit_transform(rfm_features)
        
        logger.info(f"聚类数据准备完成: {len(df)} 个用户, 3个特征")
        return rfm_scaled, df
    
    def find_optimal_k(self, rfm_scaled: np.ndarray, k_range: range = range(2, 11)) -> Dict:
        """
        使用肘部法则和轮廓系数找到最优K值
        
        Args:
            rfm_scaled: 标准化后的RFM数据
            k_range: K值范围
            
        Returns:
            Dict: 包含各K值的评估指标
        """
        logger.info(f"开始寻找最优K值，范围: {k_range.start}-{k_range.stop-1}")
        
        results = {
            'k_values': [],
            'inertia': [],
            'silhouette': [],
            'davies_bouldin': []
        }
        
        for k in k_range:
            # 训练K-Means
            kmeans = KMeans(n_clusters=k, random_state=42, n_init=10)
            labels = kmeans.fit_predict(rfm_scaled)
            
            # 计算评估指标
            results['k_values'].append(k)
            results['inertia'].append(kmeans.inertia_)
            results['silhouette'].append(silhouette_score(rfm_scaled, labels))
            results['davies_bouldin'].append(davies_bouldin_score(rfm_scaled, labels))
            
            logger.info(f"K={k}: Inertia={kmeans.inertia_:.2f}, "
                       f"Silhouette={results['silhouette'][-1]:.3f}, "
                       f"Davies-Bouldin={results['davies_bouldin'][-1]:.3f}")
        
        # 推荐最优K值（基于轮廓系数）
        optimal_k = results['k_values'][np.argmax(results['silhouette'])]
        logger.info(f"推荐最优K值: {optimal_k} (基于轮廓系数)")
        
        return results
    
    def perform_kmeans_clustering(self, rfm_scaled: np.ndarray, df: pd.DataFrame, 
                                  n_clusters: int = 5) -> pd.DataFrame:
        """
        执行K-Means聚类
        
        Args:
            rfm_scaled: 标准化后的RFM数据
            df: 原始RFM数据
            n_clusters: 聚类数量
            
        Returns:
            pd.DataFrame: 包含聚类标签的数据
        """
        logger.info(f"开始K-Means聚类，K={n_clusters}")
        
        # 训练K-Means
        kmeans = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
        df['kmeans_cluster'] = kmeans.fit_predict(rfm_scaled)
        
        # 计算聚类中心（反标准化）
        cluster_centers = self.scaler.inverse_transform(kmeans.cluster_centers_)
        
        # 评估聚类质量
        silhouette = silhouette_score(rfm_scaled, df['kmeans_cluster'])
        davies_bouldin = davies_bouldin_score(rfm_scaled, df['kmeans_cluster'])
        
        logger.info(f"聚类完成 - Silhouette: {silhouette:.3f}, Davies-Bouldin: {davies_bouldin:.3f}")
        
        # 保存聚类中心
        self.cluster_centers_ = pd.DataFrame(
            cluster_centers,
            columns=['recency_days', 'frequency', 'monetary'],
            index=[f'Cluster_{i}' for i in range(n_clusters)]
        )
        
        return df
    
    def analyze_clusters(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        分析各聚类的特征
        
        Args:
            df: 包含聚类标签的数据
            
        Returns:
            pd.DataFrame: 各聚类的统计信息
        """
        cluster_stats = df.groupby('kmeans_cluster').agg({
            'customer_unique_id': 'count',
            'recency_days': ['mean', 'median'],
            'frequency': ['mean', 'median'],
            'monetary': ['mean', 'median', 'sum']
        }).round(2)
        
        # 扁平化列名
        cluster_stats.columns = ['_'.join(col).strip() for col in cluster_stats.columns.values]
        cluster_stats = cluster_stats.rename(columns={'customer_unique_id_count': 'user_count'})
        
        # 计算百分比
        cluster_stats['user_percentage'] = (cluster_stats['user_count'] / 
                                            cluster_stats['user_count'].sum() * 100).round(2)
        cluster_stats['revenue_percentage'] = (cluster_stats['monetary_sum'] / 
                                               cluster_stats['monetary_sum'].sum() * 100).round(2)
        
        # 添加聚类标签
        cluster_stats = cluster_stats.reset_index()
        cluster_stats['cluster_label'] = cluster_stats['kmeans_cluster'].apply(
            lambda x: self._assign_cluster_label(x, cluster_stats)
        )
        
        logger.info(f"聚类分析完成，共{len(cluster_stats)}个聚类")
        return cluster_stats
    
    def _assign_cluster_label(self, cluster_id: int, stats: pd.DataFrame) -> str:
        """
        为聚类分配有意义的标签
        
        Args:
            cluster_id: 聚类ID
            stats: 聚类统计信息
            
        Returns:
            str: 聚类标签
        """
        row = stats[stats['kmeans_cluster'] == cluster_id].iloc[0]
        
        r = row['recency_days_mean']
        f = row['frequency_mean']
        m = row['monetary_mean']
        
        # 计算各指标的相对位置（与平均值比较）
        r_avg = stats['recency_days_mean'].mean()
        f_avg = stats['frequency_mean'].mean()
        m_avg = stats['monetary_mean'].mean()
        
        # 根据RFM特征分配标签
        if r < r_avg and f > f_avg and m > m_avg:
            return 'High Value'
        elif r < r_avg and f > f_avg:
            return 'Loyal'
        elif r < r_avg and m > m_avg:
            return 'Big Spenders'
        elif r < r_avg:
            return 'Recent'
        elif f > f_avg:
            return 'Frequent'
        elif m > m_avg:
            return 'High Monetary'
        elif r > r_avg and f < f_avg:
            return 'Lost'
        else:
            return 'Average'
    
    # =====================================================
    # 3. 综合分析方法
    # =====================================================
    
    def get_all_data(self) -> Dict[str, pd.DataFrame]:
        """
        获取所有RFM分析数据
        
        Returns:
            Dict[str, pd.DataFrame]: 包含所有分析结果的字典
        """
        logger.info("开始提取所有RFM分析数据...")
        
        data = {
            'rfm_metrics': self.get_rfm_metrics(),
            'rfm_scores': self.get_rfm_scores(),
            'rfm_segments': self.get_rfm_segments(),
            'segment_summary': self.get_segment_summary(),
            'score_distribution': self.get_score_distribution(),
            'segment_by_state': self.get_segment_by_state(),
            'marketing_strategy': self.get_marketing_strategy()
        }
        
        logger.info(f"成功提取 {len(data)} 个数据集")
        return data
    
    def perform_full_analysis(self, n_clusters: int = 5) -> Dict:
        """
        执行完整的RFM分析（包括K-Means聚类）
        
        Args:
            n_clusters: K-Means聚类数量
            
        Returns:
            Dict: 包含所有分析结果
        """
        logger.info("=" * 60)
        logger.info("开始完整RFM分析")
        logger.info("=" * 60)
        
        # 1. 获取基础数据
        logger.info("\n[1/5] 获取RFM数据...")
        all_data = self.get_all_data()
        
        # 2. 准备聚类数据
        logger.info("\n[2/5] 准备聚类数据...")
        rfm_scaled, rfm_df = self.prepare_clustering_data()
        
        # 3. 寻找最优K值
        logger.info("\n[3/5] 寻找最优K值...")
        optimal_k_results = self.find_optimal_k(rfm_scaled)
        
        # 4. 执行K-Means聚类
        logger.info(f"\n[4/5] 执行K-Means聚类 (K={n_clusters})...")
        rfm_with_clusters = self.perform_kmeans_clustering(rfm_scaled, rfm_df, n_clusters)
        
        # 5. 分析聚类结果
        logger.info("\n[5/5] 分析聚类结果...")
        cluster_analysis = self.analyze_clusters(rfm_with_clusters)
        
        logger.info("\n" + "=" * 60)
        logger.info("RFM分析完成")
        logger.info("=" * 60)
        
        return {
            'rfm_data': all_data,
            'optimal_k_results': optimal_k_results,
            'rfm_with_clusters': rfm_with_clusters,
            'cluster_analysis': cluster_analysis,
            'cluster_centers': self.cluster_centers_
        }
    
    def export_to_csv(self, output_dir: str = 'data/exports/rfm') -> None:
        """
        导出所有RFM数据到CSV
        
        Args:
            output_dir: 输出目录
        """
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)
        
        logger.info(f"开始导出RFM数据到 {output_dir}...")
        
        data = self.get_all_data()
        
        for name, df in data.items():
            file_path = output_path / f"{name}.csv"
            df.to_csv(file_path, index=False, encoding='utf-8-sig')
            logger.info(f"已导出: {file_path} ({len(df)} 行)")
        
        logger.info("所有数据导出完成！")
    
    def generate_summary_report(self) -> Dict:
        """
        生成RFM分析摘要报告
        
        Returns:
            Dict: 包含关键指标的摘要
        """
        logger.info("生成RFM分析摘要报告...")
        
        # 获取数据
        metrics = self.get_rfm_metrics()
        segments = self.get_segment_summary()
        
        summary = {
            'overview': {
                'total_users': len(metrics),
                'avg_recency': float(metrics['recency_days'].mean()),
                'avg_frequency': float(metrics['frequency'].mean()),
                'avg_monetary': float(metrics['monetary'].mean()),
                'total_revenue': float(metrics['monetary'].sum())
            },
            'segments': {
                'total_segments': len(segments),
                'largest_segment': segments.iloc[0]['segment_label'],
                'largest_segment_users': int(segments.iloc[0]['user_count']),
                'highest_revenue_segment': segments.iloc[0]['segment_label'],
                'highest_revenue': float(segments.iloc[0]['total_revenue'])
            },
            'top_segments': segments.head(5)[['segment_label', 'user_count', 'total_revenue']].to_dict('records')
        }
        
        logger.info("摘要报告生成完成")
        return summary


if __name__ == "__main__":
    # 测试代码
    rfm = RFMAnalysis()
    
    # 获取分群摘要
    logger.info("\n=== RFM Segment Summary ===")
    summary = rfm.get_segment_summary()
    print(summary.to_string(index=False))
    
    # 生成摘要报告
    logger.info("\n=== Summary Report ===")
    report = rfm.generate_summary_report()
    import json
    print(json.dumps(report, indent=2, ensure_ascii=False))
