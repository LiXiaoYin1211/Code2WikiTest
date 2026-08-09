#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import time
import asyncio
import json
import base64
from typing import List, Dict, Any, Optional
import logging
import aiohttp

from .task_models import DownloadUserAssetDescTask, TaskResult, DownloadUserAssetDescTaskResult, UserAssetItem
from .task_processor import TaskExecutor
from .asset_cache_manager import AssetCacheManager

logger = logging.getLogger(__name__)


class DownloadUserAssetDescExecutor(TaskExecutor):
    """下载用户资产描述任务执行器"""
    
    def __init__(self, asset_cache_manager: Optional[AssetCacheManager] = None):
        self.cache_manager = asset_cache_manager or AssetCacheManager()
        
    def get_task_type(self) -> str:
        return "download_user_asset_desc"
    
    def is_async(self) -> bool:
        return True
    
    def execute_sync(self, task) -> TaskResult:
        raise NotImplementedError("This executor only supports async execution")
    
    async def execute_async(self, task: DownloadUserAssetDescTask) -> DownloadUserAssetDescTaskResult:
        try:
            logger.info(f"Starting download for user {task.user_id}, depot {task.depot_id}")
            downloaded_assets = await self._download_assets(task.user_id, task.depot_id)
            
            logger.info(f"Download completed. Downloaded {len(downloaded_assets)} assets, user {task.user_id}, depot {task.depot_id}")
            return DownloadUserAssetDescTaskResult(
                task_id=task.task_id,
                user_id=task.user_id,
                depot_id=task.depot_id,
                success=True,
                user_assets=downloaded_assets
            )
        except Exception as e:
            logger.error(f"Download task failed: {str(e)}")
            return DownloadUserAssetDescTaskResult(
                task_id=task.task_id,
                user_id=task.user_id,
                depot_id=task.depot_id,
                user_assets=[],
                success=False,
                error_message=str(e)
            )
    
    async def _download_assets(self, user_id: str, depot_id: str) -> List[UserAssetItem]:
        api_url = "https://ultrongw.qq.com/v1/test/trpc.oasismetric.omcontentserver.Content/FindAssetMeta?x_secid=ugcprefab123456&x_stime=1767196800&x_sig=ffcbc5630ac4751bb4a70fff186eb184"
        
        all_assets = []
        page_num = 1
        page_size = 100
        
        async with aiohttp.ClientSession() as session:
            while True:
                request_data = {
                    "query": {
                        "depot_name": depot_id,
                        "user_id": user_id,
                        "state": 100
                    },
                    "pagination": {
                        "page_num": page_num,
                        "page_size": page_size,
                        "is_need_total_num": True
                    },
                    "order_by": {
                        "order_field": "create_time",
                        "order_direction": 1
                    }
                }
                
                try:
                    async with session.post(api_url, json=request_data) as response:
                        if response.status != 200:
                            logger.error(f"HTTP request failed with status {response.status}")
                            break
                        
                        result = await response.json()
                        
                        if result.get("ret") != 0:
                            logger.error(f"API returned error: {result.get('ret_msg')}")
                            break
                        
                        asset_meta_info_list = result.get("asset_meta_info_list", [])
                        total = result.get("total", 0)
                        
                        if not asset_meta_info_list:
                            break
                        
                        for asset_info in asset_meta_info_list:
                            versions = asset_info.get("versions", [])
                            if not versions:
                                continue
                            
                            first_version = versions[0]
                            origin_res_url = first_version.get("origin_res_url", "")
                            file_meta_str = first_version.get("file_meta", "{}")
                            thumbnail_url = first_version.get("thumbnail_url", "")
                            
                            try:
                                file_meta = json.loads(file_meta_str)
                            except json.JSONDecodeError:
                                logger.warning(f"Failed to parse file_meta for asset {asset_info.get('id')}")
                                file_meta = {}
                            
                            thumbnail_data = b''
                            if thumbnail_url:
                                try:
                                    async with session.get(thumbnail_url) as thumb_response:
                                        if thumb_response.status == 200:
                                            thumbnail_data = await thumb_response.read()
                                            logger.debug(f"Downloaded thumbnail for asset {asset_info.get('id')}")
                                        else:
                                            logger.warning(f"Failed to download thumbnail, status: {thumb_response.status}")
                                except Exception as e:
                                    logger.warning(f"Error downloading thumbnail: {str(e)}")
                            
                            user_asset_item = UserAssetItem(
                                path=origin_res_url,
                                file_meta=file_meta,
                                thumbnail_data=thumbnail_data,
                                thumbnail_url=thumbnail_url
                            )
                            
                            all_assets.append(user_asset_item)
                        
                        logger.info(f"Fetched page {page_num}, got {len(asset_meta_info_list)} assets, total: {total}")
                        
                        if len(all_assets) >= total:
                            break
                        
                        page_num += 1
                        
                except Exception as e:
                    logger.error(f"Error fetching assets from API: {str(e)}")
                    break
        
        logger.info(f"Downloaded {len(all_assets)} assets for user {user_id}, depot {depot_id}")
        return all_assets
