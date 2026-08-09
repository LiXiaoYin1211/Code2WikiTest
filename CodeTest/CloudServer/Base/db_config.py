import os
from . import settings

def get_user_store_root_path(username: str) -> str:
        """获取用户存储根路径"""
        return os.path.join(settings.USER_STORE_ROOT_PATH, username)

def get_user_desc_dir_path(username: str) -> str:
    """获取用户描述目录路径"""
    return os.path.join(get_user_store_root_path(username), settings.DESCRIPTIONS_DIRNAME)

def get_user_mesh_file_path(username: str) -> str:
    """获取用户网格文件路径"""
    return os.path.join(get_user_desc_dir_path(username), settings.STATICMESH_DESCRIPTIONS_FILENAME)

def get_user_index_dir_path(username: str) -> str:
    """获取用户索引目录路径"""
    return os.path.join(get_user_store_root_path(username), settings.FAISS_INDEX_DIRNAME)
