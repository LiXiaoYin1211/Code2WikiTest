#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import asyncio
import threading
import time
import traceback
from abc import ABC, abstractmethod
from datetime import datetime
from typing import Dict, Optional, Any, Union, Awaitable, TYPE_CHECKING
import logging

from .task_models import BaseTask, TaskResult, TaskStatus

if TYPE_CHECKING:
    from .async_task_manager import AsyncTaskManager

logger = logging.getLogger(__name__)

class TaskExecutor(ABC):
    def execute(self, task: BaseTask) -> Union[TaskResult, 'Awaitable[TaskResult]']:
        if hasattr(self, 'execute_async') and asyncio.iscoroutinefunction(self.execute_async):
            return self.execute_async(task)
        else:
            return self.execute_sync(task)
    
    # cpu密集型任务，run_in_executor，线程池中执行
    def execute_sync(self, task: BaseTask) -> TaskResult:
        raise NotImplementedError("Must implement either execute_sync or execute_async")

    # io密集型任务，使用协程
    async def execute_async(self, task: BaseTask) -> TaskResult:
        raise NotImplementedError("Must implement either execute_sync or execute_async")
    
    @abstractmethod
    def get_task_type(self) -> str:
        pass
    
    def is_async(self) -> bool:
        return hasattr(self, 'execute_async') and asyncio.iscoroutinefunction(self.execute_async)


class TaskProcessor:
    def __init__(self, async_task_manager: 'AsyncTaskManager', max_concurrent_tasks: int=10):
        self.max_concurrent_tasks = max_concurrent_tasks
        self.async_task_manager = async_task_manager
        self._executors: Dict[str, TaskExecutor] = {}

        self._running = False
        self._loop_thread = None
        self._event_loop = None
        self._semaphore = None
        self._active_tasks = set()
        self._lock = threading.Lock()

        logger.info(f"AsyncIOTaskProcessor initialized with max {max_concurrent_tasks} concurrent tasks")
    
    def register_executor(self, executor: TaskExecutor):
        task_type = executor.get_task_type()
        self._executors[task_type] = executor

        executor_type = "async" if executor.is_async() else "sync"
        logger.info(f"Registered {executor_type} executor for task type: {task_type}")
    
    def start(self):
        if self._running:
            logger.warning("AsyncIOTaskProcessor is already running")
            return

        self._running = True
        self._loop_thread = threading.Thread(target=self._run_event_loop, daemon=True)
        self._loop_thread.start()

        logger.info("AsyncIOTaskProcessor started")
    
    def stop(self, timeout: float = 30.0):
        if not self._running:
            return

        logger.info("Stopping AsyncIOTaskProcessor...")
        self._running = False

        if self._event_loop:
            self._event_loop.call_soon_threadsafe(self._event_loop.stop)

        if self._loop_thread:
            self._loop_thread.join(timeout)

        logger.info("AsyncIOTaskProcessor stopped")
    
    def _run_event_loop(self):
        self._event_loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self._event_loop)
        self._semaphore = asyncio.Semaphore(self.max_concurrent_tasks)

        try:
            self._event_loop.run_until_complete(self._task_loop())
        except Exception as e:
            logger.error(f"Event loop error: {e}")
        finally:
            if self._active_tasks:
                logger.info(f"Cancelling {len(self._active_tasks)} active tasks...")
                for task in list(self._active_tasks):
                    task.cancel()

                self._event_loop.run_until_complete(
                    asyncio.gather(*list(self._active_tasks), return_exceptions=True)
                )
            
            self._event_loop.close()
            logger.info("Event loop closed")
    
    async def _task_loop(self):
        logger.info("Task loop started")
        while self._running:
            try:
                task = self.async_task_manager.get_next_task(timeout=0.1)
                if task is None:
                    await asyncio.sleep(0.1)
                    continue

                if task.task_type not in self._executors:
                    error_result = TaskResult(
                        task_id=task.task_id,
                        success=False,
                        error_message=f"No executor registered for task type: {task.task_type}"
                    )
                    self.async_task_manager.complete_task(task.task_id, error_result)
                    continue

                asyncio.create_task(self._execute_task_with_semaphore(task))
            except Exception as e:
                logger.error(f"Error in task loop: {e}")
                await asyncio.sleep(1)
        logger.info("Task loop stopped")
    
    async def _execute_task_with_semaphore(self, task: BaseTask):
        if self._semaphore is None:
            logger.error("Semaphore not initialized")
            return

        async with self._semaphore:
            task_coroutine = asyncio.create_task(self._execute_single_task(task))
            self._active_tasks.add(task_coroutine)
            try:
                await task_coroutine
            finally:
                self._active_tasks.discard(task_coroutine)
    
    async def _execute_single_task(self, task: BaseTask):
        executor = self._executors[task.task_type]
        start_time = time.time()

        try:
            logger.info(f"Executing task {task.task_id} ({task.task_type})")
            task.started_at = datetime.now()
            if executor.is_async():
                result = await executor.execute_async(task)
            else:
                result = await asyncio.get_event_loop().run_in_executor(
                    None, executor.execute_sync, task
                )

            execution_time = time.time() - start_time
            result.execution_time = execution_time
            self.async_task_manager.complete_task(task.task_id, result)

            if result.success:
                logger.info(f"Task {task.task_id} completed in {execution_time:.2f}s")
            else:
                logger.error(f"Task {task.task_id} failed: {result.error_message}")
        except Exception as e:
            execution_time = time.time() - start_time
            error_msg = f"Task {task.task_id} execution error: {str(e)}"
            logger.error(f"{error_msg}\n{traceback.format_exc()}")

            error_result = TaskResult(
                task_id=task.task_id,
                success=False,
                error_message=error_msg,
                execution_time=execution_time
            )

            self.async_task_manager.complete_task(task.task_id, error_result)
    
    def get_stats(self) -> Dict[str, Any]:
        return {
            "max_concurrent_tasks": self.max_concurrent_tasks,
            "active_tasks": len(self._active_tasks),
            "registered_executors": list(self._executors.keys()),
            "is_running": self._running,
            "loop_running": self._event_loop is not None and self._event_loop.is_running()
        }
    
    def is_running(self) -> bool:
        return self._running
