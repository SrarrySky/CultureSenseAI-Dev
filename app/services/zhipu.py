import httpx
import logging
import os
from typing import Optional, Dict, Any, List
from dataclasses import dataclass
from app.core.config import settings

logger = logging.getLogger(__name__)


@dataclass
class ZhipuApiResponse:
    content: Any
    request_id: Optional[str] = None
    prompt_tokens: Optional[int] = None
    completion_tokens: Optional[int] = None
    total_tokens: Optional[int] = None


class ZhipuAIService:
    ZHIPU_API_URL = "https://open.bigmodel.cn/api/paas/v4/chat/completions"
    
    RISK_MODEL = "glm-4.6v-flash"
    TREND_MODEL = "glm-4.5"
    VIDEO_MODEL = "glm-4v-plus-0111"
    
    RISK_PROMPT_TEMPLATE = """你是一位专业的跨文化营销顾问，专门负责检测营销素材中的文化风险。请对以下素材进行详细分析，重点关注东南亚市场（印尼、马来西亚、泰国、越南、菲律宾等）的文化禁忌和敏感性问题。

分析要求：
1. 检测素材中是否存在任何可能引起文化冲突或冒犯的内容
2. 重点关注以下文化禁忌：
   - 宗教敏感性（如伊斯兰教、佛教相关的禁忌）
   - 手势和肢体语言（如左手使用、头部触碰等）
   - 服饰和着装规范
   - 食物和饮食习惯
   - 性别和社会地位相关的表现
   - 政治和历史敏感性内容
3. 对于检测到的风险，请提供：
   - 风险等级（low/medium/high）
   - 风险类型（cultural_conflict/religious_sensitivity/political_issue等）
   - 详细描述（包括具体位置和内容）
   - 严重程度评分（0-100）
   - 受影响的地区
   - 具体的修正建议

素材信息：
- 文件名：{fileName}
- 文件类型：{fileType}
- 文件大小：{fileSize} MB

请提供详细的分析结果，格式化为JSON对象，包含以下字段：
{{
  "riskLevel": "",
  "riskType": "",
  "description": "",
  "severity": 0,
  "suggestions": [],
  "affectedRegions": []
}}"""

    @staticmethod
    def _build_trend_script_prompt(item: Dict[str, Any]) -> str:
        keyword = item.get("name", "")
        country = item.get("country", "")
        platform = item.get("platform", "")
        vol = item.get("vol", "")
        days = item.get("days", "")
        tags = item.get("tags", "")

        return f"""你是一名资深「东南亚本地化增长营销总监」，擅长为不同国家和平台生成可直接拍摄投放的短视频营销脚本。
请为以下趋势关键词生成「本地化营销素材脚本」（适配 {platform} 平台，面向 {country} 市场），并确保符合当地文化与合规常识（避免宗教、手势、性别刻板印象、敏感政治等）。

【趋势信息】
- Keyword / 产品主题：{keyword}
- Tags / 卖点线索：{tags}
- Region：{country}
- Platform：{platform}
- Volume：{vol}
- 热度窗口：{days} days

【输出要求】
1) 输出为「可直接落地」的一份脚本：包含 15s 与 30s 两个版本
2) 每个版本都要包含：
   - Hook（0-2秒开场抓人一句）
   - 分镜脚本（按时间轴 0s-...，写镜头/动作/画面文字）
   - 口播台词（更口语、更本地化）
   - 屏幕字幕（适合手机端阅读，短句）
   - CTA（引导关注/进店/下单）
3) 给出「Hashtag 建议」（至少 10 个，混合英文 + 当地常用语言；如你不确定当地方言，优先给英文+中性本地化表达）
4) 给出「本地化注意事项」：结合 {country} 的文化禁忌/审美偏好/常见转化点给 6 条
5) 输出最后给一段「可选 A/B 测试点」：至少 5 个（hook、价格锚点、画面风格等）

格式：请用清晰的 Markdown 分段输出（不要输出 JSON）。
语言：主体用中文，但在需要面向当地用户的台词与字幕中，建议给出英文版本（必要时可附一行当地语言的简短候选句）。"""

    @staticmethod
    def _normalize_to_text(val: Any) -> str:
        if val is None:
            return ""
        if isinstance(val, str):
            return val.strip()
        if isinstance(val, list):
            parts = []
            for x in val:
                if isinstance(x, str):
                    parts.append(x)
                elif isinstance(x, dict):
                    parts.append(x.get("text") or x.get("content") or str(x))
                else:
                    parts.append(str(x))
            return "\n".join(parts).strip()
        if isinstance(val, dict):
            return str(val)
        return str(val).strip()

    @staticmethod
    def _extract_assistant_text_from_response(data: Dict[str, Any]) -> str:
        error_msg = (
            data.get("error", {}).get("message")
            or data.get("error", {}).get("msg")
            or (data.get("message") if isinstance(data.get("message"), str) else "")
            or ""
        )

        if not data or not data.get("choices"):
            raise ValueError(f"接口返回结构异常：{error_msg or str(data)[:800]}")

        choice0 = data["choices"][0] or {}
        msg = choice0.get("message", {})

        content_text = ZhipuAIService._normalize_to_text(msg.get("content"))
        if content_text:
            return content_text

        reasoning_text = ZhipuAIService._normalize_to_text(msg.get("reasoning_content"))
        if reasoning_text:
            return reasoning_text

        alt = ZhipuAIService._normalize_to_text(choice0.get("text")) or ZhipuAIService._normalize_to_text(
            choice0.get("delta", {}).get("content")
        )
        if alt:
            return alt

        finish_reason = choice0.get("finish_reason", "")
        content_filter = data.get("content_filter", "")
        raise ValueError(
            f"模型未返回可用文本（content 与 reasoning_content 均为空）。finish_reason={finish_reason} content_filter={content_filter}"
        )

    @staticmethod
    def _extract_json_from_model_text(text: str) -> Optional[str]:
        import re

        if not text:
            return None

        m = re.search(r"```json\s*([\s\S]*?)```", text, re.IGNORECASE)
        if m and m.group(1):
            return m.group(1).strip()

        m = re.search(r"```([\s\S]*?)```", text)
        if m and m.group(1):
            return m.group(1).strip()

        first = text.find("{")
        last = text.rfind("}")
        if first != -1 and last != -1 and last > first:
            return text[first : last + 1].strip()

        return None

    @staticmethod
    async def analyze_content_risk(
        file_name: str, file_type: str, file_size: float
    ) -> ZhipuApiResponse:
        if not settings.ZHIPU_API_KEY:
            raise ValueError("智谱API Key未配置")

        prompt = ZhipuAIService.RISK_PROMPT_TEMPLATE.format(
            fileName=file_name, fileType=file_type, fileSize=f"{file_size:.2f}"
        )

        payload = {
            "model": ZhipuAIService.RISK_MODEL,
            "messages": [{"role": "user", "content": prompt}],
            "stream": False,
            "max_tokens": 2048,
            "temperature": 0.6,
        }

        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {settings.ZHIPU_API_KEY}",
        }

        try:
            async with httpx.AsyncClient(timeout=60.0) as client:
                response = await client.post(
                    ZhipuAIService.ZHIPU_API_URL, json=payload, headers=headers
                )
                response.raise_for_status()
                data = response.json()

            text = ZhipuAIService._extract_assistant_text_from_response(data)
            json_str = ZhipuAIService._extract_json_from_model_text(text)

            usage = data.get("usage", {})
            request_id = data.get("request_id") or data.get("id")

            result_content = None
            if json_str:
                import json as json_lib
                try:
                    result_content = json_lib.loads(json_str)
                except json_lib.JSONDecodeError:
                    pass

            if result_content is None:
                result_content = {
                    "riskLevel": "unknown",
                    "riskType": "unknown",
                    "description": text,
                    "severity": 0,
                    "suggestions": [],
                    "affectedRegions": [],
                }

            return ZhipuApiResponse(
                content=result_content,
                request_id=request_id,
                prompt_tokens=usage.get("prompt_tokens"),
                completion_tokens=usage.get("completion_tokens"),
                total_tokens=usage.get("total_tokens"),
            )

        except httpx.HTTPStatusError as e:
            logger.error(f"智谱AI分析失败: HTTP {e.response.status_code} - {e.response.text}")
            raise ValueError(f"API调用失败: {e.response.status_code}")
        except Exception as e:
            logger.error(f"智谱AI分析失败: {str(e)}")
            raise

    @staticmethod
    async def generate_trend_script(
        item: Dict[str, Any], thinking_enabled: bool = False
    ) -> ZhipuApiResponse:
        if not settings.ZHIPU_API_KEY:
            raise ValueError("智谱API Key未配置")

        prompt = ZhipuAIService._build_trend_script_prompt(item)

        payload = {
            "model": ZhipuAIService.TREND_MODEL,
            "messages": [{"role": "user", "content": prompt}],
            "thinking": {"type": "enabled" if thinking_enabled else "disabled"},
            "stream": False,
            "max_tokens": 2048,
            "temperature": 0.6,
        }

        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {settings.ZHIPU_API_KEY}",
        }

        try:
            async with httpx.AsyncClient(timeout=60.0) as client:
                response = await client.post(
                    ZhipuAIService.ZHIPU_API_URL, json=payload, headers=headers
                )
                response.raise_for_status()
                data = response.json()

            text = ZhipuAIService._extract_assistant_text_from_response(data)

            request_id = data.get("request_id") or data.get("id") or ""
            usage = data.get("usage", {})
            usage_str = (
                f"prompt={usage.get('prompt_tokens')}, completion={usage.get('completion_tokens')}, total={usage.get('total_tokens')}"
                if usage
                else ""
            )
            meta_note = ""
            if request_id or usage_str:
                meta_note = f"\n\n---\n> debug: {f'request_id={request_id}' if request_id else ''}{(' | ' if request_id and usage_str else '')}{usage_str}"

            return ZhipuApiResponse(
                content=text + meta_note,
                request_id=request_id,
                prompt_tokens=usage.get("prompt_tokens"),
                completion_tokens=usage.get("completion_tokens"),
                total_tokens=usage.get("total_tokens"),
            )

        except httpx.HTTPStatusError as e:
            logger.error(f"智谱AI脚本生成失败: HTTP {e.response.status_code} - {e.response.text}")
            raise ValueError(f"API调用失败: {e.response.status_code}")
        except Exception as e:
            logger.error(f"智谱AI脚本生成失败: {str(e)}")
            raise

    TREND_SEARCH_MODEL = "glm-4-flash"
    
    TREND_SEARCH_PROMPT = """你是一位专业的东南亚美妆市场分析师。请通过网络搜索，获取当前东南亚美妆市场的热门趋势数据。

要求：
1. 搜索东南亚主要国家（泰国、越南、印尼、马来西亚、菲律宾、新加坡）的美妆趋势
2. 关注 TikTok、Shopee、Lazada 等平台的热门美妆产品/关键词
3. 每条趋势数据需要包含：
   - name: 趋势关键词/产品名称（英文）
   - country: 所属国家（Thailand/Vietnam/Indonesia/Malaysia/Philippines/Singapore）
   - platform: 主要平台（TikTok/Shopee/Lazada/Instagram）
   - vol: 搜索量/热度（如 "2.4M views", "500K searches"）
   - days: 热度持续天数（整数）
   - tags: 相关标签（用逗号分隔，如 "SPF50+, Glow, Summer"）

请返回 10-15 条最新的趋势数据，格式为 JSON 数组：
[
  {
    "name": "Watery Sunscreen",
    "country": "Thailand",
    "platform": "TikTok",
    "vol": "2.4M",
    "days": 14,
    "tags": "SPF50+, Rainy Season, Lightweight"
  },
  ...
]

注意：
- 数据必须基于真实的网络搜索结果
- 如果无法获取确切数据，请基于市场常识给出合理估计
- 确保返回的是有效的 JSON 格式"""

    @staticmethod
    async def fetch_trend_data_with_web_search() -> ZhipuApiResponse:
        if not settings.ZHIPU_API_KEY:
            raise ValueError("智谱API Key未配置")

        payload = {
            "model": ZhipuAIService.TREND_SEARCH_MODEL,
            "messages": [{"role": "user", "content": ZhipuAIService.TREND_SEARCH_PROMPT}],
            "stream": False,
            "max_tokens": 4096,
            "temperature": 0.7,
            "tools": [{
                "type": "web_search",
                "web_search": {
                    "enable": True,
                    "search_result": True
                }
            }]
        }

        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {settings.ZHIPU_API_KEY}",
        }

        try:
            async with httpx.AsyncClient(timeout=90.0) as client:
                response = await client.post(
                    ZhipuAIService.ZHIPU_API_URL, json=payload, headers=headers
                )
                response.raise_for_status()
                data = response.json()

            text = ZhipuAIService._extract_assistant_text_from_response(data)
            json_str = ZhipuAIService._extract_json_from_model_text(text)

            usage = data.get("usage", {})
            request_id = data.get("request_id") or data.get("id")

            import json as json_lib
            result_content = None
            if json_str:
                try:
                    result_content = json_lib.loads(json_str)
                    if not isinstance(result_content, list):
                        result_content = None
                except json_lib.JSONDecodeError:
                    pass

            if result_content is None:
                logger.warning("无法从模型响应中提取有效的趋势JSON数据，使用默认数据")
                result_content = ZhipuAIService._get_default_trend_data()

            return ZhipuApiResponse(
                content=result_content,
                request_id=request_id,
                prompt_tokens=usage.get("prompt_tokens"),
                completion_tokens=usage.get("completion_tokens"),
                total_tokens=usage.get("total_tokens"),
            )

        except httpx.HTTPStatusError as e:
            logger.error(f"智谱AI趋势搜索失败: HTTP {e.response.status_code} - {e.response.text}")
            raise ValueError(f"API调用失败: {e.response.status_code}")
        except Exception as e:
            logger.error(f"智谱AI趋势搜索失败: {str(e)}")
            raise

    VIDEO_ANALYSIS_PROMPT = """你是一位专业的跨文化营销顾问，专门负责检测营销视频素材中的文化风险。请对视频内容进行详细分析，重点关注东南亚市场（印尼、马来西亚、泰国、越南、菲律宾等）的文化禁忌和敏感性问题。

分析要求：
1. 仔细观看视频内容，检测是否存在任何可能引起文化冲突或冒犯的内容
2. 重点关注以下文化禁忌：
   - 宗教敏感性（如伊斯兰教、佛教相关的禁忌）
   - 手势和肢体语言（如左手使用、头部触碰、不雅手势等）
   - 服饰和着装规范（如过于暴露、宗教服饰不当使用等）
   - 食物和饮食习惯（如猪肉制品、饮酒场景等）
   - 性别和社会地位相关的表现
   - 政治和历史敏感性内容
   - 颜色和符号的文化含义
3. 对于检测到的风险，请提供：
   - 风险等级（low/medium/high）
   - 风险类型（cultural_conflict/religious_sensitivity/political_issue/gesture_issue等）
   - 详细描述（包括视频中的具体时间点和内容）
   - 严重程度评分（0-100）
   - 受影响的地区
   - 具体的修正建议

请提供详细的分析结果，格式化为JSON对象，包含以下字段：
{
  "riskLevel": "",
  "riskType": "",
  "description": "",
  "severity": 0,
  "suggestions": [],
  "affectedRegions": []
}"""

    @staticmethod
    async def analyze_video_content(
        video_url: str,
        file_type: str,
        file_size: float,
        file_path: Optional[str] = None
    ) -> ZhipuApiResponse:
        if not settings.ZHIPU_API_KEY:
            raise ValueError("智谱API Key未配置")

        import base64
        actual_url = video_url
        if file_path and os.path.exists(file_path):
            if file_size > 50:
                logger.warning(f"视频文件过大 ({file_size:.1f}MB)，超过50MB可能会超时")
            with open(file_path, "rb") as f:
                video_data = f.read()
            video_b64 = base64.b64encode(video_data).decode("utf-8")
            mime_map = {
                "video/mp4": "video/mp4",
                "video/quicktime": "video/quicktime",
                "video/x-msvideo": "video/x-msvideo",
                "video/webm": "video/webm",
            }
            mime = mime_map.get(file_type, "video/mp4")
            actual_url = f"data:{mime};base64,{video_b64}"
            logger.info(f"已将视频文件转为 base64 data URI，原始大小: {file_size:.1f}MB，编码后: {len(video_b64)/1024/1024:.1f}MB")

        content = [
            {
                "type": "video_url",
                "video_url": {
                    "url": actual_url
                }
            },
            {
                "type": "text",
                "text": ZhipuAIService.VIDEO_ANALYSIS_PROMPT
            }
        ]

        payload = {
            "model": ZhipuAIService.VIDEO_MODEL,
            "messages": [{"role": "user", "content": content}],
            "stream": False,
            "max_tokens": 4096,
            "temperature": 0.6,
        }

        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {settings.ZHIPU_API_KEY}",
        }

        try:
            async with httpx.AsyncClient(timeout=120.0) as client:
                response = await client.post(
                    ZhipuAIService.ZHIPU_API_URL, json=payload, headers=headers
                )
                response.raise_for_status()
                data = response.json()

            text = ZhipuAIService._extract_assistant_text_from_response(data)
            json_str = ZhipuAIService._extract_json_from_model_text(text)

            usage = data.get("usage", {})
            request_id = data.get("request_id") or data.get("id")

            result_content = None
            if json_str:
                import json as json_lib
                try:
                    result_content = json_lib.loads(json_str)
                except json_lib.JSONDecodeError:
                    pass

            if result_content is None:
                result_content = {
                    "riskLevel": "unknown",
                    "riskType": "unknown",
                    "description": text,
                    "severity": 0,
                    "suggestions": [],
                    "affectedRegions": [],
                }

            return ZhipuApiResponse(
                content=result_content,
                request_id=request_id,
                prompt_tokens=usage.get("prompt_tokens"),
                completion_tokens=usage.get("completion_tokens"),
                total_tokens=usage.get("total_tokens"),
            )

        except httpx.HTTPStatusError as e:
            logger.error(f"智谱AI视频分析失败: HTTP {e.response.status_code} - {e.response.text}")
            raise ValueError(f"API调用失败: {e.response.status_code}")
        except Exception as e:
            logger.error(f"智谱AI视频分析失败: {str(e)}")
            raise

    @staticmethod
    def _get_default_trend_data() -> List[Dict[str, Any]]:
        return [
            {"name": "Watery Sunscreen", "country": "Thailand", "platform": "TikTok", "vol": "2.4M", "days": 14, "tags": "SPF50+, Rainy Season"},
            {"name": "Glass Skin Serum", "country": "Vietnam", "platform": "Shopee", "vol": "1.8M", "days": 21, "tags": "Niacinamide, Glow"},
            {"name": "Halal Lip Tint", "country": "Indonesia", "platform": "TikTok", "vol": "3.2M", "days": 5, "tags": "Wudhu-friendly"},
            {"name": "Tone-up Cream", "country": "Philippines", "platform": "Lazada", "vol": "950K", "days": 9, "tags": "Whitening"},
            {"name": "Mugwort Mask", "country": "Malaysia", "platform": "TikTok", "vol": "1.1M", "days": 8, "tags": "Acne"},
            {"name": "Retinol Night", "country": "Thailand", "platform": "Shopee", "vol": "800K", "days": 25, "tags": "Anti-aging"},
            {"name": "Cushion Matte", "country": "Indonesia", "platform": "TikTok", "vol": "2.1M", "days": 3, "tags": "Coverage"},
            {"name": "Vitamin C Serum", "country": "Singapore", "platform": "Shopee", "vol": "1.5M", "days": 12, "tags": "Brightening"},
            {"name": "Brow Pomade", "country": "Vietnam", "platform": "Lazada", "vol": "680K", "days": 18, "tags": "Eyebrow"},
            {"name": "Aloe Vera Gel", "country": "Malaysia", "platform": "Shopee", "vol": "920K", "days": 30, "tags": "Soothing"},
        ]


zhipu_service = ZhipuAIService()
