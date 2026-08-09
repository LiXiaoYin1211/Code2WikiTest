
STATICMESH_DESCRIPTIONS_FILENAME = "staticmesh_descriptions.jsonl"
BLUEPRINT_DESCRIPTIONS_FILENAME = "blueprint_descriptions.jsonl"
ANIMSEQUENCE_DESCRIPTIONS_FILENAME = "animsequence_descriptions.jsonl"

USER_STORE_ROOT_PATH = "./VectorDatabase"
DESCRIPTIONS_DIRNAME = "Descriptions"
FAISS_INDEX_DIRNAME = "FaissIndex"

# Reranker开关配置
ENABLE_RERANKER_FOR_STATICMESH = True   # 静态网格体是否启用reranker（使用term级别reranker）
ENABLE_RERANKER_FOR_BLUEPRINT = True    # 蓝图是否启用reranker
ENABLE_RERANKER_FOR_ANIMATION = True    # 动画是否启用reranker

# StaticMesh Term Reranker评分模式配置
# 'average': 计算所有terms的平均相似度（公平，不受terms数量影响）
# 'max': 取所有terms中的最高相似度（强调最佳匹配）
STATICMESH_TERM_RERANKER_SCORE_MODE = 'max'
