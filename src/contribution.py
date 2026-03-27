"""
科室收益贡献指数计算模块
计算每个科室的收益贡献指数、效率指数和低效/高效标记
"""

from typing import List, Dict, Optional
from .models import DepartmentSummary, RevenueContribution, DepartmentResource
from .config import CALCULATION_PARAMS


def calculate_contribution_index(
    summaries: List[DepartmentSummary],
    resources: Dict[str, DepartmentResource],
    total_settlement: float
) -> List[RevenueContribution]:
    """
    计算每个科室的收益贡献指数

    参数:
        summaries: 科室汇总列表
        resources: 科室资源配置字典 {科室名: DepartmentResource}
        total_settlement: 全院总结算金额

    返回:
        收益贡献列表
    """
    if total_settlement <= 0:
        raise ValueError("全院总结算金额必须大于0")

    contributions = []

    # 计算总床位数和总人员数
    total_beds = sum(r.beds for r in resources.values())
    total_staff = sum(r.staff for r in resources.values())

    # 提取阈值
    low_threshold = CALCULATION_PARAMS["low_efficiency_threshold"]
    high_threshold = CALCULATION_PARAMS["high_efficiency_threshold"]

    for summary in summaries:
        # 获取科室资源配置
        resource = resources.get(summary.department)

        # 基础收益贡献指数 = 科室结算金额 / 全院结算金额 × 100
        base_contribution_index = (summary.total_settlement / total_settlement) * 100 if total_settlement > 0 else 0

        # 计算效率指数
        if resource and resource.beds > 0 and resource.staff > 0 and total_beds > 0 and total_staff > 0:
            # 效率指数 = 基础贡献指数 / (科室床位占比 × 科室人员占比)
            # 科室床位占比 = 科室床位数 / 全院床位数
            # 科室人员占比 = 科室人员数 / 全院人员数
            bed_ratio = resource.beds / total_beds
            staff_ratio = resource.staff / total_staff

            # 避免除以零
            if bed_ratio * staff_ratio > 0:
                efficiency_index = base_contribution_index / (bed_ratio * staff_ratio)
            else:
                efficiency_index = base_contribution_index  # 无资源配置信息时使用基础指数
        else:
            # 无资源配置时，效率指数等同于基础贡献指数
            efficiency_index = base_contribution_index

        # 低效/高效标记
        is_low_efficiency = efficiency_index < low_threshold
        is_high_efficiency = efficiency_index > high_threshold

        # 计算收益率 = 科室医保支付 / 科室结算金额
        margin_rate = summary.margin_rate

        # 百元资产收益（预留字段，基于人员配置）
        revenue_per_hundred_yuan = 0.0
        if resource and resource.staff > 0:
            revenue_per_hundred_yuan = (summary.total_settlement / resource.staff) / 100

        contribution = RevenueContribution(
            department=summary.department,
            contribution_index=base_contribution_index,
            is_low_efficiency=is_low_efficiency,
            is_high_efficiency=is_high_efficiency,
            margin_rate=margin_rate,
            revenue_per_hundred_yuan=revenue_per_hundred_yuan,
            beds=resource.beds if resource else 0,
            staff=resource.staff if resource else 0
        )
        contributions.append(contribution)

    return contributions


def calculate_efficiency_index(
    contribution_index: float,
    dept_beds: int,
    dept_staff: int,
    total_beds: int,
    total_staff: int
) -> float:
    """
    计算单个科室的效率指数

    效率指数 = 基础贡献指数 / (床位占比 × 人员占比)

    参数:
        contribution_index: 基础收益贡献指数
        dept_beds: 科室床位数
        dept_staff: 科室人员数
        total_beds: 全院总床位数
        total_staff: 全院总人员数

    返回:
        效率指数
    """
    if dept_beds <= 0 or dept_staff <= 0 or total_beds <= 0 or total_staff <= 0:
        return contribution_index

    bed_ratio = dept_beds / total_beds
    staff_ratio = dept_staff / total_staff

    if bed_ratio * staff_ratio <= 0:
        return contribution_index

    return contribution_index / (bed_ratio * staff_ratio)


def get_contribution_summary(contributions: List[RevenueContribution]) -> Dict[str, float]:
    """
    获取收益贡献的整体摘要统计

    参数:
        contributions: 收益贡献列表

    返回:
        摘要统计字典
    """
    if not contributions:
        return {
            "total_departments": 0,
            "avg_contribution_index": 0.0,
            "avg_efficiency_index": 0.0,
            "low_efficiency_count": 0,
            "high_efficiency_count": 0,
            "total_contribution_index": 0.0
        }

    total_contribution = sum(c.contribution_index for c in contributions)
    low_count = sum(1 for c in contributions if c.is_low_efficiency)
    high_count = sum(1 for c in contributions if c.is_high_efficiency)

    return {
        "total_departments": len(contributions),
        "avg_contribution_index": total_contribution / len(contributions),
        "avg_efficiency_index": sum(
            c.contribution_index / (c.beds * c.staff) if c.beds > 0 and c.staff > 0 else c.contribution_index
            for c in contributions
        ) / len(contributions),
        "low_efficiency_count": low_count,
        "high_efficiency_count": high_count,
        "total_contribution_index": total_contribution
    }
