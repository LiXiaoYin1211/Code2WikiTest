#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import torch
from enum import Enum
from typing import List, Literal, Optional, Union
from dataclasses import dataclass
from pydantic import BaseModel


class ResponseRetCode(Enum):
    """响应返回码"""
    SUCCESS = (0, "Success")
    INVALID_PARAM = (2001, "Invalid parameters")
    MISS_USER_NAME = (2002, "Username is required")
    FAIL_BUILD_INDEX = (2003, "Failed to build index")
    MISS_QUERY_CONTENT = (2004, "Query content is required")

    def __init__(self, code, msg):
        self.code = code
        self.msg = msg


def make_response_codes(ret: ResponseRetCode, data=None):
    """生成响应代码"""
    ret_msg = ResponseRetCode(ret).msg
    return {
        "ret": ret,
        "ret_msg": ret_msg
    }


class InputType(Enum):
    """输入类型枚举"""
    ASSET_IMAGE = "asset_image"
    BLUEPRINT = "blueprint"


@dataclass
class ModelConfig:
    """模型配置"""
    model_path: str
    device: str
    dtype: torch.dtype


class ImageUrlContent(BaseModel):
    """图片URL内容"""
    type: Literal["image_url"]
    image_url: dict


class TextContent(BaseModel):
    """文本内容"""
    type: Literal["text"]
    text: str

class ImagesContent(BaseModel):
    type: Literal["images"]
    images: List[str]

class ChatMessage(BaseModel):
    """聊天消息"""
    role: Literal["user", "assistant", "system"]
    content: Union[str, List[Union[TextContent, ImageUrlContent, ImagesContent]]]

class QueryMessage(BaseModel):
    """查询消息"""
    query_text: str
    key_terms: Optional[str] = None
    descriptions: Optional[List[str]] = None 
    top_k: Optional[int] = 0
    # Term级别reranker所需字段
    query_vectors: Optional[dict] = None  # {"subject": [...], "literal": [...], ...}
    dimension_weights: Optional[dict] = None  # {"subject": 5, "literal": 3, ...}


class AssetCaptionRequest(BaseModel):
    """资产描述请求"""
    model: str
    messages: Optional[List[ChatMessage]] = None
    
    # 查询分析相关字段
    query_type: Optional[str] = None
    query_content: Optional[QueryMessage] = None
    
    # Blueprint相关字段
    asset_type: Optional[str] = None  # "blueprint" 或 "asset_image" 或 "anim_sequence"
    blueprint_code: Optional[str] = None
    blueprint_name: Optional[str] = None

    username: Optional[str] = None
    update_asset_finished: Optional[bool] = None

    # 原有字段
    filename: Optional[str] = None
    max_tokens: Optional[int] = 128
    temperature: Optional[float] = 0.1
    stream: Optional[bool] = False
    include_vectors: Optional[bool] = True


class AssetDescription(BaseModel):
    """资产描述结构"""
    subject: str  # 主体名词，如"banana"
    literal: str
    usage: Optional[str] = None
    style: Optional[str] = None  # 风格维度（新增，用于StaticMesh）
    scene: Optional[str] = None  # 场景维度（新增，用于StaticMesh）
    associative: Optional[str] = None  # 保留用于AnimSequence

# class AnimSequenceDescription(BaseModel):
#     """动画序列描述结构"""
#     literal: Optional[str] = None
#     usage: Optional[str] = None
#     associative: Optional[str] = None
#     technical: Optional[str] = None

class UpdateUserAssetIndexRequest(BaseModel):
    """更新用户资产索引请求"""
    depot_name: str
    user_id: str

class UpdateUserAssetIndexResponse(BaseModel):
    ret: int
    ret_msg: str
    session_id: str

class QueryUpdateAssetIndexProgressRequest(BaseModel):
    """查询用户资产索引更新进度请求"""
    session_id: str

class QueryUpdateAssetIndexProgressResponse(BaseModel):
    """查询用户资产索引更新进度响应"""
    ret: int
    ret_msg: str
    status: int

class SearchUserAssetRequest(BaseModel):
    """搜索用户资产请求"""
    depot_id: str
    user_id: str
    query_content: str

class SearchUserAssetResponse(BaseModel):
    """搜索用户资产响应"""
    ret: int
    ret_msg: str
    asset_paths: List[str]
