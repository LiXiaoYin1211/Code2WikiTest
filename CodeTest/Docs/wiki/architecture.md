# 架构与模块关系

## 项目概览

本项目是一个基于 FastAPI 的 3D 资产云服务，提供资产描述生成、索引构建和语义搜索功能。技术栈包括 FastAPI、Pydantic 和 Python，入口文件为 `CloudServer/cloud_server.py`。项目包含 28 个文件、327 个符号、6 条路由、318 个导入和 2104 个函数引用。

## 模块结构

项目仅包含一个模块 `CloudServer`，所有代码均位于该模块下。模块内部按功能分为两个子目录：

- **CloudServer/Base/**：基础服务层，包含核心业务逻辑、数据模型、任务管理、搜索核心等。
- **CloudServer/Service/**：服务层，封装业务逻辑供路由调用。

## 路由与入口

所有 6 条路由均定义在 `CloudServer/cloud_server.py` 中：

| 方法 | 路径 | 函数 | 行号 |
|------|------|------|------|
| POST | /chat/completions | chat_completions | 127 |
| POST | /otas/UpdateAssetIndex | update_user_asset_index | 180 |
| POST | /otas/QueryUpdateAssetIndexProgress | query_update_asset_index_progress | 201 |
| POST | /otas/SearchUserAsset | search_user_asset | 225 |
| GET | /health | health_check | 287 |
| GET | / | root | 293 |

路由函数 `chat_completions` 在 `CloudServer/cloud_server.py:153` 处调用 `generate_stream`，这是模块内部函数调用的一个关键证据。

## 核心类与函数调用关系

### 1. 资产缓存管理

**类：`AssetCacheManager`** (`CloudServer/Base/asset_cache_manager.py:12`)

管理用户资产的本地缓存，支持静态网格、蓝图和动画序列三种资产类型。内部使用 `UserAssetCache` 和 `AssetBucket` 模型。

关键调用链：
- `get_staticmesh_asset` → `_ensure_user_cache_loaded` → `_load_user_cache_from_disk` → `_load_staticmesh_file`
- `save_user_cache` → `_save_staticmesh_to_disk` / `_save_blueprint_to_disk` / `_save_animsequence_to_disk`

`_ensure_user_cache_loaded` 在 `CloudServer/Base/asset_cache_manager.py:103` 处实例化 `UserAssetCache`（来自 `.asset_cache_models`）。

### 2. 资产描述生成

**类：`AssetCaptionGenerator`** (`CloudServer/Base/asset_caption_generator.py:18`)

使用 Qwen3-VL 模型生成 3D 资产描述。提供同步和异步两种实现：

- `generate_asset_description`（异步，121行）→ `_generate_asset_description_sync`（同步，138行）
- `generate_chat_response`（异步，560行）→ `_generate_chat_response_sync`（同步，574行）
- `parse_description_response`（668行）→ `_parse_natural_language_description`（744行）

### 3. 异步任务管理

**类：`TaskQueue`** (`CloudServer/Base/async_task_manager.py:32`)
**类：`AsyncTaskManager`** (`CloudServer/Base/async_task_manager.py:152`)

任务队列和异步任务管理器。`create_task_system` 函数（335行）是系统初始化入口，接收 `asset_caption_generator`、`query_analyzer`、`text_encoder`、`asset_cache_manager` 四个参数。

### 4. 搜索系统

**类：`UnifiedSearcher`** (`CloudServer/Base/search_core.py:17`)
**类：`UnifiedSearchSystem`** (`CloudServer/Base/search_core.py:204`)

基于 FAISS 的五维度搜索系统。`load_index` 方法（56行）在 70-74 行调用 `load_idx` 加载五个维度的索引。

### 5. 索引构建

**类：`UnifiedIndexBuilder`** (`CloudServer/Base/caption2index.py:18`)

构建统一的 FAISS 索引。`build_unified_index` 函数（282行）是主入口，调用 `UnifiedIndexBuilder` 类的方法。`build_index_direct` 函数（302行）在 317 行调用 `build_unified_index`。

### 6. 任务执行器

四个任务执行器继承自 `TaskExecutor`（`CloudServer/Base/task_processor.py:20`）：

- `DownloadUserAssetDescExecutor` (`CloudServer/Base/download_user_asset_desc_executor.py:19`)
- `GenerateAssetDescriptionExecutor` (`CloudServer/Base/generate_asset_description_executor.py:16`)
- `UpdateAssetIndexExecutor` (`CloudServer/Base/update_asset_index_executor.py:18`)
- `SearchUserAssetExecutor` (`CloudServer/Base/search_user_asset_executor.py:21`)

### 7. 服务层

**类：`ChatService`** (`CloudServer/Service/chat_service.py:89`)
**类：`UpdateUserAssetIndexService`** (`CloudServer/Service/update_asset_index_service.py:52`)

封装业务逻辑，供路由函数调用。

## 模块内部调用关系

根据模块图边信息，`CloudServer` 模块内部存在函数调用关系，证据包括：

- `CloudServer/Base/caption2index.py:317`：`build_index_direct` 调用 `build_unified_index`
- `CloudServer/Base/db_config.py:10`：`get_user_desc_dir_path` 调用 `get_user_store_root_path`
- `CloudServer/Base/db_config.py:14`：`get_user_mesh_file_path` 调用 `get_user_desc_dir_path`
- `CloudServer/Base/db_config.py:18`：`get_user_index_dir_path` 调用 `get_user_store_root_path`
- `CloudServer/Base/search_core.py:70-74`：`load_index` 多次调用 `load_idx`
- `CloudServer/cloud_server.py:153`：`chat_completions` 调用 `generate_stream`
- `CloudServer/test_cloud_server_api.py:189,196,201,207`：`main` 调用多个测试函数

## 外部依赖

项目依赖的主要外部库包括（按引用次数排序）：

| 依赖 | 引用次数 |
|------|----------|
| 内置/未识别 | 96 |
| typing | 62 |
| Base | 26 |
| traceback | 18 |
| json | 14 |
| asyncio | 9 |
| transformers | 8 |
| time | 8 |
| logging | 8 |
| os | 6 |
| torch | 6 |
| datetime | 6 |
| fastapi | 6 |
| threading | 4 |
| dataclasses | 4 |
| enum, pydantic, numpy, pathlib, uuid | 各3 |
| collections, concurrent, sentence_transformers, faiss, base64, abc, Service | 各2 |
| qwen_vl_utils, sys, aiohttp | 各1 |

## 数据流总结

1. **资产索引更新流程**：路由 `/otas/UpdateAssetIndex` → `UpdateUserAssetIndexService` → `DownloadUserAssetDescExecutor`（下载资产描述）→ `GenerateAssetDescriptionExecutor`（生成描述）→ `UpdateAssetIndexExecutor`（构建 FAISS 索引）
2. **资产搜索流程**：路由 `/otas/SearchUserAsset` → `SearchUserAssetExecutor` → `UnifiedSearchSystem` → `UnifiedSearcher`（五维度搜索）→ `Reranker`/`QwenReranker`（重排序）
3. **聊天流程**：路由 `/chat/completions` → `ChatService` → `AssetCaptionGenerator.generate_chat_response`