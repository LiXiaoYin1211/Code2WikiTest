#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import base64
import logging

from .task_models import GenerateAssetDescriptionTask, TaskResult, GenerateAssetDescriptionTaskResult, UserAssetItem, UserAssetDescItem
from .task_processor import TaskExecutor
from .asset_caption_generator import AssetCaptionGenerator
    
from .text_encoder import TextEncoder

logger = logging.getLogger(__name__)


class GenerateAssetDescriptionExecutor(TaskExecutor):
    """生成资产描述任务执行器"""

    def __init__(self, asset_caption_generator: AssetCaptionGenerator, text_encoder: TextEncoder):
        self.asset_caption_generator = asset_caption_generator
        self.text_encoder = text_encoder
        
    def get_task_type(self) -> str:
        return "generate_asset_description"
    
    def is_async(self) -> bool:
        return True
    
    async def execute_async(self, task: GenerateAssetDescriptionTask) -> TaskResult:
        try:
            logger.info(f"Generating description for user {task.user_id}")

            user_asset_desc_items = []
            for user_asset in task.user_assets:
                logger.info(f"Processing user {task.user_id} asset {user_asset.path}")

                if not user_asset.thumbnail_data:
                    logger.warning(f"User {task.user_id} asset {user_asset.path} has no thumbnail data")
                    continue

                # 将 bytes 转换为 base64 字符串
                base64_image = base64.b64encode(user_asset.thumbnail_data).decode('utf-8')

                # 异步生成资产描述
                response = await self.asset_caption_generator.generate_asset_description(
                    base64_image=base64_image,
                    filename=user_asset.path
                )
                
                # 解析描述
                description = self.asset_caption_generator.parse_description_response(response)
                
                # 异步编码向量
                vectors = await self.text_encoder.encode_description_parts(
                    description.literal,
                    description.usage,
                    description.style,
                    description.scene,
                    description.associative,
                    description.subject
                )

                user_asset_desc_item = UserAssetDescItem(
                    asset_path=user_asset.path,
                    asset_desc=description,
                    asset_vect=vectors
                )

                user_asset_desc_items.append(user_asset_desc_item)
                logger.info(f"Generated description for user {task.user_id} asset {user_asset.path}, subject: {description.subject}, literal: {description.literal}, usage: {description.usage}, style: {description.style}, scene: {description.scene}")

            logger.info(f"Batch asset description completed for user {task.user_id}, processed {len(user_asset_desc_items)} assets")
            
            return GenerateAssetDescriptionTaskResult(
                user_id=task.user_id,
                depot_id=task.depot_id,
                user_descriptions=user_asset_desc_items,
                task_id=task.task_id,
                success=True
            )
        except Exception as e:
            logger.error(f"Generate description task failed: {str(e)}")
            return TaskResult(
                task_id=task.task_id,
                success=False,
                error_message=str(e)
            )
    
    def execute_sync(self, task: GenerateAssetDescriptionTask) -> TaskResult:
        raise NotImplementedError("This executor only supports async execution")
