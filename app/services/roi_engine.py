"""
东南亚美妆投放 ROI 模拟引擎

基于漏斗模型（曝光 → 点击 → 转化 → 营收）+ 边际递减 + 跨平台协同，
比简单 ROAS 乘法更贴近真实投放逻辑。同一输入始终得到确定性输出。
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple


@dataclass(frozen=True)
class PlatformProfile:
    key: str
    display_name: str
    cpm: float              # 千次曝光成本 (USD)
    ctr: float              # 点击率 (0-1)
    cvr: float              # 点击转化率 (0-1)
    aov: float              # 客单价 (USD)
    optimal_share: float    # 建议预算占比 (0-1)
    max_efficient_share: float  # 超过后开始明显饱和
    first_touch_weight: float
    last_touch_weight: float
    role: str               # awareness / conversion / hybrid


PLATFORM_PROFILES: Dict[str, PlatformProfile] = {
    "tiktok": PlatformProfile(
        key="tiktok",
        display_name="TikTok",
        cpm=6.5,
        ctr=0.022,
        cvr=0.028,
        aov=32.0,
        optimal_share=0.50,
        max_efficient_share=0.68,
        first_touch_weight=0.48,
        last_touch_weight=0.22,
        role="awareness",
    ),
    "shopee": PlatformProfile(
        key="shopee",
        display_name="Shopee",
        cpm=4.8,
        ctr=0.031,
        cvr=0.042,
        aov=26.5,
        optimal_share=0.25,
        max_efficient_share=0.38,
        first_touch_weight=0.18,
        last_touch_weight=0.46,
        role="conversion",
    ),
    "lazada": PlatformProfile(
        key="lazada",
        display_name="Lazada",
        cpm=5.2,
        ctr=0.027,
        cvr=0.036,
        aov=28.0,
        optimal_share=0.15,
        max_efficient_share=0.28,
        first_touch_weight=0.16,
        last_touch_weight=0.40,
        role="conversion",
    ),
    "instagram": PlatformProfile(
        key="instagram",
        display_name="Instagram",
        cpm=7.8,
        ctr=0.018,
        cvr=0.022,
        aov=38.0,
        optimal_share=0.12,
        max_efficient_share=0.22,
        first_touch_weight=0.38,
        last_touch_weight=0.28,
        role="hybrid",
    ),
}


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def _concentration_efficiency(share: float, profile: PlatformProfile) -> float:
    """预算过度集中时效率下降（边际递减）。"""
    if share <= 0:
        return 0.0
    if share <= profile.optimal_share:
        # 低于最优占比：略有效率损失（样本不足 / 学习期）
        gap = profile.optimal_share - share
        return _clamp(1.0 - 0.25 * (gap / max(profile.optimal_share, 0.01)), 0.72, 1.0)

    excess = share - profile.optimal_share
    if share <= profile.max_efficient_share:
        return _clamp(1.0 - 0.55 * (excess / max(profile.max_efficient_share - profile.optimal_share, 0.01)), 0.78, 1.0)

    heavy = share - profile.max_efficient_share
    return _clamp(0.78 - 0.9 * heavy, 0.45, 0.78)


def _scale_efficiency(budget: float) -> float:
    """绝对预算规模的边际效应：过小难起量，过大略增效率。"""
    if budget <= 0:
        return 0.0
    # ln 型递增，参考点 $25k
    raw = math.log1p(budget / 25000.0) / math.log1p(4.0)
    return _clamp(0.82 + 0.22 * raw, 0.82, 1.08)


def _portfolio_synergy(shares: Dict[str, float]) -> float:
    """多平台组合协同：覆盖 awareness + conversion 时小幅加成。"""
    active = [k for k, s in shares.items() if s > 0]
    if len(active) < 2:
        return 0.96

    roles = {PLATFORM_PROFILES[k].role for k in active}
    bonus = 1.0
    if "awareness" in roles and "conversion" in roles:
        bonus += 0.04
    if len(active) >= 3:
        bonus += 0.02

    # 赫芬达尔指数 — 越分散越稳健
    hhi = sum(s * s for s in shares.values())
    if hhi < 0.45:
        bonus += 0.02
    elif hhi > 0.65:
        bonus -= 0.03

    return _clamp(bonus, 0.92, 1.10)


def _simulate_platform(
    profile: PlatformProfile,
    budget: float,
    share: float,
    total_budget: float,
) -> Dict:
    if share <= 0 or budget <= 0:
        return {}

    concentration = _concentration_efficiency(share, profile)
    scale = _scale_efficiency(budget)

    # 大促/学习期：总预算高时 CPM 略降（议价 + 模型学习）
    cpm_adj = profile.cpm * _clamp(1.0 - 0.06 * math.log1p(total_budget / 50000.0), 0.88, 1.0)

    impressions = (budget / cpm_adj) * 1000.0 * concentration * scale
    ctr_adj = profile.ctr * _clamp(0.92 + 0.12 * concentration, 0.85, 1.05)
    cvr_adj = profile.cvr * _clamp(0.90 + 0.15 * concentration, 0.82, 1.08)

    clicks = impressions * ctr_adj
    orders = clicks * cvr_adj
    revenue = orders * profile.aov
    roas = revenue / budget if budget > 0 else 0.0
    cpa = budget / orders if orders > 0 else 0.0

    return {
        "platform": profile.display_name,
        "platform_key": profile.key,
        "percentage": int(round(share * 100)),
        "budget_allocation": round(budget, 2),
        "estimated_revenue": round(revenue, 2),
        "roas": round(roas, 2),
        "conversion_rate": round(cvr_adj * 100, 2),
        "ctr": round(ctr_adj * 100, 2),
        "estimated_orders": round(orders, 1),
        "cpa": round(cpa, 2),
        "impressions": int(round(impressions)),
        "clicks": int(round(clicks)),
        "efficiency_score": round(concentration * scale * 100, 1),
    }


def calculate_attribution_breakdown(platform_results: List[Dict]) -> Dict[str, Dict[str, float]]:
    total_revenue = sum(p["estimated_revenue"] for p in platform_results)
    if total_revenue <= 0:
        return {"first_touch": {}, "last_touch": {}, "multi_touch": {}, "linear": {}}

    first_touch: Dict[str, float] = {}
    last_touch: Dict[str, float] = {}
    multi_touch: Dict[str, float] = {}
    linear: Dict[str, float] = {}

    for p in platform_results:
        key = p["platform_key"]
        profile = PLATFORM_PROFILES[key]
        rev_share = p["estimated_revenue"] / total_revenue

        ft = rev_share * profile.first_touch_weight * 2.2
        lt = rev_share * profile.last_touch_weight * 2.2
        mt = rev_share * (1.0 - (profile.first_touch_weight + profile.last_touch_weight) * 0.5)

        first_touch[key] = round(ft, 3)
        last_touch[key] = round(lt, 3)
        multi_touch[key] = round(mt, 3)
        linear[key] = round(rev_share, 3)

    def _normalize(d: Dict[str, float]) -> Dict[str, float]:
        s = sum(d.values()) or 1.0
        return {k: round(v / s, 3) for k, v in d.items()}

    return {
        "first_touch": _normalize(first_touch),
        "last_touch": _normalize(last_touch),
        "multi_touch": _normalize(multi_touch),
        "linear": linear,
    }


def generate_recommendations(
    shares: Dict[str, int],
    platform_results: List[Dict],
    overall_roas: float,
    total_budget: float,
) -> List[str]:
    recs: List[str] = []

    tiktok = shares.get("tiktok", 0)
    shopee = shares.get("shopee", 0)
    lazada = shares.get("lazada", 0)
    instagram = shares.get("instagram", 0)

    if tiktok > 70:
        recs.append("TikTok 占比超过 70%，曝光效率进入饱和区，建议将 10–15% 预算转移至 Shopee/Lazada 收割转化")
    elif tiktok < 35 and total_budget >= 30000:
        recs.append("TikTok 占比较低，东南亚美妆种草仍依赖短视频，建议提升至 45–60% 以扩大漏斗上沿")

    if shopee < 15:
        recs.append("Shopee 占比不足 15%，电商闭环转化受限，建议维持 20–30% 预算承接站内搜索与店铺流量")
    if lazada < 8:
        recs.append("Lazada 覆盖偏低，泰国/菲律宾等市场建议至少保留 10% 预算")
    if instagram < 5 and total_budget >= 40000:
        recs.append("Instagram 可用于品牌视觉与再营销，预算充足时建议配置 8–15%")

    active = sum(1 for v in shares.values() if v > 0)
    if active == 1:
        recs.append("仅投放单一平台，抗风险能力弱；建议至少组合「内容种草 + 电商转化」双平台")

    if overall_roas >= 3.8:
        recs.append(f"综合 ROAS {overall_roas:.2f} 表现优秀，可小幅加预算测试边际 ROAS，避免一次性翻倍投放")
    elif overall_roas < 2.2:
        recs.append(f"综合 ROAS {overall_roas:.2f} 偏低，优先优化高 CPA 平台并检查素材/落地页一致性")

    if total_budget < 15000:
        recs.append("预算低于 $15k，建议聚焦 1–2 个核心平台跑通模型后再扩量")
    elif total_budget >= 80000:
        recs.append("预算规模较大，建议拆分品牌广告（TikTok/IG）与效果广告（Shopee/Lazada）并设定分层 KPI")

    # 平台级具体建议
    for p in platform_results:
        if p.get("cpa", 0) > 18:
            recs.append(f"{p['platform']} CPA 约 ${p['cpa']:.1f} 偏高，可优化受众定向或创意频次")
        if p.get("efficiency_score", 100) < 75:
            recs.append(f"{p['platform']} 预算配置偏离最优区间（效率分 {p['efficiency_score']}），建议调整占比")

    if not recs:
        recs.append("当前预算结构较为均衡，建议持续 A/B 测试创意并监控 7 日滚动 ROAS")

    return recs[:8]


def calculate_confidence_score(
    shares: Dict[str, int],
    platform_results: List[Dict],
    total_budget: float,
) -> float:
    score = 0.62
    active = sum(1 for v in shares.values() if v > 0)

    if 2 <= active <= 4:
        score += 0.12
    elif active == 1:
        score -= 0.08

    hhi = sum((v / 100.0) ** 2 for v in shares.values())
    if hhi < 0.42:
        score += 0.06
    elif hhi > 0.58:
        score -= 0.05

    avg_eff = sum(p.get("efficiency_score", 80) for p in platform_results) / max(len(platform_results), 1)
    score += (avg_eff - 80) * 0.002

    if 30000 <= total_budget <= 120000:
        score += 0.05
    elif total_budget < 10000:
        score -= 0.04

    if any(p.get("estimated_orders", 0) >= 100 for p in platform_results):
        score += 0.04

    return round(_clamp(score, 0.55, 0.94), 2)


def simulate_roi(
    budget: float,
    tiktok: int,
    shopee: int,
    lazada: int,
    instagram: int,
) -> Dict:
    shares_pct = {
        "tiktok": tiktok,
        "shopee": shopee,
        "lazada": lazada,
        "instagram": instagram,
    }
    shares = {k: v / 100.0 for k, v in shares_pct.items()}

    platform_results: List[Dict] = []
    for key, pct in shares_pct.items():
        if pct <= 0:
            continue
        profile = PLATFORM_PROFILES[key]
        alloc = budget * shares[key]
        result = _simulate_platform(profile, alloc, shares[key], budget)
        if result:
            platform_results.append(result)

    synergy = _portfolio_synergy(shares)
    raw_revenue = sum(p["estimated_revenue"] for p in platform_results)
    total_revenue = raw_revenue * synergy
    synergy_factor = total_revenue / raw_revenue if raw_revenue > 0 else 1.0

    if synergy_factor != 1.0:
        for p in platform_results:
            p["estimated_revenue"] = round(p["estimated_revenue"] * synergy_factor, 2)
            alloc = p["budget_allocation"]
            p["roas"] = round(p["estimated_revenue"] / alloc, 2) if alloc > 0 else 0.0

    overall_roas = total_revenue / budget if budget > 0 else 0.0
    total_orders = sum(p.get("estimated_orders", 0) for p in platform_results) * synergy_factor

    return {
        "total_budget": budget,
        "roas": round(overall_roas, 2),
        "estimated_revenue": round(total_revenue, 2),
        "estimated_orders": round(total_orders, 1),
        "avg_cpa": round(budget / total_orders, 2) if total_orders > 0 else 0.0,
        "portfolio_synergy": round(synergy, 3),
        "platforms": platform_results,
        "attribution_breakdown": calculate_attribution_breakdown(platform_results),
        "recommendations": generate_recommendations(shares_pct, platform_results, overall_roas, budget),
        "confidence_score": calculate_confidence_score(shares_pct, platform_results, budget),
    }
