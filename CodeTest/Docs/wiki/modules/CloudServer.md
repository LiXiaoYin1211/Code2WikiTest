# CloudServer 模块

## 模块职责

CloudServer 是一个基于 FastAPI 的 3D 资产管理与搜索服务后端模块。它提供了一套完整的 RESTful API，用于处理 3D 资产的描述生成、索引构建、语义搜索以及聊天对话功能。该模块的核心职责包括：

- 提供 HTTP 接口接收客户端请求
- 管理用户 3D 资产的缓存与持久化
- 利用大语言模型（Qwen3-VL）为 3D 资产生成结构化描述
- 构建 FAISS 向量索引以支持多维度语义搜索
- 通过异步任务队列处理耗时操作（如资产下载、描述生成、索引更新）
- 支持查询分析与重排序，提升搜索结果相关性

## 关键文件

| 文件路径 | 职责 |
|---|---|
| `CloudServer/cloud_server.py` | FastAPI 应用入口，定义所有路由和请求处理函数 |
| `CloudServer/Base/asset_caption_generator.py` | 3D 资产描述生成服务，封装 Qwen3-VL 模型 |
| `CloudServer/Base/async_task_manager.py` | 异步任务队列与任务管理器 |
| `CloudServer/Base/asset_cache_manager.py` | 用户资产缓存管理器（单例） |
| `CloudServer/Base/asset_cache_models.py` | 资产数据模型（StaticMeshAsset, BlueprintAsset, AnimSequenceAsset 等） |
| `CloudServer/Base/caption2index.py` | 描述文本到 FAISS 索引的构建器 |
| `CloudServer/Base/search_core.py` | 统一的 FAISS 搜索器与交互式搜索系统 |
| `CloudServer/Base/text_encoder.py` | 文本编码器，用于生成向量嵌入 |
| `CloudServer/Base/query_analyzer.py` | 查询分析服务，解析用户搜索意图 |
| `CloudServer/Base/bge_reranker.py` | BGE 重排器，对搜索结果进行二次排序 |
| `CloudServer/Base/task_models.py` | 任务数据模型定义 |
| `CloudServer/Base/task_processor.py` | 任务处理器抽象基类与实现 |
| `CloudServer/Service/chat_service.py` | 聊天服务，处理对话逻辑 |
| `CloudServer/Service/update_asset_index_service.py` | 资产索引更新服务 |
| `CloudServer/test_cloud_server_api.py` | API 测试脚本 |

## 对外接口/路由

模块通过 FastAPI 暴露 6 个路由，全部定义在 `CloudServer/cloud_server.py` 中：

| 方法 | 路径 | 函数 | 文件:行号 |
|---|---|---|---|
| POST | `/chat/completions` | `chat_completions` | `CloudServer/cloud_server.py:127` |
| POST | `/otas/UpdateAssetIndex` | `update_user_asset_index` | `CloudServer/cloud_server.py:180` |
| POST | `/otas/QueryUpdateAssetIndexProgress` | `query_update_asset_index_progress` | `CloudServer/cloud_server.py:201` |
| POST | `/otas/SearchUserAsset` | `search_user_asset` | `CloudServer/cloud_server.py:225` |
| GET | `/health` | `health_check` | `CloudServer/cloud_server.py:287` |
| GET | `/` | `root` | `CloudServer/cloud_server.py:293` |

## 关键函数与类

### 核心类

| 类名 | 文件 | 行号 | 说明 |
|---|---|---|---|
| `SingletonMeta` | `CloudServer/Base/SingletonMeta.py` | 3-13 | 线程安全的单例元类 |
| `AssetCacheManager` | `CloudServer/Base/asset_cache_manager.py` | 12-282 | 用户资产缓存管理器（单例） |
| `AssetCaptionGenerator` | `CloudServer/Base/asset_caption_generator.py` | 18-924 | 3D 资产描述生成服务（单例） |
| `TaskQueue` | `CloudServer/Base/async_task_manager.py` | 32-149 | 任务队列 |
| `AsyncTaskManager` | `CloudServer/Base/async_task_manager.py` | 152-330 | 异步任务管理器（单例） |
| `UnifiedIndexBuilder` | `CloudServer/Base/caption2index.py` | 18-279 | 统一的 FAISS 索引构建器 |
| `UnifiedSearcher` | `CloudServer/Base/search_core.py` | 17-201 | 统一的 FAISS 搜索器 |
| `UnifiedSearchSystem` | `CloudServer/Base/search_core.py` | 204-441 | 统一的交互式搜索系统 |
| `ChatService` | `CloudServer/Service/chat_service.py` | 89-1160 | 主要的聊天服务 |
| `UpdateUserAssetIndexService` | `CloudServer/Service/update_asset_index_service.py` | 52-260 | 用户资产索引更新服务 |

### 关键函数

| 函数名 | 文件 | 行号 | 说明 |
|---|---|---|---|
| `chat_completions` | `CloudServer/cloud_server.py` | 127 | 处理 `/chat/completions` 请求 |
| `update_user_asset_index` | `CloudServer/cloud_server.py` | 180 | 处理 `/otas/UpdateAssetIndex` 请求 |
| `query_update_asset_index_progress` | `CloudServer/cloud_server.py` | 201 | 查询索引更新进度 |
| `search_user_asset` | `CloudServer/cloud_server.py` | 225 | 搜索用户资产 |
| `create_task_system` | `CloudServer/Base/async_task_manager.py` | 335-373 | 创建任务系统，注册所有执行器 |
| `build_unified_index` | `CloudServer/Base/caption2index.py` | 282-299 | 构建统一索引的主函数 |

## 函数调用与引用关系

### 路由处理函数调用链

```
chat_completions (cloud_server.py:127)
  └─> generate_stream (cloud_server.py:153) [local_call]

update_user_asset_index (cloud_server.py:180)
  └─> UpdateUserAssetIndexService.submit_update_task (update_asset_index_service.py)

query_update_asset_index_progress (cloud_server.py:201)
  └─> UpdateUserAssetIndexService.query_progress (update_asset_index_service.py)

search_user_asset (cloud_server.py:225)
  └─> SearchUserAssetExecutor.execute_sync (search_user_asset_executor.py)
```

### 资产缓存管理器内部调用链

```
AssetCacheManager.get_asset (asset_cache_manager.py:51)
  └─> _ensure_user_cache_loaded (asset_cache_manager.py:101)
       └─> UserAssetCache() (asset_cache_models.py:160) [imported_call]
       └─> _load_user_cache_from_disk (asset_cache_manager.py:106)
            ├─> get_staticmesh_file_path → os.path.join
            ├─> _load_staticmesh_file → json.loads, user_cache.add_asset_from_dict
            ├─> get_blueprint_file_path → os.path.join
            ├─> _load_blueprint_file → json.loads, user_cache.add_asset_from_dict
            ├─> get_animsequence_file_path → os.path.join
            └─> _load_animsequence_file → json.loads, user_cache.add_asset_from_dict
  └─> _cache.get_asset (asset_cache_models.py:180)

AssetCacheManager.save_user_cache (asset_cache_manager.py:76)
  ├─> _save_staticmesh_to_disk → json.dumps, f.write
  ├─> _save_blueprint_to_disk → json.dumps, f.write
  └─> _save_animsequence_to_disk → json.dumps, f.write
```

### 索引构建调用链

```
build_unified_index (caption2index.py:282)
  └─> UnifiedIndexBuilder.build_unified_index (caption2index.py:184)
       ├─> parse_unified_descriptions (caption2index.py:65)
       │    └─> AssetCacheManager (asset_cache_manager.py)
       ├─> build_dimensional_data (caption2index.py:142)
       └─> build_faiss_index (caption2index.py:235)

build_index_direct (caption2index.py:302)
  └─> build_unified_index (caption2index.py:317) [local_call]
```

### 搜索系统调用链

```
UnifiedSearchSystem.search (search_core.py)
  ├─> UnifiedSearcher.search (search_core.py)
  │    └─> faiss.Index.search
  ├─> QueryAnalyzer.analyze (query_analyzer.py)
  └─> Reranker.rerank (bge_reranker.py) 或 QwenReranker.rerank (qwen_reranker.py)
```

### 任务系统调用链

```
create_task_system (async_task_manager.py:335)
  ├─> TaskProcessor.__init__ (task_processor.py:43)
  ├─> DownloadUserAssetDescExecutor (download_user_asset_desc_executor.py:19)
  ├─> GenerateAssetDescriptionExecutor (generate_asset_description_executor.py:16)
  ├─> UpdateAssetIndexExecutor (update_asset_index_executor.py:18)
  └─> SearchUserAssetExecutor (search_user_asset_executor.py:21)
```

### 被调用关系

- `build_index_direct` (caption2index.py:302) 调用 `build_unified_index` (caption2index.py:282)
- `get_user_desc_dir_path` (db_config.py:8) 调用 `get_user_store_root_path` (db_config.py:4)
- `get_user_mesh_file_path` (db_config.py:12) 调用 `get_user_desc_dir_path` (db_config.py:8)
- `get_user_index_dir_path` (db_config.py:16) 调用 `get_user_store_root_path` (db_config.py:4)
- `UnifiedSearcher.load_index` (search_core.py:56) 调用 `load_idx` 多次（行 70-74）
- `main` (test_cloud_server_api.py:181) 调用多个测试函数：`test_health_check`、`test_update_user_asset_index`、`test_query_update_progress`、`test_search_user_asset`

## 依赖与协作

### 内部依赖

CloudServer 模块内部各子模块之间存在紧密的协作关系：

1. **cloud_server.py** 作为入口，依赖所有 Service 层和 Base 层组件
2. **Service 层**（`chat_service.py`、`update_asset_index_service.py`）依赖 Base 层的任务管理、缓存管理、描述生成等组件
3. **Base 层**内部依赖关系：
   - `asset_cache_manager.py` 依赖 `asset_cache_models.py` 和 `SingletonMeta.py`
   - `async_task_manager.py` 依赖 `task_models.py`、`task_processor.py` 以及多个执行器
   - `caption2index.py` 依赖 `asset_cache_manager.py` 和 `settings.py`
   - `search_core.py` 依赖 `text_encoder.py` 和 `settings.py`
   - `asset_caption_generator.py` 依赖 `base_models.py`、`prompt_templates.py`、`SingletonMeta.py`

### 外部依赖

| 依赖 | 用途 |
|---|---|
| `fastapi` | Web 框架，提供路由和请求处理 |
| `pydantic` | 数据模型验证 |
| `transformers` | 加载 Qwen3-VL、Qwen3-Reranker 等模型 |
| `torch` | 深度学习框架 |
| `faiss` | 向量索引构建与搜索 |
| `sentence_transformers` | BGE 重排器 |
| `numpy` | 数值计算 |
| `aiohttp` | 异步 HTTP 请求（资产下载） |
| `qwen_vl_utils` | Qwen 视觉模型工具 |
| `uvicorn` | ASGI 服务器 |

### 协作流程

典型的资产索引更新流程：

1. 客户端 POST `/otas/UpdateAssetIndex` → `update_user_asset_index`
2. `UpdateUserAssetIndexService.submit_update_task` 创建任务会话
3. 任务系统依次执行：
   - `DownloadUserAssetDescExecutor`：从远程下载用户资产描述
   - `GenerateAssetDescriptionExecutor`：调用 `AssetCaptionGenerator` 生成结构化描述
   - `UpdateAssetIndexExecutor`：调用 `UnifiedIndexBuilder` 构建 FAISS 索引
4. 客户端可通过 `/otas/QueryUpdateAssetIndexProgress` 查询进度

## Evidence

- 模块入口文件：`CloudServer/cloud_server.py`（repo_profile.entry_candidates）
- 所有路由定义在 `CloudServer/cloud_server.py` 中，共 6 个路由（routes 数组）
- 单例模式通过 `SingletonMeta` 元类实现（`CloudServer/Base/SingletonMeta.py:3-13`）
- 资产缓存管理器 `AssetCacheManager` 使用 `SingletonMeta`（`asset_cache_manager.py:12`）
- 异步任务管理器 `AsyncTaskManager` 使用 `SingletonMeta`（`async_task_manager.py:152`）
- 描述生成器 `AssetCaptionGenerator` 使用 `SingletonMeta`（`asset_caption_generator.py:18`）
- 任务系统创建函数 `create_task_system` 位于 `async_task_manager.py:335-373`
- 统一索引构建函数 `build_unified_index` 位于 `caption2index.py:282-299`
- 测试脚本 `test_cloud_server_api.py` 中的 `main` 函数调用多个测试函数（`test_cloud_server_api.py:181`）
- 模块共包含 28 个文件、327 个符号、2104 个函数引用（repo_profile.counts）