#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
统一的资产索引构建系统
支持StaticMesh和Blueprint的四维度索引
"""

import json
import sys
import numpy as np
import faiss
from pathlib import Path
from typing import List, Dict, Tuple

from . import settings


class UnifiedIndexBuilder:
    """统一的FAISS索引构建器 - 支持五个维度"""
    
    def __init__(self):
        print("Initializing Unified Index Builder (4 dimensions)")
        
        # 四个维度的索引
        self.literal_index = None
        self.usage_index = None
        self.associative_index = None
        self.functionality_index = None
        # 新增：subject 维度索引（用于StaticMesh）
        self.subject_index = None
        
        # 数据存储
        self.all_paths = []
        self.all_descriptions = []
        
        # 分维度数据
        self.literal_paths = []
        self.literal_descriptions = []
        self.literal_vectors = []
        self.literal_id_map = {}
        
        self.usage_paths = []
        self.usage_descriptions = []
        self.usage_vectors = []
        self.usage_id_map = {}
        
        self.associative_paths = []
        self.associative_descriptions = []
        self.associative_vectors = []
        self.associative_id_map = {}
        
        self.functionality_paths = []
        self.functionality_descriptions = []
        self.functionality_vectors = []
        self.functionality_id_map = {}
        
        # subject 维度数据
        self.subject_paths = []
        self.subject_descriptions = []
        self.subject_vectors = []
        self.subject_id_map = {}
        
        self.metadata = {}
    
    def parse_unified_descriptions(self, username: str) -> List[Tuple[str, Dict]]:
        results: List[Tuple[str, Dict]] = []
        
        try:
            # 延迟导入避免循环依赖
            from .asset_cache_manager import AssetCacheManager
            
            # 获取缓存管理器单例
            cache_manager = AssetCacheManager()
            
            # 确保用户缓存已加载
            cache_manager._ensure_user_cache_loaded(username)
            
            user_cache = cache_manager._cache.get(username)
            if not user_cache:
                print(f"No cache found for user: {username}")
                return results
            
            # 1. 读取 StaticMesh 资产（从内存）
            staticmesh_count = 0
            for path, mesh_asset in user_cache.bucket.staticmesh.items():
                # 转换为字典格式
                desc_data = mesh_asset.to_dict()
                
                # 统一格式：添加 functionality 字段（设为 null）
                desc_data['functionality'] = None
                desc_data['functionality_vector'] = None
                
                results.append((path, desc_data))
                staticmesh_count += 1
            
            print(f"Loaded {staticmesh_count} StaticMesh assets from cache")
            
            # 2. 读取 Blueprint 资产（从内存）
            blueprint_count = 0
            for path, bp_asset in user_cache.bucket.blueprint.items():
                # 转换为字典格式
                desc_data = bp_asset.to_dict()
                
                # 统一格式：添加 literal/usage/associative 字段（设为 null）
                desc_data['literal'] = None
                desc_data['usage'] = None
                desc_data['associative'] = None
                desc_data['literal_vector'] = None
                desc_data['usage_vector'] = None
                desc_data['associative_vector'] = None
                
                results.append((path, desc_data))
                blueprint_count += 1
            
            print(f"Loaded {blueprint_count} Blueprint assets from cache")

            # 3. 读取 AnimSequence 资产（从内存）
            animsequence_count = 0
            for path, anim_asset in user_cache.bucket.animsequence.items():
                # 转换为字典格式
                desc_data = anim_asset.to_dict()
                
                # 统一格式：添加 functionality 字段（设为 null）
                desc_data['functionality'] = None
                desc_data['functionality_vector'] = None
                
                results.append((path, desc_data))
                animsequence_count += 1

            print(f"Total parsed from cache: {len(results)} assets")
            
        except RuntimeError as e:
            print(f"Error: AssetCacheManager not initialized: {e}")
            print("Falling back to file-based loading...")
        except Exception as e:
            print(f"Error reading from cache: {e}")
            import traceback
            traceback.print_exc()
        
        return results

    def build_dimensional_data(self, descriptions: List[Tuple[str, Dict]]):
        """构建五维度数据"""
        self.all_paths = []
        self.all_descriptions = []
        
        # 重置所有维度
        for attr in ['subject', 'literal', 'usage', 'associative', 'functionality']:
            setattr(self, f'{attr}_paths', [])
            setattr(self, f'{attr}_descriptions', [])
            setattr(self, f'{attr}_vectors', [])
            setattr(self, f'{attr}_id_map', {})
        
        # 处理每个资产
        for original_id, (path, desc) in enumerate(descriptions):
            self.all_paths.append(path)
            self.all_descriptions.append(desc)
            
            # 处理各个维度（含subject）
            for dimension in ['subject', 'literal', 'usage', 'associative', 'functionality']:
                text_key = dimension
                vector_key = f'{dimension}_vector'
                
                # 检查是否有有效的文本和向量
                has_text = desc.get(text_key) not in [None, 'null', '']
                has_vector = desc.get(vector_key) is not None
                
                if has_text and has_vector:
                    dim_id = len(getattr(self, f'{dimension}_paths'))
                    getattr(self, f'{dimension}_paths').append(path)
                    getattr(self, f'{dimension}_descriptions').append(desc[text_key])
                    getattr(self, f'{dimension}_vectors').append(desc[vector_key])
                    getattr(self, f'{dimension}_id_map')[dim_id] = original_id
        
        # 打印统计信息
        print(f"\nDimensional data built:")
        print(f"  Total assets: {len(self.all_paths)}")
        print(f"  Subject entries: {len(self.subject_descriptions)}")
        print(f"  Literal entries: {len(self.literal_descriptions)}")
        print(f"  Usage entries: {len(self.usage_descriptions)}")
        print(f"  Associative entries: {len(self.associative_descriptions)}")
        print(f"  Functionality entries: {len(self.functionality_descriptions)}")
    
    def build_unified_index(self, username: str, index_type: str = "hnsw"):
        """构建统一的索引"""
        
        descriptions = self.parse_unified_descriptions(username)
        if not descriptions:
            raise ValueError(f"No valid descriptions found for user: {username}")
        
        print("\nBuilding dimensional data...")
        self.build_dimensional_data(descriptions)
        
        # 为每个维度构建索引（含subject）
        dimensions = ['subject', 'literal', 'usage', 'associative', 'functionality']
        embedding_dim = None
        
        for dimension in dimensions:
            vectors = getattr(self, f'{dimension}_vectors')
            
            if not vectors:
                print(f"No {dimension} vectors found, skipping")
                continue
            
            print(f"\nBuilding {dimension} index with {len(vectors)} vectors...")
            
            embeddings = np.array(vectors, dtype=np.float32)
            
            if embedding_dim is None:
                embedding_dim = embeddings.shape[1]
            elif embedding_dim != embeddings.shape[1]:
                print(f"Warning: Dimension mismatch for {dimension}")
                continue
            
            index = self.build_faiss_index(embeddings, index_type)
            setattr(self, f'{dimension}_index', index)
            print(f"✓ {dimension} index built successfully")
        
        # 保存元数据
        self.metadata = {
            "model_name": "server-computed-vectors",
            "model_type": "unified-5d",  # 更新模型类型
            "index_type": index_type,
            "total_items": len(descriptions),
            "subject_items": len(self.subject_descriptions),
            "literal_items": len(self.literal_descriptions),
            "usage_items": len(self.usage_descriptions),
            "associative_items": len(self.associative_descriptions),
            "functionality_items": len(self.functionality_descriptions),
            "embedding_dim": embedding_dim or 0
        }
        
        print(f"\n✓ Unified index built with embedding dim: {embedding_dim}")
    
    def build_faiss_index(self, embeddings: np.ndarray, index_type: str = "hnsw") -> faiss.Index:
        """构建单个FAISS索引"""
        d = embeddings.shape[1]
        
        if index_type == "flat":
            index = faiss.IndexFlatIP(d)
        elif index_type == "hnsw":
            index = faiss.IndexHNSWFlat(d, 32, faiss.METRIC_INNER_PRODUCT)
            index.hnsw.efConstruction = 200
        else:
            raise ValueError(f"Unsupported index type: {index_type}")
        
        # 不归一化，保留向量模长以反映term数量（如果term较多，归一化会带来一个系数，降低匹配的得分）
        index.add(embeddings)
        
        return index
    
    def save_index(self, output_dir: Path):
        """保存五维度索引和元数据"""
        output_dir.mkdir(parents=True, exist_ok=True)
        
        # 保存索引文件（含subject）
        for dimension in ['subject', 'literal', 'usage', 'associative', 'functionality']:
            index = getattr(self, f'{dimension}_index')
            if index is not None:
                index_file = output_dir / f"{dimension}_index.bin"
                faiss.write_index(index, str(index_file))
                print(f"✓ Saved {dimension}_index.bin")
        
        # 保存元数据
        metadata = {**self.metadata}
        
        # 添加各维度的数据
        for dimension in ['subject', 'literal', 'usage', 'associative', 'functionality']:
            metadata[f'{dimension}_paths'] = getattr(self, f'{dimension}_paths')
            metadata[f'{dimension}_descriptions'] = getattr(self, f'{dimension}_descriptions')
            metadata[f'{dimension}_id_map'] = getattr(self, f'{dimension}_id_map')
        
        metadata['all_paths'] = self.all_paths
        metadata['all_descriptions'] = self.all_descriptions
        
        with open(output_dir / "metadata.json", 'w', encoding='utf-8') as f:
            json.dump(metadata, f, ensure_ascii=False, indent=2)
        
        print(f"\n✓ Unified index saved to {output_dir}")


def build_unified_index(username: str, index_dir: Path):
    """构建统一索引的主函数，调用UnifiedIndexBuilder类中的build_unified_index方法"""
    builder = UnifiedIndexBuilder()
    
    try:
        builder.build_unified_index(username, index_type="hnsw")
    except Exception as e:
        print(f"Error building unified index: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    builder.save_index(index_dir)
    
    print("\n" + "=" * 70)
    print("✓ Unified index building completed successfully")
    print("=" * 70)
    return True


def build_index_direct(username: str):
    try:
        # 延迟导入避免循环依赖
        from .asset_cache_manager import AssetCacheManager
        
        # 获取缓存管理器单例
        cache_manager = AssetCacheManager()
        user_root_dir = Path(cache_manager.get_user_root_dir(username))
        print("=" * 70)
        print("Unified 4D Index Building System")
        print("=" * 70)
        print(f"Username: {username}")
        print(f"User root directory: {user_root_dir}")
        print("=" * 70)
        
        success = build_unified_index(username, Path(cache_manager.get_user_index_dir(username)))
        
        return success
        
    except RuntimeError as e:
        print(f"Error: AssetCacheManager not initialized: {e}")
        return False
    except Exception as e:
        print(f"Error in build_index_direct: {e}")
        import traceback
        traceback.print_exc()
        return False
