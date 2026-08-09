# 接口文档

本页面记录了 CloudServer 模块中所有 FastAPI 路由接口，包括请求方法、路径、处理函数及其内部调用关系。

## 路由总览

CloudServer 模块共注册 6 个路由，全部定义在 `CloudServer/cloud_server.py` 中。技术栈基于 FastAPI + Pydantic + Python。

| 方法 | 路径 | 处理函数 | 文件 | 行号 |
|------|------|----------|------|------|
| POST | /chat/completions | chat_completions | CloudServer/cloud_server.py | 127 |
| POST | /otas/UpdateAssetIndex | update_user_asset_index | CloudServer/cloud_server.py | 180 |
| POST | /otas/QueryUpdateAssetIndexProgress | query_update_asset_index_progress | CloudServer/cloud_server.py | 201 |
| POST | /otas/SearchUserAsset | search_user_asset | CloudServer/cloud_server.py | 225 |
| GET  | /health | health_check | CloudServer/cloud_server.py | 287 |
| GET  | / | root | CloudServer/cloud_server.py | 293 |

## 路由详情与调用关系

### POST /chat/completions

**处理函数**: `chat_completions` (CloudServer/cloud_server.py:127)

该接口通过 `app.post` 装饰器注册（cloud_server.py:126）。内部调用链如下：

- 使用 `fastapi.Depends` 注入依赖（cloud_server.py:129）
- 调用 `service.process_request` 处理请求（cloud_server.py:133）
- 调用 `json.dumps` 序列化数据（cloud_server.py:138, 149, 150）
- 调用 `uuid.uuid4` 生成唯一标识（cloud_server.py:140, 156）
- 调用 `time.time` 记录时间戳（cloud_server.py:142, 158）
- 调用 `generate_stream` 生成流式响应（cloud_server.py:153）
- 返回 `fastapi.responses.StreamingResponse`（cloud_server.py:153）
- 异常时调用 `traceback.print_exc` 并抛出 `fastapi.HTTPException`（cloud_server.py:176-177）

### POST /otas/UpdateAssetIndex

**处理函数**: `update_user_asset_index` (CloudServer/cloud_server.py:180)

通过 `app.post` 装饰器注册（cloud_server.py:179）。内部调用链：

- 调用 `update_user_asset_index_service.update_index` 执行索引更新（cloud_server.py:187）
- 异常时调用 `traceback.print_exc` 并抛出 `fastapi.HTTPException`（cloud_server.py:195-196）

### POST /otas/QueryUpdateAssetIndexProgress

**处理函数**: `query_update_asset_index_progress` (CloudServer/cloud_server.py:201)

通过 `app.post` 装饰器注册（cloud_server.py:200）。内部调用链：

- 调用 `update_user_asset_index_service.get_session_status` 获取会话状态（cloud_server.py:206）
- 调用 `session_status.get` 读取状态数据（cloud_server.py:209）
- 异常时调用 `traceback.print_exc` 并抛出 `fastapi.HTTPException`（cloud_server.py:219-220）

### POST /otas/SearchUserAsset

**处理函数**: `search_user_asset` (CloudServer/cloud_server.py:225)

通过 `app.post` 装饰器注册（cloud_server.py:224）。内部调用链：

- 调用 `get_async_task_manager` 获取异步任务管理器（cloud_server.py:226）
- 实例化 `SearchUserAssetTask` 任务对象（cloud_server.py:233）
- 调用 `task_manager.submit_task` 提交任务（cloud_server.py:250）
- 调用 `task_manager.wait_for_task` 等待任务完成（cloud_server.py:256）
- 调用 `search_result_container.get` 获取搜索结果（cloud_server.py:262）
- 使用 `isinstance` 检查结果类型（cloud_server.py:263）
- 构建 `SearchUserAssetResponse` 响应对象（cloud_server.py:269）
- 异常时调用 `traceback.print_exc` 并抛出 `fastapi.HTTPException`（cloud_server.py:281-282）

### GET /health

**处理函数**: `health_check` (CloudServer/cloud_server.py:287)

通过 `app.get` 装饰器注册（cloud_server.py:286）。该接口为健康检查端点，无额外内部调用。

### GET /

**处理函数**: `root` (CloudServer/cloud_server.py:293)

通过 `app.get` 装饰器注册（cloud_server.py:292）。该接口为根路径端点，无额外内部调用。

## 关键依赖与引用

所有路由均定义在 `CloudServer/cloud_server.py` 模块中。核心外部依赖包括：

- **fastapi**: 用于路由注册（`app.post`, `app.get`）、依赖注入（`Depends`）、异常处理（`HTTPException`）和流式响应（`StreamingResponse`）
- **json**: 用于数据序列化（`json.dumps`）
- **uuid**: 用于生成唯一标识（`uuid.uuid4`）
- **time**: 用于时间戳记录（`time.time`）
- **traceback**: 用于异常堆栈打印（`traceback.print_exc`）

内部服务调用涉及 `service.process_request`、`update_user_asset_index_service`、`get_async_task_manager`、`task_manager`、`search_result_container` 等模块级对象，以及 `generate_stream`、`SearchUserAssetTask`、`SearchUserAssetResponse` 等本地定义。