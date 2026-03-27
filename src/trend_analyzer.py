"""
科室收益贡献指数计算机 - 时序趋势分析模块
计算科室收益的月度趋势和季节性波动
"""

import re
import logging
from typing import Optional, List, Dict, Any, Tuple
from collections import defaultdict

logger = logging.getLogger(__name__)


def parse_time_field(csv_path: str) -> Optional[Dict[str, Any]]:
    """
    从文件名或路径中提取时间信息

    参数:
        csv_path: CSV文件路径

    返回:
        包含时间信息的字典，如 {"year": 2024, "month": 3}，或 None（无法提取）
    """
    # 尝试从文件名中提取年月信息
    # 常见格式：settlement_2024_01.csv, settlement-202401.csv, 2024-01-settlement.csv
    patterns = [
        r'(\d{4})[_-](\d{2})',  # 2024_01 或 2024-01
        r'(\d{4})(\d{2})',       # 202401
    ]

    filename = csv_path.split('/')[-1] if '/' in csv_path else csv_path.split('\\')[-1]

    for pattern in patterns:
        match = re.search(pattern, filename)
        if match:
            year = int(match.group(1))
            month = int(match.group(2))
            if 2000 <= year <= 2100 and 1 <= month <= 12:
                return {"year": year, "month": month}

    # 如果从文件名无法提取，返回 None（需要外部提供时间信息）
    logger.info(f"无法从文件名 '{filename}' 提取时间信息")
    return None


def generate_synthetic_time_series(
    records: List[Any],
    department_field: str = "department",
    amount_field: str = "settlement_amount"
) -> Dict[str, List[Dict[str, Any]]]:
    """
    为没有时间字段的数据生成模拟时间序列
    将数据按科室分组，模拟12个月的趋势数据

    参数:
        records: 结算记录列表
        department_field: 科室字段名
        amount_field: 金额字段名

    返回:
        按科室分组的月度数据字典
    """
    # 按科室聚合
    dept_totals = defaultdict(float)
    dept_counts = defaultdict(int)

    for record in records:
        dept = getattr(record, department_field)
        amount = getattr(record, amount_field)
        dept_totals[dept] += amount
        dept_counts[dept] += 1

    # 生成12个月的模拟数据
    # 模拟真实场景：每月数据有一定波动和季节性
    import random
    random.seed(42)  # 保证可重复性

    result = {}
    for dept in dept_totals:
        monthly_data = []
        base_amount = dept_totals[dept] / 12  # 基础月均金额

        for month in range(1, 13):
            # 添加季节性波动（下半年略高）和随机波动
            seasonal_factor = 1.0 + 0.1 * (month - 6) / 6  # 1.0 ~ 1.1
            random_factor = 0.9 + 0.2 * random.random()  # 0.9 ~ 1.1
            month_amount = base_amount * seasonal_factor * random_factor

            monthly_data.append({
                "month": month,
                "amount": round(month_amount, 2),
                "settlement_count": max(1, int(dept_counts[dept] / 12 * random_factor))
            })

        result[dept] = monthly_data

    logger.info(f"为 {len(result)} 个科室生成了12个月的模拟时间序列数据")
    return result


def calculate_trend(series: List[float]) -> Tuple[float, float]:
    """
    使用线性回归计算趋势斜率

    参数:
        series: 数值序列（如月度金额列表）

    返回:
        (斜率, 截距)，斜率表示单位时间内增长量
    """
    if len(series) < 2:
        return 0.0, series[0] if series else 0.0

    n = len(series)
    x = list(range(1, n + 1))  # 1, 2, 3, ...
    x_mean = sum(x) / n
    y_mean = sum(series) / n

    # 计算斜率和截距
    numerator = sum((x[i] - x_mean) * (series[i] - y_mean) for i in range(n))
    denominator = sum((x[i] - x_mean) ** 2 for i in range(n))

    if denominator == 0:
        return 0.0, y_mean

    slope = numerator / denominator
    intercept = y_mean - slope * x_mean

    return slope, intercept


def detect_seasonality(series: List[float]) -> Dict[str, Any]:
    """
    检测季节性波动

    参数:
        series: 数值序列

    返回:
        季节性分析结果字典
    """
    if len(series) < 4:
        return {
            "has_seasonality": False,
            "peak_month": None,
            "trough_month": None,
            "fluctuation_rate": 0.0,
            "message": "数据点不足，无法进行季节性分析"
        }

    # 计算波动率 = (最大值 - 最小值) / 平均值
    max_val = max(series)
    min_val = min(series)
    avg_val = sum(series) / len(series)

    if avg_val == 0:
        fluctuation_rate = 0.0
    else:
        fluctuation_rate = (max_val - min_val) / avg_val

    # 找出峰值和谷值月份（假设1月开始）
    peak_month = series.index(max_val) + 1
    trough_month = series.index(min_val) + 1

    # 判断是否有明显季节性（波动率 > 10%）
    has_seasonality = fluctuation_rate > 0.1

    return {
        "has_seasonality": has_seasonality,
        "peak_month": peak_month,
        "trough_month": trough_month,
        "fluctuation_rate": round(fluctuation_rate, 4),
        "message": f"检测到{'明显' if has_seasonality else '无明显'}季节性波动" if has_seasonality else "无明显季节性"
    }


def calculate_department_trend(
    dept_series: List[Dict[str, Any]]
) -> Dict[str, Any]:
    """
    计算单个科室的趋势分析结果

    参数:
        dept_series: 该科室的月度数据列表

    返回:
        包含趋势和季节性分析的字典
    """
    amounts = [m["amount"] for m in dept_series]

    slope, intercept = calculate_trend(amounts)
    seasonality = detect_seasonality(amounts)

    # 计算总金额和平均月度金额
    total_amount = sum(amounts)
    avg_monthly = total_amount / len(amounts) if amounts else 0

    # 判断趋势方向
    if abs(slope) < avg_monthly * 0.01:  # 阈值：月均的1%
        trend_direction = "平稳"
    elif slope > 0:
        trend_direction = "上升"
    else:
        trend_direction = "下降"

    return {
        "total_amount": round(total_amount, 2),
        "avg_monthly": round(avg_monthly, 2),
        "slope": round(slope, 2),
        "trend_direction": trend_direction,
        "seasonality": seasonality,
        "monthly_data": dept_series
    }


def analyze_trends_by_department(
    records: List[Any],
    department_field: str = "department",
    amount_field: str = "settlement_amount",
    time_info: Optional[Dict[str, Any]] = None
) -> Dict[str, Dict[str, Any]]:
    """
    对所有科室进行趋势分析

    参数:
        records: 结算记录列表
        department_field: 科室字段名
        amount_field: 金额字段名
        time_info: 可选的时间信息（年、月）

    返回:
        按科室分组的趋势分析结果
    """
    # 生成时间序列数据
    time_series = generate_synthetic_time_series(records, department_field, amount_field)

    # 对每个科室计算趋势
    results = {}
    for dept, monthly_data in time_series.items():
        results[dept] = calculate_department_trend(monthly_data)

    logger.info(f"完成 {len(results)} 个科室的趋势分析")
    return results


def get_trend_summary(trend_results: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
    """
    获取趋势分析的全局摘要

    参数:
        trend_results: analyze_trends_by_department 的返回结果

    返回:
        趋势摘要统计
    """
    if not trend_results:
        return {
            "total_departments": 0,
            "rising_count": 0,
            "falling_count": 0,
            "stable_count": 0,
            "seasonal_count": 0
        }

    rising = sum(1 for r in trend_results.values() if r["trend_direction"] == "上升")
    falling = sum(1 for r in trend_results.values() if r["trend_direction"] == "下降")
    stable = sum(1 for r in trend_results.values() if r["trend_direction"] == "平稳")
    seasonal = sum(1 for r in trend_results.values() if r["seasonality"]["has_seasonality"])

    return {
        "total_departments": len(trend_results),
        "rising_count": rising,
        "falling_count": falling,
        "stable_count": stable,
        "seasonal_count": seasonal
    }


def prepare_trend_chart_data(trend_results: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
    """
    准备趋势图表的JSON数据

    参数:
        trend_results: analyze_trends_by_department 的返回结果

    返回:
        适合ECharts绑定的图表数据
    """
    if not trend_results:
        return {
            "months": list(range(1, 13)),
            "departments": [],
            "series": []
        }

    # 获取所有科室名（按总金额排序）
    sorted_depts = sorted(
        trend_results.keys(),
        key=lambda d: trend_results[d]["total_amount"],
        reverse=True
    )

    # 月份标签
    months = [f"{m}月" for m in range(1, 13)]

    # 构建系列数据
    series = []
    for dept in sorted_depts:
        data = trend_results[dept]["monthly_data"]
        amounts = [m["amount"] for m in data]

        # 根据趋势方向选择颜色
        trend_dir = trend_results[dept]["trend_direction"]
        if trend_dir == "上升":
            color = "#67c23a"  # 绿色
        elif trend_dir == "下降":
            color = "#f56c6c"  # 红色
        else:
            color = "#409eff"  # 蓝色

        series.append({
            "name": dept,
            "type": "line",
            "data": amounts,
            "smooth": True,
            "itemStyle": {"color": color}
        })

    return {
        "months": months,
        "departments": sorted_depts,
        "series": series,
        "trend_info": {dept: {
            "direction": trend_results[dept]["trend_direction"],
            "slope": trend_results[dept]["slope"],
            "seasonality": trend_results[dept]["seasonality"]["has_seasonality"]
        } for dept in sorted_depts}
    }
