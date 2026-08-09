#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
3D Asset Caption Server
基于FastAPI的3D资产描述生成服务
集成了QwenVL模型用于生成结构化资产描述
"""

import os
os.environ["HF_ENDPOINT"] = "https://hf-mirror.com"

import argparse
import json
import time
import uuid
from contextlib import asynccontextmanager
from typing import Optional
import torch
import uvicorn
from fastapi import FastAPI, Depends, HTTPException
from fastapi.responses import StreamingResponse
import logging

from Base import *
from Base import QueryAnalyzer

from Service import (
    ChatService,
    UpdateUserAssetIndexService
)

USE_MOCK = False # 开发后台逻辑，把大模型屏蔽掉

if USE_MOCK:
    AssetCaptionGenerator = MockAssetCaptionGenerator

# Global instances
asset_caption_service: Optional[AssetCaptionGenerator] = None
query_analyzer: Optional[QueryAnalyzer] = None
chat_service: Optional[ChatService] = None
update_user_asset_index_service: Optional[UpdateUserAssetIndexService] = None

# Dependency injection
def get_chat_service() -> ChatService:
    if chat_service is None:
        raise HTTPException(status_code=500, detail="Service not initialized")
    return chat_service


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    global asset_caption_service, query_analyzer, chat_service, update_user_asset_index_service
    
    print("[Server] Initializing services...")
    
    logging.basicConfig(level=logging.DEBUG, format='%(asctime)s %(levelname)s %(name)s %(message)s')
    
    # 初始化缓存管理器（通过元类实现）
    cache_manager = AssetCacheManager(base_cache_dir="./VectorDatabase")

    # 初始化文本编码器
    text_encoder = TextEncoder()

    reranker = Reranker()

    # 创建Qwen3-VL模型配置（用于图像描述生成）
    vl_config = ModelConfig(
        model_path=app.extra["args"].vl_model_path,
        device="cuda:0" if torch.cuda.is_available() else "cpu",
        dtype=torch.float16 if torch.cuda.is_available() else torch.float32
    )
    
    # 创建Qwen3-1.7B-Instruct模型配置（用于query分析，原Qwen3-4B已注释）
    instruct_config = ModelConfig(
        model_path=app.extra["args"].instruct_model_path,
        device="cuda:0" if torch.cuda.is_available() else "cpu",
        dtype=torch.float16 if torch.cuda.is_available() else torch.float32
    )
    
    # 初始化服务（但不立即加载模型）
    asset_caption_service = AssetCaptionGenerator(vl_config)
    query_analyzer = QueryAnalyzer(instruct_config)
    
    # 默认加载query_analyzer（用于query分析，更常用）
    print("[Server] Loading query analyzer (Instruct model) by default...")
    await query_analyzer.load_model()
    
    chat_service = ChatService(asset_caption_service, query_analyzer, text_encoder, cache_manager, reranker)

    async_task_manager = create_task_system(asset_caption_service, query_analyzer, text_encoder, cache_manager)

    update_user_asset_index_service = UpdateUserAssetIndexService(async_task_manager)

    print("[Server] Services initialized successfully")
    
    yield
    
    # 清理资源
    print("[Server] Shutting down services...")
    if asset_caption_service.is_loaded:
        await asset_caption_service.unload_model()
    if query_analyzer.is_loaded:
        await query_analyzer.unload_model()
    print("[Server] Cleanup completed")


# FastAPI应用
app = FastAPI(
    title="3D Asset Caption Server",
    description="3D资产描述生成服务",
    version="1.0.0",
    lifespan=lifespan
)

from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 或指定你的域名列表
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.post("/chat/completions")
async def chat_completions(
    request: AssetCaptionRequest,
    service: ChatService = Depends(get_chat_service)
):
    """聊天完成API端点"""
    try:
        result_dict = await service.process_request(request)  # 现在返回Dict
        
        if request.stream:
            async def generate_stream():
                # 将Dict序列化为JSON字符串
                content_json = json.dumps(result_dict, ensure_ascii=False)
                chunk = {
                    "id": uuid.uuid4().hex,
                    "object": "chat.completion.chunk",
                    "created": int(time.time()),
                    "model": request.model,
                    "choices": [{
                        "delta": {"content": content_json},
                        "finish_reason": None
                    }]
                }
                yield f"data: {json.dumps(chunk)}\n\n"
                yield f"data: {json.dumps({'choices': [{'finish_reason': 'stop'}]})}\n\n"
                yield "data: [DONE]\n\n"
            
            return StreamingResponse(generate_stream(), media_type="text/event-stream")
        else:
            return {
                "id": uuid.uuid4().hex,
                "object": "chat.completion",
                "created": int(time.time()),
                "model": request.model,
                "choices": [{
                    "message": {
                        "role": "assistant",
                        "content": result_dict  # 直接返回Dict对象
                    },
                    "finish_reason": "stop"
                }],
                "usage": {
                    "prompt_tokens": 0,
                    "completion_tokens": 0,
                    "total_tokens": 0
                }
            }
    
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/otas/UpdateAssetIndex")
async def update_user_asset_index(
    request: UpdateUserAssetIndexRequest
):
    if update_user_asset_index_service is None:
        raise HTTPException(status_code=500, detail="UpdateUserAssetIndexService not initialized")

    try:
        sessionid = await update_user_asset_index_service.update_index(depot_id=request.depot_name, user_id=request.user_id)
        response = {
            "ret": 0,
            "ret_msg": "",
            "session_id": sessionid
        }
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))

    return response

@app.post("/otas/QueryUpdateAssetIndexProgress")
async def query_update_asset_index_progress(request: QueryUpdateAssetIndexProgressRequest):
    if update_user_asset_index_service is None:
        raise HTTPException(status_code=500, detail="UpdateUserAssetIndexService not initialized")

    try:
        session_status = update_user_asset_index_service.get_session_status(request.session_id)
        ret_status = -1
        if session_status:
            is_complete = session_status.get("is_complete", False)
            ret_status = 0 if is_complete else 1

        response = {
            "ret": 0,
            "ret_msg": "",
            "status": ret_status
        }
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))

    return response

@app.post("/otas/SearchUserAsset")
async def search_user_asset(request: SearchUserAssetRequest):
    task_manager = get_async_task_manager()
    """搜索用户资产"""
    if task_manager is None:
        raise HTTPException(status_code=500, detail="TaskManager not initialized")

    try:
        # 创建搜索任务
        search_task = SearchUserAssetTask(
            user_id=request.user_id,
            depot_id=request.depot_id,
            query_text=request.query_content,
            top_k=30,
            priority=TaskPriority.NORMAL
        )
        
        task_id = search_task.task_id
        
        # 用于存储结果的容器
        search_result_container = {}
        
        def result_callback(result: TaskResult):
            """任务完成回调"""
            search_result_container['result'] = result
        
        submit_success = task_manager.submit_task(search_task, callback=result_callback)
        
        if not submit_success:
            raise HTTPException(status_code=500, detail="Failed to submit search task")
        
        # 等待任务完成（设置30秒超时）
        completed = await task_manager.wait_for_task(task_id, timeout=30.0)
        
        if not completed:
            raise HTTPException(status_code=504, detail="Search task timeout")
        
        # 获取结果
        result = search_result_container.get('result')
        if result and isinstance(result, SearchUserAssetTaskResult):
            ret_asset_paths = result.asset_paths if result.success else []
        else:
            ret_asset_paths = []

        # 构建响应
        response = SearchUserAssetResponse(
            ret=0,
            ret_msg="Success",
            asset_paths=ret_asset_paths
        )
        
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))



@app.get("/health")
async def health_check():
    """健康检查端点"""
    return {"status": "healthy", "service": "3d-asset-caption-server"}


@app.get("/")
async def root():
    """根端点"""
    return {"message": "3D Asset Caption Server is running"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="3D Asset Caption Server")
    parser.add_argument("--host", type=str, default="0.0.0.0", help="Host address")
    parser.add_argument("--port", type=int, default=8000, help="Port number")
    parser.add_argument("--vl-model-path", type=str, default="Qwen/Qwen3-VL-4B-Instruct", 
                        help="Path to the Qwen3-VL model (for image description)")
    # 效果好，但时间在3-4s
    parser.add_argument("--instruct-model-path", type=str, default="Qwen/Qwen3-4B-Instruct-2507", 
                        help="Path to the Qwen3-Instruct model (for query analysis)")
    # 当前GPU不支持FP8
    # parser.add_argument("--instruct-model-path", type=str, default="Qwen/Qwen3-4B-Instruct-2507-FP8", 
    #                 help="Path to the Qwen3-Instruct model (for query analysis)")
    # 部署问题太多，容器环境不支持
    # parser.add_argument("--instruct-model-path", type=str, default="Qwen/Qwen3-4B-AWQ", 
    #             help="Path to the Qwen3-Instruct model (for query analysis)")
    # 调用时间2s，但指令遵从差
    # parser.add_argument("--instruct-model-path", type=str, default="Qwen/Qwen3-1.7B", 
    #                     help="Path to the Qwen3-Instruct model (for query analysis)")
    # 调用时间2s，但指令遵从差
    # parser.add_argument("--instruct-model-path", type=str, default="Qwen/Qwen2.5-3B-Instruct", 
    #                     help="Path to the Qwen2.5-Instruct model (for query analysis)")
    
    parser.add_argument("--workers", type=int, default=1, help="Number of worker processes")
    
    args = parser.parse_args()
    app.extra = {"args": args}
    
    print(f"Starting 3D Asset Caption Server...")
    print(f"VL Model (for assets): {args.vl_model_path}")
    print(f"Instruct Model (for queries): {args.instruct_model_path}")
    print(f"Host: {args.host}:{args.port}")
    
    uvicorn.run(
        app, 
        host=args.host, 
        port=args.port, 
        workers=args.workers
    )
