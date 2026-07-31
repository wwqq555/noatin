# -*- coding: utf-8 -*-
"""
数据存储模块
负责批改记录的增删改查和文件持久化
"""

import json
import os
from datetime import datetime

STORAGE_FILE = "essay_records.json"


def _load():
    """从文件加载全部数据"""
    if not os.path.exists(STORAGE_FILE):
        return {"records": [], "next_id": 1}
    try:
        with open(STORAGE_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {"records": [], "next_id": 1}


def _save(data):
    """保存全部数据到文件"""
    with open(STORAGE_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def save_record(title, content, result):
    """
    保存一条批改记录
    返回新记录的ID
    """
    data = _load()
    record = {
        "id": data["next_id"],
        "title": title,
        "content": content,
        "result": result,
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }
    data["records"].insert(0, record)
    data["next_id"] += 1
    _save(data)
    return record["id"]


def get_all_records():
    """
    获取所有记录摘要列表
    每条包含 id / title / score / timestamp
    """
    data = _load()
    result = []
    for r in data["records"]:
        score = r.get("result", {}).get("total_score", "N/A")
        result.append({
            "id": r["id"],
            "title": r["title"],
            "score": score,
            "timestamp": r["timestamp"]
        })
    return result


def get_record_by_id(record_id):
    """根据ID获取完整记录"""
    data = _load()
    for r in data["records"]:
        if r["id"] == record_id:
            return r
    return None


def delete_record(record_id):
    """删除指定ID的记录，成功返回True"""
    data = _load()
    before = len(data["records"])
    data["records"] = [r for r in data["records"] if r["id"] != record_id]
    if len(data["records"]) < before:
        _save(data)
        return True
    return False


def clear_all():
    """清空所有记录"""
    _save({"records": [], "next_id": 1})
