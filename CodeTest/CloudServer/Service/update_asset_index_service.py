#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
用户资产索引更新服务
协调整个任务流程：下载 -> 生成描述 -> 更新索引
"""

import asyncio
import time
import uuid
import threading
from typing import Optional, Dict, Any, List
import logging
from enum import Enum

from Base import (
    DownloadUserAssetDescTask,
    GenerateAssetDescriptionTask,
    UpdateAssetIndexTask,
    TaskPriority, 
    TaskResult,
    DownloadUserAssetDescTaskResult,
    GenerateAssetDescriptionTaskResult,
    AsyncTaskManager,
    AssetCaptionGenerator,
)

logger = logging.getLogger(__name__)

class UpdateAssetIndexStage(Enum):
    START = "start"
    DOWNLOAD = "download"
    GENERATE_DESCRIPTION = "generate_description"
    UPDATE_INDEX = "update_index"
    FINISHED = "finished"

class UpdateUserAssetIndexSession:
    """任务会话，跟踪一系列相关任务"""

    finished_at: float = 0

    def __init__(self, session_id: str, user_id: str, depot_id: str, priority: TaskPriority):
        self.session_id = session_id
        self.user_id = user_id
        self.depot_id = depot_id
        self.priority = priority
        self.download_task_id: Optional[str] = None
        self.description_task_id: Optional[str] = None
        self.index_task_id: Optional[str] = None
        self.created_at = time.time()

class UpdateUserAssetIndexService:
    """用户资产索引更新服务"""

    def __init__(self, async_task_manager: AsyncTaskManager):
        self.async_task_manager = async_task_manager
        
        # 会话管理
        self._working_sessions: Dict[str, UpdateUserAssetIndexSession] = {}
        self.__finished_sessions: Dict[str, UpdateUserAssetIndexSession] = {}
        self._session_lock = threading.Lock()

    async def update_index(self, depot_id: str, user_id: str,
                          priority: TaskPriority = TaskPriority.NORMAL) -> str:
        with self._session_lock:
            # 如果已经在更新了，就不要再次更新
            for session in self._working_sessions.values():
                if session.user_id == user_id and session.depot_id == depot_id:
                    logger.warning(f"Asset index update session already exists for user {user_id}, depot {depot_id}")
                    return session.session_id

            session_id = str(uuid.uuid4())
            session = UpdateUserAssetIndexSession(session_id, user_id, depot_id, priority)
            self._working_sessions[session_id] = session
        
        logger.info(f"Starting asset index update session {session_id} for user {user_id}, depot {depot_id}")
        
        # 创建下载任务
        download_task = DownloadUserAssetDescTask(
            user_id=user_id,
            depot_id=depot_id,
            priority=priority
        )
        
        session.download_task_id = download_task.task_id
        
        # 提交下载任务并注册回调
        if self.async_task_manager.submit_task(
            download_task, 
            callback=lambda result: self._on_download_complete(session_id, result)
        ):
            logger.info(f"Download task {download_task.task_id} submitted for session {session_id}")
            return session_id
        else:
            with self._session_lock:
                del self._working_sessions[session_id]
            raise Exception("Failed to submit download task to queue")
    
    def _on_download_complete(self, session_id: str, result: TaskResult):
        #XXX: 单独用一个事件分发线程处理
        with self._session_lock:
            session = self._working_sessions.get(session_id)
            if not session:
                logger.error(f"Session {session_id} not found")
                return
        
        if not result.success:
            logger.error(f"Download task failed for session {session_id}: {result.error_message}")
            return

        if not isinstance(result, DownloadUserAssetDescTaskResult):
            logger.error(f"Unexpected result type for session {session_id}: {type(result)}")
            return

        logger.info(f"Download completed for session {session_id}. user_id: {result.user_id}, depot_id: {result.depot_id}, asset count: {len(result.user_assets)}")

        desc_task = GenerateAssetDescriptionTask(
                user_id=session.user_id,
                depot_id=session.depot_id,
                user_assets=result.user_assets,
                priority=session.priority
            )
        
        session.description_task_id = desc_task.task_id
        
        # 提交描述任务并注册回调
        self.async_task_manager.submit_task(
            desc_task,
            callback=lambda r, sid=session_id: self._on_description_complete(sid, r)
        )
    
    def _on_description_complete(self, session_id: str, result: TaskResult):
        """描述生成任务完成回调（同步）"""
        with self._session_lock:
            session = self._working_sessions.get(session_id)
            if not session:
                logger.error(f"Session {session_id} not found")
                return

        if not result.success:
            logger.error(f"generate description failed for session {session_id}: {result.error_message}")
            return

        if not isinstance(result, GenerateAssetDescriptionTaskResult):
            logger.error(f"generate description failed for  unexpected result type for session {session_id}: {type(result)}")
            return

        logger.info(f"Description generated for session {session_id}. user_id {result.user_id}, user desc num: {len(result.user_descriptions)}")

        # 创建索引更新任务
        update_task = UpdateAssetIndexTask(
            user_id=result.user_id,
            depot_id=result.depot_id,
            user_descriptions=result.user_descriptions,
            priority=session.priority
        )
        
        # 提交索引任务并注册回调
        self.async_task_manager.submit_task(
            update_task,
            callback=lambda r, sid=session_id: self._on_index_update_complete(sid, r)
        )
    
    def _on_index_update_complete(self, session_id: str, result: TaskResult):
        with self._session_lock:
            session = self._working_sessions.get(session_id)
            if not session:
                logger.error(f"Session {session_id} not found")
                return
        
        
        if not result.success:
            logger.error(f"Index update task failed for session {session_id}: {result.error_message}")
        else:
            result_data = result.result_data or {}
            asset_path = result_data.get('asset_path', 'unknown')
            logger.info(f"Index updated for session {session_id}, asset {asset_path}")
        
        self._finished_working_session(session_id)
        logger.info(f"Session {session_id} moved to finished sessions")
    
    def _finished_working_session(self, session_id: str):
        with self._session_lock:
            if session_id in self._working_sessions:
                completed_session = self._working_sessions.pop(session_id)
                #XXX: 存储到redis
                self.__finished_sessions[session_id] = completed_session

    def get_session_status(self, session_id: str) -> Optional[Dict[str, Any]]:
        with self._session_lock:
            isFinished = False
            session = self._working_sessions.get(session_id)
            if not session:
                session = self.__finished_sessions.get(session_id)
                if not session:
                    return None
                else:
                    isFinished = True
            
            return {
                "session_id": session.session_id,
                "user_id": session.user_id,
                "depot_id": session.depot_id,
                "download_task_id": session.download_task_id,
                "created_at": session.created_at,
                "is_complete": isFinished
            }
    
    def list_all_sessions(self) -> List[Dict[str, Any]]:
        """列出所有会话"""
        with self._session_lock:
            result = []
            for sid in self._working_sessions.keys():
                status = self.get_session_status(sid)
                if status is not None:
                    result.append(status)
            return result
    
    def get_task_status(self, task_id: str) -> Optional[str]:
        """获取任务状态"""
        status = self.async_task_manager.get_task_status(task_id)
        return status.value if status else None

    def cancel_task(self, task_id: str) -> bool:
        """取消任务"""
        return self.async_task_manager.cancel_task(task_id)

    async def wait_for_task_completion(self, task_id: str, timeout: float = 300.0) -> bool:
        start_time = time.time()
        
        while time.time() - start_time < timeout:
            status = self.get_task_status(task_id)
            if status in ["completed", "failed", "cancelled"]:
                return True
            
            await asyncio.sleep(1.0)  # 每秒检查一次
        
        return False
    
    def register_task_callback(self, task_id: str, callback):
        logger.warning("register_task_callback is deprecated. Use submit_task with callback parameter instead.")
        self.async_task_manager.register_result_callback(task_id, callback)

    def shutdown(self):
        logger.info("Shutting down UpdateUserAssetIndexService")
        
        # 注意：不要停止全局的 AsyncTaskManager，因为其他服务可能还在使用
        # 只清理会话数据
        #FIXME: 回调函数抛回Service所在线程做，不然回调触发在异步任务执行线程中，会出现内存错误
        with self._session_lock:
            self._working_sessions.clear()
        
        logger.info("UpdateUserAssetIndexService shutdown completed")

    def __del__(self):
        """析构函数"""
        try:
            self.shutdown()
        except:
            pass


