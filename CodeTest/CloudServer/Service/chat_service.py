#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
聊天服务
处理各种类型的请求：图像分析、蓝图分析、搜索查询分析等
"""

import os
import json
import re
import time
from pathlib import Path
from typing import Dict, Optional
from fastapi import HTTPException

from Base import AssetCaptionRequest, ResponseRetCode, make_response_codes, PromptTemplates, AssetCaptionGenerator
from Base import TextEncoder
from Base import Reranker
from Base import UnifiedSearchSystem
from Base import caption2index
from Base import settings
from Base import StaticMeshAsset, BlueprintAsset, AssetCacheManager

class UserAssetManager:
    """管理用户资产路径和缓存操作"""
    
    def __init__(self, cache_manager: AssetCacheManager):
        self.cache_manager = cache_manager
    
    def get_user_store_root_path(self, username: str) -> str:
        """获取用户存储根路径"""
        return f"./VectorDatabase/{username}"
    
    def get_user_desc_dir_path(self, username: str) -> str:
        """获取用户描述目录路径"""
        return os.path.join(self.get_user_store_root_path(username), settings.DESCRIPTIONS_DIRNAME)

    def get_user_index_dir_path(self, username: str) -> str:
        """获取用户索引目录路径"""
        return os.path.join(self.get_user_store_root_path(username), settings.FAISS_INDEX_DIRNAME)
    
    def get_user_staticmesh_file_path(self, username: str) -> str:
        """获取用户的 StaticMesh 描述文件路径"""
        return self.cache_manager.get_staticmesh_file_path(username)
    
    def get_user_blueprint_file_path(self, username: str) -> str:
        """获取用户的 Blueprint 描述文件路径"""
        return self.cache_manager.get_blueprint_file_path(username)
    
    def save_staticmesh_to_cache(self, username: str, filename: str, asset_data: Dict):
        """保存 StaticMesh 到缓存"""
        static_mesh_asset = StaticMeshAsset(
            path=filename,
            subject=asset_data.get("subject", ""),
            literal=asset_data.get("literal", ""),
            usage=asset_data.get("usage"),
            style=asset_data.get("style"),
            scene=asset_data.get("scene"),
            subject_vector=asset_data.get("subject_vector"),
            literal_vector=asset_data.get("literal_vector"),
            usage_vector=asset_data.get("usage_vector"),
            style_vector=asset_data.get("style_vector"),
            scene_vector=asset_data.get("scene_vector"),
            subject_term_vectors=asset_data.get("subject_term_vectors"),
            literal_term_vectors=asset_data.get("literal_term_vectors"),
            usage_term_vectors=asset_data.get("usage_term_vectors"),
            style_term_vectors=asset_data.get("style_term_vectors"),
            scene_term_vectors=asset_data.get("scene_term_vectors")
        )

        self.cache_manager.add_staticmesh_asset(username, static_mesh_asset)
        self.cache_manager.save_user_cache(username)

    def save_blueprint_to_cache(self, username: str, filename: str, asset_data: Dict):
        """保存Blueprint资产到缓存"""
        blueprint_asset = BlueprintAsset(
            path=filename,
            functionality=asset_data.get("functionality", ""),
            functionality_vector=asset_data.get("functionality_vector")
        )

        self.cache_manager.add_blueprint_asset(username, blueprint_asset)
        self.cache_manager.save_user_cache(username)
    
    def save_anim_to_cache(self, username: str, filename: str, asset_data: Dict):
        """保存动画序列到缓存"""
        ...

class ChatService:
    """主要的聊天服务"""
    
    def __init__(self, asset_caption_service: AssetCaptionGenerator, query_analyzer, text_encoder: TextEncoder, cache_manager: AssetCacheManager, reranker: Reranker,):
        self.asset_caption_service = asset_caption_service
        self.query_analyzer = query_analyzer  # 用于query分析的Instruct模型
        self.text_encoder = text_encoder
        self.reranker = reranker
        self.asset_manager = UserAssetManager(cache_manager)

    async def _ensure_vl_model_loaded(self):
        """确保VL模型已加载（用于资产描述）"""
        if not self.asset_caption_service.is_loaded:
            print("[ChatService] Switching to VL model for asset description...")
            # 先卸载query_analyzer
            if self.query_analyzer.is_loaded:
                await self.query_analyzer.unload_model()
            # 加载VL模型
            await self.asset_caption_service.load_model()
            print("[ChatService] VL model loaded successfully")
    
    async def _ensure_query_analyzer_loaded(self):
        """确保Query Analyzer已加载（用于query分析）"""
        if not self.query_analyzer.is_loaded:
            print("[ChatService] Switching to Instruct model for query analysis...")
            # 先卸载VL模型
            if self.asset_caption_service.is_loaded:
                await self.asset_caption_service.unload_model()
            # 加载query_analyzer
            await self.query_analyzer.load_model()
            print("[ChatService] Query analyzer loaded successfully")

    # 处理对SM的查询分析
    def _parse_natural_language_response(self, response_text: str) -> dict:
        """解析自然语言格式的查询分析响应
        
        期望格式（按固定顺序：subject, literal, usage, style, scene）：
        5. chair; seat
        3. red; wooden
        0. none
        4. modern; minimalist
        3. dining room; indoor
        """
        result = {}
        dimensions = ["subject", "literal", "usage", "style", "scene"]
        
        # 按行分割响应
        lines = response_text.strip().split('\n')
        
        # 过滤空行
        non_empty_lines = [line.strip() for line in lines if line.strip()]
        
        # 按固定顺序解析（subject, literal, usage, associative）
        for idx, dim in enumerate(dimensions):
            if idx >= len(non_empty_lines):
                print(f"[WARNING] Missing line for dimension: {dim}, setting to default (0, null)")
                result[dim] = 0
                result[f"{dim}_terms"] = None
                continue
            
            line = non_empty_lines[idx]
            
            try:
                # 分割分数和terms（用句号分割）
                parts = line.split('.', 1)
                if len(parts) != 2:
                    print(f"[WARNING] Invalid format for {dim}: {line}")
                    result[dim] = 0
                    result[f"{dim}_terms"] = None
                    continue
                
                # 提取分数
                score_str = parts[0].strip()
                score = int(score_str)
                
                # 提取terms
                terms_str = parts[1].strip()
                
                # 调试：显示原始terms字符串（包括不可见字符）
                print(f"[ChatService] DEBUG - Raw terms_str for {dim}: repr={repr(terms_str)}, len={len(terms_str)}")
                
                # 如果是"none"，设置为null
                if terms_str.lower() == "none":
                    terms = None
                else:
                    # 清理terms字符串：移除可能的引号、多余空格等
                    terms = terms_str.strip('"\'').strip()
                    
                    # 调试：显示清理后的terms和分割后的每个term
                    term_parts = [t.strip() for t in terms.split('/') if t.strip()]
                    print(f"[ChatService] DEBUG - Split terms for {dim}: {[repr(t) for t in term_parts]}")
                
                # 添加到结果
                result[dim] = score
                result[f"{dim}_terms"] = terms
                
                print(f"[ChatService] Parsed {dim}: score={score}, terms={terms}")
                
            except (ValueError, IndexError) as e:
                print(f"[WARNING] Failed to parse {dim} from line: {line}, error: {e}")
                result[dim] = 0
                result[f"{dim}_terms"] = None
        
        return result

    def detect_input_type(self, request: AssetCaptionRequest) -> str:
        """检测输入类型"""
        if request.update_asset_finished:
            return "update_asset_finished"

        # 检查是否是搜索分析
        if hasattr(request, 'query_type') and request.query_type == "search_analysis":
            return "search_analysis"
        
        if hasattr(request, 'query_type') and request.query_type == "rerank":
            return "rerank_query"
        
        if hasattr(request, 'query_type') and request.query_type == "chat":
            return "chat"

        # 检查是否是Blueprint代码
        if hasattr(request, 'asset_type') and request.asset_type == "blueprint":
            return "blueprint"

        if hasattr(request, 'asset_type') and request.asset_type == "anim_sequence":
            return "anim_sequence"

        if hasattr(request, 'asset_type') and request.asset_type == "niagara_system":
            return "niagara_system"

        # 检查是否是图像分析
        if request.messages:
            for message in request.messages:
                if message.role == "user" and isinstance(message.content, list):
                    for content in message.content:
                        if hasattr(content, 'type') and content.type == "image_url":
                            return "asset_image"
        
        return "unknown"
    
    # 系统入口，根据输入类型调用不同的处理函数
    async def process_request(self, request: AssetCaptionRequest):
        """处理不同类型的请求"""
        input_type = self.detect_input_type(request)
        print(f"Start Process, input type: {input_type}")
        
        if input_type == "asset_image":
            return await self.process_asset_image(request)
        elif input_type == "anim_sequence":
            return await self.process_anim_sequence(request)
        elif input_type == "niagara_system":
            return await self.process_niagara_system(request)
        elif input_type == "blueprint":
            return await self.process_blueprint(request)
        elif input_type == "search_analysis":
            return await self.process_search_query(request)
        elif input_type == "update_asset_finished":
            return await self.update_user_asset_finished(request)
        elif input_type == "rerank_query":
            return await self.process_rerank_query(request)
        elif input_type == "chat":
            return await self.process_chat(request)
        else:
            raise HTTPException(status_code=400, detail="Unsupported request type")

    # 提取查询类型和文本
    def extract_query_type(self, query_text: str) -> tuple[str, str]:
        """提取查询类型和文本, type: text, :前后可以有空格。"""
        """对于type，静态网格体可以是SM、StaticMesh、物体/sm，蓝图可以是BP、Blueprint、蓝图，动画可以是Anim、Animation、动画"""
        
        # 定义类型映射
        type_mappings = {
            # 静态网格体类型
            'SM': 'STATICMESH',
            'sm': 'STATICMESH',
            'Sm': 'STATICMESH',
            'StaticMesh': 'STATICMESH', 
            '物体': 'STATICMESH',

            # 蓝图类型
            'BP': 'BLUEPRINT',
            'Blueprint': 'BLUEPRINT',
            '蓝图': 'BLUEPRINT',
            # 动画类型
            'Anim': 'ANIMATION',
            'Animation': 'ANIMATION',
            '动画': 'ANIMATION',
            # 粒子系统
            'Niagara': 'NIAGARA',
            '粒子': 'NIAGARA',
            '粒子系统': 'NIAGARA',
            'NS': 'NIAGARA',
            'ns': 'NIAGARA'
        }
        
        # 默认查询类型和文本
        default_type = None
        actual_query_text = query_text.strip()
        
        # 检查是否包含类型前缀
        for type_key, type_value in type_mappings.items():
            # 检查格式 "type_key: query_text" 或 "type_key : query_text"

            pattern1 = f"{type_key}:"
            pattern2 = f"{type_key} :"
            
            if query_text.startswith(pattern1):
                # 提取查询文本（去掉类型前缀和冒号）
                actual_query_text = query_text[len(pattern1):].strip()
                return type_value, actual_query_text
            elif query_text.startswith(pattern2):
                # 提取查询文本（去掉类型前缀和冒号）
                actual_query_text = query_text[len(pattern2):].strip()
                return type_value, actual_query_text
        
        # 如果没有找到类型前缀，返回默认类型和原始查询文本
        return default_type, actual_query_text

    # 响应搜索查询
    async def process_search_query(self, request: AssetCaptionRequest):
        """返回示例：
        "content": {
            "type": "ANIMATION",
            "key_terms": "character retreats, rolls, then counterattacks",
            "dimension_datas": {
                "literal" : "character retreats, rolls, then counterattacks",
                "action" : "retreats and rolls and counterattacks",
                "subject" : null,
            }
            "scores" : {
                "literal": 5,
                ...
            },
            "vectors": {
                "query": [...],
                "literal" : [...] ,
                "action" : [...] ,
                "subject" : [...]
            }
        }
        """
        # 确保query_analyzer已加载
        await self._ensure_query_analyzer_loaded()

        if (not request.query_content):
            print(f"[ChatService] No query content")
            return {"key_terms": "", "dimension_datas": None, "scores": None, "vectors": None}

        query_text = request.query_content.query_text
        print(f"[ChatService] Processing unified search query: {query_text}")
        
        # 记录整体开始时间
        total_start_time = time.time()
        
        asset_type, actual_query_text = self.extract_query_type(query_text)

        print(f"[ChatService] Extracted asset type: {asset_type}, actual query text: {actual_query_text}")
        
        # 使用统一的Prompt
        if (asset_type == "STATICMESH"):
            prompt_start_time = time.time()
            prompt = PromptTemplates.get_staticmesh_query_analysis_prompt(actual_query_text)
            prompt_end_time = time.time()
            print(f"[ChatService] Prompt构建用时: {prompt_end_time - prompt_start_time:.4f}s")
        elif (asset_type == "ANIMATION"):
            prompt = PromptTemplates.get_animsequence_query_analysis_prompt(actual_query_text)
        elif (asset_type == "BLUEPRINT"):
            prompt = PromptTemplates.get_blueprint_query_analysis_prompt(actual_query_text)
        elif (asset_type == "NIAGARA"):
            prompt = PromptTemplates.get_niagara_query_analysis_prompt(actual_query_text)
        else:
            prompt = PromptTemplates.get_unified_query_analysis_prompt(asset_type, actual_query_text)
        
        # 指定类型时由于Prompt不同，分开处理
        if asset_type == "STATICMESH":
                # 调用Query Analyzer
            llm_start_time = time.time()
            full_response_text = await self.query_analyzer.analyze_query(
                prompt=prompt,
                max_tokens=request.max_tokens,  # 增加到256以支持多维度JSON响应
                temperature=request.temperature
            )
            llm_end_time = time.time()
            llm_duration = llm_end_time - llm_start_time
            print(f"[ChatService] LLM调用用时: {llm_duration:.4f}s")
            
            # 解析自然语言格式的响应
            try:
                print(f"[ChatService] Raw Response: \n{full_response_text}\n")
                parse_start_time = time.time()
                analysis_result = self._parse_natural_language_response(full_response_text)
                parse_end_time = time.time()
                print(f"[ChatService] 响应解析用时: {parse_end_time - parse_start_time:.4f}s")
                print(f"[ChatService] Parsed analysis result: {json.dumps(analysis_result, ensure_ascii=False)}")
                
                # ========== 多维度联合检索方案 ==========
                # 1. 提取各维度的评分和search_terms
                dimension_extract_start = time.time()
                dimensions = ["subject", "literal", "usage", "style", "scene"]
                dimension_datas = {}
                scores = {}
                
                for dim in dimensions:
                    score = analysis_result.get(dim, 0)
                    # 主体属性最重要，乘以系数
                    if dim == "subject":
                        score = score * 1.5
                        
                    terms = analysis_result.get(f"{dim}_terms", None)
                    
                    # 只保留非零评分的维度
                    if score > 0 and terms:
                        dimension_datas[dim] = terms
                        scores[dim] = score
                
                dimension_extract_end = time.time()
                print(f"[ChatService] 维度提取用时: {dimension_extract_end - dimension_extract_start:.4f}s")
                print(f"[ChatService] Multi-dimension analysis:")
                for dim, data in dimension_datas.items():
                    print(f"  - {dim}: score={scores[dim]}, terms='{data}'")
                
                # 3. 构建返回结果（使用process_search_query_AN的格式）
                key_terms = actual_query_text
                
                result = {
                    "type": "staticmesh",
                    "key_terms": key_terms,
                    "dimension_datas": dimension_datas,
                    "scores": scores
                }

                # 4. 编码向量
                if request.include_vectors:
                    encode_start_time = time.time()
                    vectors = {}
                    term_vectors = {}  # 新增：原始term向量字典
                    
                    # 编码query向量（平均向量，用于FAISS检索）
                    query_encode_start = time.time()
                    query_vector = await self.text_encoder.encode_terms_with_split(key_terms, is_query=True)
                    query_encode_end = time.time()
                    vectors["query"] = query_vector
                    print(f"[ChatService]   - query向量编码: {query_encode_end - query_encode_start:.4f}s")
                    
                    # 为每个维度编码向量
                    for dim, data in dimension_datas.items():
                        if data:
                            # 编码平均向量（用于FAISS检索）
                            dim_encode_start = time.time()
                            dim_vector = await self.text_encoder.encode_terms_with_split(data, is_query=True)
                            dim_encode_end = time.time()
                            vectors[dim] = dim_vector
                            
                            # 编码原始term向量字典（用于term-to-term rerank）
                            term_dict_start = time.time()
                            dim_term_dict = await self.text_encoder.encode_terms_individually_dict(data, is_query=True)
                            term_dict_end = time.time()
                            term_vectors[dim] = dim_term_dict
                            
                            print(f"[ChatService]   - {dim}向量编码: avg={dim_encode_end - dim_encode_start:.4f}s, terms={term_dict_end - term_dict_start:.4f}s ({len(dim_term_dict)} terms)")
                    
                    result["vectors"] = vectors
                    result["term_vectors"] = term_vectors  # 新增：原始term向量字典
                    encode_end_time = time.time()
                    print(f"[ChatService] 向量编码总用时: {encode_end_time - encode_start_time:.4f}s")
                
                total_end_time = time.time()
                total_duration = total_end_time - total_start_time
                
                # 计算未统计时间
                accounted_time = (prompt_end_time - prompt_start_time) + llm_duration + \
                                (parse_end_time - parse_start_time) + \
                                (dimension_extract_end - dimension_extract_start)
                if request.include_vectors:
                    accounted_time += (encode_end_time - encode_start_time)
                unaccounted_time = total_duration - accounted_time
                
                print(f"[ChatService] ===== Query处理时间统计 =====")
                print(f"[ChatService] 总用时: {total_duration:.4f}s")
                print(f"[ChatService]   - Prompt构建: {prompt_end_time - prompt_start_time:.4f}s")
                print(f"[ChatService]   - LLM调用: {llm_duration:.4f}s")
                print(f"[ChatService]   - 响应解析: {parse_end_time - parse_start_time:.4f}s")
                print(f"[ChatService]   - 维度提取: {dimension_extract_end - dimension_extract_start:.4f}s")
                if request.include_vectors:
                    print(f"[ChatService]   - 向量编码: {encode_end_time - encode_start_time:.4f}s")
                print(f"[ChatService]   - 未统计时间: {unaccounted_time:.4f}s")
                print(f"[ChatService] STATICMESH analysis completed:")
                print(f"  - key_terms: '{key_terms}'")
                print(f"  - dimension_datas: {result['dimension_datas']}")
                print(f"  - scores: {result['scores']}")
                
            except (ValueError, Exception) as e:
                print(f"[WARNING] Failed to parse STATICMESH search query analysis: {e}")
                key_terms = actual_query_text
                result = {"key_terms": key_terms, "dimension_datas": None, "scores": None, "vectors": None}
        elif asset_type == "ANIMATION":
            full_response_text = await self.query_analyzer.analyze_query(
                prompt=prompt,
                max_tokens=request.max_tokens,
                temperature=request.temperature,
                with_system=False
            )
            
            answer_start = full_response_text.rfind('```json', 0, len(full_response_text))
            answer_text = full_response_text[answer_start + 7 : len(full_response_text)]
            # print(f"[ChatService] Full Response Text: {answer_text}")

            # 提取JSON
            try:
                end_index = full_response_text.rfind('}')
                start_index = full_response_text.rfind('{', 0, end_index)
                
                if start_index == -1 or end_index == -1:
                    raise ValueError("Could not find JSON in response")
                
                json_string = full_response_text[start_index : end_index + 1]
                print(f"[ChatService] Extracted JSON: {json_string}")
                
                analysis_result = json.loads(json_string)
                
                # 变量名统一
                key_terms = actual_query_text
                    
            except (json.JSONDecodeError, ValueError) as e:
                print(f"[WARNING] Failed to parse search query analysis: {e}")
                key_terms = query_text
            
            # 构建返回结果
            result = {
                "type": "animation",
                "key_terms": key_terms
            }

            # 填充dimension_datas
            dimension_datas = {}
            action = analysis_result.get("动作", "无")
            action = action if action!="无" else ""
            action_target = analysis_result.get("动作对象", "无")
            action_target = action_target if action_target!="无" else ""
            #result["actions"] = None
            dimension_datas["literal"] = action + action_target
            dimension_datas["literal"] = dimension_datas["literal"] if dimension_datas["literal"]!="" else None
            subject = analysis_result.get("动画主体", "无")
            if subject in ["character", "player", "角色", "玩家", "无"]:
                subject = None
            dimension_datas["subject"] = subject
            result["dimension_datas"] = dimension_datas

            #填充scores
            scores = {}
            if (dimension_datas["literal"] is not None):
                scores["literal"] = 1.0
            if (dimension_datas["subject"] is not None):
                scores["subject"] = 3.0
            result["scores"] = scores

            # 编码向量（使用is_query=True）
            if request.include_vectors:
                vectors = {}
                query_vector = await self.text_encoder.encode_terms_with_split(result["key_terms"], is_query=True)
                vectors["query"] = query_vector
                literal_vector = await self.text_encoder.encode_terms_with_split(dimension_datas["literal"], is_query=True)
                vectors["literal"] = literal_vector
                subject_vector = await self.text_encoder.encode_terms_with_split(dimension_datas["subject"], is_query=True)
                vectors["subject"] = subject_vector
                result["vectors"] = vectors

        elif asset_type == "NIAGARA":
            full_response_text = await self.query_analyzer.analyze_query(
                prompt=prompt,
                max_tokens=request.max_tokens, 
                temperature=request.temperature
            )
            
            # 解析自然语言格式的响应
            try:
                print(f"[ChatService] Raw Response: \n{full_response_text}\n")
                # response包括3组，每组三行：
                # 特效内容:[特效内容输出]
                # 物体类型:[物体类型输出]
                # 运动趋势:[物体运动趋势输出]
                # 提取出来每组的结果到一个数组中，放置到dimension_datas中的subject和movement字段
                # scores为subject2, movement1
                # 向量化时，query用key_terms，subject和movement字段包括3个求出来的向量List
                
                # 解析响应文本
                captions = []
                captions_eng = []
                subjects = []
                tags = []

                # 按行解析响应
                lines = full_response_text.strip().split('\n')
                i = 0
                while i < len(lines):
                    line = lines[i].strip()
                    
                    # 检查是否是物体类型行

                    if line.startswith('Caption'):
                        # 这样就可以鲁棒的处理中文或英文冒号
                        caption_value = line.replace('Caption', '')[1:].strip()
                        if caption_value:
                            captions.extend(caption_value.split('/'))
                        
                        if i + 1 < len(lines) and lines[i + 1].strip().startswith('Caption_Eng'):
                            caption_eng_line = lines[i + 1].strip()
                            caption_eng_value = caption_eng_line.replace('Caption_Eng', '')[1:].strip()
                            if caption_eng_value:
                                captions_eng.extend(caption_eng_value.split('/'))
                            i += 1  

                        # 检查下一行是否是运动趋势
                        if i + 1 < len(lines) and lines[i + 1].strip().startswith('Subject'):
                            subject_line = lines[i + 1].strip()
                            subject_value = subject_line.replace('Subject', '')[1:].strip()
                            if subject_value:
                                subjects.extend(subject_value.split('/'))
                            i += 1  
                    
                        if i + 1 < len(lines) and lines[i + 1].strip().startswith('Tags'):
                            tags_line = lines[i + 1].strip()
                            tags_value = tags_line.replace('Tags', '')[1:].strip()
                            if tags_value:
                                tags.extend(tags_value.split('/'))
                            i += 1  

                    i += 1
                
                # 构建维度数据
                dimension_datas = {
                    "caption": captions,
                    "caption_eng": captions_eng,
                    "subject": subjects,
                    "tags": tags
                }
                
                # 设置分数
                scores = {
                    "caption": 3,
                    "subject": 1,
                    "tags": 1
                }

                # 3. 构建返回结果（使用process_search_query_AN的格式）
                key_terms = captions[0]
                
                result = {
                    "type": "niagara",
                    "key_terms": key_terms,
                    "dimension_datas": dimension_datas,
                    "scores": scores
                }

                # 4. 编码向量
                if request.include_vectors:
                    vectors = {}
                    query_vector = await self.text_encoder.encode_terms_with_split(key_terms, is_query=True)
                    vectors["query"] = query_vector
                    
                    # 为每个维度编码向量
                    for dim, data in dimension_datas.items():
                        if data:
                            # 对于caption, subject和movement维度，分别对每个元素进行编码，归一化后取平均得到最终向量
                            dim_vector = await self.text_encoder.encode_terms_with_split(data, is_query=True)
                            vectors[dim] = dim_vector
                    
                    result["vectors"] = vectors
                
                print(f"[ChatService] NIAGARA analysis completed:")
                print(f"  - key_terms: '{key_terms}'")
                print(f"  - dimension_datas: {result['dimension_datas']}")
                print(f"  - scores: {result['scores']}")
                
            except (ValueError, Exception) as e:
                print(f"[WARNING] Failed to parse NIAGARA search query analysis: {e}")
                key_terms = actual_query_text
                result = {"key_terms": key_terms, "dimension_datas": None, "scores": None, "vectors": None}
        else:
            full_response_text = await self.query_analyzer.analyze_query(
                prompt=prompt,
                max_tokens=request.max_tokens,
                temperature=request.temperature,
                with_system=False
            )
            
            answer_start = full_response_text.rfind('```json', 0, len(full_response_text))
            answer_text = full_response_text[answer_start + 7 : len(full_response_text)]
            # print(f"[ChatService] Full Response Text: {answer_text}")

            # 提取JSON
            try:
                end_index = full_response_text.rfind('}')
                start_index = full_response_text.rfind('{', 0, end_index)
                
                if start_index == -1 or end_index == -1:
                    raise ValueError("Could not find JSON in response")
                
                json_string = full_response_text[start_index : end_index + 1]
                print(f"[ChatService] Extracted JSON: {json_string}")
                
                analysis_result = json.loads(json_string)
                
                # 变量名统一
                key_terms = actual_query_text
                    
            except (json.JSONDecodeError, ValueError) as e:
                print(f"[WARNING] Failed to parse search query analysis: {e}")
                key_terms = query_text
            
            # 构建返回结果
            result = {
                "key_terms": key_terms,
                "dimension_datas": analysis_result,
                "scores": None,
                "vectors": None
            }
        if request.username:
            # 执行搜索
            user_search_system = UnifiedSearchSystem(index_dir=self.asset_manager.get_user_index_dir_path(username=request.username))
            path_results = user_search_system.search_with_analysis(result["key_terms"], result["category"], result["query_vector"])
            print(f"[ChatService] Unified search analysis result: {path_results}")

        return result

    # 暂未使用
    async def update_user_asset_finished(self, request: AssetCaptionRequest):
        """在用户完成会话时保存其资产缓存到文件"""
        username = request.username
        
        if not username:
            return make_response_codes(ResponseRetCode.MISS_USER_NAME)

        print(f"[ChatService] Saving asset cache for user: {username}")
        self.cache_manager.save_user_cache(username)

        # 构建索引
        success = caption2index.build_index_direct(username)
        
        if success:
            print(f"[ChatService] Index built successfully for user: {username}")
            return make_response_codes(ResponseRetCode.SUCCESS) 
        else:
            print(f"[ChatService] Failed to build index for user: {username}")
            return make_response_codes(ResponseRetCode.FAIL_BUILD_INDEX)

    async def process_rerank_query(self, request: AssetCaptionRequest):
        if (not request.query_content):
            print(f"[ChatService] No query content")
            return make_response_codes(ResponseRetCode.MISS_QUERY_CONTENT)

        query_text = request.query_content.query_text
        key_terms = request.query_content.key_terms
        asset_type, _ = self.extract_query_type(query_text)
        if key_terms is not None and asset_type is not None:
            if asset_type == "ANIMATION":
                query_text = f"anim_sequence : {key_terms}"
            elif asset_type == "STATICMESH":
                query_text = f"staticmesh : {key_terms}"
            elif asset_type == "BLUEPRINT":
                query_text = f"blueprint : {key_terms}"
            elif asset_type == "NIAGARA":
                query_text = f"niagara_system : {key_terms}"
            else:
                query_text = f"{asset_type} : {key_terms}"
        descriptions = request.query_content.descriptions
        top_k = request.query_content.top_k
        print(f"[ChatService] Rerank query: {query_text}")
        # print(f"[ChatService] Descriptions: {descriptions}")
        print(f"[ChatService] Top k: {top_k}")

        # 检查是否需要使用reranker（根据资产类型）
        use_reranker = True
        use_term_reranker = False  # 是否使用term级别reranker
        
        if asset_type == "STATICMESH" and not settings.ENABLE_RERANKER_FOR_STATICMESH:
            use_reranker = False
            print(f"[ChatService] Reranker disabled for StaticMesh, skipping rerank stage")
        elif asset_type == "STATICMESH" and settings.ENABLE_RERANKER_FOR_STATICMESH:
            # StaticMesh启用reranker时，使用term级别reranker
            use_term_reranker = True
            print(f"[ChatService] Using term-level reranker for StaticMesh")
        elif asset_type == "BLUEPRINT" and not settings.ENABLE_RERANKER_FOR_BLUEPRINT:
            use_reranker = False
            print(f"[ChatService] Reranker disabled for Blueprint, skipping rerank stage")
        elif asset_type == "ANIMATION" and not settings.ENABLE_RERANKER_FOR_ANIMATION:
            use_reranker = False
            print(f"[ChatService] Reranker disabled for Animation, skipping rerank stage")

        # 如果不使用reranker，直接返回原始结果
        if not use_reranker:
            # 解析descriptions，提取path
            try:
                import json
                paths = []
                for desc_str in descriptions[:top_k]:
                    desc_json = json.loads(desc_str)
                    paths.append(desc_json.get('path', ''))
                
                # 返回原始顺序的结果，分数设为1.0（表示未经rerank）
                result = {
                    "scores": [1.0] * len(paths),
                    "paths": paths
                }
                print(f"[ChatService] Returning {len(paths)} results without reranking")
                return result
            except Exception as e:
                print(f"[ChatService] Error parsing descriptions without reranker: {e}")
                return make_response_codes(ResponseRetCode.INTERNAL_ERROR)

        # 记录reranker开始时间
        rerank_start_time = time.time()
        
        # 根据资产类型选择reranker
        if use_term_reranker:
            # StaticMesh的rerank在UE5本地执行，服务端直接返回原始结果
            print(f"[ChatService] StaticMesh rerank will be performed on UE5 client side, returning original results")
            # 直接返回原始结果，不进行rerank
            rerank_results = [(1.0, path) for path in descriptions]  # 给所有结果相同的分数
        else:
            # 使用传统的BGE reranker（用于Animation、Blueprint等其他资产类型）
            rerank_results = self.reranker.rerank(query_text, descriptions, top_k)
        
        rerank_end_time = time.time()
        rerank_duration = rerank_end_time - rerank_start_time
        
        print(f"[ChatService] Rerank finished, get {len(rerank_results)} results")
        print(f"[ChatService] Reranker stage time: {rerank_duration:.4f}s")
        # 自适应阈值策略 by pzy
        if False:
            if rerank_results:
                scores = [score for score, path in rerank_results]
                print(f"[ChatService] Rerank score results: {scores}")
                
                # 计算得分统计信息
                max_score = scores[0]
                mean_score = sum(scores) / len(scores)
                
                # 检测得分分布模式
                score_gap = max_score - scores[1] if len(scores) > 1 else 0
                
                print(f"[ChatService] Score statistics - Max: {max_score:.4f}, Mean: {mean_score:.4f}, Gap: {score_gap:.4f}")
                
                # 自适应阈值策略
                if score_gap > 0.5:  # 如果第1名和第2名差距超过0.5
                    # 说明有明显的"最佳答案"，使用严格阈值
                    threshold = max(0.5, max_score * 0.7)
                    print(f"[ChatService] Detected clear winner, using strict threshold: {threshold:.4f}")
                elif max_score > 0.8:  # 如果最高分超过0.8
                    # 高质量结果，使用中等阈值
                    threshold = mean_score * 0.1
                    print(f"[ChatService] High quality results, using medium threshold: {threshold:.4f}")
                else:
                    # 一般质量结果，使用宽松阈值
                    threshold = mean_score * 0.01
                    print(f"[ChatService] Normal quality results, using loose threshold: {threshold:.4f}")
                
                # 过滤
                filtered_results = [result for result in rerank_results if result[0] >= threshold]
                
                # 保底机制：至少保留1个结果
                if not filtered_results and rerank_results:
                    filtered_results = [rerank_results[0]]
                    print(f"[ChatService] No results passed threshold, keeping top 1")
                
                print(f"[ChatService] After adaptive filtering: {len(filtered_results)} results retained")
                rerank_results = filtered_results
            print(f"[ChatService] Rerank score results: {[score for score, path in rerank_results]}")
        # 严格阈值策略 by cxb，在动画测试良好
        else:
            max_score = rerank_results[0][0]
            score_threshold = max(max_score * 0.9, 0.5)
            rerank_results = [result for result in rerank_results if result[0] >= score_threshold]
            print(f"[ChatService] Path results : {[path for score, path in rerank_results]}")

        result = {
            "scores": [score for score, path in rerank_results],
            "paths": [path for score, path in rerank_results]
        }
        return result 

    async def process_chat(self, request: AssetCaptionRequest):
        """处理聊天消息请求"""
        await self._ensure_query_analyzer_loaded()
        msg_count = len(request.messages) if request.messages else 0
        print(f"[process asset length: {msg_count}]")

        messages = request.messages
        
        # 检查消息是否为空
        if not messages:
            raise HTTPException(status_code=400, detail="No messages provided for chat processing")
        
        print(f"[ChatService] Processing chat request with {msg_count} messages")
        
        try:
            response = await self.query_analyzer.generate_chat_response(messages)
            print(f"[ChatService] Chat response generated successfully")
        except Exception as e:
            print(f"[ERROR] Failed to generate chat response: {e}")
            raise HTTPException(status_code=500, detail=f"Chat response generation failed: {str(e)}")
        
        # 构建result JSON
        result = {
            "response": response,
            "message_count": msg_count,
            "query_type": "chat"
        }
        
        return result

    async def process_asset_image(self, request: AssetCaptionRequest):
        """处理3D资产图像"""
        # 切换到VL模型（如果需要）
        await self._ensure_vl_model_loaded()
        
        # 提取图像数据
        msg_count = len(request.messages) if request.messages else 0
        print(f"[process asset length: {msg_count}]")
        image_base64 = self.asset_caption_service.extract_image_from_messages(request.messages or [])
        if not image_base64:
            raise HTTPException(status_code=400, detail="No image found in request")
        
        # 获取文件名
        filename = request.filename or "unknown"
        
        print(f"[ChatService] Processing asset image, filename: {filename}")
        
        # 生成描述
        response = await self.asset_caption_service.generate_asset_description(
            base64_image=image_base64,
            filename=filename,
            max_tokens=request.max_tokens,
            temperature=request.temperature
        )
        
        print(f"[ChatService] Description response: {response}")

        # 解析结构化描述
        description = self.asset_caption_service.parse_description_response(response)
        
        # 构建基础返回结果
        result = {
            "asset_type": "staticmesh",  # 标记为staticmesh类型
            "subject": description.subject,
            "literal": description.literal,
            "usage": description.usage if description.usage else None,
            "style": description.style if description.style else None,
            "scene": description.scene if description.scene else None
        }

        print(f"[ChatService] Description parsed: {result}")

        # 如果需要向量，进行编码
        if request.include_vectors:
            print(f"[ChatService] Encoding description vectors...")
            
            # 1. 编码各个维度的平均向量（用于FAISS检索）
            vectors = await self.text_encoder.encode_result_description(result)
            result.update(vectors)
            
            print(f"[ChatService] Average vector encoding completed")
            print(f"  - subject_vector: {len(vectors['subject_vector']) if vectors.get('subject_vector') else 0} dims")
            print(f"  - literal_vector: {len(vectors['literal_vector']) if vectors.get('literal_vector') else 0} dims")
            print(f"  - usage_vector: {len(vectors['usage_vector']) if vectors.get('usage_vector') else 0} dims")
            print(f"  - style_vector: {len(vectors['style_vector']) if vectors.get('style_vector') else 0} dims")
            print(f"  - scene_vector: {len(vectors['scene_vector']) if vectors.get('scene_vector') else 0} dims")
            
            # 2. 编码每个term的独立向量（用于细粒度reranker）
            print(f"[ChatService] Encoding term-level vectors for StaticMesh...")
            term_vectors = await self.text_encoder.encode_terms_individually(result)
            result.update(term_vectors)
            
            print(f"[ChatService] Term-level vector encoding completed")
            for key, value in term_vectors.items():
                if value:
                    print(f"  - {key}: {len(value)} terms")
                else:
                    print(f"  - {key}: None")
        
        # 如果上传的资产带有用户名，则保存到用户缓存
        if request.username:
            if request.filename:
                print(f"[ChatService] Request processed for user: {request.username}, saving asset vector {request.filename}")
                self.asset_manager.save_staticmesh_to_cache(request.username, request.filename, result)
            else:
                print(f"[WARNING] Asset filename is None, cannot save user {request.username} asset to cache")

        print(f"[ChatService] Asset image processing completed")

        return result

    async def process_blueprint(self, request: AssetCaptionRequest):
        """处理Blueprint代码 - 简化版（仅功能标签）"""
        # 切换到VL模型（Blueprint分析也使用VL模型）
        await self._ensure_vl_model_loaded()
        
        print(f"[ChatService] Processing Blueprint: {request.filename}")
        
        if not request.blueprint_code:
            raise HTTPException(status_code=400, detail="No blueprint_code provided")
        
        # 截断过长的代码
        max_code_length = 15000
        code_truncated = request.blueprint_code[:max_code_length]
        if len(request.blueprint_code) > max_code_length:
            print(f"[ChatService] Blueprint code truncated from {len(request.blueprint_code)} to {max_code_length} chars")
        
        # 构建提示
        display_name = request.blueprint_name or request.filename or "Unknown"
        prompt = PromptTemplates.get_blueprint_functional_prompt(display_name, code_truncated)
        
        # 调用LLM
        full_response = await self.asset_caption_service.generate_text_response(
            prompt=prompt,
            max_tokens=64,
            temperature=request.temperature
        )
        
        print(f"[ChatService] Raw Blueprint analysis:\n{full_response}")
        
        # 提取JSON
        try:
            end_index = full_response.rfind('}')
            start_index = full_response.rfind('{', 0, end_index)
            
            if start_index == -1 or end_index == -1:
                raise ValueError("Could not find JSON in response")
            
            json_string = full_response[start_index : end_index + 1]
            print(f"[ChatService] Extracted JSON: {json_string}")
            
            analysis_result = json.loads(json_string)
            functionality = analysis_result.get("functionality", "").strip()
            
            if not functionality or functionality.lower() in ['null', 'none', 'unknown']:
                # 降级：从文件名推断
                functionality = f"Blueprint: {display_name}"
                print(f"[WARNING] Empty functionality, using fallback: {functionality}")
                
        except (json.JSONDecodeError, ValueError) as e:
            print(f"[WARNING] Failed to parse Blueprint analysis: {e}")
            functionality = f"Blueprint: {display_name}"
        
        # 构建返回结果（单维度）
        result = {
            "asset_type": "blueprint",  # 标记为blueprint类型
            "functionality": functionality
        }
        
        # 编码向量
        if request.include_vectors:
            print(f"[ChatService] Encoding functionality vector...")
            
            functionality_vector = await self.text_encoder.encode_result_description(result)
            result["functionality_vector"] = functionality_vector
            
            print(f"[ChatService] Blueprint vector encoding completed")
            print(f"  - functionality_vector: {len(functionality_vector)} dims")
        
        # 如果上传的资产带有用户名，则保存到用户缓存
        if request.username:
            if request.filename:
                print(f"[ChatService] Request processed for user: {request.username}, saving blueprint vector {request.filename}")
                self.asset_manager.save_blueprint_to_cache(request.username, request.filename, result)
            else:
                print(f"[WARNING] Blueprint filename is None, cannot save user {request.username} blueprint to cache")

        print(f"[ChatService] Blueprint processing completed")

        return result

    async def process_anim_sequence(self, request: AssetCaptionRequest):
        """处理动画序列"""
        # 切换到VL模型（动画分析使用VL模型）
        await self._ensure_vl_model_loaded()

        images_base64 = self.asset_caption_service.extract_images_from_messages(request.messages)
        if len(images_base64) == 0:
            raise HTTPException(status_code=400, detail="No image found in request")
        
        # 获取文件名
        filename = request.filename or "unknown"
        
        print(f"[ChatService] Processing asset image, filename: {filename}")

        response = await self.asset_caption_service.generate_anim_sequence_description(
            base64_images=images_base64,
            filename=filename,
            max_tokens=request.max_tokens,
            temperature=request.temperature
        )

        result = self.asset_caption_service.parse_anim_sequence_response(response)

        # result = {
        #     "literal": description.literal if description.literal else None,
        #     "usage": description.usage if description.usage else None,
        #     "associative": description.associative if description.associative else None,
        #     "technical": description.technical if description.technical else None
        # }

        if request.include_vectors:
            print(f"[ChatService] Encoding functionality vector...")
            
            anim_vector = await self.text_encoder.encode_result_description(result)
            result.update(anim_vector)
            
            print(f"[ChatService] Anim sequence vector encoding completed")
            # print(f"  - literal_vector: {len(anim_vector['literal_vector']) if anim_vector['literal_vector'] else 0} dims")
            # print(f"  - usage_vector: {len(anim_vector['usage_vector']) if anim_vector['usage_vector'] else 0} dims")
            # print(f"  - associative_vector: {len(anim_vector['associative_vector']) if anim_vector['associative_vector'] else 0} dims")
            # print(f"  - technical_vector: {len(anim_vector['technical_vector']) if anim_vector['technical_vector'] else 0} dims")

        if request.username:
            if request.filename:
                print(f"[ChatService] Request processed for user: {request.username}, saving anim vector {request.filename}")
                self.asset_manager.save_anim_to_cache(request.username, request.filename, result)
            else:
                print(f"[WARNING] Anim filename is None, cannot save user {request.username} anim to cache")
        
        print(f"[ChatService] Animation processing completed")
        
        return result

    async def process_niagara_system(self, request: AssetCaptionRequest):
        """处理Niagara系统"""
        await self._ensure_vl_model_loaded()

        # 获取文件名
        filename = request.filename or "unknown"
        
        print(f"[ChatService] Processing niagara system, filename: {filename}")
        # 从messages中提取imgs的base64数据
        images_base64 = self.asset_caption_service.extract_images_from_messages(request.messages)
            
        # if len(images_base64) == 0:
        #     raise HTTPException(status_code=400, detail="No image found in request")
    
        # 使用VL模型生成Niagara系统描述
        caption, caption_eng, niagara_description = await self.asset_caption_service.generate_niagara_system_description(
            base64_images=images_base64,
            filename=filename,
            max_tokens=request.max_tokens or 256,
            temperature=request.temperature or 0.1
        )
        
        # 解析响应
        result = self.asset_caption_service.parse_niagara_system_response(niagara_description)
        
        # 构建返回结果
        # result = {
        #     "filename": request.filename,
        #     "frame_count": frame_count,
        #     "niagara_description": parsed_response,
        #     "raw_response": niagara_description
        # }

        result["caption"] = caption
        
        if request.include_vectors:
            print(f"[ChatService] Encoding vectors...")
            
            niagara_vector = await self.text_encoder.encode_result_description(result)
            result.update(niagara_vector)
            
            print(f"[ChatService] Niagara system vectors encoding completed")

        if len(images_base64) == 0:
            result["WARNING"] = "No image found in request"

        return result
