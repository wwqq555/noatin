# -*- coding: utf-8 -*-
"""
AI作文批改模块
负责调用大语言模型API对作文进行智能评分、评语生成和润色
"""

import json
import requests

# 系统提示词：设定AI为初中语文老师的角色和评分标准
SYSTEM_PROMPT = """你是一位经验丰富的初中语文老师，正在严格按中考作文评分标准批改作文。

请以纯JSON格式返回（不要包含任何其他内容，不要用markdown代码块包裹），格式如下：
{
  "total_score": 整数总分(0-100),
  "dimensions": {"内容": 整数(0-25), "结构": 整数(0-25), "语言": 整数(0-25), "创意": 整数(0-25)},
  "strengths": ["优点1（20字内）", "优点2（20字内）", "优点3（20字内）"],
  "weaknesses": ["不足1（20字内）", "不足2（20字内）", "不足3（20字内）"],
  "suggestions": "改进建议（50字以内）",
  "polished": "选取原文一段有代表性的文字进行润色提升（100字以内）"
}

评分标准：
1. 内容（25分）：主题鲜明、内容充实、情感真挚、材料典型
2. 结构（25分）：层次清晰、结构严谨、过渡自然、详略得当
3. 语言（25分）：语言流畅、用词准确、句式灵活、表达生动
4. 创意（25分）：构思新颖、角度独特、见解深刻、个性鲜明

等级参考：90-100优秀 80-89良好 70-79中等 60-69及格 60以下不及格"""


class EssayGrader:
    """作文批改器，封装API调用和结果解析"""

    def __init__(self, api_key, base_url, model, timeout=120):
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout = timeout

    def _call_api(self, payload):
        """执行API请求"""
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        url = f"{self.base_url}/chat/completions"
        resp = requests.post(url, headers=headers, json=payload, timeout=self.timeout)
        resp.raise_for_status()
        return resp.json()

    def _parse_reply(self, reply):
        """从AI回复中提取并解析JSON，兼容多种格式噪声"""
        reply = reply.strip()

        # 去掉markdown代码块标记
        if reply.startswith("```"):
            lines = reply.split("\n", 1)
            if len(lines) > 1:
                reply = lines[1]
            if reply.endswith("```"):
                reply = reply[:-3]
            reply = reply.strip()

        # 尝试直接解析
        try:
            return json.loads(reply)
        except json.JSONDecodeError:
            pass

        # 尝试提取第一个JSON对象
        start = reply.find("{")
        end = reply.rfind("}")
        if start != -1 and end != -1 and end > start:
            try:
                return json.loads(reply[start:end + 1])
            except json.JSONDecodeError:
                pass

        raise ValueError("无法从AI回复中提取有效JSON")

    def _validate(self, result):
        """验证并规范化批改结果"""
        required = ["total_score", "dimensions", "strengths", "weaknesses", "suggestions", "polished"]
        for key in required:
            if key not in result:
                raise ValueError(f"结果缺少必要字段：{key}")

        # 规范化总分
        total = result["total_score"]
        if not isinstance(total, (int, float)):
            total = int(total)
        result["total_score"] = max(0, min(100, int(total)))

        # 规范化维度分数
        dims = result["dimensions"]
        for k in ["内容", "结构", "语言", "创意"]:
            if k not in dims:
                dims[k] = 0
            v = dims[k]
            if not isinstance(v, (int, float)):
                v = int(v)
            dims[k] = max(0, min(25, int(v)))

        # 确保数组类型
        if not isinstance(result["strengths"], list):
            result["strengths"] = [str(result["strengths"])]
        if not isinstance(result["weaknesses"], list):
            result["weaknesses"] = [str(result["weaknesses"])]

        return result

    def grade(self, title, content, max_retries=2):
        """
        批改作文
        title: 作文标题
        content: 作文正文
        返回: 解析后的结果字典，失败时包含"error"字段
        """
        user_prompt = f"请批改以下作文：\n标题：{title}\n正文：{content}"

        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt}
            ],
            "temperature": 0.3,
            "max_tokens": 2000
        }

        for attempt in range(max_retries):
            try:
                data = self._call_api(payload)
                reply = data["choices"][0]["message"]["content"]
                if not reply.strip():
                    continue
                result = self._parse_reply(reply)
                return self._validate(result)

            except requests.exceptions.Timeout:
                if attempt < max_retries - 1:
                    continue
                return {"error": "API请求超时，请检查网络连接"}
            except requests.exceptions.ConnectionError:
                if attempt < max_retries - 1:
                    continue
                return {"error": "无法连接API服务器，请检查网络和API地址"}
            except requests.exceptions.HTTPError as e:
                status = e.response.status_code
                msgs = {
                    401: "API密钥无效，请在系统设置中重新配置",
                    402: "API余额不足，请充值",
                    429: "请求频率过高，请稍后再试"
                }
                return {"error": msgs.get(status, f"HTTP {status}请求失败")}
            except Exception as e:
                if attempt < max_retries - 1:
                    continue
                return {"error": f"批改失败：{str(e)}"}

        return {"error": "批改失败，请稍后重试"}
