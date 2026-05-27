"""
东南亚美妆趋势预测 — 本地 Mock 数据引擎

支持每次 refresh 返回不同批次：热度波动、窗口变化、综合评分重算、国家/平台/品类多元化采样。
"""
from __future__ import annotations

import random
import re
from copy import deepcopy
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional


# fmt: off
TREND_POOL: List[Dict[str, Any]] = [
    # ── 泰国 · 雨季 / 高温 ──
    {"name": "Watery Sunscreen SPF50+", "country": "Thailand", "platform": "TikTok", "vol_base": 2.4, "days_base": 14, "tags": "SPF50+, Rainy Season, Lightweight", "category": "Sun Care", "season": "Rainy Season", "competition": "medium", "growth_base": 22},
    {"name": "Cooling Aloe Gel Stick", "country": "Thailand", "platform": "Shopee", "vol_base": 1.1, "days_base": 9, "tags": "After-sun, Portable, Oil-free", "category": "Body Care", "season": "Hot Season", "competition": "low", "growth_base": 15},
    {"name": "Matte Cushion Foundation", "country": "Thailand", "platform": "Lazada", "vol_base": 0.85, "days_base": 18, "tags": "Humidity-proof, Longwear, Local shade", "category": "Makeup", "season": "All Year", "competition": "high", "growth_base": 8},
    {"name": "Rice Bran Bright Serum", "country": "Thailand", "platform": "TikTok", "vol_base": 1.6, "days_base": 11, "tags": "Brightening, K-Beauty, Gentle", "category": "Skincare", "season": "All Year", "competition": "medium", "growth_base": 19},
    {"name": "Anti-frizz Hair Oil", "country": "Thailand", "platform": "Instagram", "vol_base": 0.52, "days_base": 21, "tags": "Humidity, Sleek hair, Salon finish", "category": "Hair Care", "season": "Rainy Season", "competition": "medium", "growth_base": 11},

    # ── 越南 · 年轻肌 / 性价比 ──
    {"name": "Glass Skin Essence", "country": "Vietnam", "platform": "Shopee", "vol_base": 1.8, "days_base": 21, "tags": "Niacinamide, Glow, Affordable", "category": "Skincare", "season": "All Year", "competition": "high", "growth_base": 17},
    {"name": "Centella Acne Patch", "country": "Vietnam", "platform": "TikTok", "vol_base": 2.2, "days_base": 6, "tags": "Cica, Overnight, Student favorite", "category": "Skincare", "season": "School Season", "competition": "medium", "growth_base": 28},
    {"name": "Peach Lip Stain", "country": "Vietnam", "platform": "TikTok", "vol_base": 1.3, "days_base": 8, "tags": "MLBB, Gradient lips, Viral dupe", "category": "Makeup", "season": "All Year", "competition": "high", "growth_base": 24},
    {"name": "Rice Water Shampoo", "country": "Vietnam", "platform": "Lazada", "vol_base": 0.95, "days_base": 16, "tags": "Hair growth, Scalp care, Natural", "category": "Hair Care", "season": "All Year", "competition": "low", "growth_base": 13},
    {"name": "Snail Mucin Moisturizer", "country": "Vietnam", "platform": "Shopee", "vol_base": 0.72, "days_base": 25, "tags": "Hydration, Repair barrier, Night care", "category": "Skincare", "season": "Dry Season", "competition": "medium", "growth_base": 9},

    # ── 印尼 · Halal / 穆斯林市场 ──
    {"name": "Halal Lip Tint", "country": "Indonesia", "platform": "TikTok", "vol_base": 3.2, "days_base": 5, "tags": "Wudhu-friendly, MBPJ certified, Transfer-proof", "category": "Halal Beauty", "season": "Ramadan Prep", "competition": "medium", "growth_base": 31},
    {"name": "Hijab Setting Spray", "country": "Indonesia", "platform": "Shopee", "vol_base": 1.4, "days_base": 12, "tags": "Modest wear, Long-lasting, No white cast", "category": "Makeup", "season": "All Year", "competition": "low", "growth_base": 20},
    {"name": "Underarm Brightening Cream", "country": "Indonesia", "platform": "TikTok", "vol_base": 2.8, "days_base": 3, "tags": "Even tone, Daily use, Local hero", "category": "Body Care", "season": "All Year", "competition": "high", "growth_base": 35},
    {"name": "Clay Pore Stick Mask", "country": "Indonesia", "platform": "TikTok", "vol_base": 3.5, "days_base": 4, "tags": "Pore care, Oily skin, Satisfying peel", "category": "Skincare", "season": "Hot Season", "competition": "medium", "growth_base": 29},
    {"name": "Halal BB Cushion", "country": "Indonesia", "platform": "Lazada", "vol_base": 1.9, "days_base": 10, "tags": "Full coverage, Sweat-proof, BPOM", "category": "Halal Beauty", "season": "11.11 Festival", "competition": "high", "growth_base": 26},

    # ── 马来西亚 · 多元 / Halal ──
    {"name": "Mugwort Calming Mask", "country": "Malaysia", "platform": "TikTok", "vol_base": 1.1, "days_base": 8, "tags": "Acne, Sensitive skin, K-Beauty", "category": "Skincare", "season": "All Year", "competition": "medium", "growth_base": 18},
    {"name": "Double Cleansing Balm", "country": "Malaysia", "platform": "Shopee", "vol_base": 1.2, "days_base": 18, "tags": "Makeup remover, Barrier safe, Halal", "category": "Skincare", "season": "All Year", "competition": "medium", "growth_base": 14},
    {"name": "Vitamin C Dark Spot Serum", "country": "Malaysia", "platform": "Lazada", "vol_base": 0.88, "days_base": 15, "tags": "Hyperpigmentation, AM routine, SPF pair", "category": "Skincare", "season": "All Year", "competition": "high", "growth_base": 12},
    {"name": "Modest Glow Highlighter", "country": "Malaysia", "platform": "Instagram", "vol_base": 0.45, "days_base": 20, "tags": "Soft shimmer, Hijab-friendly, Natural", "category": "Makeup", "season": "Festive Season", "competition": "low", "growth_base": 10},

    # ── 菲律宾 · 美白 / 社交传播 ──
    {"name": "Tone-up Sunscreen", "country": "Philippines", "platform": "Lazada", "vol_base": 0.95, "days_base": 9, "tags": "Instant bright, No white cast, Daily UV", "category": "Sun Care", "season": "Summer", "competition": "high", "growth_base": 21},
    {"name": "Glutathione Body Lotion", "country": "Philippines", "platform": "Shopee", "vol_base": 1.5, "days_base": 13, "tags": "Even skin, Body glow, Night repair", "category": "Body Care", "season": "All Year", "competition": "medium", "growth_base": 16},
    {"name": "Lash Lift Mascara", "country": "Philippines", "platform": "TikTok", "vol_base": 1.7, "days_base": 7, "tags": "Curl hold, Waterproof, GRWM", "category": "Makeup", "season": "All Year", "competition": "high", "growth_base": 23},
    {"name": "Fake Freckle Pen", "country": "Philippines", "platform": "TikTok", "vol_base": 0.48, "days_base": 6, "tags": "Soft glam, Teen trend, Easy remove", "category": "Makeup", "season": "All Year", "competition": "low", "growth_base": 27},

    # ── 新加坡 · 高端 / 成分党 ──
    {"name": "Retinol Night Cream", "country": "Singapore", "platform": "Shopee", "vol_base": 0.62, "days_base": 28, "tags": "Anti-aging, Encapsulated, Derm-safe", "category": "Skincare", "season": "All Year", "competition": "medium", "growth_base": 7},
    {"name": "Probiotic Skin Barrier", "country": "Singapore", "platform": "Instagram", "vol_base": 0.38, "days_base": 22, "tags": "Microbiome, Sensitive, Clean beauty", "category": "Skincare", "season": "All Year", "competition": "low", "growth_base": 14},
    {"name": "SPF Lip Balm Hybrid", "country": "Singapore", "platform": "Lazada", "vol_base": 0.55, "days_base": 17, "tags": "UV protection, Tinted, Office commute", "category": "Sun Care", "season": "All Year", "competition": "medium", "growth_base": 11},

    # ── 跨境大促 / 季节热点 ──
    {"name": "11.11 Bundle Set", "country": "Indonesia", "platform": "Shopee", "vol_base": 4.2, "days_base": 2, "tags": "Mega sale, Gift set, Flash deal", "category": "Promotion", "season": "11.11 Festival", "competition": "high", "growth_base": 42},
    {"name": "12.12 Live Flash SKU", "country": "Thailand", "platform": "TikTok", "vol_base": 3.8, "days_base": 2, "tags": "Live commerce, Limited stock, Creator collab", "category": "Promotion", "season": "12.12 Festival", "competition": "high", "growth_base": 38},
    {"name": "Songkran Waterproof Base", "country": "Thailand", "platform": "TikTok", "vol_base": 2.6, "days_base": 5, "tags": "Water festival, Smudge-proof, Festival makeup", "category": "Makeup", "season": "Songkran", "competition": "medium", "growth_base": 33},
    {"name": "Hari Raya Gift Hamper", "country": "Malaysia", "platform": "Shopee", "vol_base": 1.8, "days_base": 6, "tags": "Festive gifting, Halal set, Family pack", "category": "Promotion", "season": "Hari Raya", "competition": "medium", "growth_base": 30},
    {"name": "Back-to-School Teen Kit", "country": "Vietnam", "platform": "TikTok", "vol_base": 1.4, "days_base": 10, "tags": "Acne care, Budget kit, Dorm friendly", "category": "Skincare", "season": "School Season", "competition": "medium", "growth_base": 19},

    # ── 新兴细分 ──
    {"name": "Men's Oil Control Face Wash", "country": "Thailand", "platform": "Shopee", "vol_base": 0.78, "days_base": 19, "tags": "Men grooming, Pore control, Gym bag", "category": "Men's Care", "season": "All Year", "competition": "low", "growth_base": 16},
    {"name": "Scalp Scrub Detox", "country": "Indonesia", "platform": "TikTok", "vol_base": 1.05, "days_base": 11, "tags": "Dandruff, Hijab scalp, Weekly reset", "category": "Hair Care", "season": "All Year", "competition": "medium", "growth_base": 22},
    {"name": "Kojic Acid Soap Bar", "country": "Philippines", "platform": "Shopee", "vol_base": 1.25, "days_base": 14, "tags": "Body bright, Drugstore, Daily shower", "category": "Body Care", "season": "All Year", "competition": "high", "growth_base": 13},
    {"name": "Brow Soap Styling Gel", "country": "Thailand", "platform": "Instagram", "vol_base": 0.58, "days_base": 7, "tags": "Feather brows, Styling, Clean girl", "category": "Makeup", "season": "All Year", "competition": "low", "growth_base": 18},
    {"name": "Niacinamide Body Serum", "country": "Vietnam", "platform": "Lazada", "vol_base": 0.67, "days_base": 16, "tags": "Body acne, Even tone, Lightweight", "category": "Body Care", "season": "Hot Season", "competition": "medium", "growth_base": 15},
    {"name": "Cushion Refill Pack", "country": "Singapore", "platform": "Shopee", "vol_base": 0.42, "days_base": 24, "tags": "Eco refill, Value size, Sustainable", "category": "Makeup", "season": "All Year", "competition": "low", "growth_base": 9},
    {"name": "TikTok Shop Live Serum", "country": "Indonesia", "platform": "TikTok", "vol_base": 2.9, "days_base": 4, "tags": "Creator exclusive, Live-only price, FOMO", "category": "Skincare", "season": "All Year", "competition": "high", "growth_base": 36},
    {"name": "Mineral Sun Stick", "country": "Malaysia", "platform": "Lazada", "vol_base": 0.82, "days_base": 12, "tags": "Reapply easy, Reef-safe, Outdoor", "category": "Sun Care", "season": "Hot Season", "competition": "medium", "growth_base": 17},
    {"name": "Peptide Eye Cream", "country": "Singapore", "platform": "Instagram", "vol_base": 0.35, "days_base": 26, "tags": "Dark circle, Anti-fatigue, Office worker", "category": "Skincare", "season": "All Year", "competition": "low", "growth_base": 8},
    {"name": "Local Herb Facial Toner", "country": "Thailand", "platform": "Shopee", "vol_base": 0.92, "days_base": 20, "tags": "Turmeric, Herbal, Traditional modern", "category": "Skincare", "season": "All Year", "competition": "low", "growth_base": 12},
]
# fmt: on


PLATFORM_WEIGHT = {"TikTok": 1.15, "Shopee": 1.0, "Lazada": 0.92, "Instagram": 0.85}
COMPETITION_PENALTY = {"low": 0, "medium": 4, "high": 8}


def _format_vol(millions: float) -> str:
    if millions >= 1.0:
        return f"{millions:.1f}M".replace(".0M", "M")
    return f"{int(round(millions * 1000))}K"


def _parse_vol(vol: str) -> float:
    vol = vol.strip().upper()
    m = re.match(r"^([\d.]+)\s*([KM])?$", vol)
    if not m:
        return 1.0
    num = float(m.group(1))
    unit = m.group(2) or "M"
    return num / 1000 if unit == "K" else num


def _compute_score(item: Dict[str, Any]) -> int:
    vol_m = _parse_vol(item["vol"])
    days = max(int(item["days"]), 1)
    platform_w = PLATFORM_WEIGHT.get(item["platform"], 1.0)
    competition = COMPETITION_PENALTY.get(item.get("competition", "medium"), 4)
    growth = int(item.get("growth_rate", "+0%").strip("+").replace("%", "") or 0)

    freshness = max(0, 30 - days) * 1.6
    heat = min(vol_m * 12, 40)
    raw = freshness + heat + growth * 0.45 + platform_w * 8 - competition
    return max(58, min(99, int(round(raw))))


def _compute_radar(item: Dict[str, Any]) -> Dict[str, int]:
    score = item["score"]
    growth = int(str(item.get("growth_rate", "+0%")).strip("+").replace("%", "") or 0)
    competition = item.get("competition", "medium")
    comp_map = {"low": 85, "medium": 62, "high": 38}
    risk_map = {"Halal Beauty": 25, "Promotion": 35, "Makeup": 42, "Sun Care": 30}

    return {
        "heat": min(99, score),
        "growth": min(99, 50 + growth),
        "conversion": min(99, score - 8 + (5 if item["platform"] == "Shopee" else 0)),
        "competition": comp_map.get(competition, 55),
        "risk": risk_map.get(item.get("category", "Skincare"), 40),
    }


def _jitter_item(base: Dict[str, Any], rng: random.Random) -> Dict[str, Any]:
    item = deepcopy(base)
    vol_jitter = rng.uniform(0.88, 1.18)
    days_jitter = rng.randint(-3, 3)
    growth_jitter = rng.randint(-6, 10)

    vol_m = max(0.12, base["vol_base"] * vol_jitter)
    days = max(2, min(35, base["days_base"] + days_jitter))
    growth = max(-5, base["growth_base"] + growth_jitter)

    item["vol"] = _format_vol(vol_m)
    item["days"] = days
    item["tags"] = base["tags"]
    item["growth_rate"] = f"{growth:+d}%"
    item["trend_direction"] = "surging" if growth >= 20 else ("rising" if growth >= 8 else "stable")
    item["score"] = 0  # placeholder
    item["radar"] = {}
    return item


def _diverse_sample(pool: List[Dict[str, Any]], count: int, rng: random.Random) -> List[Dict[str, Any]]:
    """按国家/品类分层抽样，保证 refresh 后多元化。"""
    by_country: Dict[str, List[Dict[str, Any]]] = {}
    for row in pool:
        by_country.setdefault(row["country"], []).append(row)

    countries = list(by_country.keys())
    rng.shuffle(countries)

    picked: List[Dict[str, Any]] = []
    seen_names: set[str] = set()
    round_idx = 0

    while len(picked) < count and round_idx < 20:
        for country in countries:
            if len(picked) >= count:
                break
            candidates = [c for c in by_country[country] if c["name"] not in seen_names]
            if not candidates:
                continue
            choice = rng.choice(candidates)
            seen_names.add(choice["name"])
            picked.append(choice)
        round_idx += 1

    if len(picked) < count:
        remaining = [c for c in pool if c["name"] not in seen_names]
        rng.shuffle(remaining)
        picked.extend(remaining[: count - len(picked)])

    rng.shuffle(picked)
    return picked[:count]


def generate_mock_trends(
    count: int = 15,
    seed: Optional[int] = None,
    enterprise_id: Optional[int] = None,
) -> Dict[str, Any]:
    """
    生成本次 refresh 的趋势批次。
    seed 为空时使用当前时间戳，保证每次刷新不同。
    """
    if seed is None:
        seed = int(datetime.now(timezone.utc).timestamp()) ^ (enterprise_id or 0)

    rng = random.Random(seed)
    sampled = _diverse_sample(TREND_POOL, count, rng)
    items = [_jitter_item(row, rng) for row in sampled]

    for item in items:
        item["score"] = _compute_score(item)
        item["radar"] = _compute_radar(item)

    items.sort(key=lambda x: x["score"], reverse=True)

    countries = {}
    platforms = {}
    categories = {}
    for item in items:
        countries[item["country"]] = countries.get(item["country"], 0) + 1
        platforms[item["platform"]] = platforms.get(item["platform"], 0) + 1
        categories[item["category"]] = categories.get(item["category"], 0) + 1

    tag_counter: Dict[str, int] = {}
    for item in items:
        for tag in [t.strip() for t in item["tags"].split(",") if t.strip()]:
            tag_counter[tag] = tag_counter.get(tag, 0) + 1

    top_tags = sorted(tag_counter.items(), key=lambda x: x[1], reverse=True)[:18]

    avg_radar = {"heat": 0, "growth": 0, "conversion": 0, "competition": 0, "risk": 0}
    for item in items:
        for k in avg_radar:
            avg_radar[k] += item["radar"][k]
    n = len(items) or 1
    avg_radar = {k: int(round(v / n)) for k, v in avg_radar.items()}

    refreshed_at = datetime.now(timezone.utc).isoformat()

    return {
        "data": items,
        "meta": {
            "source": "mock_simulation",
            "refreshed_at": refreshed_at,
            "batch_seed": seed,
            "total_pool_size": len(TREND_POOL),
            "market_summary": {
                "top_market": max(countries, key=countries.get) if countries else "",
                "hottest_platform": max(platforms, key=platforms.get) if platforms else "",
                "dominant_category": max(categories, key=categories.get) if categories else "",
                "avg_score": round(sum(i["score"] for i in items) / n, 1),
                "surging_count": sum(1 for i in items if i["trend_direction"] == "surging"),
            },
            "distribution": {
                "by_country": countries,
                "by_platform": platforms,
                "by_category": categories,
            },
            "tag_cloud": [{"name": name, "value": weight} for name, weight in top_tags],
            "radar_avg": avg_radar,
        },
    }


def get_static_fallback_trends(count: int = 10) -> List[Dict[str, Any]]:
    """智谱 API 失败时的兜底（仍带评分，保证前端可用）。"""
    result = generate_mock_trends(count=count, seed=20260527)
    return result["data"]
