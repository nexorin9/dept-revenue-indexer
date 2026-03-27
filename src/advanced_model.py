"""
科室收益贡献指数计算机 - 高级效率指数模型
考虑更多因素：床位使用率、门诊住院比、DRG多样性等
"""

from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from .models import DepartmentSummary, RevenueContribution, DepartmentResource
from .config import CALCULATION_PARAMS


@dataclass
class AdvancedContribution:
    """高级收益贡献（包含更详细的指标）"""
    department: str                          # 科室名
    simple_contribution_index: float        # 简单模型贡献指数
    simple_efficiency_index: float          # 简单模型效率指数
    advanced_efficiency_index: float         # 高级模型效率指数
    outpatient_ratio: float                 # 门诊比例
    drg_diversity_index: float              # DRG多样性指数
    bed_utilization_factor: float           # 床位利用率因子
    outpatient_factor: float                 # 门诊因子
    drg_factor: float                       # DRG多样性因子
    is_low_efficiency: bool                 # 低效标记
    is_high_efficiency: bool                # 高效标记
    efficiency_change: float                 # 与简单模型相比的变化（%）
    beds: int = 0                           # 床位数
    staff: int = 0                          # 人员数
    margin_rate: float = 0.0                # 收益率


def weighted_efficiency_index(
    contribution: float,
    beds: int,
    staff: int,
    outpatient_ratio: float,
    drg_count: int,
    total_beds: int = 0,
    total_staff: int = 0
) -> float:
    """
    计算加权效率指数

    综合考虑床位数、人员数、门诊住院比、DRG多样性等因素
    与简单模型保持相同尺度以便比较

    参数:
        contribution: 基础收益贡献指数
        beds: 科室床位数
        staff: 科室人员数
        outpatient_ratio: 门诊比例（0-1）
        drg_count: DRG病组数量
        total_beds: 全院总床位数（用于标准化）
        total_staff: 全院总人员数（用于标准化）

    返回:
        加权效率指数（与简单模型相同尺度）
    """
    params = CALCULATION_PARAMS

    # 1. 基础效率指数（与简单模型相同的标准化方法）
    # 效率指数 = 贡献指数 / (床位占比 × 人员占比)
    if total_beds > 0 and total_staff > 0 and beds > 0 and staff > 0:
        bed_ratio = beds / total_beds
        staff_ratio = staff / total_staff
        if bed_ratio * staff_ratio > 0:
            base_efficiency = contribution / (bed_ratio * staff_ratio)
        else:
            base_efficiency = contribution
    else:
        base_efficiency = contribution

    # 2. 门诊比例调整因子
    # 门诊比例越高，通常均次费用越低，效率应适当降低
    # 公式：factor = 1 - outpatient_ratio * outpatient_weight
    outpatient_factor = 1.0 - (outpatient_ratio * params["outpatient_weight"])

    # 3. DRG多样性调整因子
    # DRG病组越多，服务范围越广，通常效率越高
    # 使用对数函数平滑处理，避免极端值影响
    # 公式：factor = 1 + (log(drg_count + 1) / log(max_drg + 1)) * drg_diversity_weight
    max_drg_count = 50  # 假设最大DRG数为50
    if drg_count > 0:
        drg_log = np_log(drg_count + 1)
        max_log = np_log(max_drg_count + 1)
        drg_factor = 1.0 + (drg_log / max_log) * params["drg_diversity_weight"]
    else:
        drg_factor = 1.0 - params["drg_diversity_weight"]  # 无DRG数据时降低因子

    # 4. 床位效率因子
    # 基于人员和床位比例，评估资源配置合理性
    if staff > 0:
        bed_per_staff = beds / staff
        # 基准：每员工配备0.5张床
        reference_bed_per_staff = 0.5
        # 偏离基准越多，因子越低
        bed_ratio_factor = 1.0 - abs(bed_per_staff - reference_bed_per_staff) * 0.1
        bed_ratio_factor = max(0.7, min(bed_ratio_factor, 1.3))  # 限制范围
    else:
        bed_ratio_factor = 1.0

    # 综合加权效率指数（与简单模型相同尺度）
    weighted_efficiency = (
        base_efficiency
        * outpatient_factor
        * drg_factor
        * bed_ratio_factor
    )

    return weighted_efficiency


def np_log(x: float) -> float:
    """计算自然对数"""
    import math
    return math.log(x) if x > 0 else 0.0


def calculate_advanced_contribution(
    summaries: List[DepartmentSummary],
    contributions: List[RevenueContribution],
    resources: Dict[str, DepartmentResource]
) -> List[AdvancedContribution]:
    """
    计算高级收益贡献指数

    在简单模型基础上，增加以下调整因子：
    - 门诊住院比例因子
    - DRG多样性因子
    - 床位人员配比因子

    参数:
        summaries: 科室汇总列表
        contributions: 简单模型收益贡献列表
        resources: 科室资源配置字典

    返回:
        高级收益贡献列表
    """
    if not summaries or not contributions:
        return []

    # 构建贡献映射
    contribution_map = {c.department: c for c in contributions}

    # 计算总床位数和总人员数（用于计算效率指数）
    total_beds = sum(r.beds for r in resources.values()) if resources else 0
    total_staff = sum(r.staff for r in resources.values()) if resources else 0

    # 提取阈值
    low_threshold = CALCULATION_PARAMS["low_efficiency_threshold"]
    high_threshold = CALCULATION_PARAMS["high_efficiency_threshold"]

    advanced_contributions = []

    for summary in summaries:
        simple_contribution = contribution_map.get(summary.department)

        if not simple_contribution:
            continue

        # 获取科室资源配置
        resource = resources.get(summary.department)
        beds = resource.beds if resource else 0
        staff = resource.staff if resource else 0

        # 计算简单模型的效率指数
        if beds > 0 and staff > 0 and total_beds > 0 and total_staff > 0:
            bed_ratio = beds / total_beds
            staff_ratio = staff / total_staff
            if bed_ratio * staff_ratio > 0:
                simple_efficiency_index = simple_contribution.contribution_index / (bed_ratio * staff_ratio)
            else:
                simple_efficiency_index = simple_contribution.contribution_index
        else:
            simple_efficiency_index = simple_contribution.contribution_index

        # 门诊比例
        outpatient_ratio = summary.outpatient_ratio if hasattr(summary, 'outpatient_ratio') else 0.0

        # DRG多样性指数（病组数量，标准化到0-1）
        drg_count = summary.drg_group_count if hasattr(summary, 'drg_group_count') else 0
        max_drg_count = 50
        drg_diversity_index = min(drg_count / max_drg_count, 1.0)

        # 计算高级效率指数
        advanced_efficiency = weighted_efficiency_index(
            contribution=simple_contribution.contribution_index,
            beds=beds,
            staff=staff,
            outpatient_ratio=outpatient_ratio,
            drg_count=drg_count,
            total_beds=total_beds,
            total_staff=total_staff
        )

        # 效率指数变化（%）
        if simple_efficiency_index > 0:
            efficiency_change = ((advanced_efficiency - simple_efficiency_index) / simple_efficiency_index) * 100
        else:
            efficiency_change = 0.0

        # 低效/高效标记（基于高级效率指数）
        is_low_efficiency = advanced_efficiency < low_threshold
        is_high_efficiency = advanced_efficiency > high_threshold

        # 计算各因子
        params = CALCULATION_PARAMS
        outpatient_factor = 1.0 - (outpatient_ratio * params["outpatient_weight"])

        max_drg_count = 50
        if drg_count > 0:
            drg_log = np_log(drg_count + 1)
            max_log = np_log(max_drg_count + 1)
            drg_factor = 1.0 + (drg_log / max_log) * params["drg_diversity_weight"]
        else:
            drg_factor = 1.0 - params["drg_diversity_weight"]

        if staff > 0:
            bed_per_staff = beds / staff
            reference_bed_per_staff = 0.5
            bed_utilization_factor = 1.0 - abs(bed_per_staff - reference_bed_per_staff) * 0.1
            bed_utilization_factor = max(0.7, min(bed_utilization_factor, 1.3))
        else:
            bed_utilization_factor = 1.0

        advanced_contrib = AdvancedContribution(
            department=summary.department,
            simple_contribution_index=simple_contribution.contribution_index,
            simple_efficiency_index=simple_efficiency_index,
            advanced_efficiency_index=advanced_efficiency,
            outpatient_ratio=outpatient_ratio,
            drg_diversity_index=drg_diversity_index,
            bed_utilization_factor=bed_utilization_factor,
            outpatient_factor=outpatient_factor,
            drg_factor=drg_factor,
            is_low_efficiency=is_low_efficiency,
            is_high_efficiency=is_high_efficiency,
            efficiency_change=efficiency_change,
            beds=beds,
            staff=staff,
            margin_rate=simple_contribution.margin_rate
        )

        advanced_contributions.append(advanced_contrib)

    return advanced_contributions


def compare_models(
    simple_contributions: List[RevenueContribution],
    advanced_contributions: List[AdvancedContribution]
) -> Dict[str, Any]:
    """
    对比简单模型和高级模型的结果

    分析高级模型相比简单模型在效率评估上的差异

    参数:
        simple_contributions: 简单模型收益贡献列表
        advanced_contributions: 高级模型收益贡献列表

    返回:
        模型对比结果字典
    """
    if not simple_contributions or not advanced_contributions:
        return {
            "simple_avg_efficiency": 0.0,
            "advanced_avg_efficiency": 0.0,
            "avg_efficiency_change": 0.0,
            "avg_efficiency_change_pct": 0.0,
            "low_efficiency_improved": 0,
            "low_efficiency_worsened": 0,
            "high_efficiency_improved": 0,
            "high_efficiency_worsened": 0,
            "significant_change_count": 0,
            "significant_change_depts": []
        }

    # 构建高级贡献映射
    advanced_map = {a.department: a for a in advanced_contributions}

    simple_efficiencies = []
    advanced_efficiencies = []
    low_efficiency_improved = 0
    low_efficiency_worsened = 0
    high_efficiency_improved = 0
    high_efficiency_worsened = 0
    significant_change_depts = []

    low_threshold = CALCULATION_PARAMS["low_efficiency_threshold"]
    high_threshold = CALCULATION_PARAMS["high_efficiency_threshold"]

    for simple_c in simple_contributions:
        advanced_c = advanced_map.get(simple_c.department)
        if not advanced_c:
            continue

        # 使用AdvancedContribution中存储的简单模型效率指数（与contribution.py一致）
        simple_eff = advanced_c.simple_efficiency_index

        simple_efficiencies.append(simple_eff)
        advanced_efficiencies.append(advanced_c.advanced_efficiency_index)

        # 检查效率等级变化
        if simple_c.is_low_efficiency:
            # 简单模型判定为低效
            if advanced_c.advanced_efficiency_index >= low_threshold:
                low_efficiency_improved += 1  # 升级为正常或高效
            elif advanced_c.advanced_efficiency_index < simple_eff:
                low_efficiency_worsened += 1
        elif simple_c.is_high_efficiency:
            # 简单模型判定为高效
            if advanced_c.advanced_efficiency_index <= high_threshold:
                high_efficiency_worsened += 1  # 降级为正常或低效
            elif advanced_c.advanced_efficiency_index > simple_eff:
                high_efficiency_improved += 1

        # 显著变化（变化超过20%）
        if abs(advanced_c.efficiency_change) > 20:
            significant_change_depts.append({
                "department": simple_c.department,
                "change_pct": advanced_c.efficiency_change,
                "simple_efficiency": simple_eff,
                "advanced_efficiency": advanced_c.advanced_efficiency_index
            })

    # 计算平均值
    simple_avg = sum(simple_efficiencies) / len(simple_efficiencies) if simple_efficiencies else 0.0
    advanced_avg = sum(advanced_efficiencies) / len(advanced_efficiencies) if advanced_efficiencies else 0.0

    avg_change = advanced_avg - simple_avg
    avg_change_pct = (avg_change / simple_avg * 100) if simple_avg > 0 else 0.0

    return {
        "simple_avg_efficiency": round(simple_avg, 2),
        "advanced_avg_efficiency": round(advanced_avg, 2),
        "avg_efficiency_change": round(avg_change, 2),
        "avg_efficiency_change_pct": round(avg_change_pct, 2),
        "low_efficiency_improved": low_efficiency_improved,
        "low_efficiency_worsened": low_efficiency_worsened,
        "high_efficiency_improved": high_efficiency_improved,
        "high_efficiency_worsened": high_efficiency_worsened,
        "significant_change_count": len(significant_change_depts),
        "significant_change_depts": significant_change_depts
    }


def prepare_advanced_chart_data(
    advanced_contributions: List[AdvancedContribution]
) -> Dict[str, Any]:
    """
    准备高级模型的图表数据

    参数:
        advanced_contributions: 高级收益贡献列表

    返回:
        图表数据字典
    """
    if not advanced_contributions:
        return {}

    # 按科室名排序
    sorted_contributions = sorted(advanced_contributions, key=lambda x: x.department)

    departments = [a.department for a in sorted_contributions]
    simple_efficiencies = [round(a.simple_efficiency_index, 2) for a in sorted_contributions]
    advanced_efficiencies = [round(a.advanced_efficiency_index, 2) for a in sorted_contributions]
    efficiency_changes = [round(a.efficiency_change, 2) for a in sorted_contributions]

    # 按效率变化排序（用于条形图）
    sorted_by_change = sorted(advanced_contributions, key=lambda x: x.efficiency_change)
    change_depts = [a.department for a in sorted_by_change]
    change_values = [round(a.efficiency_change, 2) for a in sorted_by_change]

    # 低效/高效/正常计数
    efficiency_counts = {
        "高效": sum(1 for a in advanced_contributions if a.is_high_efficiency),
        "正常": sum(1 for a in advanced_contributions
                   if not a.is_high_efficiency and not a.is_low_efficiency),
        "低效": sum(1 for a in advanced_contributions if a.is_low_efficiency)
    }

    return {
        "departments": departments,
        "simple_efficiencies": simple_efficiencies,
        "advanced_efficiencies": advanced_efficiencies,
        "efficiency_changes": efficiency_changes,
        "change_depts": change_depts,
        "change_values": change_values,
        "efficiency_counts": efficiency_counts
    }