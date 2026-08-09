#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import json
import os
import logging
from typing import List

from .task_models import BaseTask, SearchUserAssetTask, SearchUserAssetTaskResult, TaskResult, TaskPriority
from .task_processor import TaskExecutor
from .text_encoder import TextEncoder
from .prompt_templates import PromptTemplates
from .db_config import *
from .search_core import UnifiedSearchSystem
from . import settings

logger = logging.getLogger(__name__)



class SearchUserAssetExecutor(TaskExecutor):
    """搜索用户资产任务执行器"""

    def __init__(self, query_analyzer, text_encoder: TextEncoder):
        self.query_analyzer = query_analyzer
        self.text_encoder = text_encoder
        
    def get_task_type(self) -> str:
        return "search_user_asset"
    
    def is_async(self) -> bool:
        return True
    
    async def execute_async(self, task: SearchUserAssetTask) -> TaskResult:
        """异步执行搜索任务"""
        try:
            logger.info(f"Processing search query for user {task.user_id}: {task.query_text}")
            
            # Step 1: 使用Query Analyzer分析查询意图
            prompt = PromptTemplates.get_unified_query_analysis_prompt(task.query_text)
            
        # 调用Query Analyzer（使用Qwen3-1.7B-Instruct模型，原Qwen3-4B已注释）
            full_response_text = await self.query_analyzer.analyze_query(
                prompt=prompt,
                max_tokens=64,
                temperature=0.0
            )
            
            # Step 2: 提取JSON分析结果
            try:
                end_index = full_response_text.rfind('}')
                start_index = full_response_text.rfind('{', 0, end_index)
                
                if start_index == -1 or end_index == -1:
                    raise ValueError("Could not find JSON in response")
                
                json_string = full_response_text[start_index : end_index + 1]
                logger.info(f"Extracted JSON: {json_string}")
                
                analysis_result = json.loads(json_string)
                
                # 变量名统一
                key_terms = analysis_result.get("search_terms", task.query_text)
                category = analysis_result.get("dimension", "literal")
                
# 验证category的有效性
                valid_categories = ["subject", "literal", "usage", "associative", "functionality"]
                if category not in valid_categories:
                    logger.warning(f"Invalid category '{category}', using 'literal'")
                    category = "literal"
                    
            except (json.JSONDecodeError, ValueError) as e:
                logger.warning(f"Failed to parse search query analysis: {e}")
                key_terms = task.query_text
                category = "literal"
            
            # Step 3: 编码查询向量（使用is_query=True）
            query_vector = await self.text_encoder.encode_terms_with_split(key_terms, is_query=True)
            
            # Step 4: 执行搜索
            # 动态导入避免循环依赖
            
            
            # 获取用户索引目录
            user_index_dir = get_user_index_dir_path(task.user_id)
            
            # 创建搜索系统并执行搜索
            user_search_system = UnifiedSearchSystem(index_dir=user_index_dir)
            asset_paths = user_search_system.search_with_analysis(
                key_terms=key_terms,
                dimension=category,
                query_vector=query_vector,
                top_k=task.top_k
            )
            
            logger.info(f"Search completed for user {task.user_id}: found {len(asset_paths)} results")
            
            # Step 5: 返回结果
            return SearchUserAssetTaskResult(
                task_id=task.task_id,
                success=True,
                user_id=task.user_id,
                depot_id=task.depot_id,
                query_text=task.query_text,
                key_terms=key_terms,
                category=category,
                query_vector=query_vector,
                asset_paths=asset_paths
            )
            
        except Exception as e:
            logger.error(f"Search task failed for user {task.user_id}: {str(e)}")
            return TaskResult(
                task_id=task.task_id,
                success=False,
                error_message=str(e)
            )
    
    def execute_sync(self, task: SearchUserAssetTask) -> TaskResult:
        raise NotImplementedError("This executor only supports async execution")
