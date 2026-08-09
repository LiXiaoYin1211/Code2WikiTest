#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
资产描述生成服务
负责使用Qwen-VL模型生成3D资产的结构化描述
"""

import json
import asyncio
import torch
from typing import List, Optional, Dict, Tuple
from transformers import AutoProcessor, Qwen2_5_VLForConditionalGeneration, Qwen3VLForConditionalGeneration
from qwen_vl_utils import process_vision_info
from .SingletonMeta import SingletonMeta

from . import ModelConfig, ChatMessage, AssetDescription, PromptTemplates

class AssetCaptionGenerator(metaclass=SingletonMeta):
    """3D资产描述生成服务"""
    
    def __init__(self, config: ModelConfig):
        self.config = config
        self.model = None
        self.processor = None
        self._generation_lock = asyncio.Lock()  # 添加锁确保串行执行
        self._is_loaded = False
    
    @property
    def is_loaded(self) -> bool:
        """检查模型是否已加载"""
        return self._is_loaded and self.model is not None
    
    async def load_model(self):
        """加载Qwen3-VL模型"""
        if self._is_loaded:
            print(f"[AssetCaption] Model already loaded, skipping")
            return
            
        print(f"[AssetCaption] Loading Qwen3-VL model: {self.config.model_path}")
        print(f"[AssetCaption] Device: {self.config.device}, dtype: {self.config.dtype}")
        
        if "Qwen2.5" in self.config.model_path:
            self.model = Qwen2_5_VLForConditionalGeneration.from_pretrained(
                self.config.model_path,
                device_map=self.config.device,
                torch_dtype=self.config.dtype,
                trust_remote_code=True
            )
        elif "Qwen3" in self.config.model_path:
            self.model = Qwen3VLForConditionalGeneration.from_pretrained(
                self.config.model_path,
                device_map=self.config.device,
                torch_dtype=self.config.dtype,
                trust_remote_code=True
            )
        else:
            raise ValueError(f"Unsupported model path: {self.config.model_path}")
        self.processor = AutoProcessor.from_pretrained(self.config.model_path)
        self._is_loaded = True
        print(f"[AssetCaption] Qwen3-VL model loaded successfully")
        
        # 显示GPU内存使用情况
        if torch.cuda.is_available():
            print(f"[AssetCaption] GPU memory allocated: {torch.cuda.memory_allocated() / 1024**3:.2f} GB")
    
    async def unload_model(self):
        """卸载模型并释放显存"""
        if not self._is_loaded:
            print(f"[AssetCaption] Model not loaded, skipping unload")
            return
            
        print(f"[AssetCaption] Unloading model...")
        
        if self.model:
            del self.model
            self.model = None
        if self.processor:
            del self.processor
            self.processor = None
        
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
            torch.cuda.synchronize()
            print(f"[AssetCaption] GPU memory after unload: {torch.cuda.memory_allocated() / 1024**3:.2f} GB")
        
        self._is_loaded = False
        print("[AssetCaption] Model unloaded successfully")
    
    def extract_image_from_messages(self, messages: List[ChatMessage]) -> Optional[str]:
        """从消息中提取base64图像数据"""
        for message in messages:
            if message.role == "user" and isinstance(message.content, list):
                for content in message.content:
                    if hasattr(content, 'type') and content.type == "image_url":
                        image_url = content.image_url.get("url", "")
                        if image_url.startswith("UGCEditor,"):
                            return image_url[10:]  # 移除前缀
                        elif image_url.startswith("data:image") and "base64," in image_url:
                            return image_url.split("base64,")[1]
        return None
    
    def extract_images_from_messages(self, messages: List[ChatMessage]) -> List[str]:
        """从消息中提取所有base64图像数据"""
        images = []
        for message in messages:
            if message.role == "user" and isinstance(message.content, list):
                for content in message.content:
                    if hasattr(content, 'type') and content.type == "images":
                        # 遍历images，判断并移除前缀
                        for image in content.images:
                            if image.startswith("UGCEditor,"):
                                images.append(image[10:])
                            elif image.startswith("data:image") and "base64," in image:
                                images.append(image.split("base64,")[1])
        return images

    async def extract_frames_from_gif(self, base64_gif: str) -> List[str]:
        """从GIF中提取帧"""
        return []

    async def generate_asset_description(
        self, 
        base64_image: str, 
        filename: str = "unknown", 
        max_tokens: int = 128,
        temperature: float = 0.1
    ) -> str:
        """生成3D资产描述（异步，串行执行，不阻塞主线程）"""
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
        """生成3D资产描述（同步实现）"""
        if not self._is_loaded:
            raise RuntimeError("Model not loaded. Call load_model() first.")
            
        try:
            print(f"[AssetCaption] Processing image for filename: {filename}")
            print(f"[AssetCaption] Base64 image length: {len(base64_image)}")
            
            # 构建提示
            prompt = PromptTemplates.get_asset_description_prompt(filename)
            
            # 构建消息 - 直接使用base64数据，假设是JPEG格式
            messages = [{
                "role": "user",
                "content": [
                    {"type": "image", "image": f"data:image/jpeg;base64,{base64_image}"},
                    {"type": "text", "text": prompt},
                ]
            }]
            
            print("[AssetCaption] Applying chat template...")
            # 应用chat模板
            text = self.processor.apply_chat_template(
                messages, tokenize=False, add_generation_prompt=True
            )
            
            print("[AssetCaption] Processing vision inputs...")
            # 处理图像输入
            image_inputs, video_inputs = process_vision_info(messages)
            
            print("[AssetCaption] Tokenizing inputs...")
            inputs = self.processor(
                text=[text], 
                images=image_inputs, 
                videos=video_inputs,
                padding=True, 
                return_tensors="pt"
            )
            
            # 移动到设备
            inputs = {k: v.to(self.model.device) for k, v in inputs.items()}
            print(f"[AssetCaption] Inputs moved to device: {self.model.device}")
            
            # 生成响应
            print("[AssetCaption] Generating response...")
            with torch.no_grad():
                out = self.model.generate(
                    **inputs,
                    max_new_tokens=max_tokens,
                    do_sample=temperature > 0,
                    temperature=temperature if temperature > 0 else None,
                    pad_token_id=self.processor.tokenizer.eos_token_id
                )
            
            print("[AssetCaption] Decoding output...")
            # 解码输出
            trimmed = [o[len(i):] for i, o in zip(inputs["input_ids"], out)]
            text_out = self.processor.batch_decode(
                trimmed, skip_special_tokens=True, clean_up_tokenization_spaces=False
            )[0]
            
            result = text_out.strip()
            print(f"[AssetCaption] Generated response: {result}")
            return result
            
        except Exception as e:
            print(f"[Error] Failed to generate description: {str(e)}")
            import traceback
            traceback.print_exc()
            raise ValueError(f"Failed to generate description: {str(e)}")
    
    async def generate_text_response(
        self,
        prompt: str,
        max_tokens: int = 64,
        temperature: float = 0.0
    ) -> str:
        """生成纯文本响应（异步，串行执行，用于查询分析等）"""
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
        """生成纯文本响应（同步实现）"""
        try:
            messages = [
                {"role": "system", "content": "You are a helpful assistant."},
                {"role": "user", "content": prompt}
            ]
            
            text = self.processor.apply_chat_template(
                messages, tokenize=False, add_generation_prompt=True
            )
            
            inputs = self.processor(
                text=[text], return_tensors="pt"
            ).to(self.model.device)

            with torch.no_grad():
                out = self.model.generate(
                    **inputs,
                    max_new_tokens=max_tokens,
                    do_sample=temperature > 0,
                    temperature=temperature if temperature > 0 else None,
                    pad_token_id=self.processor.tokenizer.eos_token_id
                )
            
            # 解码输出
            full_response = self.processor.batch_decode(
                out, skip_special_tokens=True
            )[0]
            
            return full_response
            
        except Exception as e:
            print(f"[Error] Failed to generate text response: {str(e)}")
            raise ValueError(f"Failed to generate text response: {str(e)}")
    
    async def generate_anim_sequence_description(
        self, 
        base64_images: list, 
        filename: str = "unknown", 
        max_tokens: int = 256,
        temperature: float = 0.1
    ) -> str:
        """生成动画序列描述（异步，串行执行，不阻塞主线程）"""
        async with self._generation_lock:
            return await asyncio.to_thread(
                self._generate_anim_sequence_description_sync,
                base64_images,
                filename,
                max_tokens,
                temperature
            )

    def _generate_anim_sequence_description_sync(
        self, 
        base64_images: list, 
        filename: str = "unknown", 
        max_tokens: int = 256,
        temperature: float = 0.1
    ) -> str:
        try:
            print(f"[AssetCaption] Processing animation sequence for filepath: {filename}")
            print(f"[AssetCaption] Number of frames: {len(base64_images)}")
            
            # 先根据filename获取Literal
            literal = self._get_anim_literal_from_filename(filename)

            # 构建提示
            prompt = PromptTemplates.get_anim_description_prompt(filename=filename, literal=literal)
            
            # 构建消息 - 包含所有图像帧
            image_contents = []
            for i, base64_image in enumerate(base64_images):
                # print(f"[AssetCaption] Get base64 image: {base64_image}")
                image_contents.append({"type": "image", "image": f"data:image/jpeg;base64,{base64_image}"})
            
            messages = [{
                "role": "user",
                "content": image_contents + [
                    {"type": "text", "text": prompt},
                ]
            }]
            
            print("[AssetCaption] Applying chat template...")
            # 应用chat模板
            text = self.processor.apply_chat_template(
                messages, tokenize=False, add_generation_prompt=True
            )
            
            print("[AssetCaption] Processing vision inputs...")
            # 处理图像输入
            image_inputs, video_inputs = process_vision_info(messages)
            
            print("[AssetCaption] Tokenizing inputs...")
            inputs = self.processor(
                text=[text], 
                images=image_inputs, 
                videos=video_inputs,
                padding=True, 
                return_tensors="pt"
            )
            
            # 移动到设备
            inputs = {k: v.to(self.model.device) for k, v in inputs.items()}
            print(f"[AssetCaption] Inputs moved to device: {self.model.device}")
            
            # 生成响应
            print("[AssetCaption] Generating response...")
            with torch.no_grad():
                out = self.model.generate(
                    **inputs,
                    max_new_tokens=max_tokens,
                    do_sample=temperature > 0,
                    temperature=temperature if temperature > 0 else None,
                    pad_token_id=self.processor.tokenizer.eos_token_id
                )
            
            print("[AssetCaption] Decoding output...")
            # 解码输出
            trimmed = [o[len(i):] for i, o in zip(inputs["input_ids"], out)]
            text_out = self.processor.batch_decode(
                trimmed, skip_special_tokens=True, clean_up_tokenization_spaces=False
            )[0]
            
            result = text_out.strip()
            print(f"[AssetCaption] Generated animation description: {result}")
            return result
            
        except Exception as e:
            #i = 0
            print(f"[Error] Failed to generate animation description: {str(e)}")
            # import traceback
            # traceback.print_exc()
            # raise ValueError(f"Failed to generate animation description: {str(e)}")

    def _get_anim_literal_from_filename(self, filename: str) -> str:
        """从文件名中获取Literal"""
        prompt = PromptTemplates.get_anim_filename_extract_prompt(filename=filename)

        messages = [{
            "role": "user",
            "content": [
                {"type": "text", "text": prompt},
            ]
        }]

        # 应用chat模板
        text = self.processor.apply_chat_template(
            messages, tokenize=False, add_generation_prompt=True
        )
        image_inputs, video_inputs = process_vision_info(messages)
        inputs = self.processor(
            text=[text], 
            images=image_inputs, 
            videos=video_inputs,
            padding=True, 
            return_tensors="pt"
        )
        inputs = {k: v.to(self.model.device) for k, v in inputs.items()}

        with torch.no_grad():
            out = self.model.generate(
                **inputs,
                max_new_tokens=64,
                do_sample=False,
                temperature=0.0,
                pad_token_id=self.processor.tokenizer.eos_token_id
            )
        
        trimmed = [o[len(i):] for i, o in zip(inputs["input_ids"], out)]
        text_out = self.processor.batch_decode(
            trimmed, skip_special_tokens=True, clean_up_tokenization_spaces=False
        )[0]
        literal = text_out.strip()

        return literal

    async def generate_niagara_system_description(
        self, 
        base64_images: list, 
        filename: str = "unknown", 
        max_tokens: int = 256,
        temperature: float = 0.1
    ) -> Tuple[str, str, str]:
        """生成Niagara系统描述（异步，串行执行，不阻塞主线程）"""
        async with self._generation_lock:
            return await asyncio.to_thread(
                self._generate_niagara_system_description_sync,
                base64_images,
                filename,
                max_tokens,
                temperature
            )

    def _generate_niagara_system_description_sync(
        self, 
        base64_images: list, 
        filename: str = "unknown", 
        max_tokens: int = 256,
        temperature: float = 0.1
    ) -> Tuple[str, str, str]:
        """生成Niagara系统描述（同步实现）"""
        try:
            print(f"[AssetCaption] Processing niagara system for filepath: {filename}")
            print(f"[AssetCaption] Number of frames: {len(base64_images)}")

            content_raw = self._get_niagara_content_from_filename(filename)

            captions = content_raw.split("\n")
            caption_eng = captions[0]
            caption = captions[1]

            print(f"[AssetCaption] Niagara Content From Filename: {content_raw}")

            prompt = PromptTemplates.get_niagara_description_prompt(filename=filename, caption=caption)

            image_contents = []
            for i, base64_image in enumerate(base64_images):
                # print(f"[AssetCaption] Get base64 image: {base64_image}")
                image_contents.append({"type": "image", "image": f"data:image/jpeg;base64,{base64_image}"})
            
            messages = [{
                "role": "user",
                "content": image_contents + [
                    {"type": "text", "text": prompt},
                ]
            }]

            print("[AssetCaption] Applying chat template...")
            # 应用chat模板
            text = self.processor.apply_chat_template(
                messages, tokenize=False, add_generation_prompt=True
            )
            
            print("[AssetCaption] Processing vision inputs...")
            # 处理图像输入
            image_inputs, video_inputs = process_vision_info(messages)
            
            print("[AssetCaption] Tokenizing inputs...")
            inputs = self.processor(
                text=[text], 
                images=image_inputs, 
                videos=video_inputs,
                padding=True, 
                return_tensors="pt"
            )
            
            # 移动到设备
            inputs = {k: v.to(self.model.device) for k, v in inputs.items()}
            print(f"[AssetCaption] Inputs moved to device: {self.model.device}")
            
            # 生成响应
            print("[AssetCaption] Generating response...")
            with torch.no_grad():
                out = self.model.generate(
                    **inputs,
                    max_new_tokens=max_tokens,
                    do_sample=temperature > 0,
                    temperature=temperature if temperature > 0 else None,
                    pad_token_id=self.processor.tokenizer.eos_token_id
                )
            
            print("[AssetCaption] Decoding output...")
            # 解码输出
            trimmed = [o[len(i):] for i, o in zip(inputs["input_ids"], out)]
            text_out = self.processor.batch_decode(
                trimmed, skip_special_tokens=True, clean_up_tokenization_spaces=False
            )[0]
            
            result = text_out.strip()
            print(f"[AssetCaption] Generated animation description: {result}")
            return caption, caption_eng, result
            
        except Exception as e:
            #i = 0
            print(f"[Error] Failed to generate animation description: {str(e)}")

    def _get_niagara_content_from_filename(self, filepath: str) -> str:
        """从文件名中获取Content"""

        filename = filepath.split("/")[-1]

        print(f"Get niagara content from filename: {filename}, filepath: {filepath}")

        prompt = PromptTemplates.get_niagara_system_filename_extract_prompt(filename=filename, filepath=filepath)

        messages = [{
            "role": "user",
            "content": [
                {"type": "text", "text": prompt},
            ]
        }]

        # 应用chat模板
        text = self.processor.apply_chat_template(
            messages, tokenize=False, add_generation_prompt=True
        )
        image_inputs, video_inputs = process_vision_info(messages)
        inputs = self.processor(
            text=[text], 
            images=image_inputs, 
            videos=video_inputs,
            padding=True, 
            return_tensors="pt"
        )
        inputs = {k: v.to(self.model.device) for k, v in inputs.items()}

        with torch.no_grad():
            out = self.model.generate(
                **inputs,
                max_new_tokens=64,
                do_sample=False,
                temperature=0.0,
                pad_token_id=self.processor.tokenizer.eos_token_id
            )
        
        trimmed = [o[len(i):] for i, o in zip(inputs["input_ids"], out)]
        text_out = self.processor.batch_decode(
            trimmed, skip_special_tokens=True, clean_up_tokenization_spaces=False
        )[0]
        literal = text_out.strip()

        return literal

    async def generate_chat_response(
        self, 
        messages: List[ChatMessage],
        max_tokens: int = 256,
        temperature: float = 0.1) -> str:
        """生成聊天响应（异步）"""
        async with self._generation_lock:
            return await asyncio.to_thread(
                self._generate_chat_response_sync,
                messages,
                max_tokens,
                temperature
            )

    def _generate_chat_response_sync(
        self, 
        messages: List[ChatMessage], 
        max_tokens: int = 256, 
        temperature: float = 0.1
    ) -> str:
        """生成聊天响应（同步实现）"""
        try:
            # 将ChatMessage转换为模型期望的格式
            model_messages = []
            
            for message in messages:
                content_list = []
                
                if isinstance(message.content, list):
                    for content in message.content:
                        if hasattr(content, 'type'):
                            if content.type == "text":
                                content_list.append({"type": "text", "text": content.text})
                            elif content.type == "image_url":
                                image_url = content.image_url.get("url", "")
                                if image_url.startswith("UGCEditor,"):
                                    base64_image = image_url[10:]
                                    content_list.append({"type": "image", "image": f"data:image/jpeg;base64,{base64_image}"})
                                elif image_url.startswith("data:image") and "base64," in image_url:
                                    base64_image = image_url.split("base64,")[1]
                                    content_list.append({"type": "image", "image": f"data:image/jpeg;base64,{base64_image}"})
                            elif content.type == "images":
                                for image in content.images:
                                    if image.startswith("UGCEditor,"):
                                        base64_image = image[10:]
                                        content_list.append({"type": "image", "image": f"data:image/jpeg;base64,{base64_image}"})
                                    elif image.startswith("data:image") and "base64," in image:
                                        base64_image = image.split("base64,")[1]
                                        content_list.append({"type": "image", "image": f"data:image/jpeg;base64,{base64_image}"})
                elif isinstance(message.content, str):
                    content_list.append({"type": "text", "text": message.content})
                
                if content_list:
                    model_messages.append({
                        "role": message.role,
                        "content": content_list
                    })
            
            print(f"[AssetCaption] Processing chat request with {len(model_messages)} messages")

            # 应用chat模板
            text = self.processor.apply_chat_template(
                model_messages, tokenize=False, add_generation_prompt=True
            )
            
            # 处理视觉输入
            image_inputs, video_inputs = process_vision_info(model_messages)
            
            # Tokenizing inputs
            inputs = self.processor(
                text=[text], 
                images=image_inputs, 
                videos=video_inputs,
                padding=True, 
                return_tensors="pt"
            )
            
            # 移动到设备
            inputs = {k: v.to(self.model.device) for k, v in inputs.items()}
            print(f"[AssetCaption] Inputs moved to device: {self.model.device}")
            
            # 生成响应
            print("[AssetCaption] Generating chat response...")
            with torch.no_grad():
                out = self.model.generate(
                    **inputs,
                    max_new_tokens=max_tokens,
                    do_sample=temperature > 0,
                    temperature=temperature if temperature > 0 else None,
                    pad_token_id=self.processor.tokenizer.eos_token_id
                )
            
            # 解码输出
            trimmed = [o[len(i):] for i, o in zip(inputs["input_ids"], out)]
            text_out = self.processor.batch_decode(
                trimmed, skip_special_tokens=True, clean_up_tokenization_spaces=False
            )[0]
            
            result = text_out.strip()
            print(f"[AssetCaption] Generated chat response: {result}")
            return result
            
        except Exception as e:
            print(f"[Error] Failed to generate chat response: {str(e)}")
            import traceback
            traceback.print_exc()
            raise ValueError(f"Failed to generate chat response: {str(e)}")

    def parse_description_response(self, response: str) -> AssetDescription:
        """解析模型响应为结构化描述
        支持两种格式：
        1. 自然语言格式
        2. JSON格式（向后兼容）
        """
        try:
            # 清理响应
            response_clean = response.strip()
            
            # 尝试解析自然语言格式
            if ':' in response_clean and not response_clean.startswith('{'):
                print("[AssetCaption] Parsing natural language format")
                return self._parse_natural_language_description(response_clean)
            
            # 尝试解析JSON格式（向后兼容）
            print("[AssetCaption] Parsing JSON format")
            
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
                # subject 兜底
                subject_val = desc_data.get('subject')
                if isinstance(subject_val, str):
                    subject_val = subject_val.strip()
                if not subject_val:
                    # 简单从 literal 或文件名线索回退推断主体：取第一个单词的小写
                    lit = desc_data.get('literal') or ''
                    subject_val = (lit.split()[0].lower() if lit else 'unknown')
                
                return AssetDescription(
                    subject=subject_val,
                    literal=desc_data['literal'],
                    usage=desc_data.get('usage'),
                    associative=desc_data.get('associative')
                )
                
            except (json.JSONDecodeError, ValueError) as e:
                # 降级处理：使用原始响应作为literal，subject未知
                print(f"[Warning] Failed to parse JSON response: {e}")
                return AssetDescription(
                    subject="unknown",
                    literal=response_clean[:100] if response_clean else "Unknown asset",
                    usage=None,
                    associative=None
                )
                
        except Exception as e:
            print(f"[Error] Failed to parse description: {e}")
            return AssetDescription(
                subject="unknown",
                literal="Error processing asset",
                usage=None,
                associative=None
            )
    
    def _parse_natural_language_description(self, response_text: str) -> AssetDescription:
        """解析自然语言格式的资产描述
        
        期望格式：
        subject: chair; seat; furniture
        literal: red; wooden
        usage: seating; sitting
        style: modern; minimalist
        scene: dining room; indoor
        """
        result = {}
        dimensions = ["subject", "literal", "usage", "style", "scene"]
        
        # 按行分割响应
        lines = response_text.strip().split('\n')
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            # 查找维度名称
            for dim in dimensions:
                # 匹配格式: dimension: terms
                if line.lower().startswith(dim + ':'):
                    try:
                        # 移除维度名称和冒号
                        content = line[len(dim)+1:].strip()
                        
                        # 如果是"none"，设置为None
                        if content.lower() == "none":
                            result[dim] = None
                        else:
                            result[dim] = content
                        
                        print(f"[AssetCaption] Parsed {dim}: {result[dim]}")
                        break
                        
                    except Exception as e:
                        print(f"[WARNING] Failed to parse {dim} from line: {line}, error: {e}")
                        continue
        
        # 验证必要字段
        if 'literal' not in result or result['literal'] is None:
            raise ValueError("Missing required 'literal' field")
        
        # subject
        subject_val = result.get('subject')
        if subject_val and subject_val.lower() == 'none':
            subject_val = None
            
        # 处理usage的none值
        usage_val = result.get('usage')
        if usage_val and usage_val.lower() == 'none':
            usage_val = None
        
        # 处理style的none值
        style_val = result.get('style')
        if style_val and style_val.lower() == 'none':
            style_val = None
        
        # 处理scene的none值
        scene_val = result.get('scene')
        if scene_val and scene_val.lower() == 'none':
            scene_val = None
        
        return AssetDescription(
            subject=subject_val,
            literal=result['literal'],
            usage=usage_val,
            style=style_val,
            scene=scene_val
        )

    def parse_anim_sequence_response(self, response: str) -> Dict[str, any]:
        """参考parse_static_mesh_response，解析模型响应为结构化描述"""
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
                
                return desc_data
                
            except (json.JSONDecodeError, ValueError) as e:
                # 降级处理：使用原始响应作为action_description
                print(f"[Warning] Failed to parse JSON response: {e}")
                print(f"[Warning] Raw response: {response}")
                return {}
                
        except Exception as e:
            print(f"[Error] Failed to parse animation description: {e}")
            print(f"[Error] Raw response: {response}")
            return {}

    def parse_niagara_system_response(self, response: str) -> Dict[str, any]:
        """解析模型响应为结构化描述
        
        期望格式：
        subject: 金色光环/金色粒子
        category: 持续的
        character_usage: 能量蓄力/施放技能/传送启动
        scene_usage: 场景传送门/能量核心运作/科幻装置启动
        movement: none
        
        返回格式：
        {
            "subject": ["金色光环", "金色粒子"],
            "category": "持续的",
            "character_usage": ["能量蓄力", "施放技能", "传送启动"],
            "scene_usage": ["场景传送门", "能量核心运作", "科幻装置启动"],
            "movement": None
        }
        """
        try:
            result = {}
            dimensions = ["caption", "subject", "movement", "tags"]
            
            # 清理响应
            response_text = response.strip()
            
            # 按行分割响应
            lines = response_text.split('\n')
            
            for line in lines:
                line = line.strip()
                if not line:
                    continue
                
                # 查找维度名称
                for dim in dimensions:
                    # 匹配格式: dimension: terms
                    if line.lower().startswith(dim):
                        try:
                            # 移除维度名称和冒号
                            content = line[len(dim)+1:].strip()
                            
                            # 如果是"none"，设置为None
                            if content.lower() == "none":
                                result[dim] = None
                            # 对于包含多个值的字段，使用"/"分割
                            elif '/' in content:
                                # 分割并去除每项的空白
                                result[dim] = [item.strip() for item in content.split('/') if item.strip()]
                            else:
                                result[dim] = content
                            
                            print(f"[AssetCaption] Parsed {dim}: {result[dim]}")
                            break
                            
                        except Exception as e:
                            print(f"[WARNING] Failed to parse {dim} from line: {line}, error: {e}")
                            continue
            
            # 验证必要字段
            if 'subject' not in result:
                print("[Warning] Missing 'subject' field in niagara system response")
                result['subject'] = []
            
            return result
            
        except Exception as e:
            print(f"[Error] Failed to parse niagara system description: {e}")
            print(f"[Error] Raw response: {response}")
            return {}
