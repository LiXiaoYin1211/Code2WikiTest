#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import asyncio
import threading
import time
from collections import defaultdict, deque
from typing import Dict, List, Optional, Callable, Any
from concurrent.futures import ThreadPoolExecutor
import logging
from datetime import datetime, timedelta

from .task_models import (
    BaseTask, TaskStatus, TaskPriority, TaskResult, TaskQueueStats
)
from .SingletonMeta import SingletonMeta

from .task_processor import TaskProcessor
from .download_user_asset_desc_executor import DownloadUserAssetDescExecutor
from .generate_asset_description_executor import GenerateAssetDescriptionExecutor
from .update_asset_index_executor import UpdateAssetIndexExecutor
from .search_user_asset_executor import SearchUserAssetExecutor
from .asset_cache_manager import AssetCacheManager
from .asset_caption_generator import AssetCaptionGenerator
from .text_encoder import TextEncoder


logger = logging.getLogger(__name__)

_task_system_initialized = False

class TaskQueue:
    def __init__(self, max_size: int = 1000):
        self.max_size = max_size
        self._queues: Dict[TaskPriority, deque] = {
            priority: deque() for priority in TaskPriority
        }
        self._lock = threading.RLock()
        self._not_empty = threading.Condition(self._lock)
        self._tasks: Dict[str, BaseTask] = {}
        self._task_events: Dict[str, threading.Event] = {}  # 任务完成事件
        
    def put(self, task: BaseTask) -> bool:
        with self._lock:
            if len(self._tasks) >= self.max_size:
                logger.warning(f"Task queue is full, rejecting task {task.task_id}")
                return False
            
            self._queues[task.priority].append(task)
            self._tasks[task.task_id] = task
            self._task_events[task.task_id] = threading.Event()  # 创建任务完成事件
            task.status = TaskStatus.PENDING

            logger.info(f"Task {task.task_id} ({task.task_type}) added to queue with priority {task.priority.name}")

            self._not_empty.notify()
            return True
    
    def get(self, timeout: Optional[float] = None) -> Optional[BaseTask]:
        with self._not_empty:
            start_time = time.time()
            while True:
                for priority in sorted(TaskPriority, key=lambda x: x.value, reverse=True):
                    if self._queues[priority]:
                        task = self._queues[priority].popleft()
                        task.status = TaskStatus.RUNNING
                        logger.info(f"Task {task.task_id} ({task.task_type}) retrieved from queue")
                        return task
                
                if timeout is not None:
                    elapsed = time.time() - start_time
                    if elapsed >= timeout:
                        return None
                    remaining = timeout - elapsed
                    self._not_empty.wait(remaining)
                else:
                    self._not_empty.wait()
    
    def update_task_status(self, task_id: str, status: TaskStatus, error_message: Optional[str] = None):
        with self._lock:
            if task_id in self._tasks:
                task = self._tasks[task_id]
                task.status = status

                if error_message:
                    task.error_message = error_message
                
                if status in [TaskStatus.COMPLETED, TaskStatus.FAILED, TaskStatus.CANCELLED]:
                    from datetime import datetime
                    task.completed_at = datetime.now()
                    # 触发任务完成事件
                    if task_id in self._task_events:
                        self._task_events[task_id].set()
                
                logger.info(f"Task {task_id} status updated to {status.value}")
    
    def get_task(self, task_id: str) -> Optional[BaseTask]:
        with self._lock:
            return self._tasks.get(task_id)
    
    def get_task_event(self, task_id: str) -> Optional[threading.Event]:
        """获取任务完成事件"""
        with self._lock:
            return self._task_events.get(task_id)
    
    def remove_task(self, task_id: str) -> bool:
        with self._lock:
            if task_id in self._tasks:
                task = self._tasks[task_id]

                try:
                    self._queues[task.priority].remove(task)
                except ValueError:
                    pass

                del self._tasks[task_id]
                # 清理任务事件
                if task_id in self._task_events:
                    del self._task_events[task_id]
                logger.info(f"Task {task_id} removed from queue")
                return True
            return False
    
    def get_stats(self) -> TaskQueueStats:
        with self._lock:
            status_counts = defaultdict(int)
            total_execution_seconds = 0.0
            completed_count = 0

            for task in self._tasks.values():
                status_counts[task.status] += 1
                if task.status == TaskStatus.COMPLETED and task.completed_at and task.started_at:
                    execution_time = (task.completed_at - task.started_at).total_seconds()
                    total_execution_seconds += execution_time
                    completed_count += 1
            
            queue_size = sum(len(q) for q in self._queues.values())
            avg_execution_time = total_execution_seconds / completed_count if completed_count > 0 else 0

            return TaskQueueStats(
                total_tasks=len(self._tasks),
                pending_tasks=status_counts[TaskStatus.PENDING],
                running_tasks=status_counts[TaskStatus.RUNNING],
                completed_tasks=status_counts[TaskStatus.COMPLETED],
                failed_tasks=status_counts[TaskStatus.FAILED],
                queue_size=queue_size,
                worker_count=0,
                average_execution_time=avg_execution_time
            )


class AsyncTaskManager(metaclass=SingletonMeta):
    def __init__(self, max_queue_size: int = 1000, max_concurrent_tasks: int = 10):
        if hasattr(self, '_initialized'):
            return
        
        self._initialized = True

        self.task_queue = TaskQueue(max_queue_size)
        
        self.task_processor = TaskProcessor(
            max_concurrent_tasks=max_concurrent_tasks,
            async_task_manager=self
        )
        self._result_callbacks: Dict[str, Callable] = {}
        self._lock = threading.Lock()
        logger.info(f"AsyncTaskManager initialized (queue_size={max_queue_size}, concurrent={max_concurrent_tasks})")
    
    def register_executor(self, executor):
        return self.task_processor.register_executor(executor)
    
    def start(self):
        return self.task_processor.start()
    
    def stop(self):
        return self.task_processor.stop()
    
    def is_running(self) -> bool:
        return self.task_processor.is_running()
    
    def get_stats(self) -> Dict[str, Any]:
        return self.task_processor.get_stats()
    
    def submit_task(self, task: BaseTask, callback: Optional[Callable[[TaskResult], None]] = None) -> bool:
        with self._lock:
            success = self.task_queue.put(task)
            if success and callback is not None:
                    self._result_callbacks[task.task_id] = callback
        return success
    
    def get_next_task(self, timeout: Optional[float] = None) -> Optional[BaseTask]:
        return self.task_queue.get(timeout)
    
    def complete_task(self, task_id: str, result: TaskResult):
        callback = None
        with self._lock:
            if task_id in self._result_callbacks:
                callback = self._result_callbacks.pop(task_id)
        
        if callback is not None:
            try:
                callback(result)
            except Exception as e:
                logger.error(f"Error in result callback for task {task_id}: {e}")
        
        status = TaskStatus.COMPLETED if result.success else TaskStatus.FAILED
        error_message = result.error_message if not result.success else None
        self.task_queue.update_task_status(task_id, status, error_message)
    
    def register_result_callback(self, task_id: str, callback: Callable[[TaskResult], None]):
        with self._lock:
            self._result_callbacks[task_id] = callback
    
    def get_task_status(self, task_id: str) -> Optional[TaskStatus]:
        task = self.task_queue.get_task(task_id)
        return task.status if task else None
    
    def cancel_task(self, task_id: str) -> bool:
        task = self.task_queue.get_task(task_id)
        if task and task.status == TaskStatus.PENDING:
            self.task_queue.update_task_status(task_id, TaskStatus.CANCELLED)
            return True
        
        return False
    
    def get_queue_stats(self) -> TaskQueueStats:
        return self.task_queue.get_stats()
    
    async def wait_for_task(self, task_id: str, timeout: Optional[float] = None) -> bool:
        """
        等待任务完成（异步版本）
        
        注意：threading.Event.wait() 的行为：
        - 如果 event 已经被 set()，wait() 会立即返回 True
        - 即使 set() 在 wait() 之前调用，wait() 也能正确返回
        - 因此不存在"错过信号"的问题
        """
        # 先检查任务状态（快速路径）
        task = self.task_queue.get_task(task_id)
        if not task:
            logger.warning(f"Task {task_id} not found")
            return False
        
        # 如果任务已经是终态，直接返回
        if task.status in [TaskStatus.COMPLETED, TaskStatus.FAILED, TaskStatus.CANCELLED]:
            logger.debug(f"Task {task_id} already in terminal state: {task.status.value}")
            return True
        
        # 获取事件
        event = self.task_queue.get_task_event(task_id)
        if not event:
            # 再次检查状态（可能在获取事件前已完成并被清理）
            task = self.task_queue.get_task(task_id)
            if task and task.status in [TaskStatus.COMPLETED, TaskStatus.FAILED, TaskStatus.CANCELLED]:
                return True
            logger.warning(f"Task {task_id} event not found")
            return False
        
        # 等待事件
        # 即使任务在此时刻完成并调用了 event.set()，
        # event.wait() 也会立即返回 True（不会阻塞）
        result = await asyncio.to_thread(event.wait, timeout)
        
        # 等待完成后再次确认任务状态
        if result:
            task = self.task_queue.get_task(task_id)
            if task:
                logger.debug(f"Task {task_id} completed with status: {task.status.value}")
        else:
            logger.warning(f"Task {task_id} wait timeout after {timeout}s")
        
        return result
    
    def wait_for_task_sync(self, task_id: str, timeout: Optional[float] = None) -> bool:
        """
        等待任务完成（同步版本）
        
        注意：threading.Event.wait() 的行为：
        - 如果 event 已经被 set()，wait() 会立即返回 True
        - 即使 set() 在 wait() 之前调用，wait() 也能正确返回
        - 因此不存在"错过信号"的问题
        """
        # 先检查任务状态（快速路径）
        task = self.task_queue.get_task(task_id)
        if not task:
            logger.warning(f"Task {task_id} not found")
            return False
        
        # 如果任务已经是终态，直接返回
        if task.status in [TaskStatus.COMPLETED, TaskStatus.FAILED, TaskStatus.CANCELLED]:
            logger.debug(f"Task {task_id} already in terminal state: {task.status.value}")
            return True
        
        # 获取事件
        event = self.task_queue.get_task_event(task_id)
        if not event:
            # 再次检查状态（可能在获取事件前已完成并被清理）
            task = self.task_queue.get_task(task_id)
            if task and task.status in [TaskStatus.COMPLETED, TaskStatus.FAILED, TaskStatus.CANCELLED]:
                return True
            logger.warning(f"Task {task_id} event not found")
            return False
        
        # 等待事件（会阻塞当前线程）
        # 即使任务在此时刻完成并调用了 event.set()，
        # event.wait() 也会立即返回 True（不会阻塞）
        result = event.wait(timeout)
        
        # 等待完成后再次确认任务状态
        if result:
            task = self.task_queue.get_task(task_id)
            if task:
                logger.debug(f"Task {task_id} completed with status: {task.status.value}")
        else:
            logger.warning(f"Task {task_id} wait timeout after {timeout}s")
        
        return result
    
    def cleanup_completed_tasks(self, max_age_hours: int = 24):
        
        current_time = datetime.now()
        cutoff_time = current_time - timedelta(hours=max_age_hours)
        completed_task_ids = []
        for task_id, task in self.task_queue._tasks.items():
            if (task.status in [TaskStatus.COMPLETED, TaskStatus.FAILED, TaskStatus.CANCELLED] 
                and task.completed_at and task.completed_at < cutoff_time):
                completed_task_ids.append(task_id)
        for task_id in completed_task_ids:
            self.task_queue.remove_task(task_id)
        logger.info(f"Cleaned up {len(completed_task_ids)} completed tasks")


_async_task_mgr: Optional[AsyncTaskManager] = None

def create_task_system(asset_caption_generator: AssetCaptionGenerator, query_analyzer, text_encoder: TextEncoder, asset_cache_manager: AssetCacheManager) -> AsyncTaskManager:
    global _async_task_mgr
    if _async_task_mgr:
        return _async_task_mgr

    logger.info("Initializing global task execution system...")

    try:
        _async_task_mgr = AsyncTaskManager()

        download_executor = DownloadUserAssetDescExecutor()
        _async_task_mgr.register_executor(download_executor)

        desc_executor = GenerateAssetDescriptionExecutor(
            asset_caption_generator,
            text_encoder
        )
        _async_task_mgr.register_executor(desc_executor)
        
        asset_cache_manager = AssetCacheManager()
        index_executor = UpdateAssetIndexExecutor(asset_cache_manager)
        _async_task_mgr.register_executor(index_executor)

        search_executor = SearchUserAssetExecutor(
            query_analyzer,
            text_encoder
        )
        _async_task_mgr.register_executor(search_executor)

        if not _async_task_mgr.is_running():
            _async_task_mgr.start()
            logger.info("✓ TaskProcessor started")

        _task_system_initialized = True
        logger.info("✅ Global task execution system initialized successfully")
        return _async_task_mgr
    except Exception as e:
        logger.error(f"Failed to initialize task system: {e}")
        raise

def get_async_task_manager() -> Optional[AsyncTaskManager]:
    return _async_task_mgr
