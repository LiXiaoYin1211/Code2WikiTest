# Module: CloudServer static intermediate

## Key files

| 文件 | 语言 | 大小 bytes | 测试文件 |
| --- | --- | --- | --- |
| CloudServer/Base/SingletonMeta.py | Python | 379 | 否 |
| CloudServer/Base/__init__.py | Python | 815 | 否 |
| CloudServer/Base/asset_cache_manager.py | Python | 12887 | 否 |
| CloudServer/Base/asset_cache_models.py | Python | 7808 | 否 |
| CloudServer/Base/asset_caption_generator.py | Python | 37532 | 否 |
| CloudServer/Base/async_task_manager.py | Python | 15496 | 否 |
| CloudServer/Base/base_models.py | Python | 4170 | 否 |
| CloudServer/Base/bge_reranker.py | Python | 7894 | 否 |
| CloudServer/Base/caption2index.py | Python | 13096 | 否 |
| CloudServer/Base/db_config.py | Python | 775 | 否 |
| CloudServer/Base/download_user_asset_desc_executor.py | Python | 6928 | 否 |
| CloudServer/Base/generate_asset_description_executor.py | Python | 3761 | 否 |
| CloudServer/Base/mock_asset_caption_generator.py | Python | 8184 | 否 |
| CloudServer/Base/prompt_templates.py | Python | 52064 | 否 |
| CloudServer/Base/query_analyzer.py | Python | 12938 | 否 |
| CloudServer/Base/qwen_reranker.py | Python | 8001 | 否 |
| CloudServer/Base/search_core.py | Python | 17643 | 否 |
| CloudServer/Base/search_user_asset_executor.py | Python | 4782 | 否 |
| CloudServer/Base/settings.py | Python | 854 | 否 |
| CloudServer/Base/task_models.py | Python | 3450 | 否 |
| CloudServer/Base/task_processor.py | Python | 7433 | 否 |
| CloudServer/Base/text_encoder.py | Python | 24364 | 否 |
| CloudServer/Base/update_asset_index_executor.py | Python | 3375 | 否 |
| CloudServer/Service/__init__.py | Python | 642 | 否 |
| CloudServer/Service/chat_service.py | Python | 55261 | 否 |
| CloudServer/Service/update_asset_index_service.py | Python | 10312 | 否 |
| CloudServer/cloud_server.py | Python | 11946 | 否 |
| CloudServer/test_cloud_server_api.py | Python | 7166 | 是 |

## Public interfaces

| 方法 | 路径 | Handler | 位置 |
| --- | --- | --- | --- |
| POST | /chat/completions | chat_completions | CloudServer/cloud_server.py:127 |
| POST | /otas/UpdateAssetIndex | update_user_asset_index | CloudServer/cloud_server.py:180 |
| POST | /otas/QueryUpdateAssetIndexProgress | query_update_asset_index_progress | CloudServer/cloud_server.py:201 |
| POST | /otas/SearchUserAsset | search_user_asset | CloudServer/cloud_server.py:225 |
| GET | /health | health_check | CloudServer/cloud_server.py:287 |
| GET | / | root | CloudServer/cloud_server.py:293 |

## Symbols

| 类型 | 名称 | 签名 | 位置 |
| --- | --- | --- | --- |
| class | SingletonMeta | class SingletonMeta(type) | CloudServer/Base/SingletonMeta.py:3-13 |
| function | __call__ | __call__(cls, *args, **kwargs) | CloudServer/Base/SingletonMeta.py:7-13 |
| class | AssetCacheManager | class AssetCacheManager | CloudServer/Base/asset_cache_manager.py:12-282 |
| function | __init__ | __init__(self, base_cache_dir) | CloudServer/Base/asset_cache_manager.py:13-16 |
| function | get_user_root_dir | get_user_root_dir(self, username) | CloudServer/Base/asset_cache_manager.py:18-19 |
| function | get_user_desc_dir | get_user_desc_dir(self, username) | CloudServer/Base/asset_cache_manager.py:21-22 |
| function | get_user_index_dir | get_user_index_dir(self, username) | CloudServer/Base/asset_cache_manager.py:24-25 |
| function | get_staticmesh_file_path | get_staticmesh_file_path(self, username) | CloudServer/Base/asset_cache_manager.py:27-28 |
| function | get_blueprint_file_path | get_blueprint_file_path(self, username) | CloudServer/Base/asset_cache_manager.py:30-31 |
| function | get_animsequence_file_path | get_animsequence_file_path(self, username) | CloudServer/Base/asset_cache_manager.py:33-34 |
| function | get_staticmesh_asset | get_staticmesh_asset(self, username, path) | CloudServer/Base/asset_cache_manager.py:36-39 |
| function | get_blueprint_asset | get_blueprint_asset(self, username, path) | CloudServer/Base/asset_cache_manager.py:41-44 |
| function | get_animsequence_asset | get_animsequence_asset(self, username, path) | CloudServer/Base/asset_cache_manager.py:46-49 |
| function | get_asset | get_asset(self, username, path) | CloudServer/Base/asset_cache_manager.py:51-55 |
| function | add_staticmesh_asset | add_staticmesh_asset(self, username, asset) | CloudServer/Base/asset_cache_manager.py:57-61 |
| function | add_blueprint_asset | add_blueprint_asset(self, username, asset) | CloudServer/Base/asset_cache_manager.py:63-67 |
| function | add_animsequence_asset | add_animsequence_asset(self, username, asset) | CloudServer/Base/asset_cache_manager.py:69-73 |
| function | save_user_cache | save_user_cache(self, username) | CloudServer/Base/asset_cache_manager.py:76-87 |
| function | get_user_stats | get_user_stats(self, username) | CloudServer/Base/asset_cache_manager.py:89-91 |
| function | clear_user_cache | clear_user_cache(self, username) | CloudServer/Base/asset_cache_manager.py:93-96 |
| function | get_all_cached_users | get_all_cached_users(self) | CloudServer/Base/asset_cache_manager.py:98-99 |
| function | _ensure_user_cache_loaded | _ensure_user_cache_loaded(self, username) | CloudServer/Base/asset_cache_manager.py:101-104 |
| function | _load_user_cache_from_disk | _load_user_cache_from_disk(self, username) | CloudServer/Base/asset_cache_manager.py:106-120 |
| function | _load_staticmesh_file | _load_staticmesh_file(self, username, file_path, user_cache) | CloudServer/Base/asset_cache_manager.py:122-154 |
| function | _load_blueprint_file | _load_blueprint_file(self, username, file_path, user_cache) | CloudServer/Base/asset_cache_manager.py:156-188 |
| function | _load_animsequence_file | _load_animsequence_file(self, username, file_path, user_cache) | CloudServer/Base/asset_cache_manager.py:190-222 |
| function | _save_staticmesh_to_disk | _save_staticmesh_to_disk(self, username) | CloudServer/Base/asset_cache_manager.py:224-242 |
| function | _save_blueprint_to_disk | _save_blueprint_to_disk(self, username) | CloudServer/Base/asset_cache_manager.py:244-262 |
| function | _save_animsequence_to_disk | _save_animsequence_to_disk(self, username) | CloudServer/Base/asset_cache_manager.py:264-282 |
| class | StaticMeshAsset | class StaticMeshAsset | CloudServer/Base/asset_cache_models.py:10-59 |
| function | to_dict | to_dict(self) | CloudServer/Base/asset_cache_models.py:33-34 |
| function | from_dict | from_dict(cls, data) | CloudServer/Base/asset_cache_models.py:37-59 |
| class | BlueprintAsset | class BlueprintAsset | CloudServer/Base/asset_cache_models.py:63-79 |
| function | to_dict | to_dict(self) | CloudServer/Base/asset_cache_models.py:69-70 |
| function | from_dict | from_dict(cls, data) | CloudServer/Base/asset_cache_models.py:73-79 |
| class | AnimSequenceAsset | class AnimSequenceAsset | CloudServer/Base/asset_cache_models.py:82-107 |
| function | from_dict | from_dict(cls, data) | CloudServer/Base/asset_cache_models.py:95-107 |
| class | AssetBucket | class AssetBucket | CloudServer/Base/asset_cache_models.py:110-156 |
| function | add_staticmesh | add_staticmesh(self, asset) | CloudServer/Base/asset_cache_models.py:115-116 |
| function | add_blueprint | add_blueprint(self, asset) | CloudServer/Base/asset_cache_models.py:118-119 |
| function | add_animsequence | add_animsequence(self, asset) | CloudServer/Base/asset_cache_models.py:121-122 |
| function | get_asset | get_asset(self, path) | CloudServer/Base/asset_cache_models.py:124-131 |
| function | get_staticmesh_count | get_staticmesh_count(self) | CloudServer/Base/asset_cache_models.py:133-134 |
| function | get_blueprint_count | get_blueprint_count(self) | CloudServer/Base/asset_cache_models.py:136-137 |
| function | get_animsequence_count | get_animsequence_count(self) | CloudServer/Base/asset_cache_models.py:139-140 |
| function | get_total_count | get_total_count(self) | CloudServer/Base/asset_cache_models.py:142-143 |
| function | to_jsonl_lines | to_jsonl_lines(self) | CloudServer/Base/asset_cache_models.py:145-156 |
| class | UserAssetCache | class UserAssetCache | CloudServer/Base/asset_cache_models.py:160-189 |
| function | add_asset_from_dict | add_asset_from_dict(self, asset_data) | CloudServer/Base/asset_cache_models.py:164-178 |
| function | get_asset | get_asset(self, path) | CloudServer/Base/asset_cache_models.py:180-181 |
| function | get_stats | get_stats(self) | CloudServer/Base/asset_cache_models.py:183-189 |
| class | AssetCaptionGenerator | class AssetCaptionGenerator | CloudServer/Base/asset_caption_generator.py:18-924 |
| function | __init__ | __init__(self, config) | CloudServer/Base/asset_caption_generator.py:21-26 |
| function | is_loaded | is_loaded(self) | CloudServer/Base/asset_caption_generator.py:29-31 |
| async_function | load_model | async load_model(self) | CloudServer/Base/asset_caption_generator.py:33-64 |
| async_function | unload_model | async unload_model(self) | CloudServer/Base/asset_caption_generator.py:66-87 |
| function | extract_image_from_messages | extract_image_from_messages(self, messages) | CloudServer/Base/asset_caption_generator.py:89-100 |
| function | extract_images_from_messages | extract_images_from_messages(self, messages) | CloudServer/Base/asset_caption_generator.py:102-115 |
| async_function | extract_frames_from_gif | async extract_frames_from_gif(self, base64_gif) | CloudServer/Base/asset_caption_generator.py:117-119 |
| async_function | generate_asset_description | async generate_asset_description(self, base64_image, filename, max_tokens, temperature) | CloudServer/Base/asset_caption_generator.py:121-136 |
| function | _generate_asset_description_sync | _generate_asset_description_sync(self, base64_image, filename, max_tokens, temperature) | CloudServer/Base/asset_caption_generator.py:138-214 |
| async_function | generate_text_response | async generate_text_response(self, prompt, max_tokens, temperature) | CloudServer/Base/asset_caption_generator.py:216-229 |
| function | _generate_text_response_sync | _generate_text_response_sync(self, prompt, max_tokens, temperature) | CloudServer/Base/asset_caption_generator.py:231-270 |
| async_function | generate_anim_sequence_description | async generate_anim_sequence_description(self, base64_images, filename, max_tokens, temperature) | CloudServer/Base/asset_caption_generator.py:272-287 |
| function | _generate_anim_sequence_description_sync | _generate_anim_sequence_description_sync(self, base64_images, filename, max_tokens, temperature) | CloudServer/Base/asset_caption_generator.py:289-366 |
| function | _get_anim_literal_from_filename | _get_anim_literal_from_filename(self, filename) | CloudServer/Base/asset_caption_generator.py:371-411 |
| async_function | generate_niagara_system_description | async generate_niagara_system_description(self, base64_images, filename, max_tokens, temperature) | CloudServer/Base/asset_caption_generator.py:413-428 |
| function | _generate_niagara_system_description_sync | _generate_niagara_system_description_sync(self, base64_images, filename, max_tokens, temperature) | CloudServer/Base/asset_caption_generator.py:430-511 |
| function | _get_niagara_content_from_filename | _get_niagara_content_from_filename(self, filepath) | CloudServer/Base/asset_caption_generator.py:513-558 |
| async_function | generate_chat_response | async generate_chat_response(self, messages, max_tokens, temperature) | CloudServer/Base/asset_caption_generator.py:560-572 |
| function | _generate_chat_response_sync | _generate_chat_response_sync(self, messages, max_tokens, temperature) | CloudServer/Base/asset_caption_generator.py:574-666 |
| function | parse_description_response | parse_description_response(self, response) | CloudServer/Base/asset_caption_generator.py:668-742 |
| function | _parse_natural_language_description | _parse_natural_language_description(self, response_text) | CloudServer/Base/asset_caption_generator.py:744-816 |
| function | parse_anim_sequence_response | parse_anim_sequence_response(self, response) | CloudServer/Base/asset_caption_generator.py:818-853 |
| function | parse_niagara_system_response | parse_niagara_system_response(self, response) | CloudServer/Base/asset_caption_generator.py:855-924 |
| class | TaskQueue | class TaskQueue | CloudServer/Base/async_task_manager.py:32-149 |
| function | __init__ | __init__(self, max_size) | CloudServer/Base/async_task_manager.py:33-41 |
| function | put | put(self, task) | CloudServer/Base/async_task_manager.py:43-57 |
| function | get | get(self, timeout) | CloudServer/Base/async_task_manager.py:59-77 |
| function | update_task_status | update_task_status(self, task_id, status, error_message) | CloudServer/Base/async_task_manager.py:79-95 |
| function | get_task | get_task(self, task_id) | CloudServer/Base/async_task_manager.py:97-99 |
| function | get_task_event | get_task_event(self, task_id) | CloudServer/Base/async_task_manager.py:101-104 |
| function | remove_task | remove_task(self, task_id) | CloudServer/Base/async_task_manager.py:106-122 |
| function | get_stats | get_stats(self) | CloudServer/Base/async_task_manager.py:124-149 |
| class | AsyncTaskManager | class AsyncTaskManager | CloudServer/Base/async_task_manager.py:152-330 |
| function | __init__ | __init__(self, max_queue_size, max_concurrent_tasks) | CloudServer/Base/async_task_manager.py:153-167 |
| function | register_executor | register_executor(self, executor) | CloudServer/Base/async_task_manager.py:169-170 |
| function | start | start(self) | CloudServer/Base/async_task_manager.py:172-173 |
| function | stop | stop(self) | CloudServer/Base/async_task_manager.py:175-176 |
| function | is_running | is_running(self) | CloudServer/Base/async_task_manager.py:178-179 |
| function | get_stats | get_stats(self) | CloudServer/Base/async_task_manager.py:181-182 |
| function | submit_task | submit_task(self, task, callback) | CloudServer/Base/async_task_manager.py:184-189 |
| function | get_next_task | get_next_task(self, timeout) | CloudServer/Base/async_task_manager.py:191-192 |
| function | complete_task | complete_task(self, task_id, result) | CloudServer/Base/async_task_manager.py:194-208 |
| function | register_result_callback | register_result_callback(self, task_id, callback) | CloudServer/Base/async_task_manager.py:210-212 |
| function | get_task_status | get_task_status(self, task_id) | CloudServer/Base/async_task_manager.py:214-216 |
| function | cancel_task | cancel_task(self, task_id) | CloudServer/Base/async_task_manager.py:218-224 |
| function | get_queue_stats | get_queue_stats(self) | CloudServer/Base/async_task_manager.py:226-227 |
| async_function | wait_for_task | async wait_for_task(self, task_id, timeout) | CloudServer/Base/async_task_manager.py:229-272 |
| function | wait_for_task_sync | wait_for_task_sync(self, task_id, timeout) | CloudServer/Base/async_task_manager.py:274-317 |
| function | cleanup_completed_tasks | cleanup_completed_tasks(self, max_age_hours) | CloudServer/Base/async_task_manager.py:319-330 |
| function | create_task_system | create_task_system(asset_caption_generator, query_analyzer, text_encoder, asset_cache_manager) | CloudServer/Base/async_task_manager.py:335-373 |
| function | get_async_task_manager | get_async_task_manager() | CloudServer/Base/async_task_manager.py:375-376 |
| class | ResponseRetCode | class ResponseRetCode(Enum) | CloudServer/Base/base_models.py:11-21 |
| function | __init__ | __init__(self, code, msg) | CloudServer/Base/base_models.py:19-21 |
| function | make_response_codes | make_response_codes(ret, data) | CloudServer/Base/base_models.py:24-30 |
| class | InputType | class InputType(Enum) | CloudServer/Base/base_models.py:33-36 |
| class | ModelConfig | class ModelConfig | CloudServer/Base/base_models.py:40-44 |
| class | ImageUrlContent | class ImageUrlContent(BaseModel) | CloudServer/Base/base_models.py:47-50 |
| class | TextContent | class TextContent(BaseModel) | CloudServer/Base/base_models.py:53-56 |
| class | ImagesContent | class ImagesContent(BaseModel) | CloudServer/Base/base_models.py:58-60 |
| class | ChatMessage | class ChatMessage(BaseModel) | CloudServer/Base/base_models.py:62-65 |
| class | QueryMessage | class QueryMessage(BaseModel) | CloudServer/Base/base_models.py:67-75 |
| class | AssetCaptionRequest | class AssetCaptionRequest(BaseModel) | CloudServer/Base/base_models.py:78-100 |
| class | AssetDescription | class AssetDescription(BaseModel) | CloudServer/Base/base_models.py:103-110 |
| class | UpdateUserAssetIndexRequest | class UpdateUserAssetIndexRequest(BaseModel) | CloudServer/Base/base_models.py:119-122 |
| class | UpdateUserAssetIndexResponse | class UpdateUserAssetIndexResponse(BaseModel) | CloudServer/Base/base_models.py:124-127 |
| class | QueryUpdateAssetIndexProgressRequest | class QueryUpdateAssetIndexProgressRequest(BaseModel) | CloudServer/Base/base_models.py:129-131 |
| class | QueryUpdateAssetIndexProgressResponse | class QueryUpdateAssetIndexProgressResponse(BaseModel) | CloudServer/Base/base_models.py:133-137 |
| class | SearchUserAssetRequest | class SearchUserAssetRequest(BaseModel) | CloudServer/Base/base_models.py:139-143 |
| class | SearchUserAssetResponse | class SearchUserAssetResponse(BaseModel) | CloudServer/Base/base_models.py:145-149 |
| class | Reranker | class Reranker | CloudServer/Base/bge_reranker.py:6-197 |
| function | __init__ | __init__(self, model_name) | CloudServer/Base/bge_reranker.py:14-25 |
| function | _format_document_old | _format_document_old(self, doc_json) | CloudServer/Base/bge_reranker.py:27-58 |
| function | _format_document | _format_document(self, doc_json) | CloudServer/Base/bge_reranker.py:60-145 |
| function | rerank | rerank(self, query, descriptions, top_k) | CloudServer/Base/bge_reranker.py:147-197 |
| class | UnifiedIndexBuilder | class UnifiedIndexBuilder | CloudServer/Base/caption2index.py:18-279 |
| function | __init__ | __init__(self) | CloudServer/Base/caption2index.py:21-63 |
| function | parse_unified_descriptions | parse_unified_descriptions(self, username) | CloudServer/Base/caption2index.py:65-140 |
| function | build_dimensional_data | build_dimensional_data(self, descriptions) | CloudServer/Base/caption2index.py:142-182 |
| function | build_unified_index | build_unified_index(self, username, index_type) | CloudServer/Base/caption2index.py:184-233 |
| function | build_faiss_index | build_faiss_index(self, embeddings, index_type) | CloudServer/Base/caption2index.py:235-250 |
| function | save_index | save_index(self, output_dir) | CloudServer/Base/caption2index.py:252-279 |
| function | build_unified_index | build_unified_index(username, index_dir) | CloudServer/Base/caption2index.py:282-299 |
| function | build_index_direct | build_index_direct(username) | CloudServer/Base/caption2index.py:302-328 |
| function | get_user_store_root_path | get_user_store_root_path(username) | CloudServer/Base/db_config.py:4-6 |
| function | get_user_desc_dir_path | get_user_desc_dir_path(username) | CloudServer/Base/db_config.py:8-10 |
| function | get_user_mesh_file_path | get_user_mesh_file_path(username) | CloudServer/Base/db_config.py:12-14 |
| function | get_user_index_dir_path | get_user_index_dir_path(username) | CloudServer/Base/db_config.py:16-18 |
| class | DownloadUserAssetDescExecutor | class DownloadUserAssetDescExecutor(TaskExecutor) | CloudServer/Base/download_user_asset_desc_executor.py:19-151 |
| function | __init__ | __init__(self, asset_cache_manager) | CloudServer/Base/download_user_asset_desc_executor.py:22-23 |
| function | get_task_type | get_task_type(self) | CloudServer/Base/download_user_asset_desc_executor.py:25-26 |
| function | is_async | is_async(self) | CloudServer/Base/download_user_asset_desc_executor.py:28-29 |
| function | execute_sync | execute_sync(self, task) | CloudServer/Base/download_user_asset_desc_executor.py:31-32 |
| async_function | execute_async | async execute_async(self, task) | CloudServer/Base/download_user_asset_desc_executor.py:34-56 |
| async_function | _download_assets | async _download_assets(self, user_id, depot_id) | CloudServer/Base/download_user_asset_desc_executor.py:58-151 |
| class | GenerateAssetDescriptionExecutor | class GenerateAssetDescriptionExecutor(TaskExecutor) | CloudServer/Base/generate_asset_description_executor.py:16-90 |
| function | __init__ | __init__(self, asset_caption_generator, text_encoder) | CloudServer/Base/generate_asset_description_executor.py:19-21 |
| function | get_task_type | get_task_type(self) | CloudServer/Base/generate_asset_description_executor.py:23-24 |
| function | is_async | is_async(self) | CloudServer/Base/generate_asset_description_executor.py:26-27 |
| async_function | execute_async | async execute_async(self, task) | CloudServer/Base/generate_asset_description_executor.py:29-87 |
| function | execute_sync | execute_sync(self, task) | CloudServer/Base/generate_asset_description_executor.py:89-90 |
| class | MockAssetCaptionGenerator | class MockAssetCaptionGenerator | CloudServer/Base/mock_asset_caption_generator.py:15-205 |
| function | __init__ | __init__(self, config) | CloudServer/Base/mock_asset_caption_generator.py:18-23 |
| async_function | load_model | async load_model(self) | CloudServer/Base/mock_asset_caption_generator.py:25-31 |
| async_function | unload_model | async unload_model(self) | CloudServer/Base/mock_asset_caption_generator.py:33-38 |
| function | extract_image_from_messages | extract_image_from_messages(self, messages) | CloudServer/Base/mock_asset_caption_generator.py:40-51 |
| async_function | generate_asset_description | async generate_asset_description(self, base64_image, filename, max_tokens, temperature) | CloudServer/Base/mock_asset_caption_generator.py:53-68 |
| function | _generate_asset_description_sync | _generate_asset_description_sync(self, base64_image, filename, max_tokens, temperature) | CloudServer/Base/mock_asset_caption_generator.py:70-95 |
| async_function | generate_text_response | async generate_text_response(self, prompt, max_tokens, temperature) | CloudServer/Base/mock_asset_caption_generator.py:97-110 |

## Dependencies

| 导入 | 位置 |
| --- | --- |
| threading | CloudServer/Base/SingletonMeta.py:1 |
| .SingletonMeta.* | CloudServer/Base/__init__.py:4 |
| .base_models.* | CloudServer/Base/__init__.py:5 |
| .prompt_templates.* | CloudServer/Base/__init__.py:6 |
| .settings.* | CloudServer/Base/__init__.py:7 |
| .mock_asset_caption_generator.MockAssetCaptionGenerator | CloudServer/Base/__init__.py:9 |
| .asset_caption_generator.AssetCaptionGenerator | CloudServer/Base/__init__.py:10 |
| .query_analyzer.QueryAnalyzer | CloudServer/Base/__init__.py:11 |
| .text_encoder.* | CloudServer/Base/__init__.py:13 |
| .task_models.* | CloudServer/Base/__init__.py:14 |
| .async_task_manager.* | CloudServer/Base/__init__.py:15 |
| .task_processor.* | CloudServer/Base/__init__.py:16 |
| .asset_cache_models.* | CloudServer/Base/__init__.py:17 |
| .asset_cache_manager.* | CloudServer/Base/__init__.py:18 |
| .download_user_asset_desc_executor.* | CloudServer/Base/__init__.py:19 |
| .generate_asset_description_executor.* | CloudServer/Base/__init__.py:20 |
| .update_asset_index_executor.* | CloudServer/Base/__init__.py:21 |
| .search_user_asset_executor.* | CloudServer/Base/__init__.py:22 |
| .caption2index.* | CloudServer/Base/__init__.py:23 |
| .bge_reranker.* | CloudServer/Base/__init__.py:24 |
| .qwen_reranker.* | CloudServer/Base/__init__.py:25 |
| os | CloudServer/Base/asset_cache_manager.py:3 |
| json | CloudServer/Base/asset_cache_manager.py:4 |
| traceback | CloudServer/Base/asset_cache_manager.py:5 |
| typing.Dict | CloudServer/Base/asset_cache_manager.py:6 |
| typing.Optional | CloudServer/Base/asset_cache_manager.py:6 |
| typing.Union | CloudServer/Base/asset_cache_manager.py:6 |
| .asset_cache_models.AnimSequenceAsset | CloudServer/Base/asset_cache_manager.py:7 |
| .asset_cache_models.BlueprintAsset | CloudServer/Base/asset_cache_manager.py:7 |
| .asset_cache_models.StaticMeshAsset | CloudServer/Base/asset_cache_manager.py:7 |
| .asset_cache_models.UserAssetCache | CloudServer/Base/asset_cache_manager.py:7 |
| .SingletonMeta.SingletonMeta | CloudServer/Base/asset_cache_manager.py:8 |
| ..settings | CloudServer/Base/asset_cache_manager.py:9 |
| typing.Dict | CloudServer/Base/asset_cache_models.py:4 |
| typing.List | CloudServer/Base/asset_cache_models.py:4 |
| typing.Optional | CloudServer/Base/asset_cache_models.py:4 |
| dataclasses.asdict | CloudServer/Base/asset_cache_models.py:5 |
| dataclasses.dataclass | CloudServer/Base/asset_cache_models.py:5 |
| dataclasses.field | CloudServer/Base/asset_cache_models.py:5 |
| json | CloudServer/Base/asset_cache_models.py:6 |
| traceback | CloudServer/Base/asset_cache_models.py:176 |
| json | CloudServer/Base/asset_caption_generator.py:8 |
| asyncio | CloudServer/Base/asset_caption_generator.py:9 |
| torch | CloudServer/Base/asset_caption_generator.py:10 |
| typing.Dict | CloudServer/Base/asset_caption_generator.py:11 |
| typing.List | CloudServer/Base/asset_caption_generator.py:11 |
| typing.Optional | CloudServer/Base/asset_caption_generator.py:11 |
| typing.Tuple | CloudServer/Base/asset_caption_generator.py:11 |
| transformers.AutoProcessor | CloudServer/Base/asset_caption_generator.py:12 |
| transformers.Qwen2_5_VLForConditionalGeneration | CloudServer/Base/asset_caption_generator.py:12 |
| transformers.Qwen3VLForConditionalGeneration | CloudServer/Base/asset_caption_generator.py:12 |
| qwen_vl_utils.process_vision_info | CloudServer/Base/asset_caption_generator.py:13 |
| .SingletonMeta.SingletonMeta | CloudServer/Base/asset_caption_generator.py:14 |
| ..AssetDescription | CloudServer/Base/asset_caption_generator.py:16 |
| ..ChatMessage | CloudServer/Base/asset_caption_generator.py:16 |
| ..ModelConfig | CloudServer/Base/asset_caption_generator.py:16 |
| ..PromptTemplates | CloudServer/Base/asset_caption_generator.py:16 |
| traceback | CloudServer/Base/asset_caption_generator.py:212 |
| traceback | CloudServer/Base/asset_caption_generator.py:664 |
| asyncio | CloudServer/Base/async_task_manager.py:4 |
| threading | CloudServer/Base/async_task_manager.py:5 |
| time | CloudServer/Base/async_task_manager.py:6 |
| collections.defaultdict | CloudServer/Base/async_task_manager.py:7 |
| collections.deque | CloudServer/Base/async_task_manager.py:7 |
| typing.Any | CloudServer/Base/async_task_manager.py:8 |
| typing.Callable | CloudServer/Base/async_task_manager.py:8 |
| typing.Dict | CloudServer/Base/async_task_manager.py:8 |
| typing.List | CloudServer/Base/async_task_manager.py:8 |
| typing.Optional | CloudServer/Base/async_task_manager.py:8 |
| concurrent.futures.ThreadPoolExecutor | CloudServer/Base/async_task_manager.py:9 |
| logging | CloudServer/Base/async_task_manager.py:10 |
| datetime.datetime | CloudServer/Base/async_task_manager.py:11 |
| datetime.timedelta | CloudServer/Base/async_task_manager.py:11 |
| .task_models.BaseTask | CloudServer/Base/async_task_manager.py:13 |
| .task_models.TaskPriority | CloudServer/Base/async_task_manager.py:13 |
| .task_models.TaskQueueStats | CloudServer/Base/async_task_manager.py:13 |
| .task_models.TaskResult | CloudServer/Base/async_task_manager.py:13 |
| .task_models.TaskStatus | CloudServer/Base/async_task_manager.py:13 |
| .SingletonMeta.SingletonMeta | CloudServer/Base/async_task_manager.py:16 |
| .task_processor.TaskProcessor | CloudServer/Base/async_task_manager.py:18 |
| .download_user_asset_desc_executor.DownloadUserAssetDescExecutor | CloudServer/Base/async_task_manager.py:19 |
| .generate_asset_description_executor.GenerateAssetDescriptionExecutor | CloudServer/Base/async_task_manager.py:20 |
| .update_asset_index_executor.UpdateAssetIndexExecutor | CloudServer/Base/async_task_manager.py:21 |
| .search_user_asset_executor.SearchUserAssetExecutor | CloudServer/Base/async_task_manager.py:22 |
| .asset_cache_manager.AssetCacheManager | CloudServer/Base/async_task_manager.py:23 |
| .asset_caption_generator.AssetCaptionGenerator | CloudServer/Base/async_task_manager.py:24 |
| .text_encoder.TextEncoder | CloudServer/Base/async_task_manager.py:25 |
| datetime.datetime | CloudServer/Base/async_task_manager.py:89 |
| torch | CloudServer/Base/base_models.py:4 |
| enum.Enum | CloudServer/Base/base_models.py:5 |
| typing.List | CloudServer/Base/base_models.py:6 |
| typing.Literal | CloudServer/Base/base_models.py:6 |
| typing.Optional | CloudServer/Base/base_models.py:6 |
| typing.Union | CloudServer/Base/base_models.py:6 |
| dataclasses.dataclass | CloudServer/Base/base_models.py:7 |
| pydantic.BaseModel | CloudServer/Base/base_models.py:8 |
| torch | CloudServer/Base/bge_reranker.py:1 |
| sentence_transformers.cross_encoder.CrossEncoder | CloudServer/Base/bge_reranker.py:2 |
| typing.Any | CloudServer/Base/bge_reranker.py:3 |
| typing.Dict | CloudServer/Base/bge_reranker.py:3 |

## Evidence

- `CloudServer/Base/SingletonMeta.py`
- `CloudServer/Base/__init__.py`
- `CloudServer/Base/asset_cache_manager.py`
- `CloudServer/Base/asset_cache_models.py`
- `CloudServer/Base/asset_caption_generator.py`
- `CloudServer/Base/async_task_manager.py`
- `CloudServer/Base/base_models.py`
- `CloudServer/Base/bge_reranker.py`
- `CloudServer/Base/caption2index.py`
- `CloudServer/Base/db_config.py`
- `CloudServer/Base/download_user_asset_desc_executor.py`
- `CloudServer/Base/generate_asset_description_executor.py`
- `CloudServer/Base/mock_asset_caption_generator.py`
- `CloudServer/Base/prompt_templates.py`
- `CloudServer/Base/query_analyzer.py`
- `CloudServer/Base/qwen_reranker.py`
- `CloudServer/Base/search_core.py`
- `CloudServer/Base/search_user_asset_executor.py`
- `CloudServer/Base/settings.py`
- `CloudServer/Base/task_models.py`
- `CloudServer/Base/task_processor.py`
- `CloudServer/Base/text_encoder.py`
- `CloudServer/Base/update_asset_index_executor.py`
- `CloudServer/Service/__init__.py`
- `CloudServer/Service/chat_service.py`
- `CloudServer/Service/update_asset_index_service.py`
- `CloudServer/cloud_server.py`
- `CloudServer/test_cloud_server_api.py`
