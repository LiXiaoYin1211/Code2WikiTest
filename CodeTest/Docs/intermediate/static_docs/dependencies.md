# Dependencies static intermediate

## Imported packages

| 依赖 | 出现次数 |
| --- | --- |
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
| enum | 3 |
| pydantic | 3 |
| numpy | 3 |
| pathlib | 3 |
| uuid | 3 |
| collections | 2 |
| concurrent | 2 |
| sentence_transformers | 2 |
| faiss | 2 |
| base64 | 2 |
| abc | 2 |
| Service | 2 |
| qwen_vl_utils | 1 |
| sys | 1 |
| aiohttp | 1 |
| re | 1 |
| argparse | 1 |
| contextlib | 1 |
| uvicorn | 1 |
| requests | 1 |

## Import evidence

| 导入 | 位置 | 模块 |
| --- | --- | --- |
| threading | CloudServer/Base/SingletonMeta.py:1 | CloudServer |
| .SingletonMeta.* | CloudServer/Base/__init__.py:4 | CloudServer |
| .base_models.* | CloudServer/Base/__init__.py:5 | CloudServer |
| .prompt_templates.* | CloudServer/Base/__init__.py:6 | CloudServer |
| .settings.* | CloudServer/Base/__init__.py:7 | CloudServer |
| .mock_asset_caption_generator.MockAssetCaptionGenerator | CloudServer/Base/__init__.py:9 | CloudServer |
| .asset_caption_generator.AssetCaptionGenerator | CloudServer/Base/__init__.py:10 | CloudServer |
| .query_analyzer.QueryAnalyzer | CloudServer/Base/__init__.py:11 | CloudServer |
| .text_encoder.* | CloudServer/Base/__init__.py:13 | CloudServer |
| .task_models.* | CloudServer/Base/__init__.py:14 | CloudServer |
| .async_task_manager.* | CloudServer/Base/__init__.py:15 | CloudServer |
| .task_processor.* | CloudServer/Base/__init__.py:16 | CloudServer |
| .asset_cache_models.* | CloudServer/Base/__init__.py:17 | CloudServer |
| .asset_cache_manager.* | CloudServer/Base/__init__.py:18 | CloudServer |
| .download_user_asset_desc_executor.* | CloudServer/Base/__init__.py:19 | CloudServer |
| .generate_asset_description_executor.* | CloudServer/Base/__init__.py:20 | CloudServer |
| .update_asset_index_executor.* | CloudServer/Base/__init__.py:21 | CloudServer |
| .search_user_asset_executor.* | CloudServer/Base/__init__.py:22 | CloudServer |
| .caption2index.* | CloudServer/Base/__init__.py:23 | CloudServer |
| .bge_reranker.* | CloudServer/Base/__init__.py:24 | CloudServer |
| .qwen_reranker.* | CloudServer/Base/__init__.py:25 | CloudServer |
| os | CloudServer/Base/asset_cache_manager.py:3 | CloudServer |
| json | CloudServer/Base/asset_cache_manager.py:4 | CloudServer |
| traceback | CloudServer/Base/asset_cache_manager.py:5 | CloudServer |
| typing.Dict | CloudServer/Base/asset_cache_manager.py:6 | CloudServer |
| typing.Optional | CloudServer/Base/asset_cache_manager.py:6 | CloudServer |
| typing.Union | CloudServer/Base/asset_cache_manager.py:6 | CloudServer |
| .asset_cache_models.AnimSequenceAsset | CloudServer/Base/asset_cache_manager.py:7 | CloudServer |
| .asset_cache_models.BlueprintAsset | CloudServer/Base/asset_cache_manager.py:7 | CloudServer |
| .asset_cache_models.StaticMeshAsset | CloudServer/Base/asset_cache_manager.py:7 | CloudServer |
| .asset_cache_models.UserAssetCache | CloudServer/Base/asset_cache_manager.py:7 | CloudServer |
| .SingletonMeta.SingletonMeta | CloudServer/Base/asset_cache_manager.py:8 | CloudServer |
| ..settings | CloudServer/Base/asset_cache_manager.py:9 | CloudServer |
| typing.Dict | CloudServer/Base/asset_cache_models.py:4 | CloudServer |
| typing.List | CloudServer/Base/asset_cache_models.py:4 | CloudServer |
| typing.Optional | CloudServer/Base/asset_cache_models.py:4 | CloudServer |
| dataclasses.asdict | CloudServer/Base/asset_cache_models.py:5 | CloudServer |
| dataclasses.dataclass | CloudServer/Base/asset_cache_models.py:5 | CloudServer |
| dataclasses.field | CloudServer/Base/asset_cache_models.py:5 | CloudServer |
| json | CloudServer/Base/asset_cache_models.py:6 | CloudServer |
| traceback | CloudServer/Base/asset_cache_models.py:176 | CloudServer |
| json | CloudServer/Base/asset_caption_generator.py:8 | CloudServer |
| asyncio | CloudServer/Base/asset_caption_generator.py:9 | CloudServer |
| torch | CloudServer/Base/asset_caption_generator.py:10 | CloudServer |
| typing.Dict | CloudServer/Base/asset_caption_generator.py:11 | CloudServer |
| typing.List | CloudServer/Base/asset_caption_generator.py:11 | CloudServer |
| typing.Optional | CloudServer/Base/asset_caption_generator.py:11 | CloudServer |
| typing.Tuple | CloudServer/Base/asset_caption_generator.py:11 | CloudServer |
| transformers.AutoProcessor | CloudServer/Base/asset_caption_generator.py:12 | CloudServer |
| transformers.Qwen2_5_VLForConditionalGeneration | CloudServer/Base/asset_caption_generator.py:12 | CloudServer |
| transformers.Qwen3VLForConditionalGeneration | CloudServer/Base/asset_caption_generator.py:12 | CloudServer |
| qwen_vl_utils.process_vision_info | CloudServer/Base/asset_caption_generator.py:13 | CloudServer |
| .SingletonMeta.SingletonMeta | CloudServer/Base/asset_caption_generator.py:14 | CloudServer |
| ..AssetDescription | CloudServer/Base/asset_caption_generator.py:16 | CloudServer |
| ..ChatMessage | CloudServer/Base/asset_caption_generator.py:16 | CloudServer |
| ..ModelConfig | CloudServer/Base/asset_caption_generator.py:16 | CloudServer |
| ..PromptTemplates | CloudServer/Base/asset_caption_generator.py:16 | CloudServer |
| traceback | CloudServer/Base/asset_caption_generator.py:212 | CloudServer |
| traceback | CloudServer/Base/asset_caption_generator.py:664 | CloudServer |
| asyncio | CloudServer/Base/async_task_manager.py:4 | CloudServer |
| threading | CloudServer/Base/async_task_manager.py:5 | CloudServer |
| time | CloudServer/Base/async_task_manager.py:6 | CloudServer |
| collections.defaultdict | CloudServer/Base/async_task_manager.py:7 | CloudServer |
| collections.deque | CloudServer/Base/async_task_manager.py:7 | CloudServer |
| typing.Any | CloudServer/Base/async_task_manager.py:8 | CloudServer |
| typing.Callable | CloudServer/Base/async_task_manager.py:8 | CloudServer |
| typing.Dict | CloudServer/Base/async_task_manager.py:8 | CloudServer |
| typing.List | CloudServer/Base/async_task_manager.py:8 | CloudServer |
| typing.Optional | CloudServer/Base/async_task_manager.py:8 | CloudServer |
| concurrent.futures.ThreadPoolExecutor | CloudServer/Base/async_task_manager.py:9 | CloudServer |
| logging | CloudServer/Base/async_task_manager.py:10 | CloudServer |
| datetime.datetime | CloudServer/Base/async_task_manager.py:11 | CloudServer |
| datetime.timedelta | CloudServer/Base/async_task_manager.py:11 | CloudServer |
| .task_models.BaseTask | CloudServer/Base/async_task_manager.py:13 | CloudServer |
| .task_models.TaskPriority | CloudServer/Base/async_task_manager.py:13 | CloudServer |
| .task_models.TaskQueueStats | CloudServer/Base/async_task_manager.py:13 | CloudServer |
| .task_models.TaskResult | CloudServer/Base/async_task_manager.py:13 | CloudServer |
| .task_models.TaskStatus | CloudServer/Base/async_task_manager.py:13 | CloudServer |
| .SingletonMeta.SingletonMeta | CloudServer/Base/async_task_manager.py:16 | CloudServer |
| .task_processor.TaskProcessor | CloudServer/Base/async_task_manager.py:18 | CloudServer |
| .download_user_asset_desc_executor.DownloadUserAssetDescExecutor | CloudServer/Base/async_task_manager.py:19 | CloudServer |
| .generate_asset_description_executor.GenerateAssetDescriptionExecutor | CloudServer/Base/async_task_manager.py:20 | CloudServer |
| .update_asset_index_executor.UpdateAssetIndexExecutor | CloudServer/Base/async_task_manager.py:21 | CloudServer |
| .search_user_asset_executor.SearchUserAssetExecutor | CloudServer/Base/async_task_manager.py:22 | CloudServer |
| .asset_cache_manager.AssetCacheManager | CloudServer/Base/async_task_manager.py:23 | CloudServer |
| .asset_caption_generator.AssetCaptionGenerator | CloudServer/Base/async_task_manager.py:24 | CloudServer |
| .text_encoder.TextEncoder | CloudServer/Base/async_task_manager.py:25 | CloudServer |
| datetime.datetime | CloudServer/Base/async_task_manager.py:89 | CloudServer |
| torch | CloudServer/Base/base_models.py:4 | CloudServer |
| enum.Enum | CloudServer/Base/base_models.py:5 | CloudServer |
| typing.List | CloudServer/Base/base_models.py:6 | CloudServer |
| typing.Literal | CloudServer/Base/base_models.py:6 | CloudServer |
| typing.Optional | CloudServer/Base/base_models.py:6 | CloudServer |
| typing.Union | CloudServer/Base/base_models.py:6 | CloudServer |
| dataclasses.dataclass | CloudServer/Base/base_models.py:7 | CloudServer |
| pydantic.BaseModel | CloudServer/Base/base_models.py:8 | CloudServer |
| torch | CloudServer/Base/bge_reranker.py:1 | CloudServer |
| sentence_transformers.cross_encoder.CrossEncoder | CloudServer/Base/bge_reranker.py:2 | CloudServer |
| typing.Any | CloudServer/Base/bge_reranker.py:3 | CloudServer |
| typing.Dict | CloudServer/Base/bge_reranker.py:3 | CloudServer |
| typing.List | CloudServer/Base/bge_reranker.py:3 | CloudServer |
| json | CloudServer/Base/bge_reranker.py:4 | CloudServer |
| json | CloudServer/Base/caption2index.py:8 | CloudServer |
| sys | CloudServer/Base/caption2index.py:9 | CloudServer |
| numpy | CloudServer/Base/caption2index.py:10 | CloudServer |
| faiss | CloudServer/Base/caption2index.py:11 | CloudServer |
| pathlib.Path | CloudServer/Base/caption2index.py:12 | CloudServer |
| typing.Dict | CloudServer/Base/caption2index.py:13 | CloudServer |
| typing.List | CloudServer/Base/caption2index.py:13 | CloudServer |
| typing.Tuple | CloudServer/Base/caption2index.py:13 | CloudServer |
| ..settings | CloudServer/Base/caption2index.py:15 | CloudServer |
| .asset_cache_manager.AssetCacheManager | CloudServer/Base/caption2index.py:70 | CloudServer |
| traceback | CloudServer/Base/caption2index.py:137 | CloudServer |
| traceback | CloudServer/Base/caption2index.py:290 | CloudServer |
| .asset_cache_manager.AssetCacheManager | CloudServer/Base/caption2index.py:305 | CloudServer |
| traceback | CloudServer/Base/caption2index.py:326 | CloudServer |
| os | CloudServer/Base/db_config.py:1 | CloudServer |
| ..settings | CloudServer/Base/db_config.py:2 | CloudServer |
| time | CloudServer/Base/download_user_asset_desc_executor.py:4 | CloudServer |
| asyncio | CloudServer/Base/download_user_asset_desc_executor.py:5 | CloudServer |
| json | CloudServer/Base/download_user_asset_desc_executor.py:6 | CloudServer |
| base64 | CloudServer/Base/download_user_asset_desc_executor.py:7 | CloudServer |
| typing.Any | CloudServer/Base/download_user_asset_desc_executor.py:8 | CloudServer |
| typing.Dict | CloudServer/Base/download_user_asset_desc_executor.py:8 | CloudServer |
| typing.List | CloudServer/Base/download_user_asset_desc_executor.py:8 | CloudServer |
| typing.Optional | CloudServer/Base/download_user_asset_desc_executor.py:8 | CloudServer |
| logging | CloudServer/Base/download_user_asset_desc_executor.py:9 | CloudServer |
| aiohttp | CloudServer/Base/download_user_asset_desc_executor.py:10 | CloudServer |
| .task_models.DownloadUserAssetDescTask | CloudServer/Base/download_user_asset_desc_executor.py:12 | CloudServer |
| .task_models.DownloadUserAssetDescTaskResult | CloudServer/Base/download_user_asset_desc_executor.py:12 | CloudServer |
| .task_models.TaskResult | CloudServer/Base/download_user_asset_desc_executor.py:12 | CloudServer |
| .task_models.UserAssetItem | CloudServer/Base/download_user_asset_desc_executor.py:12 | CloudServer |
| .task_processor.TaskExecutor | CloudServer/Base/download_user_asset_desc_executor.py:13 | CloudServer |
| .asset_cache_manager.AssetCacheManager | CloudServer/Base/download_user_asset_desc_executor.py:14 | CloudServer |
| base64 | CloudServer/Base/generate_asset_description_executor.py:4 | CloudServer |
| logging | CloudServer/Base/generate_asset_description_executor.py:5 | CloudServer |
| .task_models.GenerateAssetDescriptionTask | CloudServer/Base/generate_asset_description_executor.py:7 | CloudServer |
| .task_models.GenerateAssetDescriptionTaskResult | CloudServer/Base/generate_asset_description_executor.py:7 | CloudServer |
| .task_models.TaskResult | CloudServer/Base/generate_asset_description_executor.py:7 | CloudServer |
| .task_models.UserAssetDescItem | CloudServer/Base/generate_asset_description_executor.py:7 | CloudServer |
| .task_models.UserAssetItem | CloudServer/Base/generate_asset_description_executor.py:7 | CloudServer |
| .task_processor.TaskExecutor | CloudServer/Base/generate_asset_description_executor.py:8 | CloudServer |
| .asset_caption_generator.AssetCaptionGenerator | CloudServer/Base/generate_asset_description_executor.py:9 | CloudServer |
| .text_encoder.TextEncoder | CloudServer/Base/generate_asset_description_executor.py:11 | CloudServer |
| json | CloudServer/Base/mock_asset_caption_generator.py:8 | CloudServer |
| asyncio | CloudServer/Base/mock_asset_caption_generator.py:9 | CloudServer |
| typing.List | CloudServer/Base/mock_asset_caption_generator.py:10 | CloudServer |
| typing.Optional | CloudServer/Base/mock_asset_caption_generator.py:10 | CloudServer |
| .SingletonMeta.SingletonMeta | CloudServer/Base/mock_asset_caption_generator.py:11 | CloudServer |
| .base_models.AssetDescription | CloudServer/Base/mock_asset_caption_generator.py:12 | CloudServer |
| .base_models.ChatMessage | CloudServer/Base/mock_asset_caption_generator.py:12 | CloudServer |
| .base_models.ModelConfig | CloudServer/Base/mock_asset_caption_generator.py:12 | CloudServer |
| .prompt_templates.PromptTemplates | CloudServer/Base/mock_asset_caption_generator.py:13 | CloudServer |
| asyncio | CloudServer/Base/query_analyzer.py:7 | CloudServer |
| torch | CloudServer/Base/query_analyzer.py:8 | CloudServer |
| typing.Dict | CloudServer/Base/query_analyzer.py:9 | CloudServer |
| typing.List | CloudServer/Base/query_analyzer.py:9 | CloudServer |
| typing.Optional | CloudServer/Base/query_analyzer.py:9 | CloudServer |
| transformers.AutoModelForCausalLM | CloudServer/Base/query_analyzer.py:10 | CloudServer |
| transformers.AutoTokenizer | CloudServer/Base/query_analyzer.py:10 | CloudServer |
| .SingletonMeta.SingletonMeta | CloudServer/Base/query_analyzer.py:11 | CloudServer |
| ..ChatMessage | CloudServer/Base/query_analyzer.py:12 | CloudServer |
| ..ModelConfig | CloudServer/Base/query_analyzer.py:12 | CloudServer |
| transformers.activations | CloudServer/Base/query_analyzer.py:16 | CloudServer |
| time | CloudServer/Base/query_analyzer.py:127 | CloudServer |
| traceback | CloudServer/Base/query_analyzer.py:200 | CloudServer |
| traceback | CloudServer/Base/query_analyzer.py:305 | CloudServer |
| torch | CloudServer/Base/qwen_reranker.py:1 | CloudServer |
| transformers.AutoModelForCausalLM | CloudServer/Base/qwen_reranker.py:2 | CloudServer |
| transformers.AutoTokenizer | CloudServer/Base/qwen_reranker.py:2 | CloudServer |
| typing.Any | CloudServer/Base/qwen_reranker.py:3 | CloudServer |
| typing.Dict | CloudServer/Base/qwen_reranker.py:3 | CloudServer |
| typing.List | CloudServer/Base/qwen_reranker.py:3 | CloudServer |
| typing.Tuple | CloudServer/Base/qwen_reranker.py:3 | CloudServer |
| json | CloudServer/Base/qwen_reranker.py:4 | CloudServer |
| json | CloudServer/Base/search_core.py:8 | CloudServer |
| pathlib.Path | CloudServer/Base/search_core.py:9 | CloudServer |
| typing.Dict | CloudServer/Base/search_core.py:10 | CloudServer |
| typing.List | CloudServer/Base/search_core.py:10 | CloudServer |
| numpy | CloudServer/Base/search_core.py:11 | CloudServer |
| faiss | CloudServer/Base/search_core.py:12 | CloudServer |
| datetime.datetime | CloudServer/Base/search_core.py:13 | CloudServer |
| os | CloudServer/Base/search_core.py:14 | CloudServer |
| traceback | CloudServer/Base/search_core.py:219 | CloudServer |
| traceback | CloudServer/Base/search_core.py:341 | CloudServer |
| traceback | CloudServer/Base/search_core.py:420 | CloudServer |
| json | CloudServer/Base/search_user_asset_executor.py:4 | CloudServer |
| os | CloudServer/Base/search_user_asset_executor.py:5 | CloudServer |
| logging | CloudServer/Base/search_user_asset_executor.py:6 | CloudServer |
| typing.List | CloudServer/Base/search_user_asset_executor.py:7 | CloudServer |
| .task_models.BaseTask | CloudServer/Base/search_user_asset_executor.py:9 | CloudServer |
| .task_models.SearchUserAssetTask | CloudServer/Base/search_user_asset_executor.py:9 | CloudServer |
| .task_models.SearchUserAssetTaskResult | CloudServer/Base/search_user_asset_executor.py:9 | CloudServer |
| .task_models.TaskPriority | CloudServer/Base/search_user_asset_executor.py:9 | CloudServer |
| .task_models.TaskResult | CloudServer/Base/search_user_asset_executor.py:9 | CloudServer |
| .task_processor.TaskExecutor | CloudServer/Base/search_user_asset_executor.py:10 | CloudServer |
| .text_encoder.TextEncoder | CloudServer/Base/search_user_asset_executor.py:11 | CloudServer |
| .prompt_templates.PromptTemplates | CloudServer/Base/search_user_asset_executor.py:12 | CloudServer |
| .db_config.* | CloudServer/Base/search_user_asset_executor.py:13 | CloudServer |
| .search_core.UnifiedSearchSystem | CloudServer/Base/search_user_asset_executor.py:14 | CloudServer |
| ..settings | CloudServer/Base/search_user_asset_executor.py:15 | CloudServer |
| uuid | CloudServer/Base/task_models.py:4 | CloudServer |
| datetime.datetime | CloudServer/Base/task_models.py:5 | CloudServer |
| enum.Enum | CloudServer/Base/task_models.py:6 | CloudServer |
| typing.Any | CloudServer/Base/task_models.py:7 | CloudServer |
| typing.Dict | CloudServer/Base/task_models.py:7 | CloudServer |
| typing.List | CloudServer/Base/task_models.py:7 | CloudServer |
| typing.Optional | CloudServer/Base/task_models.py:7 | CloudServer |
| pydantic.BaseModel | CloudServer/Base/task_models.py:8 | CloudServer |
| pydantic.Field | CloudServer/Base/task_models.py:8 | CloudServer |
| .base_models.AssetDescription | CloudServer/Base/task_models.py:9 | CloudServer |
| asyncio | CloudServer/Base/task_processor.py:4 | CloudServer |
| threading | CloudServer/Base/task_processor.py:5 | CloudServer |
| time | CloudServer/Base/task_processor.py:6 | CloudServer |
| traceback | CloudServer/Base/task_processor.py:7 | CloudServer |
| abc.ABC | CloudServer/Base/task_processor.py:8 | CloudServer |
| abc.abstractmethod | CloudServer/Base/task_processor.py:8 | CloudServer |
| datetime.datetime | CloudServer/Base/task_processor.py:9 | CloudServer |
| typing.Any | CloudServer/Base/task_processor.py:10 | CloudServer |
| typing.Awaitable | CloudServer/Base/task_processor.py:10 | CloudServer |
| typing.Dict | CloudServer/Base/task_processor.py:10 | CloudServer |
| typing.Optional | CloudServer/Base/task_processor.py:10 | CloudServer |
| typing.TYPE_CHECKING | CloudServer/Base/task_processor.py:10 | CloudServer |
| typing.Union | CloudServer/Base/task_processor.py:10 | CloudServer |
| logging | CloudServer/Base/task_processor.py:11 | CloudServer |
| .task_models.BaseTask | CloudServer/Base/task_processor.py:13 | CloudServer |
| .task_models.TaskResult | CloudServer/Base/task_processor.py:13 | CloudServer |
| .task_models.TaskStatus | CloudServer/Base/task_processor.py:13 | CloudServer |
| .async_task_manager.AsyncTaskManager | CloudServer/Base/task_processor.py:16 | CloudServer |
| asyncio | CloudServer/Base/text_encoder.py:4 | CloudServer |
| numpy | CloudServer/Base/text_encoder.py:5 | CloudServer |
| typing.Dict | CloudServer/Base/text_encoder.py:6 | CloudServer |
| typing.List | CloudServer/Base/text_encoder.py:6 | CloudServer |
| typing.Optional | CloudServer/Base/text_encoder.py:6 | CloudServer |
| sentence_transformers.SentenceTransformer | CloudServer/Base/text_encoder.py:7 | CloudServer |
| .SingletonMeta.SingletonMeta | CloudServer/Base/text_encoder.py:8 | CloudServer |
| asyncio | CloudServer/Base/update_asset_index_executor.py:4 | CloudServer |
| concurrent.futures | CloudServer/Base/update_asset_index_executor.py:5 | CloudServer |
| typing.Optional | CloudServer/Base/update_asset_index_executor.py:6 | CloudServer |
| logging | CloudServer/Base/update_asset_index_executor.py:7 | CloudServer |
