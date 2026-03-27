"""
科室收益贡献指数计算机 - 科室汇总模块
将结算明细按科室聚合，计算科室层面的汇总统计
"""

import logging
from typing import List, Dict, Set
from collections import defaultdict

from .models import SettlementRecord, DepartmentSummary, SettlementType
from .config import DEPARTMENT_STANDARDIZATION

logger = logging.getLogger(__name__)


def _standardize_department_name(dept_name: str) -> str:
    """
    标准化科室名称（内部用）

    Args:
        dept_name: 原始科室名称

    Returns:
        标准化后的科室名称
    """
    if not dept_name:
        return ""

    dept_name = dept_name.strip()

    # 先检查已知别名
    if dept_name in DEPARTMENT_STANDARDIZATION:
        return DEPARTMENT_STANDARDIZATION[dept_name]

    return dept_name


def aggregate_by_department(records: List[SettlementRecord]) -> List[DepartmentSummary]:
    """
    按科室名聚合结算数据

    Args:
        records: 结算记录列表

    Returns:
        科室汇总统计列表
    """
    if not records:
        logger.warning("没有结算记录可聚合")
        return []

    # 按科室名聚合的数据结构
    dept_data = defaultdict(lambda: {
        "total_settlement": 0.0,
        "total_insurance": 0.0,
        "total_patient": 0.0,
        "settlement_count": 0,
        "outpatient_count": 0,
        "inpatient_count": 0,
        "drg_groups": set(),
    })

    # 遍历所有记录进行聚合
    for record in records:
        # 标准化科室名
        dept = _standardize_department_name(record.department)
        if not dept:
            logger.warning(f"跳过空科室名记录: {record}")
            continue

        data = dept_data[dept]

        # 累加金额
        data["total_settlement"] += record.settlement_amount
        data["total_insurance"] += record.insurance_payment
        data["total_patient"] += record.patient_payment

        # 累加人次
        data["settlement_count"] += 1

        # 门诊/住院计数
        if record.settlement_type == SettlementType.OUTPATIENT:
            data["outpatient_count"] += 1
        else:
            data["inpatient_count"] += 1

        # 记录DRG病组
        if record.drg_group:
            data["drg_groups"].add(record.drg_group)

    # 转换为 DepartmentSummary 对象列表
    summaries = []
    for dept, data in dept_data.items():
        # 计算均次结算金额
        avg_settlement = 0.0
        if data["settlement_count"] > 0:
            avg_settlement = data["total_settlement"] / data["settlement_count"]

        # 计算门诊比例
        outpatient_ratio = 0.0
        if data["settlement_count"] > 0:
            outpatient_ratio = data["outpatient_count"] / data["settlement_count"]

        summary = DepartmentSummary(
            department=dept,
            total_settlement=round(data["total_settlement"], 2),
            total_insurance=round(data["total_insurance"], 2),
            total_patient=round(data["total_patient"], 2),
            settlement_count=data["settlement_count"],
            avg_settlement=round(avg_settlement, 2),
            outpatient_count=data["outpatient_count"],
            inpatient_count=data["inpatient_count"],
            drg_group_count=len(data["drg_groups"]),
            outpatient_ratio=round(outpatient_ratio, 4),
        )
        summaries.append(summary)

    # 按总结算金额降序排序
    summaries.sort(key=lambda x: x.total_settlement, reverse=True)

    logger.info(f"聚合完成，共 {len(summaries)} 个科室")
    return summaries


def get_department_detail(records: List[SettlementRecord], department: str) -> Dict:
    """
    获取指定科室的详细统计信息

    Args:
        records: 结算记录列表
        department: 科室名

    Returns:
        科室详细统计
    """
    # 标准化科室名
    dept = _standardize_department_name(department)

    # 筛选该科室的记录
    dept_records = [
        r for r in records
        if _standardize_department_name(r.department) == dept
    ]

    if not dept_records:
        return {"department": dept, "record_count": 0}

    # 基本统计
    total_amount = sum(r.settlement_amount for r in dept_records)
    total_insurance = sum(r.insurance_payment for r in dept_records)
    total_patient = sum(r.patient_payment for r in dept_records)

    # 按结算类型分组
    outpatient = [r for r in dept_records if r.settlement_type == SettlementType.OUTPATIENT]
    inpatient = [r for r in dept_records if r.settlement_type == SettlementType.INPATIENT]

    # 按DRG分组
    drg_groups = {}
    for r in dept_records:
        if r.drg_group not in drg_groups:
            drg_groups[r.drg_group] = {
                "count": 0,
                "total_amount": 0.0,
                "total_insurance": 0.0,
            }
        drg_groups[r.drg_group]["count"] += 1
        drg_groups[r.drg_group]["total_amount"] += r.settlement_amount
        drg_groups[r.drg_group]["total_insurance"] += r.insurance_payment

    return {
        "department": dept,
        "record_count": len(dept_records),
        "total_settlement": round(total_amount, 2),
        "total_insurance": round(total_insurance, 2),
        "total_patient": round(total_patient, 2),
        "avg_settlement": round(total_amount / len(dept_records), 2) if dept_records else 0,
        "outpatient_count": len(outpatient),
        "inpatient_count": len(inpatient),
        "drg_groups": len(drg_groups),
        "drg_detail": drg_groups,
    }


def get_summary_statistics(summaries: List[DepartmentSummary]) -> Dict:
    """
    获取汇总统计信息

    Args:
        summaries: 科室汇总列表

    Returns:
        全局统计信息
    """
    if not summaries:
        return {
            "total_departments": 0,
            "total_settlement": 0,
            "total_insurance": 0,
            "total_patient": 0,
            "total_settlement_count": 0,
            "avg_settlement_per_dept": 0,
        }

    total_settlement = sum(s.total_settlement for s in summaries)
    total_insurance = sum(s.total_insurance for s in summaries)
    total_patient = sum(s.total_patient for s in summaries)
    total_count = sum(s.settlement_count for s in summaries)

    return {
        "total_departments": len(summaries),
        "total_settlement": round(total_settlement, 2),
        "total_insurance": round(total_insurance, 2),
        "total_patient": round(total_patient, 2),
        "total_settlement_count": total_count,
        "avg_settlement_per_dept": round(total_settlement / len(summaries), 2) if summaries else 0,
        "avg_count_per_dept": round(total_count / len(summaries), 2) if summaries else 0,
        "insurance_rate": round(total_insurance / total_settlement, 4) if total_settlement > 0 else 0,
    }