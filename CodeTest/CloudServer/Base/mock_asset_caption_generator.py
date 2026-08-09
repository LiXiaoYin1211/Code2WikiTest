#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Mock 资产描述生成服务
用于测试和开发，不需要加载实际的 Qwen 模型
"""

import json
import asyncio
from typing import List, Optional
from .SingletonMeta import SingletonMeta
from .base_models import ChatMessage, AssetDescription, ModelConfig
from .prompt_templates import PromptTemplates

class MockAssetCaptionGenerator(metaclass=SingletonMeta):
    """Mock 3D资产描述生成服务（用于测试）"""
    
    def __init__(self, config: Optional[ModelConfig] = None):
        self.config = config
        self.model = None
        self.processor = None
        self._generation_lock = asyncio.Lock()
        print("[MockAssetCaption] Mock service initialized (no actual model loaded)")
    
    async def load_model(self):
        """模拟加载模型"""
        print("[MockAssetCaption] Simulating model loading...")
        await asyncio.sleep(0.1)  # 模拟加载延迟
        self.model = "mock_model"
        self.processor = "mock_processor"
        print("[MockAssetCaption] Mock model 'loaded' successfully")
    
    async def unload_model(self):
        """模拟卸载模型"""
        print("[MockAssetCaption] Unloading mock model...")
        self.model = None
        self.processor = None
        print("[MockAssetCaption] Mock model unloaded")
    
    def extract_image_from_messages(self, messages: List[ChatMessage]) -> Optional[str]:
        """从消息中提取base64图像数据"""
        for message in messages:
            if message.role == "user" and isinstance(message.content, list):
                for content in message.content:
                    if hasattr(content, 'type') and content.type == "image_url":
                        image_url = content.image_url.get("url", "")
                        if image_url.startswith("UGCEditor,"):
                            return image_url[10:]
                        elif image_url.startswith("data:image") and "base64," in image_url:
                            return image_url.split("base64,")[1]
        return None
    
    async def generate_asset_description(
        self, 
        base64_image: str, 
        filename: str = "unknown", 
        max_tokens: int = 128,
        temperature: float = 0.1
    ) -> str:
        """生成 Mock 3D资产描述（异步，串行执行）"""
        async with self._generation_lock:
            return await asyncio.to_thread(
                self._generate_asset_description_sync,
                base64_image,
                filename,
                max_tokens,
                temperature
            )
    
    def _generate_asset_description_sync(
        self, 
        base64_image: str, 
        filename: str = "unknown", 
        max_tokens: int = 128,
        temperature: float = 0.1
    ) -> str:
        """生成 Mock 3D资产描述（同步实现）"""
        print(f"[MockAssetCaption] Generating mock description for: {filename}")
        print(f"[MockAssetCaption] Image data length: {len(base64_image) if base64_image else 0}")
        print(f"[MockAssetCaption] Parameters: max_tokens={max_tokens}, temperature={temperature}")
        
        # 根据文件名生成不同的描述
        file_lower = filename.lower()

        description = {
            "literal": f"A 3D asset named '{filename}' with geometric structure and surface details",
            "usage": "General purpose 3D model suitable for various applications",
            "associative": "3D model, asset, object, generic, mesh"
        }
        
        # 返回 JSON 格式的字符串
        result = json.dumps(description, ensure_ascii=False, indent=2)
        print(f"[MockAssetCaption] Generated mock description:\n{result}")
        
        return result
    
    async def generate_text_response(
        self,
        prompt: str,
        max_tokens: int = 64,
        temperature: float = 0.0
    ) -> str:
        """生成 Mock 文本响应（异步，串行执行）"""
        async with self._generation_lock:
            return await asyncio.to_thread(
                self._generate_text_response_sync,
                prompt,
                max_tokens,
                temperature
            )
    
    def _generate_text_response_sync(
        self,
        prompt: str,
        max_tokens: int = 64,
        temperature: float = 0.0
    ) -> str:
        """生成 Mock 文本响应（同步实现）"""
        print(f"[MockAssetCaption] Generating mock text response for prompt: {prompt[:100]}...")
        print(f"[MockAssetCaption] Parameters: max_tokens={max_tokens}, temperature={temperature}")
        
        # 根据提示词生成不同的响应
        prompt_lower = prompt.lower()
        
        if "search" in prompt_lower or "query" in prompt_lower:
            # 搜索查询分析
            response = {
                "key_terms": "test asset object",
                "category": "general",
                "filters": ["3d", "model"]
            }
        elif "blueprint" in prompt_lower:
            # 蓝图分析
            response = {
                "functionality": "This is a mock blueprint that performs basic game logic operations"
            }
        elif "analyze" in prompt_lower:
            # 通用分析
            response = {
                "analysis": "Mock analysis result",
                "summary": "This is a simulated response for testing purposes"
            }
        else:
            # 默认响应
            response = {
                "response": "This is a mock response from the test caption generator"
            }
        
        result = json.dumps(response, ensure_ascii=False)
        print(f"[MockAssetCaption] Generated mock text response: {result}")
        
        return result
    
    def parse_description_response(self, response: str) -> AssetDescription:
        """解析模型响应为结构化描述"""
        try:
            # 清理响应
            response_clean = response.strip()
            
            # 移除markdown代码块标记
            if '```json' in response_clean:
                response_clean = response_clean.split('```json')[1].split('```')[0]
            elif '```' in response_clean:
                parts = response_clean.split('```')
                if len(parts) >= 2:
                    response_clean = parts[1]
            
            response_clean = response_clean.strip()
            
            # 解析JSON
            try:
                desc_data = json.loads(response_clean)
                
                # 验证必要字段
                if 'literal' not in desc_data:
                    raise ValueError("Missing 'literal' field")
                
                # 处理null值
                if desc_data.get('usage') in ['null', '']:
                    desc_data['usage'] = None
                if desc_data.get('associative') in ['null', '']:
                    desc_data['associative'] = None
                
                return AssetDescription(
                    literal=desc_data['literal'],
                    usage=desc_data.get('usage'),
                    associative=desc_data.get('associative')
                )
                
            except (json.JSONDecodeError, ValueError) as e:
                # 降级处理：使用原始响应作为literal
                print(f"[MockAssetCaption] Failed to parse JSON response: {e}")
                return AssetDescription(
                    literal=response_clean[:100] if response_clean else "Unknown asset",
                    usage=None,
                    associative=None
                )
                
        except Exception as e:
            print(f"[MockAssetCaption] Error parsing description: {e}")
            return AssetDescription(
                literal="Mock test asset",
                usage="For testing purposes",
                associative="test, mock, development"
            )
