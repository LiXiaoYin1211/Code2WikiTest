# 函数调用与引用

## 模块概览

本页面记录 `CloudServer` 模块内部的函数调用关系。该模块基于 FastAPI + Pydantic 技术栈，包含 28 个文件、327 个符号、6 条路由和 2104 条函数引用。

## 核心调用链：AssetCacheManager

`CloudServer/Base/asset_cache_manager.py` 是模块中函数引用最密集的文件，包含完整的资产缓存管理调用链。

### 入口方法调用关系

| 调用者 | 被调用者 | 文件位置 | 行号 |
|--------|----------|----------|------|
| `get_staticmesh_asset` | `self._ensure_user_cache_loaded` | asset_cache_manager.py | 37 |
| `get_staticmesh_asset` | `self._cache.bucket.staticmesh.get` | asset_cache_manager.py | 38 |
| `get_blueprint_asset` | `self._ensure_user_cache_loaded` | asset_cache_manager.py | 42 |
| `get_blueprint_asset` | `self._cache.bucket.blueprint.get` | asset_cache_manager.py | 43 |
| `get_animsequence_asset` | `self._ensure_user_cache_loaded` | asset_cache_manager.py | 47 |
| `get_animsequence_asset` | `self._cache.bucket.animsequence.get` | asset_cache_manager.py | 48 |
| `get_asset` | `self._ensure_user_cache_loaded` | asset_cache_manager.py | 52 |
| `get_asset` | `self._cache.get_asset` | asset_cache_manager.py | 54 |

**证据**：所有 getter 方法（`get_staticmesh_asset`、`get_blueprint_asset`、`get_animsequence_asset`、`get_asset`）均首先调用 `self._ensure_user_cache_loaded`（asset_cache_manager.py:37,42,47,52），然后委托给 `self._cache` 的对应方法。

### 添加方法调用关系

| 调用者 | 被调用者 | 文件位置 | 行号 |
|--------|----------|----------|------|
| `add_staticmesh_asset` | `self._ensure_user_cache_loaded` | asset_cache_manager.py | 58 |
| `add_staticmesh_asset` | `self._cache.bucket.add_staticmesh` | asset_cache_manager.py | 59 |
| `add_blueprint_asset` | `self._ensure_user_cache_loaded` | asset_cache_manager.py | 64 |
| `add_blueprint_asset` | `self._cache.bucket.add_blueprint` | asset_cache_manager.py | 65 |
| `add_animsequence_asset` | `self._ensure_user_cache_loaded` | asset_cache_manager.py | 70 |
| `add_animsequence_asset` | `self._cache.bucket.add_animsequence` | asset_cache_manager.py | 71 |

**证据**：所有 add 方法同样先调用 `self._ensure_user_cache_loaded`，然后调用 `self._cache.bucket` 的对应 add 方法（asset_cache_manager.py:58-71）。

### 持久化调用链

`save_user_cache` 方法（asset_cache_manager.py:76）的调用链：

```
save_user_cache
  ├── self._save_staticmesh_to_disk    (line 82)
  ├── self._save_blueprint_to_disk     (line 83)
  ├── self._save_animsequence_to_disk  (line 84)
  └── self._cache.get_stats            (line 86)
```

每个 `_save_*_to_disk` 方法内部调用：
- `self.get_*_file_path` 获取路径
- `os.makedirs(os.path.dirname(...))` 创建目录
- `open(...)` 打开文件
- `json.dumps(asset.to_dict())` 序列化
- `f.write(...)` 写入

**证据**：`_save_staticmesh_to_disk` 调用链位于 asset_cache_manager.py:224-242，`_save_blueprint_to_disk` 位于 :244-262，`_save_animsequence_to_disk` 位于 :264-282。

### 磁盘加载调用链

`_load_user_cache_from_disk` 方法（asset_cache_manager.py:106）的调用链：

```
_load_user_cache_from_disk
  ├── self.get_staticmesh_file_path    (line 110)
  ├── self._load_staticmesh_file       (line 111)
  ├── self.get_blueprint_file_path     (line 114)
  ├── self._load_blueprint_file        (line 115)
  ├── self.get_animsequence_file_path  (line 117)
  └── self._load_animsequence_file     (line 118)
```

每个 `_load_*_file` 方法内部调用：
- `os.path.exists(...)` 检查文件存在
- `open(...)` 打开文件
- `enumerate(...)` 遍历行
- `json.loads(...)` 反序列化
- `user_cache.add_asset_from_dict(...)` 添加资产

**证据**：`_load_staticmesh_file` 调用链位于 asset_cache_manager.py:122-152，`_load_blueprint_file` 位于 :156-186，`_load_animsequence_file` 位于 :190-220。

## 路径构建方法

`AssetCacheManager` 中的路径构建方法均调用 `os.path.join`：

| 方法 | 被调用者 | 文件位置 | 行号 |
|------|----------|----------|------|
| `get_user_root_dir` | `os.path.join` | asset_cache_manager.py | 19 |
| `get_user_desc_dir` | `os.path.join`, `self.get_user_root_dir` | asset_cache_manager.py | 22 |
| `get_user_index_dir` | `os.path.join`, `self.get_user_root_dir` | asset_cache_manager.py | 25 |
| `get_staticmesh_file_path` | `os.path.join`, `self.get_user_desc_dir` | asset_cache_manager.py | 28 |
| `get_blueprint_file_path` | `os.path.join`, `self.get_user_desc_dir` | asset_cache_manager.py | 31 |
| `get_animsequence_file_path` | `os.path.join`, `self.get_user_desc_dir` | asset_cache_manager.py | 34 |

**证据**：所有路径方法均依赖 `os.path.join`（来自 `os` 模块），且 `get_user_desc_dir` 和 `get_user_index_dir` 调用 `self.get_user_root_dir`，文件路径方法调用 `self.get_user_desc_dir`。

## 跨模块引用

`CloudServer` 模块内部存在跨文件函数调用，证据包括：

- `CloudServer/Base/caption2index.py:317`
- `CloudServer/Base/db_config.py:10,14,18`
- `CloudServer/Base/search_core.py:70-74`
- `CloudServer/cloud_server.py:153`
- `CloudServer/test_cloud_server_api.py:189,196,201,207`

**证据**：cross_module_edges 显示 source 和 target 均为 `CloudServer`，reason 为 `function_call`，表明这些引用发生在模块内部不同文件之间。

## 单例模式引用

`CloudServer/Base/SingletonMeta.py` 中的 `__call__` 方法（第7行）调用 `super()` 和 `super.__call__()`（第11行），实现单例元类。

**证据**：function_refs_by_module 中 `__call__` 调用 `super` 和 `super.__call__`，位于 SingletonMeta.py:7,11。

## 统计信息

- 总函数引用数：2104
- 模块内文件数：28
- 模块内符号数：327
- 路由数：6
- 导入数：318