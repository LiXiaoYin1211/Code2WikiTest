import torch
from sentence_transformers.cross_encoder import CrossEncoder
from typing import List, Dict, Any
import json

class Reranker:
    """
    一个封装了BAAI/bge-reranker-v2-m3模型的重排服务类。
    
    该类在初始化时加载模型到指定设备（优先使用GPU），并提供一个 rerank 方法
    用于对输入的文档列表根据与查询的相关性进行重排序。

    """
    def __init__(self, model_name: str = 'BAAI/bge-reranker-v2-m3'):
        """
        初始化 Reranker 类，加载模型。

        :param model_name: 要加载的 Hugging Face 模型名称。
        """
        self.device = 'cuda' if torch.cuda.is_available() else 'cpu'
        print(f"Initializing Reranker on device: {self.device}")
        
        # 加载模型，如果设备是GPU，则使用半精度浮点数(fp16)以提高速度和减少显存占用
        self.model = CrossEncoder(model_name, device=self.device)
        print(f"Model '{model_name}' loaded successfully.")

    def _format_document_old(self, doc_json: Dict[str, Any]) -> str:
        """
        将结构化的JSON内容转换为单一的文本字符串，用于模型输入。
        动态处理所有不为null的key。

        :param doc_json: 单个文档的字典对象。
        :return: 拼接后的文本字符串。
        """
        parts = []
        
        # 1. 添加asset_type字段（如果存在且不为null）
        asset_type = doc_json.get('asset_type')
        if asset_type is not None:
            parts.append(f"asset type: {asset_type}")
        
        # 2. 遍历所有其他key，过滤掉值为null的
        for key, value in doc_json.items():
            # 跳过asset_type（已经处理过）和值为null的key
            # category中的one-shot和查询中的shoot不能很好区分，先屏蔽
            if key == 'asset_type' or key == 'category' or value is None:
                continue
            
            # 如果值是列表，将元素用逗号连接
            if isinstance(value, list):
                if value:  # 列表不为空
                    parts.append(f"{key}: {', '.join(str(item) for item in value)}")
            # 其他类型直接添加
            else:
                parts.append(f"{key}: {value}")

        # 3. 将所有部分用分号连接
        return '; '.join(parts)

    def _format_document(self, doc_json: Dict[str, Any]) -> str:
        """
        将结构化的JSON内容转换为自然的中文段落，用于模型输入。
        
        :param doc_json: 单个文档的字典对象。
        :return: 组织好的中文段落。
        """
        # 资产类型映射
        asset_type_map = {
            'niagara_system': '粒子系统',
            'anim_sequence': '动画序列',
            'blueprint': '蓝图',
            'staticmesh': '静态网格体',
            'skeletal_mesh': '骨骼网格体',
            'material': '材质',
            'texture': '贴图'
        }
        
        # 获取并转换资产类型
        asset_type = doc_json.get('asset_type', '')
        asset_type_cn = asset_type_map.get(asset_type, '资产')
        
        # 构建段落
        parts = []
        
        # 1. 开头：一个[资产类型]
        # parts.append(f"一个{asset_type_cn}。")
        
        # 2. 添加caption描述（如果有）
        caption = doc_json.get('caption')
        literal = doc_json.get('literal')
        if caption:
            # 检查caption是否以句号结尾
            if caption.endswith('。'):
                parts.append(f"{caption}")
            else:
                parts.append(f"{caption}，")
        elif literal:
            if literal.endswith('。'):
                parts.append(f"{literal}")
            else:
                parts.append(f"{literal}，")

        # 3. 添加subject主题（如果有）
        subject = doc_json.get('subject')
        if subject and isinstance(subject, list) and subject:
            subject_text = '、'.join(str(item) for item in subject)
            parts.append(f"主要包含{subject_text}，")
        
        # 4. 添加tags标签（如果有）
        tags = doc_json.get('tags')
        if tags and isinstance(tags, list) and tags:
            tags_text = '、'.join(str(item) for item in tags)
            parts.append(f"标签有{tags_text},")
        
        actions = doc_json.get('actions')
        if actions and isinstance(actions, list) and actions:
            actions_text = '、'.join(str(item) for item in actions)
            parts.append(f"动作有{actions_text},")

        # 5. 添加其他有价值的字段
        for key, value in doc_json.items():
            if key in ['asset_type', 'caption', 'subject', 'tags', 'path', 'category'] or value is None:
                continue
            
            if isinstance(value, list):
                if value:
                    value_text = '、'.join(str(item) for item in value)
                    parts.append(f"{key}为{value_text}，")
            elif value:
                parts.append(f"{key}为{value}，")
        
        # 6. 添加路径（保留完整路径）
        path = doc_json.get('path')
        if path:
            parts.append(f"路径为\"{path}\"")
        
        # 组合成完整段落
        result = ''.join(parts)
        
        # 去除末尾可能多余的逗号,添加句号
        result = result.rstrip('，')
        if not result.endswith('。'):
            result += '。'
        
        return result

    def rerank(self, query: str, descriptions: List[str], top_k: int) -> List[any]:
        """
        对外暴露的重排接口。

        :param query: 用户的查询字符串。
        :param descriptions: 粗排返回的文档列表，每个文档是一个JSON字符串。
        :param top_k: 需要返回的排名最靠前的结果数量。
        :return: 重排并截取后的文档JSON字符串列表。
        """
        if not query or not descriptions:
            return []

        # 1. 解析JSON字符串为字典
        try:
            contents = [json.loads(doc_str) for doc_str in descriptions]
        except json.JSONDecodeError as e:
            print(f"Error parsing JSON: {e}")
            return []

        # 2. 为每个文档构建 (query, document_text) 对
        
        document_texts = [self._format_document_old(doc) for doc in contents]
        sentence_pairs = [[query, doc_text] for doc_text in document_texts]

        # print(f"[ChatService] Rerank documents: {document_texts}")

        # 3. 使用 model.predict() 批量计算相关性分数
        scores = self.model.predict(
            sentence_pairs, 
            batch_size=8, # 可根据VRAM调整batch_size
            show_progress_bar=False # 在库函数中通常关闭进度条，设为True可用于调试
        )

        # 4. 将分数与原始文档关联并排序
        if not isinstance(scores, list):
            scores = scores.tolist()
        
        # 将分数与原始JSON字符串关联
        paths = [doc['path'] for doc in contents]
        scored_results = list(zip(scores, descriptions, paths))
        
        # 按分数降序排序
        sorted_results = sorted(scored_results, key=lambda x: x[0], reverse=True)

        print(f"Scores: {[score for score, description, path in sorted_results]}")
        print(f"Paths: {[path for score, description, path in sorted_results]}")

        # 5. 提取排序后的JSON字符串，并截取 top_k
        final_results = [[score, path] for score, doc_str, path in sorted_results]
        
        return final_results[:top_k]
