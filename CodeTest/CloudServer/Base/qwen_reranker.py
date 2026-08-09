import torch
from transformers import AutoModelForCausalLM, AutoTokenizer
from typing import List, Dict, Any, Tuple
import json

class QwenReranker:
    """
    一个封装了 Qwen3-Reranker 模型的重排器类。
    """

    def __init__(self, model_path: str = "Qwen/Qwen3-Reranker-0.6B", device: str = "auto", max_length: int = 1024):
        """
        初始化 Reranker。

        Args:
            model_path (str): Hugging Face Hub 上的模型路径或本地模型目录。
            device (str): 运行模型的设备 ('cpu', 'cuda', 'cuda:0'等)。
                          如果设置为 'auto'，将自动检测并使用 GPU (如果可用)。
            max_length (int): 模型支持的最大序列长度。
        """
        if device == "auto":
            self.device = "cuda" if torch.cuda.is_available() else "cpu"
        else:
            self.device = device
            
        print(f"Initializing QwenReranker on device: {self.device}")

        # 加载分词器和模型
        self.tokenizer = AutoTokenizer.from_pretrained(model_path, padding_side='left', trust_remote_code=True)
        self.model = AutoModelForCausalLM.from_pretrained(model_path, trust_remote_code=True).to(self.device).eval()
        
        # 推荐在 GPU 上启用 flash_attention_2 以获得更好的加速和内存节省
        # if self.device == "cuda":
        #     self.model = AutoModelForCausalLM.from_pretrained(
        #         model_path,
        #         torch_dtype=torch.float16,
        #         attn_implementation="flash_attention_2",
        #         trust_remote_code=True
        #     ).to(self.device).eval()

        # 获取 'yes' 和 'no' 的 token ID
        self.token_false_id = self.tokenizer.convert_tokens_to_ids("no")
        self.token_true_id = self.tokenizer.convert_tokens_to_ids("yes")
        
        self.max_length = max_length

        # 定义并预编码 prompt 的前缀和后缀，以提高效率
        prefix = "<|im_start|>system\nJudge whether the Document meets the requirements based on the Query and the Instruct provided. Note that the answer can only be \"yes\" or \"no\".<|im_end|>\n<|im_start|>user\n"
        suffix = "<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n"
        self.prefix_tokens = self.tokenizer.encode(prefix, add_special_tokens=False)
        self.suffix_tokens = self.tokenizer.encode(suffix, add_special_tokens=False)
        
        # 默认指令
        self.instruction = 'Given a web search query, retrieve relevant passages that answer the query'

    def _format_document(self, doc_json: Dict[str, Any]) -> str:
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

    def _format_instruction(self, query: str, doc: str) -> str:
        """
        根据模板格式化输入。
        """
        return f"<Instruct>: {self.instruction}\n<Query>: {query}\n<Document>: {doc}"

    def _process_inputs(self, pairs: List[str]) -> Dict[str, torch.Tensor]:
        """
        对输入的 query-document 对进行分词、添加前后缀和填充。
        """
        # 1. 对核心内容进行分词
        inputs = self.tokenizer(
            pairs, 
            padding=False, 
            truncation='longest_first',
            return_attention_mask=False, 
            max_length=self.max_length - len(self.prefix_tokens) - len(self.suffix_tokens)
        )
        
        # 2. 手动添加前缀和后缀的 token
        for i in range(len(inputs['input_ids'])):
            inputs['input_ids'][i] = self.prefix_tokens + inputs['input_ids'][i] + self.suffix_tokens
        
        # 3. 对整个 batch 进行填充
        inputs = self.tokenizer.pad(inputs, padding=True, return_tensors="pt", max_length=self.max_length)
        
        # 4. 将数据移动到指定设备
        for key in inputs:
            inputs[key] = inputs[key].to(self.device)
            
        return inputs

    @torch.no_grad()
    def _compute_scores(self, inputs: Dict[str, torch.Tensor]) -> List[float]:
        """
        使用模型计算相关性分数。
        """
        # 获取模型输出的 logits
        outputs = self.model(**inputs)
        
        # 我们只需要最后一个 token 的 logits
        last_token_logits = outputs.logits[:, -1, :]
        
        # 提取 'yes' 和 'no' 对应的 logits
        true_vector = last_token_logits[:, self.token_true_id]
        false_vector = last_token_logits[:, self.token_false_id]
        
        # 将 'no' 和 'yes' 的 logits 组合起来
        batch_scores = torch.stack([false_vector, true_vector], dim=1)
        
        # 使用 log_softmax 进行归一化，然后用 exp() 转换回概率
        # 我们只关心 'yes' 的概率，它在 dim=1 的索引 1 位置
        scores = torch.nn.functional.log_softmax(batch_scores, dim=1)[:, 1].exp().tolist()
        
        return scores

    def rerank(self, query: str, descriptions: List[str], top_k: int) -> List[Tuple[str, Any]]:
        """
        对给定的 query 和一批 documents (descriptions) 进行重排，返回最相关的 top_k 个结果。

        Args:
            query (str): 查询字符串。
            descriptions (List[str]): 待排序的文档列表。
            top_k (int): 需要返回的最相关结果的数量。

        Returns:
            List[Dict[float, str]]: 一个字典列表，每个字典包含:
                - 'score' (float): 相关性分数，范围 [0, 1]，越高越相关。
                - 'path' (str): 文档的路径。
        """
        if not descriptions:
            return []

        try:
            contents = [json.loads(doc_str) for doc_str in descriptions]
        except json.JSONDecodeError as e:
            print(f"Error parsing JSON: {e}")
            return []

        document_texts = [self._format_document(doc) for doc in contents]

        # 1. 为每个文档创建一个 query-document 对
        pairs = [self._format_instruction(query, doc) for doc in document_texts]

        # 2. 处理输入并分词
        inputs = self._process_inputs(pairs)

        # 3. 计算分数
        scores = self._compute_scores(inputs)

        paths = [doc['path'] for doc in contents]
        scored_results = list(zip(scores, descriptions, paths))

        # 5. 按分数降序排序
        sorted_results = sorted(scored_results, key=lambda x: x[0], reverse=True)

        final_results = [[score, path] for score, doc_str, path in sorted_results]

        # 6. 返回 top_k 个结果
        return final_results[:top_k]
