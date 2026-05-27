"""ROI 漏斗引擎单元测试"""
from app.services.roi_engine import simulate_roi


def test_simulate_roi_deterministic():
    a = simulate_roi(50000, 60, 20, 10, 10)
    b = simulate_roi(50000, 60, 20, 10, 10)
    assert a == b


def test_simulate_roi_balanced_portfolio():
    result = simulate_roi(50000, 50, 25, 15, 10)
    assert result["roas"] > 0
    assert result["estimated_revenue"] > 0
    assert len(result["platforms"]) == 4
    assert 0.55 <= result["confidence_score"] <= 0.94
    assert result["portfolio_synergy"] >= 0.92


def test_tiktok_heavy_lower_synergy_than_balanced():
    heavy = simulate_roi(50000, 85, 10, 5, 0)
    balanced = simulate_roi(50000, 50, 25, 15, 10)
    assert heavy["portfolio_synergy"] <= balanced["portfolio_synergy"]


def test_attribution_breakdown_normalized():
    result = simulate_roi(30000, 40, 30, 20, 10)
    ft = result["attribution_breakdown"]["first_touch"]
    lt = result["attribution_breakdown"]["last_touch"]
    assert abs(sum(ft.values()) - 1.0) < 0.01
    assert abs(sum(lt.values()) - 1.0) < 0.01
    assert "linear" in result["attribution_breakdown"]


def test_platform_funnel_metrics():
    result = simulate_roi(20000, 100, 0, 0, 0)
    tiktok = result["platforms"][0]
    assert tiktok["impressions"] > 0
    assert tiktok["clicks"] > 0
    assert tiktok["estimated_orders"] > 0
    assert tiktok["cpa"] > 0


def test_recommendations_generated():
    result = simulate_roi(50000, 80, 5, 5, 10)
    assert len(result["recommendations"]) >= 1
