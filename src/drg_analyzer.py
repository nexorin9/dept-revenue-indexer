"""
科室收益贡献指数计算机 - DRG病组分析模块
按DRG病组维度分析各科室的收益结构
"""

import logging
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field

from .models import SettlementRecord

logger = logging.getLogger(__name__)


@dataclass
class DRGSummary:
    """
    DRG病组汇总统计数据
    """
    drg_group: str              # DRG组名称
    total_settlement: float     # 总结算金额
    total_insurance: float     # 总医保支付
    total_patient: float       # 总自付
    settlement_count: int      # 结算人次
    avg_settlement: float      # 均次结算金额
    department_count: int       # 涉及科室数
    departments: List[str] = field(default_factory=list)  # 涉及科室列表


@dataclass
class DepartmentDRGContribution:
    """
    科室DRG贡献详情
    """
    department: str             # 科室名
    drg_group: str             # DRG组
    settlement_amount: float   # 该DRG结算金额
    insurance_payment: float   # 该DRG医保支付
    patient_payment: float     # 该DRG自付
    count: int                 # 结算人次
    contribution_to_dept: float  # 该DRG对科室的贡献占比（%）
    contribution_to_drg: float   # 该科室对该DRG的贡献占比（%）


@dataclass
class DRGAnalysisResult:
    """
    DRG分析结果
    """
    drg_summaries: List[DRGSummary]                    # 各DRG汇总
    dept_drg_contributions: Dict[str, List[DepartmentDRGContribution]]  # 科室->DRG贡献列表
    high_value_drgs: List[DRGSummary]                  # 高价值DRG列表
    total_settlement: float                            # 全院总结算
    total_drgs: int                                    # DRG病组总数


def aggregate_by_drg(records: List[SettlementRecord]) -> List[DRGSummary]:
    """
    按DRG病组聚合结算数据

    Args:
        records: 结算记录列表

    Returns:
        DRGSummary列表，按总结算金额降序排列
    """
    if not records:
        return []

    # 按DRG组聚合
    drg_data: Dict[str, Dict[str, Any]] = {}

    for record in records:
        drg = record.drg_group or "未分组"

        if drg not in drg_data:
            drg_data[drg] = {
                "total_settlement": 0.0,
                "total_insurance": 0.0,
                "total_patient": 0.0,
                "settlement_count": 0,
                "departments": set()
            }

        drg_data[drg]["total_settlement"] += record.settlement_amount
        drg_data[drg]["total_insurance"] += record.insurance_payment
        drg_data[drg]["total_patient"] += record.patient_payment
        drg_data[drg]["settlement_count"] += 1
        drg_data[drg]["departments"].add(record.department)

    # 转换为DRGSummary列表
    summaries = []
    for drg, data in drg_data.items():
        avg = data["total_settlement"] / data["settlement_count"] if data["settlement_count"] > 0 else 0.0
        summaries.append(DRGSummary(
            drg_group=drg,
            total_settlement=round(data["total_settlement"], 2),
            total_insurance=round(data["total_insurance"], 2),
            total_patient=round(data["total_patient"], 2),
            settlement_count=data["settlement_count"],
            avg_settlement=round(avg, 2),
            department_count=len(data["departments"]),
            departments=sorted(list(data["departments"]))
        ))

    # 按总结算金额降序排列
    summaries.sort(key=lambda x: x.total_settlement, reverse=True)

    logger.info(f"按DRG聚合完成，共 {len(summaries)} 个病组")
    return summaries


def calculate_drg_contribution(
    records: List[SettlementRecord],
    drg_summaries: List[DRGSummary]
) -> Dict[str, List[DepartmentDRGContribution]]:
    """
    计算每个DRG病组对各科室的贡献度

    Args:
        records: 结算记录列表
        drg_summaries: DRG汇总列表

    Returns:
        {科室名: [DepartmentDRGContribution列表]} 的字典
    """
    if not records or not drg_summaries:
        return {}

    # 构建科室维度的DRG数据
    dept_drg_data: Dict[str, Dict[str, Dict[str, Any]]] = {}

    for record in records:
        dept = record.department
        drg = record.drg_group or "未分组"

        if dept not in dept_drg_data:
            dept_drg_data[dept] = {}

        if drg not in dept_drg_data[dept]:
            dept_drg_data[dept][drg] = {
                "settlement_amount": 0.0,
                "insurance_payment": 0.0,
                "patient_payment": 0.0,
                "count": 0
            }

        dept_drg_data[dept][drg]["settlement_amount"] += record.settlement_amount
        dept_drg_data[dept][drg]["insurance_payment"] += record.insurance_payment
        dept_drg_data[dept][drg]["patient_payment"] += record.patient_payment
        dept_drg_data[dept][drg]["count"] += 1

    # 计算各科室DRG贡献
    dept_contributions: Dict[str, List[DepartmentDRGContribution]] = {}

    # 构建DRG总金额映射
    drg_total_map = {s.drg_group: s.total_settlement for s in drg_summaries}

    # 构建科室总金额映射
    dept_total_map: Dict[str, float] = {}
    for dept, drg_data in dept_drg_data.items():
        dept_total_map[dept] = sum(d["settlement_amount"] for d in drg_data.values())

    for dept, drg_data in dept_drg_data.items():
        contributions = []
        dept_total = dept_total_map.get(dept, 0.0)

        for drg, data in drg_data.items():
            drg_total = drg_total_map.get(drg, 0.0)

            # 该DRG对科室的贡献占比
            contribution_to_dept = (data["settlement_amount"] / dept_total * 100) if dept_total > 0 else 0.0

            # 该科室对该DRG的贡献占比
            contribution_to_drg = (data["settlement_amount"] / drg_total * 100) if drg_total > 0 else 0.0

            contributions.append(DepartmentDRGContribution(
                department=dept,
                drg_group=drg,
                settlement_amount=round(data["settlement_amount"], 2),
                insurance_payment=round(data["insurance_payment"], 2),
                patient_payment=round(data["patient_payment"], 2),
                count=data["count"],
                contribution_to_dept=round(contribution_to_dept, 2),
                contribution_to_drg=round(contribution_to_drg, 2)
            ))

        # 按结算金额降序排列
        contributions.sort(key=lambda x: x.settlement_amount, reverse=True)
        dept_contributions[dept] = contributions

    logger.info(f"计算科室DRG贡献完成，共 {len(dept_contributions)} 个科室")
    return dept_contributions


def identify_high_value_drg(
    drg_summaries: List[DRGSummary],
    top_n: int = 10
) -> List[DRGSummary]:
    """
    识别高价值DRG病组

    高价值DRG定义：
    1. 总结算金额排名前 top_n
    2. 均次结算金额高于全院均次

    Args:
        drg_summaries: DRG汇总列表
        top_n: 返回前N个高价值病组

    Returns:
        高价值DRG列表
    """
    if not drg_summaries:
        return []

    # 计算全院均次结算金额
    total_settlement = sum(s.total_settlement for s in drg_summaries)
    total_count = sum(s.settlement_count for s in drg_summaries)
    avg_settlement = total_settlement / total_count if total_count > 0 else 0.0

    logger.info(f"全院DRG均次结算金额: {avg_settlement:.2f}")

    # 按总结算金额排序，取前top_n
    sorted_drgs = sorted(drg_summaries, key=lambda x: x.total_settlement, reverse=True)

    # 筛选高价值病组（均次高于全院均次）
    high_value = [s for s in sorted_drgs[:top_n] if s.avg_settlement >= avg_settlement]

    # 如果少于5个，放宽条件（只取结算金额前N）
    if len(high_value) < 5:
        high_value = sorted_drgs[:top_n]

    logger.info(f"识别到 {len(high_value)} 个高价值DRG病组")
    return high_value


def analyze_drg(records: List[SettlementRecord]) -> DRGAnalysisResult:
    """
    执行完整的DRG分析

    Args:
        records: 结算记录列表

    Returns:
        DRGAnalysisResult分析结果
    """
    if not records:
        return DRGAnalysisResult(
            drg_summaries=[],
            dept_drg_contributions={},
            high_value_drgs=[],
            total_settlement=0.0,
            total_drgs=0
        )

    # 1. 按DRG聚合
    drg_summaries = aggregate_by_drg(records)

    # 2. 计算科室DRG贡献
    dept_drg_contributions = calculate_drg_contribution(records, drg_summaries)

    # 3. 识别高价值DRG
    high_value_drgs = identify_high_value_drg(drg_summaries)

    # 4. 计算总金额
    total_settlement = sum(s.total_settlement for s in drg_summaries)

    return DRGAnalysisResult(
        drg_summaries=drg_summaries,
        dept_drg_contributions=dept_drg_contributions,
        high_value_drgs=high_value_drgs,
        total_settlement=total_settlement,
        total_drgs=len(drg_summaries)
    )


def prepare_drg_chart_data(drg_summaries: List[DRGSummary], top_n: int = 15) -> Dict[str, Any]:
    """
    准备DRG图表数据

    Args:
        drg_summaries: DRG汇总列表
        top_n: 显示前N个病组

    Returns:
        图表数据字典
    """
    if not drg_summaries:
        return {
            "drg_names": [],
            "settlement_values": [],
            "insurance_values": [],
            "count_values": [],
            "avg_values": [],
            "dept_count_values": []
        }

    # 取前N个
    top_drgs = drg_summaries[:top_n]

    return {
        "drg_names": [s.drg_group for s in top_drgs],
        "settlement_values": [round(s.total_settlement, 2) for s in top_drgs],
        "insurance_values": [round(s.total_insurance, 2) for s in top_drgs],
        "count_values": [s.settlement_count for s in top_drgs],
        "avg_values": [round(s.avg_settlement, 2) for s in top_drgs],
        "dept_count_values": [s.department_count for s in top_drgs]
    }


def get_drg_summary_stats(drg_summaries: List[DRGSummary]) -> Dict[str, Any]:
    """
    获取DRG汇总统计

    Args:
        drg_summaries: DRG汇总列表

    Returns:
        统计信息字典
    """
    if not drg_summaries:
        return {
            "total_drgs": 0,
            "total_settlement": 0.0,
            "total_insurance": 0.0,
            "total_patient": 0.0,
            "total_count": 0,
            "avg_settlement": 0.0,
            "avg_count_per_drg": 0.0,
            "avg_depts_per_drg": 0.0
        }

    total_settlement = sum(s.total_settlement for s in drg_summaries)
    total_insurance = sum(s.total_insurance for s in drg_summaries)
    total_patient = sum(s.total_patient for s in drg_summaries)
    total_count = sum(s.settlement_count for s in drg_summaries)

    return {
        "total_drgs": len(drg_summaries),
        "total_settlement": round(total_settlement, 2),
        "total_insurance": round(total_insurance, 2),
        "total_patient": round(total_patient, 2),
        "total_count": total_count,
        "avg_settlement": round(total_settlement / len(drg_summaries), 2) if drg_summaries else 0.0,
        "avg_count_per_drg": round(total_count / len(drg_summaries), 1) if drg_summaries else 0.0,
        "avg_depts_per_drg": round(sum(s.department_count for s in drg_summaries) / len(drg_summaries), 1) if drg_summaries else 0.0
    }