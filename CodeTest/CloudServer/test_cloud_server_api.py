#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Cloud Server API 测试脚本
测试 /otas/UpdateUserAssetIndex, /otas/QueryUpdateAssetIndexProgress, /otas/SearchUserAsset 接口
"""

import requests
import time
import json


# 服务器地址
BASE_URL = "http://localhost:8000"

TEST_USER = "yulinluo4-AssetLibrary"
TEST_DEPOT_ID = "ugcprefab"


def test_update_user_asset_index():
    """测试更新用户资产索引接口"""
    print("\n" + "="*60)
    print("测试 1: /otas/UpdateUserAssetIndex")
    print("="*60)
    
    url = f"{BASE_URL}/otas/UpdateUserAssetIndex"
    payload = {
        "depot_id": TEST_DEPOT_ID,
        "user_id": TEST_USER
    }
    
    print(f"📤 发送请求: POST {url}")
    print(f"📦 请求数据: {json.dumps(payload, indent=2, ensure_ascii=False)}")
    
    try:
        response = requests.post(url, json=payload)
        response.raise_for_status()
        
        result = response.json()
        print(f"✅ 响应状态码: {response.status_code}")
        print(f"📨 响应数据: {json.dumps(result, indent=2, ensure_ascii=False)}")
        
        # 验证响应格式
        assert "ret" in result, "响应缺少 ret 字段"
        assert "session_id" in result, "响应缺少 session_id 字段"
        assert result["ret"] == 0, f"ret 应该为 0，实际为 {result['ret']}"
        
        session_id = result["session_id"]
        print(f"✅ 获取到 session_id: {session_id}")
        
        return session_id
        
    except requests.exceptions.RequestException as e:
        print(f"❌ 请求失败: {e}")
        raise
    except AssertionError as e:
        print(f"❌ 断言失败: {e}")
        raise


def test_query_update_progress(session_id: str, max_attempts: int = 100):
    """测试查询更新进度接口"""
    print("\n" + "="*60)
    print("测试 2: /otas/QueryUpdateAssetIndexProgress")
    print("="*60)
    
    url = f"{BASE_URL}/otas/QueryUpdateAssetIndexProgress"
    payload = {
        "session_id": session_id
    }
    
    print(f"📤 发送请求: POST {url}")
    print(f"📦 请求数据: {json.dumps(payload, indent=2, ensure_ascii=False)}")
    
    for attempt in range(max_attempts):
        try:
            response = requests.post(url, json=payload)
            response.raise_for_status()
            
            result = response.json()
            print(f"\n第 {attempt + 1} 次查询:")
            print(f"✅ 响应状态码: {response.status_code}")
            print(f"📨 响应数据: {json.dumps(result, indent=2, ensure_ascii=False)}")
            
            # 验证响应格式
            assert "ret" in result, "响应缺少 ret 字段"
            assert "status" in result, "响应缺少 status 字段"
            assert result["ret"] == 0, f"ret 应该为 0，实际为 {result['ret']}"
            
            status = result["status"]
            if status == 0:
                print(f"✅ 索引更新完成!")
                return True
            elif status == 1:
                print(f"⏳ 索引更新中... 等待 2 秒后重试")
                time.sleep(2)
            else:
                print(f"⚠️ 未知状态: {status}")
                
        except requests.exceptions.RequestException as e:
            print(f"❌ 请求失败: {e}")
            raise
        except AssertionError as e:
            print(f"❌ 断言失败: {e}")
            raise
    
    print(f"⚠️ 达到最大查询次数 {max_attempts}，任务可能未完成")
    return False


def test_search_user_asset():
    """测试搜索用户资产接口"""
    print("\n" + "="*60)
    print("测试 3: /otas/SearchUserAsset")
    print("="*60)
    
    url = f"{BASE_URL}/otas/SearchUserAsset"
    payload = {
        "user_id": TEST_USER,
        "depot_id": TEST_DEPOT_ID,
        "query": "a chair"
    }
    
    print(f"📤 发送请求: POST {url}")
    print(f"📦 请求数据: {json.dumps(payload, indent=2, ensure_ascii=False)}")
    
    try:
        response = requests.post(url, json=payload)
        response.raise_for_status()
        
        result = response.json()
        print(f"✅ 响应状态码: {response.status_code}")
        print(f"📨 响应数据: {json.dumps(result, indent=2, ensure_ascii=False)}")
        
        # 验证响应格式
        assert "ret" in result, "响应缺少 ret 字段"
        assert "asset_paths" in result, "响应缺少 asset_paths 字段"
        assert result["ret"] == 0, f"ret 应该为 0，实际为 {result['ret']}"
        
        asset_paths = result["asset_paths"]
        print(f"✅ 搜索成功! 找到 {len(asset_paths)} 个资产")
        
        if asset_paths:
            print(f"\n前 5 个搜索结果:")
            for i, path in enumerate(asset_paths[:5], 1):
                print(f"  {i}. {path}")
        else:
            print("⚠️ 未找到匹配的资产")
        
        return asset_paths
        
    except requests.exceptions.RequestException as e:
        print(f"❌ 请求失败: {e}")
        raise
    except AssertionError as e:
        print(f"❌ 断言失败: {e}")
        raise


def test_health_check():
    """测试健康检查接口"""
    print("\n" + "="*60)
    print("健康检查: /health")
    print("="*60)
    
    url = f"{BASE_URL}/health"
    
    try:
        response = requests.get(url)
        response.raise_for_status()
        
        result = response.json()
        print(f"✅ 服务器状态: {result.get('status')}")
        return True
        
    except requests.exceptions.RequestException as e:
        print(f"❌ 服务器未启动或无法访问: {e}")
        return False


def main():
    """主测试流程"""
    print("\n" + "🚀 " + "="*58)
    print("Cloud Server API 测试开始")
    print("="*60)
    print(f"服务器地址: {BASE_URL}")
    
    # 先检查服务器是否运行
    if not test_health_check():
        print("\n❌ 测试终止: 请先启动服务器")
        print("启动命令: python cloud_server.py --model-path Qwen/Qwen2.5-VL-3B-Instruct")
        return
    
    try:
        # 测试 1: 更新用户资产索引
        session_id = test_update_user_asset_index()

        input("Press Enter to continue...")

        # 测试 2: 查询更新进度
        completed = test_query_update_progress(session_id, max_attempts=100)

        input("Press Enter to continue...")

        if completed:
            # 测试 3: 搜索用户资产
            test_search_user_asset()
        else:
            print("\n⚠️ 索引更新未完成，跳过搜索测试")
        
        print("\n" + "="*60)
        print("✅ 所有测试完成!")
        print("="*60)
        
    except Exception as e:
        print("\n" + "="*60)
        print(f"❌ 测试失败: {e}")
        print("="*60)
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
