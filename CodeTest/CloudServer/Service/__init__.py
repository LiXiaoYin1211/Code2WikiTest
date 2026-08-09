#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Service模块
包含业务服务实现，依赖 Base 模块
提供全导出接口
"""

# 导入 Base 模块的所有内容
from Base import *

# 导入 Service 特定的服务
from .chat_service import *
from .update_asset_index_service import *

# 获取所有模块的 __all__ 内容
import Base
_base_all = getattr(Base, '__all__', [])

_chat_service_all = getattr(__import__('Service.chat_service', fromlist=['__all__']), '__all__', [])
_update_asset_index_service_all = getattr(__import__('Service.update_asset_index_service', fromlist=['__all__']), '__all__', [])
