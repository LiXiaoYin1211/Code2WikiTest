#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import asyncio
import concurrent.futures
from typing import Optional
import logging

from .task_models import UpdateAssetIndexTask, TaskResult
from .task_processor import TaskExecutor
from .asset_cache_models import *
from .asset_cache_manager import AssetCacheManager
from . import caption2index

logger = logging.getLogger(__name__)


class UpdateAssetIndexExecutor(TaskExecutor):
    def __init__(self, cache_manager: AssetCacheManager):
        self.cache_manager = cache_manager
        
    def get_task_type(self) -> str:
        return "update_asset_index"
    
    def is_async(self) -> bool:
        return True
    
    def execute_sync(self, task) -> TaskResult:
        raise NotImplementedError("This executor only supports async execution")
    
    async def execute_async(self, task: UpdateAssetIndexTask) -> TaskResult:
        try:
            logger.info(f"Updating index for user {task.user_id}")

            # 保存非编码数据用于调试
            static_mesh_assets = []
            for user_asset_desc_item in task.user_descriptions:

                if user_asset_desc_item.asset_type == "blueprint":
                    #TODO
                    pass
                elif user_asset_desc_item.asset_type == "staticmesh":
                    #TODO
                    pass
                else:
                    static_mesh_asset = StaticMeshAsset(
                        path=user_asset_desc_item.asset_path,
                        subject=user_asset_desc_item.asset_desc.subject,
                        literal=user_asset_desc_item.asset_desc.literal,
                        usage=user_asset_desc_item.asset_desc.usage,
                        style=user_asset_desc_item.asset_desc.style,
                        scene=user_asset_desc_item.asset_desc.scene,
                        subject_vector=user_asset_desc_item.asset_vect.get("subject_vector"),
                        literal_vector=user_asset_desc_item.asset_vect.get("literal_vector"),
                        usage_vector=user_asset_desc_item.asset_vect.get("usage_vector"),
                        style_vector=user_asset_desc_item.asset_vect.get("style_vector"),
                        scene_vector=user_asset_desc_item.asset_vect.get("scene_vector")
                    )

                    self.cache_manager.add_staticmesh_asset(task.user_id, static_mesh_asset)

            self.cache_manager.save_user_cache(task.user_id)
            # 保存向量数据库
            success = caption2index.build_index_direct(task.user_id)

            return TaskResult(
                task_id=task.task_id,
                success=success
            )
        except Exception as e:
            logger.error(f"Update index task failed: {str(e)}")
            return TaskResult(
                task_id=task.task_id,
                success=False,
                error_message=str(e)
            )
    
    def _determine_asset_type(self, asset_path: str) -> str:
        if asset_path.endswith('.uasset') and 'BP_' in asset_path:
            return "blueprint"
        elif asset_path.endswith('.uasset') and ('SM_' in asset_path or 'StaticMesh' in asset_path):
            return "staticmesh"
        else:
            return "unknown"
