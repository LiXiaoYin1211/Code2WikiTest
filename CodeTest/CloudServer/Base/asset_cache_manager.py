#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import os
import json
import traceback
from typing import Dict, Optional, Union
from .asset_cache_models import UserAssetCache, StaticMeshAsset, BlueprintAsset, AnimSequenceAsset
from .SingletonMeta import SingletonMeta
from . import settings


class AssetCacheManager(metaclass=SingletonMeta):
    def __init__(self, base_cache_dir: str = settings.USER_STORE_ROOT_PATH):
        self.base_cache_dir = base_cache_dir
        self._cache: Dict[str, UserAssetCache] = {}
        print(f"[AssetCacheManager] Initialized with base directory: {base_cache_dir}")
    
    def get_user_root_dir(self, username: str) -> str:
        return os.path.join(self.base_cache_dir, username)
    
    def get_user_desc_dir(self, username: str) -> str:
        return os.path.join(self.get_user_root_dir(username), settings.DESCRIPTIONS_DIRNAME)
    
    def get_user_index_dir(self, username: str) -> str:
        return os.path.join(self.get_user_root_dir(username), settings.FAISS_INDEX_DIRNAME)
    
    def get_staticmesh_file_path(self, username: str) -> str:
        return os.path.join(self.get_user_desc_dir(username), settings.STATICMESH_DESCRIPTIONS_FILENAME)
    
    def get_blueprint_file_path(self, username: str) -> str:
        return os.path.join(self.get_user_desc_dir(username), settings.BLUEPRINT_DESCRIPTIONS_FILENAME)

    def get_animsequence_file_path(self, username: str) -> str:
        return os.path.join(self.get_user_desc_dir(username), settings.ANIMSEQUENCE_DESCRIPTIONS_FILENAME)
    
    def get_staticmesh_asset(self, username: str, path: str) -> Optional[StaticMeshAsset]:
        self._ensure_user_cache_loaded(username)
        asset = self._cache[username].bucket.staticmesh.get(path)
        return asset
    
    def get_blueprint_asset(self, username: str, path: str) -> Optional[BlueprintAsset]:
        self._ensure_user_cache_loaded(username)
        asset = self._cache[username].bucket.blueprint.get(path)
        return asset

    def get_animsequence_asset(self, username: str, path: str) -> Optional[AnimSequenceAsset]:
        self._ensure_user_cache_loaded(username)
        asset = self._cache[username].bucket.animsequence.get(path)
        return asset
    
    def get_asset(self, username: str, path: str) -> Optional[Union[StaticMeshAsset, BlueprintAsset]]:
        self._ensure_user_cache_loaded(username)
        
        asset = self._cache[username].get_asset(path)
        return asset
    
    def add_staticmesh_asset(self, username: str, asset: StaticMeshAsset):
        self._ensure_user_cache_loaded(username)
        self._cache[username].bucket.add_staticmesh(asset)
        
        print(f"[AssetCacheManager] Added StaticMesh asset to cache for user: {username}, path: {asset.path}")
    
    def add_blueprint_asset(self, username: str, asset: BlueprintAsset):
        self._ensure_user_cache_loaded(username)
        self._cache[username].bucket.add_blueprint(asset)

        print(f"[AssetCacheManager] Added Blueprint asset to cache for user: {username}, path: {asset.path}")
    
    def add_animsequence_asset(self, username: str, asset: AnimSequenceAsset):
        self._ensure_user_cache_loaded(username)
        self._cache[username].bucket.add_animsequence(asset)

        print(f"[AssetCacheManager] Added AnimSequence asset to cache for user: {username}, path: {asset.path}")


    def save_user_cache(self, username: str):
        if username not in self._cache:
            print(f"[WARNING] No cache found for user: {username}")
            return
        
        # 分别保存三种类型的资产
        self._save_staticmesh_to_disk(username)
        self._save_blueprint_to_disk(username)
        self._save_animsequence_to_disk(username)
        
        stats = self._cache[username].get_stats()
        print(f"[AssetCacheManager] Saved total {stats['total_count']} assets for user: {username}")
    
    def get_user_stats(self, username: str) -> Dict[str, int]:
        self._ensure_user_cache_loaded(username)
        return self._cache[username].get_stats()
    
    def clear_user_cache(self, username: str):
        if username in self._cache:
            del self._cache[username]
            print(f"[AssetCacheManager] Cleared memory cache for user: {username}")
    
    def get_all_cached_users(self) -> list:
        return list(self._cache.keys())

    def _ensure_user_cache_loaded(self, username: str):
        if username not in self._cache:
            self._cache[username] = UserAssetCache(username=username)
            self._load_user_cache_from_disk(username)
    
    def _load_user_cache_from_disk(self, username: str):
        user_cache = self._cache[username]
        
        # 加载 StaticMesh 资产
        staticmesh_file = self.get_staticmesh_file_path(username)
        staticmesh_count = self._load_staticmesh_file(username, staticmesh_file, user_cache)
        
        # 加载 Blueprint 资产
        blueprint_file = self.get_blueprint_file_path(username)
        blueprint_count = self._load_blueprint_file(username, blueprint_file, user_cache)

        animsequence_file = self.get_animsequence_file_path(username)
        animsequence_count = self._load_animsequence_file(username, animsequence_file, user_cache)
        
        print(f"[AssetCacheManager] Loaded {staticmesh_count} staticmesh, {blueprint_count} blueprint and {animsequence_count} animsequence assets for user: {username}")
    
    def _load_staticmesh_file(self, username: str, file_path: str, user_cache: UserAssetCache) -> int:
        count = 0
        if not os.path.exists(file_path):
            print(f"[AssetCacheManager] No existing staticmesh cache file for user: {username}")
            return count
        
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                for line_num, line in enumerate(f, 1):
                    line = line.strip()
                    if not line:
                        continue
                    
                    try:
                        asset_data = json.loads(line)
                        path = asset_data.get("path", "")
                        
                        if not path or path == "unknown":
                            continue
                        
                        # 确保 asset_type 为 staticmesh
                        asset_data["asset_type"] = "staticmesh"
                        user_cache.add_asset_from_dict(asset_data)
                        count += 1
                    
                    except json.JSONDecodeError as e:
                        print(f"[WARNING] Failed to parse line {line_num} in {file_path}: {e}")
            
        except Exception as e:
            print(f"[Error] Failed to load staticmesh cache from file for user {username}: {e}")
            traceback.print_exc()
        
        return count
    
    def _load_blueprint_file(self, username: str, file_path: str, user_cache: UserAssetCache) -> int:
        count = 0
        if not os.path.exists(file_path):
            print(f"[AssetCacheManager] No existing blueprint cache file for user: {username}")
            return count
        
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                for line_num, line in enumerate(f, 1):
                    line = line.strip()
                    if not line:
                        continue
                    
                    try:
                        asset_data = json.loads(line)
                        path = asset_data.get("path", "")
                        
                        if not path or path == "unknown":
                            continue
                        
                        # 确保 asset_type 为 blueprint
                        asset_data["asset_type"] = "blueprint"
                        user_cache.add_asset_from_dict(asset_data)
                        count += 1
                    
                    except json.JSONDecodeError as e:
                        print(f"[WARNING] Failed to parse line {line_num} in {file_path}: {e}")
            
        except Exception as e:
            print(f"[Error] Failed to load blueprint cache from file for user {username}: {e}")
            traceback.print_exc()
        
        return count
    
    def _load_animsequence_file(self, username: str, file_path: str, user_cache: UserAssetCache) -> int:
        count = 0
        if not os.path.exists(file_path):
            print(f"[AssetCacheManager] No existing animsequence cache file for user: {username}")
            return count
        
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                for line_num, line in enumerate(f, 1):
                    line = line.strip()
                    if not line:
                        continue
                    
                    try:
                        asset_data = json.loads(line)
                        path = asset_data.get("path", "")
                        
                        if not path or path == "unknown":
                            continue
                        
                        # 确保 asset_type 为 animsequence
                        asset_data["asset_type"] = "animsequence"
                        user_cache.add_asset_from_dict(asset_data)
                        count += 1
                    
                    except json.JSONDecodeError as e:
                        print(f"[WARNING] Failed to parse line {line_num} in {file_path}: {e}")
            
        except Exception as e:
            print(f"[Error] Failed to load animsequence cache from file for user {username}: {e}")
            traceback.print_exc()
        
        return count

    def _save_staticmesh_to_disk(self, username: str):
        staticmesh_file = self.get_staticmesh_file_path(username)
        os.makedirs(os.path.dirname(staticmesh_file), exist_ok=True)
        
        try:
            user_cache = self._cache[username]
            staticmesh_assets = user_cache.bucket.staticmesh
            
            with open(staticmesh_file, "w", encoding="utf-8") as f:
                for asset in staticmesh_assets.values():
                    json_string = json.dumps(asset.to_dict(), ensure_ascii=False, separators=(',', ':'))
                    f.write(json_string + "\n")
            
            count = len(staticmesh_assets)
            print(f"[AssetCacheManager] Saved {count} staticmesh assets to {staticmesh_file}")
            
        except Exception as e:
            print(f"[Error] Failed to save staticmesh cache for user {username}: {e}")
            traceback.print_exc()
    
    def _save_blueprint_to_disk(self, username: str):
        blueprint_file = self.get_blueprint_file_path(username)
        os.makedirs(os.path.dirname(blueprint_file), exist_ok=True)
        
        try:
            user_cache = self._cache[username]
            blueprint_assets = user_cache.bucket.blueprint
            
            with open(blueprint_file, "w", encoding="utf-8") as f:
                for asset in blueprint_assets.values():
                    json_string = json.dumps(asset.to_dict(), ensure_ascii=False, separators=(',', ':'))
                    f.write(json_string + "\n")
            
            count = len(blueprint_assets)
            print(f"[AssetCacheManager] Saved {count} blueprint assets to {blueprint_file}")
            
        except Exception as e:
            print(f"[Error] Failed to save blueprint cache for user {username}: {e}")
            traceback.print_exc()

    def _save_animsequence_to_disk(self, username: str):
        animsequence_file = self.get_animsequence_file_path(username)
        os.makedirs(os.path.dirname(animsequence_file), exist_ok=True)

        try:
            user_cache = self._cache[username]
            animsequence_assets = user_cache.bucket.animsequence

            with open(animsequence_file, "w", encoding="utf-8") as f:
                for asset in animsequence_assets.values():
                    json_string = json.dumps(asset.to_dict(), ensure_ascii=False, separators=(',', ':'))
                    f.write(json_string + "\n")
            
            count = len(animsequence_assets)
            print(f"[AssetCacheManager] Saved {count} animsequence assets to {animsequence_file}")
            
        except Exception as e:
            print(f"[Error] Failed to save animsequence cache for user {username}: {e}")
            traceback.print_exc()

assetCacheMgr = AssetCacheManager()
