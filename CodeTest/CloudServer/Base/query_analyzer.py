#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
查询分析服务
"""

import asyncio
import torch
from typing import Optional, List, Dict
from transformers import AutoTokenizer, AutoModelForCausalLM
from .SingletonMeta import SingletonMeta
from . import ModelConfig, ChatMessage

# 修复 autoawq 与 transformers 4.57.0 的兼容性问题
# autoawq 依赖的 PytorchGELUTanh 在新版本中已被移除，创建别名以保持兼容
from transformers import activations
if not hasattr(activations, 'PytorchGELUTanh'):
    activations.PytorchGELUTanh = activations.GELUTanh


class QueryAnalyzer(metaclass=SingletonMeta):
    """查询分析服务 - 使用纯文本Instruct模型"""
    
    def __init__(self, config: ModelConfig):
        self.config = config
        self.model = None
        self.tokenizer = None
        self._generation_lock = asyncio.Lock()  # 添加锁确保串行执行
        self._is_loaded = False
    
    @property
    def is_loaded(self) -> bool:
        """检查模型是否已加载"""
        return self._is_loaded and self.model is not None
    
    async def load_model(self):
        if self._is_loaded:
            print(f"[QueryAnalyzer] Model already loaded, skipping")
            return
            
        print(f"[QueryAnalyzer] Loading model: {self.config.model_path}")
        print(f"[QueryAnalyzer] Device: {self.config.device}, dtype: {self.config.dtype}")
        
        # 检测是否为AWQ量化模型
        is_awq_model = "awq" in self.config.model_path.lower()
        
        # 强制使用GPU，不做任何回退
        if not torch.cuda.is_available():
            raise RuntimeError("GPU is not available! AWQ models require GPU support.")
        
        print(f"[QueryAnalyzer] GPU is available, forcing GPU mode")
        if is_awq_model:
            print(f"[QueryAnalyzer] Detected AWQ model, will use GPU")
        
        device_map = "auto"  # 强制使用auto让模型自动分配到GPU
        
        self.tokenizer = AutoTokenizer.from_pretrained(
            self.config.model_path,
            trust_remote_code=True
        )
        
        # 统一使用GPU加载模型（AWQ和非AWQ）
        print(f"[QueryAnalyzer] Loading model on GPU with device_map='{device_map}'")
        self.model = AutoModelForCausalLM.from_pretrained(
            self.config.model_path,
            device_map=device_map,  # 强制使用auto，让模型分配到GPU
            torch_dtype=self.config.dtype,
            trust_remote_code=True,
            use_cache=True  # 启用KV cache加速推理
        )
        
        self._is_loaded = True
        print(f"[QueryAnalyzer] Model loaded successfully on {device_map}")
        
    async def unload_model(self):
        """卸载模型并释放显存"""
        if not self._is_loaded:
            print(f"[QueryAnalyzer] Model not loaded, skipping unload")
            return
            
        print(f"[QueryAnalyzer] Unloading model...")
        
        if self.model:
            del self.model
            self.model = None
        if self.tokenizer:
            del self.tokenizer
            self.tokenizer = None
        
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
            torch.cuda.synchronize()
            print(f"[QueryAnalyzer] GPU memory after unload: {torch.cuda.memory_allocated() / 1024**3:.2f} GB")
        
        self._is_loaded = False
        print("[QueryAnalyzer] Model unloaded successfully")
    
    async def analyze_query(
        self,
        prompt: str,
        max_tokens: int = 512,
        temperature: float = 0.0,
        with_system : bool = True
    ) -> str:
        """分析查询（异步，串行执行）"""
        if not self._is_loaded:
            raise RuntimeError("Model not loaded. Call load_model() first.")
            
        async with self._generation_lock:
            return await asyncio.to_thread(
                self._analyze_query_sync,
                prompt,
                max_tokens,
                temperature,
                with_system
            )
    
    def _analyze_query_sync(
        self,
        prompt: str,
        max_tokens: int = 512,
        temperature: float = 0.0,
        with_system : bool = True
    ) -> str:
        """分析查询（同步实现）"""
        try:
            import time
            
            # 构建消息
            msg_start = time.time()
            messages = [
                {"role": "system", "content": "You are a helpful assistant that analyzes search queries and extracts structured information."},
                {"role": "user", "content": prompt}
            ]
            if not with_system:
                messages = messages[1:]
            msg_end = time.time()
            
            # 应用chat模板（禁用think模式）
            template_start = time.time()
            text = self.tokenizer.apply_chat_template(
                messages,
                tokenize=False,
                add_generation_prompt=True,
                enable_thinking=False  # 显式禁用think模式
            )
            template_end = time.time()
            
            # 编码输入
            encode_start = time.time()
            inputs = self.tokenizer(
                text,
                return_tensors="pt"
            ).to(self.model.device)
            encode_end = time.time()
            
            input_length = len(inputs.input_ids[0])
            
            # 生成响应（禁用think模式，添加重复惩罚）
            generate_start = time.time()
            with torch.no_grad():
                outputs = self.model.generate(
                    **inputs,
                    max_new_tokens=max_tokens,
                    do_sample=temperature > 0,
                    temperature=temperature if temperature > 0 else None,
                    pad_token_id=self.tokenizer.eos_token_id,
                    eos_token_id=self.tokenizer.eos_token_id,
                    use_cache=True,  # 显式启用KV cache
                    num_beams=1,  # 使用贪婪搜索（最快）
                    repetition_penalty=1.1  # 添加重复惩罚，防止模型重复生成相同内容
                )
            generate_end = time.time()
            
            # 解码输出（只返回新生成的部分）
            decode_start = time.time()
            generated_ids = outputs[0][len(inputs.input_ids[0]):]
            response = self.tokenizer.decode(
                generated_ids,
                skip_special_tokens=True,
                clean_up_tokenization_spaces=True
            )
            decode_end = time.time()
            
            output_length = len(generated_ids)
            
            # 打印详细时间统计
            print(f"[QueryAnalyzer] LLM内部耗时统计:")
            print(f"  - 消息构建: {(msg_end - msg_start)*1000:.1f}ms")
            print(f"  - 模板应用: {(template_end - template_start)*1000:.1f}ms")
            print(f"  - 输入编码: {(encode_end - encode_start)*1000:.1f}ms (input_tokens={input_length})")
            print(f"  - 模型推理: {(generate_end - generate_start)*1000:.1f}ms  [KV Cache已启用]")
            print(f"  - 输出解码: {(decode_end - decode_start)*1000:.1f}ms (output_tokens={output_length})")
            print(f"  - 推理速度: {output_length / (generate_end - generate_start):.1f} tokens/s")
            
            return response.strip()
            
        except Exception as e:
            print(f"[Error] Failed to analyze query: {str(e)}")
            import traceback
            traceback.print_exc()
            raise ValueError(f"Failed to analyze query: {str(e)}")
    
    async def generate_chat_response(
        self, 
        messages: List[ChatMessage],
        max_tokens: int = 256,
        temperature: float = 0.1
    ) -> str:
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
            if not messages:
                raise ValueError("No messages provided")
            
            first_message = messages[0]
            content_text = ""
            
            # 检查content类型并提取文本
            if isinstance(first_message.content, str):
                content_text = first_message.content
            elif isinstance(first_message.content, list):
                # 对于list类型，检查是否有图像内容并记录LOG
                has_images = False
                for content in first_message.content:
                    if hasattr(content, 'type'):
                        if content.type == "text" and hasattr(content, 'text'):
                            content_text = content.text
                            break
                        elif content.type in ["image_url", "images"]:
                            has_images = True
                
                if has_images:
                    print(f"[QueryAnalyzer] LOG: Image content detected in first message, but this is a text-only model")
                
                # 如果没有找到文本内容，使用空字符串
                if not content_text:
                    content_text = ""
            else:
                # 其他类型的内容，转换为字符串
                content_text = str(first_message.content)
            
            print(f"[QueryAnalyzer] Processing chat request with extracted text: '{content_text}'")

            # 构建简单的消息格式
            model_messages = [
                {
                    "role": first_message.role,
                    "content": content_text
                }
            ]

            # 应用chat模板
            text = self.tokenizer.apply_chat_template(
                model_messages, tokenize=False, add_generation_prompt=True
            )
            
            # Tokenizing inputs
            inputs = self.tokenizer(
                text=[text], 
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
                    pad_token_id=self.tokenizer.eos_token_id
                )
            
            # 解码输出
            trimmed = [o[len(i):] for i, o in zip(inputs["input_ids"], out)]
            text_out = self.tokenizer.batch_decode(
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

    async def translate_to_english(self, text: str) -> str:
        """将中文文本翻译为英文"""
        translation_prompt = f"""Translate the following Chinese text to English. Only output the English translation, no explanations.

        Chinese: {text}
        English:"""
        
        try:
            translation = await self.analyze_query(
                prompt=translation_prompt,
                max_tokens=128,
                temperature=0.0
            )
            # 清理翻译结果
            translation = translation.strip()
            print(f"[QueryAnalyzer] Translated '{text}' to '{translation}'")
            return translation
        except Exception as e:
            print(f"[QueryAnalyzer] Translation failed: {e}, using original text")
            return text
