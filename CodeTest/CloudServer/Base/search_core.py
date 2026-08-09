#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Unified Search Core System
统一的资产搜索系统 - 支持四维度搜索
"""

import json
from pathlib import Path
from typing import List, Dict
import numpy as np
import faiss
from datetime import datetime
import os


class UnifiedSearcher:
    """统一的FAISS搜索器 - 支持五个维度"""
    
    def __init__(self):
        self.literal_index = None
        self.usage_index = None
        self.associative_index = None
        self.functionality_index = None
        # 新增：subject 维度
        self.subject_index = None
        
        # 数据存储
        self.all_paths = []
        self.all_descriptions = []
        
        # 分维度数据
        self.literal_paths = []
        self.literal_descriptions = []
        self.literal_id_map = {}
        
        self.usage_paths = []
        self.usage_descriptions = []
        self.usage_id_map = {}
        
        self.associative_paths = []
        self.associative_descriptions = []
        self.associative_id_map = {}
        
        self.functionality_paths = []
        self.functionality_descriptions = []
        self.functionality_id_map = {}
        
        # 新增 subject 数据
        self.subject_paths = []
        self.subject_descriptions = []
        self.subject_id_map = {}
        
        self.metadata = {}

    def load_index(self, index_dir: Path):
        """加载统一的四维度索引"""
        print(f"Loading unified index from: {index_dir}")
        
        metadata_file = index_dir / "metadata.json"
        with open(metadata_file, 'r', encoding='utf-8') as f:
            metadata = json.load(f)
        
        # 加载索引文件的辅助函数
        def load_idx(fname):
            p = index_dir / fname
            return faiss.read_index(str(p)) if p.exists() else None
        
        # 加载索引（含subject）
        self.subject_index = load_idx("subject_index.bin")
        self.literal_index = load_idx("literal_index.bin")
        self.usage_index = load_idx("usage_index.bin")
        self.associative_index = load_idx("associative_index.bin")
        self.functionality_index = load_idx("functionality_index.bin")
        
        # 加载元数据
        self.all_paths = metadata["all_paths"]
        self.all_descriptions = metadata["all_descriptions"]
        
        # 加载各维度数据
        for dimension in ['subject', 'literal', 'usage', 'associative', 'functionality']:
            setattr(self, f'{dimension}_paths', metadata.get(f'{dimension}_paths', []))
            setattr(self, f'{dimension}_descriptions', metadata.get(f'{dimension}_descriptions', []))
            id_map_data = metadata.get(f'{dimension}_id_map', {})
            setattr(self, f'{dimension}_id_map', {int(k): v for k, v in id_map_data.items()})
        
        print(f"Loaded unified index:")
        print(f"  Total assets: {len(self.all_paths)}")
        print(f"  Subject entries: {len(self.subject_descriptions)}")
        print(f"  Literal entries: {len(self.literal_descriptions)}")
        print(f"  Usage entries: {len(self.usage_descriptions)}")
        print(f"  Associative entries: {len(self.associative_descriptions)}")
        print(f"  Functionality entries: {len(self.functionality_descriptions)}")
    
    def search_with_vector(self, query_vector: List[float], dimension="literal", top_k=10) -> List[Dict]:
        """使用预计算的查询向量进行单维度搜索"""
        
        print(f"[UnifiedSearcher] Searching in dimension: {dimension}")
        
        # 选择对应维度的索引和数据
        index = getattr(self, f'{dimension}_index')
        paths = getattr(self, f'{dimension}_paths')
        descriptions = getattr(self, f'{dimension}_descriptions')
        id_map = getattr(self, f'{dimension}_id_map')
        
        if not index:
            print(f"[UnifiedSearcher] Warning: No {dimension} index found")
            return []
        
        # 执行搜索
        query_vec = np.array([query_vector], dtype=np.float32)
        faiss.normalize_L2(query_vec)
        
        actual_k = min(top_k, len(descriptions))
        scores, indices = index.search(query_vec, actual_k)
        
        print(f"[UnifiedSearcher] FAISS search completed, got {len(indices[0])} results")
        
        # 构建结果
        results = []
        for rank, (score, idx) in enumerate(zip(scores[0], indices[0]), 1):
            if idx == -1:
                break
            original_id = id_map[idx]
            results.append({
                "rank": rank,
                "score": float(score),
                "path": self.all_paths[original_id],
                "dimension": dimension  # 标记搜索的维度
            })
        
        return results
    
    def search_multi_dimension_weighted(self, dimension_queries: Dict[str, tuple], top_k=30) -> List[Dict]:
        """
        多维度加权搜索
        
        Args:
            dimension_queries: 字典，格式为 {dimension_name: (query_vector, weight)}
                             例如: {"subject": (vector1, 4), "literal": (vector2, 5)}
            top_k: 每个维度返回的top结果数量
            
        Returns:
            加权合并后的结果列表，按最终得分排序
        """
        print(f"[UnifiedSearcher] Multi-dimension weighted search")
        print(f"[UnifiedSearcher] Active dimensions: {list(dimension_queries.keys())}")
        
        # 存储所有维度的搜索结果
        all_results = {}
        total_weight = sum(weight for _, weight in dimension_queries.values())
        
        # 对每个维度进行搜索
        for dimension, (query_vector, weight) in dimension_queries.items():
            print(f"[UnifiedSearcher] Searching {dimension} (weight: {weight}/{total_weight})")
            
            # 在该维度进行搜索
            dimension_results = self.search_with_vector(query_vector, dimension, top_k)
            
            # 归一化权重 (weight / total_weight)
            normalized_weight = weight / total_weight if total_weight > 0 else 0
            
            # 将该维度的结果加权累加到总结果中
            for result in dimension_results:
                path = result['path']
                # 加权得分 = 原始相似度得分 * 归一化权重
                weighted_score = result['score'] * normalized_weight
                
                if path not in all_results:
                    all_results[path] = {
                        'path': path,
                        'weighted_score': 0.0,
                        'dimension_scores': {},  # 记录每个维度的贡献
                        'dimensions': []  # 记录命中的维度
                    }
                
                # 累加加权得分
                all_results[path]['weighted_score'] += weighted_score
                all_results[path]['dimension_scores'][dimension] = {
                    'raw_score': result['score'],
                    'weight': weight,
                    'contribution': weighted_score
                }
                all_results[path]['dimensions'].append(dimension)
        
        # 转换为列表并按加权得分排序
        final_results = sorted(
            all_results.values(),
            key=lambda x: x['weighted_score'],
            reverse=True
        )
        
        # 添加排名
        for rank, result in enumerate(final_results, 1):
            result['rank'] = rank
        
        print(f"[UnifiedSearcher] Multi-dimension search completed:")
        print(f"  - Total unique results: {len(final_results)}")
        print(f"  - Top score: {final_results[0]['weighted_score']:.4f}" if final_results else "  - No results")
        
        return final_results


class UnifiedSearchSystem:
    """统一的交互式搜索系统"""
    
    def __init__(self, index_dir="UnifiedFaissIndex"):
        print("=" * 70)
        print("Initializing Unified Search System")
        print("=" * 70)
        print(f"Index directory: {index_dir}")
        
        try:
            self.searcher = UnifiedSearcher()
            self.searcher.load_index(Path(index_dir))
            print("✓ Unified search system initialized successfully")
        except Exception as e:
            print(f"✗ Failed to initialize search system: {e}")
            import traceback
            traceback.print_exc()
            raise
        
        # 初始化日志
        self.log_file = self._find_writable_log_path()
        if self.log_file:
            self._init_log_file()
        else:
            print("[WARNING] No writable log path found")

    def _find_writable_log_path(self):
        """寻找可写的日志文件路径"""
        possible_paths = [
            "./unified_search_log.txt",
            os.path.expanduser("~/unified_search_log.txt"),
            os.path.join(os.getcwd(), "Saved", "Logs", "unified_search_log.txt")
        ]
        
        for path in possible_paths:
            try:
                directory = os.path.dirname(path)
                if directory:
                    os.makedirs(directory, exist_ok=True)
                with open(path, 'a', encoding='utf-8') as f:
                    pass
                return path
            except Exception:
                continue
        return None

    def _init_log_file(self):
        """初始化日志文件"""
        if not self.log_file:
            return
        try:
            with open(self.log_file, 'w', encoding='utf-8') as f:
                f.write("=== Unified Search System Log ===\n")
                f.write(f"Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
        except Exception:
            self.log_file = None

    def _log_search(self, query_txt, key_terms, dimension, results):
        """记录搜索信息"""
        if not self.log_file:
            return
            
        try:
            timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            
            log_entry = f"""
Time: {timestamp}
Query: {query_txt}
Keywords: {key_terms}
Dimension: {dimension}
Results: {len(results)}
"""
            for i, result in enumerate(results[:10], 1):
                log_entry += f"  {i}. {result.get('path', 'N/A')} (score: {result.get('score', 0):.4f})\n"
            
            log_entry += "-" * 60 + "\n"
            
            with open(self.log_file, 'a', encoding='utf-8') as f:
                f.write(log_entry)
        except Exception as e:
            print(f"Failed to write log: {e}")

    def _log_error(self, query_txt, error_msg, traceback_info):
        """记录错误信息"""
        if not self.log_file:
            return
            
        try:
            error_log = f"""
Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
Error Query: {query_txt}
Error: {error_msg}
Traceback:
{traceback_info}
{"-" * 60}
"""
            with open(self.log_file, 'a', encoding='utf-8') as f:
                f.write(error_log)
        except Exception:
            pass

    def search_with_analysis(self, key_terms: str, dimension: str, 
                           query_vector: List[float] = None, top_k: int = 30):
        """单维度搜索（向后兼容）"""
        
        try:
            print(f"[UnifiedSearch] Single-dimension search - Terms: {key_terms}, Dimension: {dimension}")
            
            # 执行搜索
            detailed_results = self.searcher.search_with_vector(query_vector, dimension, top_k)
            
            if not detailed_results:
                print("[UnifiedSearch] No results found")
                return []
            
            # 动态阈值计算
            highest_score = detailed_results[0]['score']
            dynamic_threshold = highest_score * 0.85
            
            print(f"[UnifiedSearch] Score Analysis:")
            print(f"  - Highest score: {highest_score:.4f}")
            print(f"  - Dynamic threshold (85%): {dynamic_threshold:.4f}")
            print(f"  - Total candidates: {len(detailed_results)}")
            
            # 根据阈值筛选结果
            final_results = [res for res in detailed_results if res['score'] >= dynamic_threshold]
            
            path_results = [res['path'] for res in final_results]
            
            print(f"[UnifiedSearch] Filtered results: {len(path_results)} assets")

            # 记录日志
            self._log_search(f"Terms: {key_terms}", key_terms, dimension, detailed_results)
            
            return path_results
            
        except Exception as e:
            import traceback
            error_msg = str(e)
            traceback_info = traceback.format_exc()
            
            print(f"[UnifiedSearch] Search failed: {error_msg}")
            print(traceback_info)
            
            self._log_error(f"Terms: {key_terms}", error_msg, traceback_info)
            
            return []
    
    def search_multi_dimension(self, dimension_queries: Dict[str, tuple], top_k: int = 30):
        """
        多维度加权搜索（新方法）
        
        Args:
            dimension_queries: 字典，格式为 {dimension_name: (query_vector, weight, search_terms)}
                             例如: {"subject": (vector1, 4, "chair"), "literal": (vector2, 5, "red wooden")}
            top_k: 每个维度返回的top结果数量
            
        Returns:
            加权合并后的资产路径列表
        """
        try:
            print(f"[UnifiedSearch] Multi-dimension weighted search")
            print(f"[UnifiedSearch] Active dimensions: {list(dimension_queries.keys())}")
            
            # 提取维度查询数据（去掉search_terms，只保留vector和weight）
            dimension_data = {}
            for dim, (vector, weight, terms) in dimension_queries.items():
                dimension_data[dim] = (vector, weight)
                print(f"  - {dim}: weight={weight}, terms='{terms}'")
            
            # 执行多维度加权搜索
            detailed_results = self.searcher.search_multi_dimension_weighted(
                dimension_data, top_k
            )
            
            if not detailed_results:
                print("[UnifiedSearch] No results found")
                return []
            
            # 动态阈值计算（基于加权得分）
            highest_score = detailed_results[0]['weighted_score']
            dynamic_threshold = highest_score * 0.75  # 多维度搜索使用更宽松的阈值
            
            print(f"[UnifiedSearch] Score Analysis:")
            print(f"  - Highest weighted score: {highest_score:.4f}")
            print(f"  - Dynamic threshold (75%): {dynamic_threshold:.4f}")
            print(f"  - Total candidates: {len(detailed_results)}")
            
            # 根据阈值筛选结果
            final_results = [res for res in detailed_results if res['weighted_score'] >= dynamic_threshold]
            
            # 打印前10个结果的详细信息
            print(f"\n[UnifiedSearch]  Top 10 Weighted Ranking Results:")
            print("=" * 100)
            for i, res in enumerate(final_results[:10], 1):
                print(f"\n  Rank #{i}")
                print(f"   Path: {res['path']}")
                print(f"   Weighted Score: {res['weighted_score']:.4f}")
                print(f"  Dimension Breakdown:")
                for dim in res['dimensions']:
                    dim_info = res['dimension_scores'][dim]
                    print(f"      - {dim}: raw={dim_info['raw_score']:.4f}, weight={dim_info['weight']}, contribution={dim_info['contribution']:.4f}")
            print("=" * 100 + "\n")
            
            path_results = [res['path'] for res in final_results]
            
            print(f"[UnifiedSearch] Filtered results: {len(path_results)} assets")
            
            # 记录日志
            log_terms = ', '.join([f"{dim}:{terms}" for dim, (_, _, terms) in dimension_queries.items()])
            log_dims = '+'.join(dimension_queries.keys())
            self._log_search(f"Multi-dim: {log_terms}", log_terms, log_dims, detailed_results)
            
            return path_results
            
        except Exception as e:
            import traceback
            error_msg = str(e)
            traceback_info = traceback.format_exc()
            
            print(f"[UnifiedSearch] Multi-dimension search failed: {error_msg}")
            print(traceback_info)
            
            log_terms = ', '.join([f"{dim}:{terms}" for dim, (_, _, terms) in dimension_queries.items()])
            self._log_error(f"Multi-dim: {log_terms}", error_msg, traceback_info)
            
            return []
    
    def cleanup(self):
        """清理资源"""
        if self.log_file:
            try:
                with open(self.log_file, 'a', encoding='utf-8') as f:
                    f.write(f"\nShutdown: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            except Exception:
                pass
        
        print("Unified search system cleaned up")
