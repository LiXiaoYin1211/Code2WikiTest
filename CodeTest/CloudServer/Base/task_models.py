#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import uuid
from datetime import datetime
from enum import Enum
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field
from .base_models import AssetDescription


class TaskStatus(Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class TaskPriority(Enum):
    LOW = 1
    NORMAL = 2
    HIGH = 3
    URGENT = 4

class BaseTask(BaseModel):
    task_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    task_type: str
    status: TaskStatus = TaskStatus.PENDING
    priority: TaskPriority = TaskPriority.NORMAL
    created_at: datetime = Field(default_factory=datetime.now)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    error_message: Optional[str] = None
    retry_count: int = 0
    max_retries: int = 3
    metadata: Dict[str, Any] = Field(default_factory=dict)


class TaskResult(BaseModel):
    task_id: str
    success: bool
    result_data: Optional[Dict[str, Any]] = None
    error_message: Optional[str] = None
    execution_time: Optional[float] = None
    
    class Config:
        arbitrary_types_allowed = True

class DownloadUserAssetDescTask(BaseTask):
    task_type: str = "download_user_asset_desc"
    user_id: str
    depot_id: str
    
    class Config:
        arbitrary_types_allowed = True

class UserAssetItem(BaseModel):
    path: str
    file_meta: Dict[str, Any]
    thumbnail_data: bytes
    thumbnail_url: Optional[str] = None

class GenerateAssetDescriptionTask(BaseTask):
    task_type: str = "generate_asset_description"
    user_id: str
    depot_id: str
    user_assets: List[UserAssetItem]
    
    class Config:
        arbitrary_types_allowed = True

class UserAssetDescItem(BaseModel):
    asset_path: str
    asset_type: Optional[str] = None
    asset_desc: AssetDescription
    asset_vect: Dict[str, Optional[List[float]]]

class GenerateAssetDescriptionTaskResult(TaskResult):
    user_id: str
    depot_id: str
    user_descriptions: List[UserAssetDescItem]

    class Config:
        arbitrary_types_allowed = True

class UpdateAssetIndexTask(BaseTask):
    task_type: str = "update_asset_index"
    user_id: str
    depot_id: str
    user_descriptions: List[UserAssetDescItem]
    
    class Config:
        arbitrary_types_allowed = True

class DownloadUserAssetDescTaskResult(TaskResult):
    user_id: str
    depot_id: str
    user_assets: List[UserAssetItem]


class SearchUserAssetTask(BaseTask):
    task_type: str = "search_user_asset"
    user_id: str
    depot_id: str
    query_text: str
    top_k: int = 30


class SearchUserAssetTaskResult(TaskResult):
    user_id: str
    depot_id: str
    query_text: str
    key_terms: str
    category: str
    query_vector: List[float]
    asset_paths: List[str]


class BatchTaskRequest(BaseModel):
    user_id: str
    depot_id: str
    task_type: str = "batch_update_asset_index"
    priority: TaskPriority = TaskPriority.NORMAL
    asset_filter: Optional[Dict[str, Any]] = None

class TaskQueueStats(BaseModel):
    total_tasks: int
    pending_tasks: int
    running_tasks: int
    completed_tasks: int
    failed_tasks: int
    queue_size: int
    worker_count: int
    average_execution_time: float
