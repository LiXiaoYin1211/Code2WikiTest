#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import asyncio
import numpy as np
from typing import List, Optional, Dict
from sentence_transformers import SentenceTransformer
from .SingletonMeta import SingletonMeta

class TextEncoder(metaclass=SingletonMeta):

    def __init__(self):
        self.model_name = "Qwen/Qwen3-Embedding-0.6B"#"BAAI/bge-large-en-v1.5"
        print(f"[TextEncoding] Loading embedding model: {self.model_name}")
        self.embedding_model = SentenceTransformer(self.model_name)
        self._encoding_lock = asyncio.Lock()
        print(f"[TextEncoding] Model loaded successfully")

    # 编码单个str
    async def encode_text(self, text: str, is_query: bool = False) -> List[float]:
        if not text:
            return []
        
        # Qwen3-Embedding模型不需要特殊前缀，直接编码原始文本
        # is_query参数保留用于未来可能的扩展
        
        async with self._encoding_lock:
            embeddings = await asyncio.to_thread(
                self.embedding_model.encode,
                [text],
                convert_to_numpy=True,
                normalize_embeddings=True
            )
            return embeddings[0].tolist()
    
    def encode_text_sync(self, text: str, is_query: bool = False) -> List[float]:
        if not text:
            return []
        
        # Qwen3-Embedding模型不需要特殊前缀，直接编码原始文本
        # is_query参数保留用于未来可能的扩展
        
        embeddings = self.embedding_model.encode([text], convert_to_numpy=True, normalize_embeddings=True)
        return embeddings[0].tolist()
    
    # 编码单个str或斜杠分隔的terms，返回原始term向量字典（用于term-to-term rerank）
    async def encode_terms_individually_dict(self, terms: str, is_query: bool = False) -> Dict[str, List[float]]:
        """
        对包含斜杠的terms进行分割编码，返回每个term的独立向量字典
        
        Args:
            terms: 包含斜杠分隔的terms字符串，如 "seat; thing to sit on"
            is_query: 是否为查询模式
            
        Returns:
            字典 {term_name: vector}，如 {"seat": [...], "thing to sit on": [...]}
        """
        if not terms:
            return {}
        
        # 按斜杠分割terms
        term_parts = [part.strip() for part in terms.split('/') if part.strip()]
        
        if not term_parts:
            return {}
        
        print(f"[TextEncoding] Processing {len(term_parts)} term parts individually: {term_parts}")
        print(f"[TextEncoding] DEBUG - Each term repr: {[repr(t) for t in term_parts]}")
        
        # 批量编码多个terms
        async with self._encoding_lock:
            embeddings = await asyncio.to_thread(
                self.embedding_model.encode,
                term_parts,
                convert_to_numpy=True,
                normalize_embeddings=True
            )
        
        # 构建字典
        result = {}
        for i, term in enumerate(term_parts):
            result[term] = embeddings[i].tolist()
        
        return result
    
    # 编码单个str或斜杠分隔的terms
    # TODO: 改名，明确是编码Query的Terms并求平均，同时和encode_result_description一样支持3类输入
    async def encode_terms_with_split(self, terms: str | List[str], is_query: bool = False) -> List[float]:
        """
        对包含斜杠的terms进行分割编码，然后直接相加（模型已自动归一化）
        
        Args:
            terms: 包含斜杠分隔的terms字符串，如 "air conditioner stand"
            is_query: 是否为查询模式
            
        Returns:
            相加后的向量
        """
        if not terms:
            return []
        
        if isinstance(terms, list):
            # 处理字符串列表
            term_parts = [str(item).strip() for item in terms if str(item).strip()]
        elif isinstance(terms, str):
            # 处理字符串（包括斜杠分隔的情况）
            term_parts = [part.strip() for part in terms.split('/') if part.strip()]
        else:
            # 其他类型转换为字符串处理
            term_parts = [str(terms).strip()]
        
        if not term_parts:
            return []
        
        print(f"[TextEncoding] Processing {len(term_parts)} term parts: {term_parts}")
        
        # 如果只有一个term，直接编码
        if len(term_parts) == 1:
            return await self.encode_text(term_parts[0], is_query)
        
        # 批量编码多个terms
        # Qwen3-Embedding模型不需要特殊前缀，直接编码原始文本
        all_texts = term_parts
        
        async with self._encoding_lock:
            embeddings = await asyncio.to_thread(
                self.embedding_model.encode,
                all_texts,
                convert_to_numpy=True,
                normalize_embeddings=True
            )
        
        # 求均值
        sum_vector = np.sum(embeddings, axis=0).astype(np.float32)
        print(f"[TextEncoding] Summed {len(term_parts)} vectors for terms: {terms}")
        
        return sum_vector.tolist()
    
    def encode_terms_with_split_sync(self, terms: str | List[str], is_query: bool = False) -> List[float]:
        """
        同步版本的对包含斜杠的terms进行分割编码，然后直接相加（模型已自动归一化）
        """
        if not terms:
            return []
        
        if isinstance(terms, list):
            # 处理字符串列表
            term_parts = [str(item).strip() for item in terms if str(item).strip()]
        elif isinstance(terms, str):
            # 处理字符串（包括斜杠分隔的情况）
            term_parts = [part.strip() for part in terms.split('/') if part.strip()]
        else:
            # 其他类型转换为字符串处理
            term_parts = [str(terms).strip()]
        
        if not term_parts:
            return []
        
        print(f"[TextEncoding] Processing {len(term_parts)} term parts (sync): {term_parts}")
        
        # 如果只有一个term，直接编码
        if len(term_parts) == 1:
            return self.encode_text_sync(term_parts[0], is_query)
        
        # 批量编码多个terms
        # Qwen3-Embedding模型不需要特殊前缀，直接编码原始文本
        all_texts = term_parts
        
        embeddings = self.embedding_model.encode(all_texts, convert_to_numpy=True, normalize_embeddings=True)
        
        # 直接相加（模型已自动归一化输出）
        sum_vector = np.sum(embeddings, axis=0).astype(np.float32)
        print(f"[TextEncoding] Summed {len(term_parts)} vectors for terms: {terms} (sync)")
        
    # 用于带Username的异步请求，在目前的主流程中未使用
    async def encode_description_parts(self, literal: str, usage: Optional[str], style: Optional[str] = None, scene: Optional[str] = None, associative: Optional[str] = None, subject: Optional[str] = None) -> Dict[str, Optional[List[float]]]:
        result = {
            "literal_vector": None,
            "usage_vector": None, 
            "style_vector": None,
            "scene_vector": None,
            "associative_vector": None,
            "subject_vector": None
        }
        
        # 收集所有需要编码的文本片段
        all_texts = []
        dimension_ranges = {}  # 记录每个维度对应的文本索引范围
        
        # 处理literal维度
        if literal:
            literal_parts = [part.strip() for part in literal.split('/') if part.strip()]
            start_idx = len(all_texts)
            all_texts.extend(literal_parts)
            dimension_ranges["literal"] = (start_idx, len(all_texts))
            print(f"[TextEncoding] Literal dimension: {len(literal_parts)} parts")
            
        # 处理usage维度
        if usage:
            usage_parts = [part.strip() for part in usage.split('/') if part.strip()]
            start_idx = len(all_texts)
            all_texts.extend(usage_parts)
            dimension_ranges["usage"] = (start_idx, len(all_texts))
            print(f"[TextEncoding] Usage dimension: {len(usage_parts)} parts")
            
        # 处理style维度（StaticMesh新增）
        if style:
            style_parts = [part.strip() for part in style.split('/') if part.strip()]
            start_idx = len(all_texts)
            all_texts.extend(style_parts)
            dimension_ranges["style"] = (start_idx, len(all_texts))
            print(f"[TextEncoding] Style dimension: {len(style_parts)} parts")
            
        # 处理scene维度（StaticMesh新增）
        if scene:
            scene_parts = [part.strip() for part in scene.split('/') if part.strip()]
            start_idx = len(all_texts)
            all_texts.extend(scene_parts)
            dimension_ranges["scene"] = (start_idx, len(all_texts))
            print(f"[TextEncoding] Scene dimension: {len(scene_parts)} parts")
            
        # 处理associative维度（AnimSequence保留）
        if associative:
            associative_parts = [part.strip() for part in associative.split('/') if part.strip()]
            start_idx = len(all_texts)
            all_texts.extend(associative_parts)
            dimension_ranges["associative"] = (start_idx, len(all_texts))
            print(f"[TextEncoding] Associative dimension: {len(associative_parts)} parts")
            
        # 处理subject维度
        if subject:
            subject_parts = [part.strip() for part in subject.split('/') if part.strip()]
            start_idx = len(all_texts)
            all_texts.extend(subject_parts)
            dimension_ranges["subject"] = (start_idx, len(all_texts))
            print(f"[TextEncoding] Subject dimension: {len(subject_parts)} parts")
        
        # 批量编码所有文本
        if all_texts:
            print(f"[TextEncoding] Encoding {len(all_texts)} text parts in total...")

            async with self._encoding_lock:
                embeddings = await asyncio.to_thread(
                    self.embedding_model.encode,
                    all_texts,
                    convert_to_numpy=True,
                    normalize_embeddings=True
                )

            # 对每个维度的embeddings直接求和（模型已自动归一化输出）
            for dimension, (start_idx, end_idx) in dimension_ranges.items():
                dimension_embeddings = embeddings[start_idx:end_idx]
                sum_vector = np.sum(dimension_embeddings, axis=0).astype(np.float32)
                result[f"{dimension}_vector"] = sum_vector.tolist()
                print(f"[TextEncoding] {dimension} summed from {end_idx - start_idx} vectors")

        return result

    def encode_description_parts_sync(self, literal: str, usage: Optional[str], style: Optional[str] = None, scene: Optional[str] = None, associative: Optional[str] = None, subject: Optional[str] = None) -> Dict[str, Optional[List[float]]]:
        result = {
            "literal_vector": None,
            "usage_vector": None, 
            "style_vector": None,
            "scene_vector": None,
            "associative_vector": None,
            "subject_vector": None
        }
        
        # 收集所有需要编码的文本片段
        all_texts = []
        dimension_ranges = {}  # 记录每个维度对应的文本索引范围
        
        # 处理literal维度
        if literal:
            literal_parts = [part.strip() for part in literal.split('/') if part.strip()]
            start_idx = len(all_texts)
            all_texts.extend(literal_parts)
            dimension_ranges["literal"] = (start_idx, len(all_texts))
            print(f"[TextEncoding] Literal dimension: {len(literal_parts)} parts")
            
        # 处理usage维度
        if usage:
            usage_parts = [part.strip() for part in usage.split('/') if part.strip()]
            start_idx = len(all_texts)
            all_texts.extend(usage_parts)
            dimension_ranges["usage"] = (start_idx, len(all_texts))
            print(f"[TextEncoding] Usage dimension: {len(usage_parts)} parts")
            
        # 处理style维度（StaticMesh新增）
        if style:
            style_parts = [part.strip() for part in style.split('/') if part.strip()]
            start_idx = len(all_texts)
            all_texts.extend(style_parts)
            dimension_ranges["style"] = (start_idx, len(all_texts))
            print(f"[TextEncoding] Style dimension: {len(style_parts)} parts")
            
        # 处理scene维度（StaticMesh新增）
        if scene:
            scene_parts = [part.strip() for part in scene.split('/') if part.strip()]
            start_idx = len(all_texts)
            all_texts.extend(scene_parts)
            dimension_ranges["scene"] = (start_idx, len(all_texts))
            print(f"[TextEncoding] Scene dimension: {len(scene_parts)} parts")
            
        # 处理associative维度（AnimSequence保留）
        if associative:
            associative_parts = [part.strip() for part in associative.split('/') if part.strip()]
            start_idx = len(all_texts)
            all_texts.extend(associative_parts)
            dimension_ranges["associative"] = (start_idx, len(all_texts))
            print(f"[TextEncoding] Associative dimension: {len(associative_parts)} parts")
            
        # 处理subject维度
        if subject:
            subject_parts = [part.strip() for part in subject.split('/') if part.strip()]
            start_idx = len(all_texts)
            all_texts.extend(subject_parts)
            dimension_ranges["subject"] = (start_idx, len(all_texts))
            print(f"[TextEncoding] Subject dimension: {len(subject_parts)} parts")
        
        # 批量编码所有文本
        if all_texts:
            print(f"[TextEncoding] Encoding {len(all_texts)} text parts in total...")
            embeddings = self.embedding_model.encode(all_texts, convert_to_numpy=True, normalize_embeddings=True)
            
            # 对每个维度的embeddings直接求和（模型已自动归一化输出）
            for dimension, (start_idx, end_idx) in dimension_ranges.items():
                dimension_embeddings = embeddings[start_idx:end_idx]
                sum_vector = np.sum(dimension_embeddings, axis=0).astype(np.float32)
                result[f"{dimension}_vector"] = sum_vector.tolist()
                print(f"[TextEncoding] {dimension} summed from {end_idx - start_idx} vectors")
        
        return result
    
    # 编码结果中所有维度的terms，每个维度的向量求和。支持单个字符串、字符串列表、单个字符串中包含斜杠分隔的多个字符串
    async def encode_result_description(self, result: Dict[str, any]) -> Dict[str, Optional[List[float]]]:
        """
        通用方法，为字典中的每个非空值生成对应的向量
        支持三种输入格式：
        - 单个字符串
        - 字符串列表（List[str]）
        - 单个字符串中包含斜杠分隔的多个字符串
        会对多个文本分别编码后直接相加（模型已自动归一化）
        返回格式：{"key_vector": List[float], ...}
        """
        encoded = {}
        
        # 收集所有需要编码的文本片段
        all_texts = []
        dimension_ranges = {}  # 记录每个维度对应的文本索引范围
        
        for key, value in result.items():
            # 忽略asset_type字段和所有向量字段
            if key == "asset_type" or key.endswith("_vector") or key.endswith("_term_vectors"):
                continue
                
            # 跳过空值
            if not value:
                encoded[f"{key}_vector"] = None
                continue
            
            # 处理不同类型的值
            parts = []
            
            if isinstance(value, list):
                # 处理字符串列表
                parts = [str(item).strip() for item in value if str(item).strip()]
            elif isinstance(value, str):
                # 处理字符串（包括斜杠分隔的情况）
                parts = [part.strip() for part in value.split('/') if part.strip()]
            else:
                # 其他类型转换为字符串处理
                parts = [str(value).strip()]
            
            # 如果没有有效部分，设置为None
            if not parts:
                encoded[f"{key}_vector"] = None
                continue
                
            start_idx = len(all_texts)
            all_texts.extend(parts)
            dimension_ranges[key] = (start_idx, len(all_texts))
            print(f"[TextEncoding] {key} dimension: {len(parts)} parts")
        
        # 批量编码所有文本
        if all_texts:
            print(f"[TextEncoding] Encoding {len(all_texts)} text parts in total...")
            
            async with self._encoding_lock:
                embeddings = await asyncio.to_thread(
                    self.embedding_model.encode,
                    all_texts,
                    convert_to_numpy=True,
                    normalize_embeddings=True
                )
            
            # 对每个维度的embeddings直接求和（模型已自动归一化输出）
            for dimension, (start_idx, end_idx) in dimension_ranges.items():
                dimension_embeddings = embeddings[start_idx:end_idx]
                sum_vector = np.sum(dimension_embeddings, axis=0).astype(np.float32)
                encoded[f"{dimension}_vector"] = sum_vector.tolist()
                print(f"[TextEncoding] {dimension} summed from {end_idx - start_idx} vectors")
        
        return encoded

    def encode_result_description_sync(self, result: Dict[str, any]) -> Dict[str, Optional[List[float]]]:
        """
        同步版本的通用方法，为字典中的每个非空值生成对应的向量
        支持三种输入格式：
        - 单个字符串
        - 字符串列表（List[str]）
        - 单个字符串中包含斜杠分隔的多个字符串
        会对多个文本分别编码后直接相加（模型已自动归一化）
        返回格式：{"key_vector": List[float], ...}
        """
        encoded = {}
        
        # 收集所有需要编码的文本片段
        all_texts = []
        dimension_ranges = {}  # 记录每个维度对应的文本索引范围
        
        for key, value in result.items():
            # 忽略asset_type字段和所有向量字段
            if key == "asset_type" or key.endswith("_vector") or key.endswith("_term_vectors"):
                continue
                
            # 跳过空值
            if not value:
                encoded[f"{key}_vector"] = None
                continue
            
            # 处理不同类型的值
            parts = []
            
            if isinstance(value, list):
                # 处理字符串列表
                parts = [str(item).strip() for item in value if str(item).strip()]
            elif isinstance(value, str):
                # 处理字符串（包括斜杠分隔的情况）
                parts = [part.strip() for part in value.split('/') if part.strip()]
            else:
                # 其他类型转换为字符串处理
                parts = [str(value).strip()]
            
            # 如果没有有效部分，设置为None
            if not parts:
                encoded[f"{key}_vector"] = None
                continue
                
            start_idx = len(all_texts)
            all_texts.extend(parts)
            dimension_ranges[key] = (start_idx, len(all_texts))
            print(f"[TextEncoding] {key} dimension: {len(parts)} parts")
        
        # 批量编码所有文本
        if all_texts:
            print(f"[TextEncoding] Encoding {len(all_texts)} text parts in total...")
            embeddings = self.embedding_model.encode(all_texts, convert_to_numpy=True, normalize_embeddings=True)
            
            # 对每个维度的embeddings直接求和（模型已自动归一化输出）
            for dimension, (start_idx, end_idx) in dimension_ranges.items():
                dimension_embeddings = embeddings[start_idx:end_idx]
                sum_vector = np.sum(dimension_embeddings, axis=0).astype(np.float32)
                encoded[f"{dimension}_vector"] = sum_vector.tolist()
                print(f"[TextEncoding] {dimension} summed from {end_idx - start_idx} vectors")
        
        return encoded
    
    # TODO: 和encode_result_description做整合，只做一次embedding
    async def encode_terms_individually(self, result: Dict[str, any]) -> Dict[str, Optional[Dict[str, List[float]]]]:
        """
        为每个维度的每个term生成独立的向量（用于细粒度reranker）
        
        Args:
            result: 包含各维度文本的字典，如 {"subject": "chair; seat", "literal": "wooden; brown"}
            
        Returns:
            格式：{
                "subject_term_vectors": {"chair": [0.1, ...], "seat": [0.2, ...]},
                "literal_term_vectors": {"wooden": [0.3, ...], "brown": [0.4, ...]},
                ...
            }
        """
        encoded = {}
        
        # 收集所有需要编码的文本片段
        all_texts = []
        dimension_term_map = {}  # {dimension: [(term, start_idx), ...]}
        
        for key, value in result.items():
            # 忽略asset_type字段和所有向量字段
            if key == "asset_type" or key.endswith("_vector") or key.endswith("_term_vectors"):
                continue
                
            # 跳过空值
            if not value:
                encoded[f"{key}_term_vectors"] = None
                continue
            
            # 处理不同类型的值，提取terms
            terms = []
            
            if isinstance(value, list):
                terms = [str(item).strip() for item in value if str(item).strip()]
            elif isinstance(value, str):
                terms = [part.strip() for part in value.split('/') if part.strip()]
            else:
                terms = [str(value).strip()]
            
            if not terms:
                encoded[f"{key}_term_vectors"] = None
                continue
            
            # 记录每个term的位置
            term_indices = []
            for term in terms:
                start_idx = len(all_texts)
                all_texts.append(term)
                term_indices.append((term, start_idx))
            
            dimension_term_map[key] = term_indices
            print(f"[TextEncoding] {key} dimension: {len(terms)} individual terms")
        
        # 批量编码所有文本
        if all_texts:
            print(f"[TextEncoding] Encoding {len(all_texts)} individual terms...")
            
            async with self._encoding_lock:
                embeddings = await asyncio.to_thread(
                    self.embedding_model.encode,
                    all_texts,
                    convert_to_numpy=True,
                    normalize_embeddings=True
                )
            
            # 为每个维度构建term->vector映射
            for dimension, term_indices in dimension_term_map.items():
                term_vectors = {}
                for term, idx in term_indices:
                    term_vectors[term] = embeddings[idx].tolist()
                encoded[f"{dimension}_term_vectors"] = term_vectors
                print(f"[TextEncoding] {dimension}: stored {len(term_vectors)} term vectors")
        
        return encoded
