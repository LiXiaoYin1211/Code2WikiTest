#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from typing import List, Optional, Dict
from dataclasses import dataclass, field, asdict
import json


@dataclass
class StaticMeshAsset:
    path: str
    subject: str  # 主体名词，如"banana"
    literal: str
    usage: Optional[str] = None
    style: Optional[str] = None  # 风格维度（新增）
    scene: Optional[str] = None  # 场景维度（新增）
    associative: Optional[str] = None  # 保留用于向后兼容
    subject_vector: Optional[List[float]] = None
    literal_vector: Optional[List[float]] = None
    usage_vector: Optional[List[float]] = None
    style_vector: Optional[List[float]] = None  # 风格向量（新增）
    scene_vector: Optional[List[float]] = None  # 场景向量（新增）
    associative_vector: Optional[List[float]] = None  # 保留用于向后兼容
    # Term级别的向量存储（用于细粒度reranker）
    subject_term_vectors: Optional[Dict[str, List[float]]] = None  # {"chair": [0.1, ...], "seat": [0.2, ...]}
    literal_term_vectors: Optional[Dict[str, List[float]]] = None
    usage_term_vectors: Optional[Dict[str, List[float]]] = None
    style_term_vectors: Optional[Dict[str, List[float]]] = None  # 风格term向量（新增）
    scene_term_vectors: Optional[Dict[str, List[float]]] = None  # 场景term向量（新增）
    associative_term_vectors: Optional[Dict[str, List[float]]] = None  # 保留用于向后兼容
    asset_type: str = "staticmesh"
    
    def to_dict(self) -> Dict:
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: Dict) -> 'StaticMeshAsset':
        return cls(
            path=data.get("path", ""),
            subject=data.get("subject", ""),
            literal=data.get("literal", ""),
            usage=data.get("usage"),
            style=data.get("style"),
            scene=data.get("scene"),
            associative=data.get("associative"),
            subject_vector=data.get("subject_vector"),
            literal_vector=data.get("literal_vector"),
            usage_vector=data.get("usage_vector"),
            style_vector=data.get("style_vector"),
            scene_vector=data.get("scene_vector"),
            associative_vector=data.get("associative_vector"),
            subject_term_vectors=data.get("subject_term_vectors"),
            literal_term_vectors=data.get("literal_term_vectors"),
            usage_term_vectors=data.get("usage_term_vectors"),
            style_term_vectors=data.get("style_term_vectors"),
            scene_term_vectors=data.get("scene_term_vectors"),
            associative_term_vectors=data.get("associative_term_vectors"),
            asset_type="staticmesh"
        )


@dataclass
class BlueprintAsset:
    path: str
    functionality: str
    functionality_vector: Optional[List[float]] = None
    asset_type: str = "blueprint"
    
    def to_dict(self) -> Dict:
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: Dict) -> 'BlueprintAsset':
        return cls(
            path=data.get("path", ""),
            functionality=data.get("functionality", ""),
            functionality_vector=data.get("functionality_vector"),
            asset_type="blueprint"
        )

@dataclass
class AnimSequenceAsset:
    path: str
    literal: str
    usage: Optional[str] = None
    associative: Optional[str] = None
    technical : Optional[str] = None
    literal_vector: Optional[List[float]] = None
    usage_vector: Optional[List[float]] = None
    associative_vector: Optional[List[float]] = None
    technical_vector: Optional[List[float]] = None
    asset_type: str = "animsequence"

    @classmethod
    def from_dict(cls, data: Dict) -> 'AnimSequenceAsset':
        return cls(
            path=data.get("path", ""),
            literal=data.get("literal", ""),
            usage=data.get("usage"),
            associative=data.get("associative"),
            technical=data.get("technical"),
            literal_vector=data.get("literal_vector"),
            usage_vector=data.get("usage_vector"),
            associative_vector=data.get("associative_vector"),
            technical_vector=data.get("technical_vector"),
            asset_type="animsequence"
        )

@dataclass
class AssetBucket:
    staticmesh: Dict[str, StaticMeshAsset] = field(default_factory=dict)
    blueprint: Dict[str, BlueprintAsset] = field(default_factory=dict)
    animsequence: Dict[str, AnimSequenceAsset] = field(default_factory=dict)
    
    def add_staticmesh(self, asset: StaticMeshAsset):
        self.staticmesh[asset.path] = asset
    
    def add_blueprint(self, asset: BlueprintAsset):
        self.blueprint[asset.path] = asset

    def add_animsequence(self, asset: AnimSequenceAsset):
        self.animsequence[asset.path] = asset
    
    def get_asset(self, path: str) -> Optional[StaticMeshAsset | BlueprintAsset | AnimSequenceAsset]:
        if path in self.staticmesh:
            return self.staticmesh[path]
        if path in self.blueprint:
            return self.blueprint[path]
        if path in self.animsequence:
            return self.animsequence[path]
        return None
    
    def get_staticmesh_count(self) -> int:
        return len(self.staticmesh)
    
    def get_blueprint_count(self) -> int:
        return len(self.blueprint)

    def get_animsequence_count(self) -> int:
        return len(self.animsequence)
    
    def get_total_count(self) -> int:
        return len(self.staticmesh) + len(self.blueprint) + len(self.animsequence)
    
    def to_jsonl_lines(self) -> List[str]:
        lines = []
        for static_asset in self.staticmesh.values():
            json_string = json.dumps(static_asset.to_dict(), ensure_ascii=False, separators=(',', ':'))
            lines.append(json_string)
        for blueprint_asset in self.blueprint.values():
            json_string = json.dumps(blueprint_asset.to_dict(), ensure_ascii=False, separators=(',', ':'))
            lines.append(json_string)
        for animsequence_asset in self.animsequence.values():
            json_string = json.dumps(animsequence_asset.to_dict(), ensure_ascii=False, separators=(',', ':'))
            lines.append(json_string)
        return lines


@dataclass
class UserAssetCache:
    username: str
    bucket: AssetBucket = field(default_factory=AssetBucket)
    
    def add_asset_from_dict(self, asset_data: Dict):
        asset_type = asset_data.get("asset_type", "")
        if asset_type == "staticmesh":
            static_asset = StaticMeshAsset.from_dict(asset_data)
            self.bucket.add_staticmesh(static_asset)
        elif asset_type == "blueprint":
            blueprint_asset = BlueprintAsset.from_dict(asset_data)
            self.bucket.add_blueprint(blueprint_asset)
        elif asset_type == "animsequence":
            animsequence_asset = AnimSequenceAsset.from_dict(asset_data)
            self.bucket.add_animsequence(animsequence_asset)
        else:
            import traceback
            traceback.print_stack()
            raise ValueError(f"[Error] Unknown asset_type '{asset_type}' for user '{self.username}'. Data: {asset_data}")
    
    def get_asset(self, path: str) -> Optional[StaticMeshAsset | BlueprintAsset]:
        return self.bucket.get_asset(path)
    
    def get_stats(self) -> Dict[str, int]:
        return {
            "staticmesh_count": self.bucket.get_staticmesh_count(),
            "blueprint_count": self.bucket.get_blueprint_count(),
            "animsequence_count": self.bucket.get_animsequence_count(),
            "total_count": self.bucket.get_total_count()
        }
