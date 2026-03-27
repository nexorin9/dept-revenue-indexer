"""
科室收益贡献指数计算机 - 数据质量检查模块
在数据加载后进行质量检查，过滤异常数据
"""

import logging
from typing import List, Dict, Any, Set, Tuple
from collections import Counter

from .models import SettlementRecord
from .config import (
    CALCULATION_PARAMS,
    DEPARTMENT_STANDARDIZATION,
)

logger = logging.getLogger(__name__)


class DataQualityError(Exception):
    """数据质量异常"""
    pass


def check_missing_rate(records: List[SettlementRecord]) -> Dict[str, Any]:
    """
    检查各列缺失率

    Args:
        records: 结算记录列表

    Returns:
        包含各字段缺失率统计的字典
    """
    if not records:
        return {"total_records": 0, "field_stats": {}, "issues": []}

    total = len(records)
    field_stats = {}

    # 检查各字段的缺失/零值情况
    fields_to_check = [
        ("department", "科室名"),
        ("settlement_amount", "结算金额"),
        ("insurance_payment", "医保支付"),
        ("patient_payment", "患者自付"),
        ("diagnosis", "诊断"),
        ("drg_group", "DRG组"),
    ]

    issues = []
    max_missing_rate = CALCULATION_PARAMS.get("max_missing_rate", 0.3)

    for field_name, field_label in fields_to_check:
        zero_count = sum(1 for r in records if getattr(r, field_name) in (None, "", 0, 0.0))
        zero_rate = zero_count / total
        field_stats[field_label] = {
            "zero_count": zero_count,
            "zero_rate": zero_rate,
            "valid_count": total - zero_count,
        }

        if zero_rate > max_missing_rate:
            issues.append(f"{field_label}零值率过高: {zero_count}条 ({zero_rate*100:.1f}%)")

    # 特殊检查：结算金额和医保支付同时为零
    both_zero = sum(1 for r in records if r.settlement_amount == 0 and r.insurance_payment == 0)
    if both_zero > 0:
        issues.append(f"警告: {both_zero}条记录结算金额和医保支付同时为0 ({(both_zero/total)*100:.1f}%)")

    return {
        "total_records": total,
        "field_stats": field_stats,
        "issues": issues,
        "has_critical_issues": any(
            stat.get("zero_rate", 0) > max_missing_rate for stat in field_stats.values()
        ),
    }


def check_negative_amounts(records: List[SettlementRecord]) -> Dict[str, Any]:
    """
    标记负数金额记录

    Args:
        records: 结算记录列表

    Returns:
        包含负数记录统计的字典
    """
    if not records:
        return {"total_records": 0, "negative_records": [], "issues": []}

    total = len(records)
    negative_records = []
    negative_fields = ["settlement_amount", "insurance_payment", "patient_payment"]

    for idx, record in enumerate(records):
        for field in negative_fields:
            value = getattr(record, field)
            if value < 0:
                negative_records.append({
                    "index": idx,
                    "department": record.department,
                    "field": field,
                    "value": value,
                })

    issues = []
    if negative_records:
        issues.append(f"发现 {len(negative_records)} 条负数金额记录")

    return {
        "total_records": total,
        "negative_count": len(negative_records),
        "negative_records": negative_records[:100],  # 最多返回100条
        "issues": issues,
        "has_negative": len(negative_records) > 0,
    }


def check_department_consistency(records: List[SettlementRecord]) -> Dict[str, Any]:
    """
    检查科室名一致性

    Args:
        records: 结算记录列表

    Returns:
        包含科室名一致性分析的字典
    """
    if not records:
        return {"total_records": 0, "unique_names": [], "issues": []}

    # 提取所有科室名
    department_names = [r.department for r in records if r.department]
    name_counter = Counter(department_names)
    unique_names = sorted(set(department_names))

    # 检查可能的别名（未标准化的名称）
    potential_aliases: Dict[str, Set[str]] = {}
    for raw_name in unique_names:
        standardized = DEPARTMENT_STANDARDIZATION.get(raw_name)
        if standardized and standardized in name_counter:
            if standardized not in potential_aliases:
                potential_aliases[standardized] = set()
            potential_aliases[standardized].add(raw_name)

    issues = []
    if potential_aliases:
        alias_details = []
        for std_name, aliases in potential_aliases.items():
            alias_details.append(f"{', '.join(aliases)} -> {std_name}")
        issues.append(f"发现未标准化的科室别名: {', '.join(alias_details)}")

    # 检查包含空格的科室名
    names_with_spaces = [n for n in unique_names if " " in n]
    if names_with_spaces:
        issues.append(f"发现 {len(names_with_spaces)} 个科室名包含空格: {', '.join(names_with_spaces[:5])}")

    # 检查过短的科室名
    short_names = [n for n in unique_names if len(n) < 2]
    if short_names:
        issues.append(f"发现 {len(short_names)} 个科室名过短（<2字符）: {', '.join(short_names)}")

    return {
        "total_records": len(records),
        "unique_department_count": len(unique_names),
        "unique_names": unique_names,
        "record_counts": dict(name_counter),
        "potential_aliases": {
            k: list(v) for k, v in potential_aliases.items()
        },
        "issues": issues,
        "has_issues": len(issues) > 0,
    }


def check_outlier_records(records: List[SettlementRecord]) -> Dict[str, Any]:
    """
    标记结算金额异常值（使用IQR方法）

    Args:
        records: 结算记录列表

    Returns:
        包含异常值统计的字典
    """
    if not records:
        return {"total_records": 0, "outlier_records": [], "issues": []}

    total = len(records)

    # 提取所有结算金额
    amounts = [r.settlement_amount for r in records]

    # 计算IQR
    sorted_amounts = sorted(amounts)
    n = len(sorted_amounts)

    q1_index = n // 4
    q3_index = 3 * n // 4
    q1 = sorted_amounts[q1_index]
    q3 = sorted_amounts[q3_index]
    iqr = q3 - q1

    # IQR倍数阈值
    iqr_multiplier = CALCULATION_PARAMS.get("outlier_iqr_multiplier", 1.5)
    lower_bound = q1 - iqr_multiplier * iqr
    upper_bound = q3 + iqr_multiplier * iqr

    # 标记异常值
    outlier_records = []
    for idx, record in enumerate(records):
        amount = record.settlement_amount
        if amount < lower_bound or amount > upper_bound:
            outlier_type = "偏低" if amount < lower_bound else "偏高"
            outlier_records.append({
                "index": idx,
                "department": record.department,
                "amount": amount,
                "type": outlier_type,
                "lower_bound": lower_bound,
                "upper_bound": upper_bound,
            })

    issues = []
    if outlier_records:
        issues.append(f"发现 {len(outlier_records)} 条结算金额异常值 (IQR倍数={iqr_multiplier})")
        issues.append(f"IQR范围: [{lower_bound:.2f}, {upper_bound:.2f}]")

    return {
        "total_records": total,
        "outlier_count": len(outlier_records),
        "outlier_records": outlier_records[:100],  # 最多返回100条
        "q1": q1,
        "q3": q3,
        "iqr": iqr,
        "lower_bound": lower_bound,
        "upper_bound": upper_bound,
        "issues": issues,
        "has_outliers": len(outlier_records) > 0,
    }


def get_comprehensive_quality_report(records: List[SettlementRecord]) -> Dict[str, Any]:
    """
    生成综合数据质量报告

    Args:
        records: 结算记录列表

    Returns:
        综合数据质量报告
    """
    missing_report = check_missing_rate(records)
    negative_report = check_negative_amounts(records)
    consistency_report = check_department_consistency(records)
    outlier_report = check_outlier_records(records)

    # 汇总所有问题
    all_issues = (
        missing_report.get("issues", []) +
        negative_report.get("issues", []) +
        consistency_report.get("issues", []) +
        outlier_report.get("issues", [])
    )

    return {
        "total_records": len(records),
        "missing_rate": missing_report,
        "negative_amounts": negative_report,
        "department_consistency": consistency_report,
        "outliers": outlier_report,
        "all_issues": all_issues,
        "issue_count": len(all_issues),
        "is_clean": len(all_issues) == 0,
    }


def filter_clean_records(
    records: List[SettlementRecord],
    remove_negative: bool = True,
    remove_outliers: bool = False,
) -> Tuple[List[SettlementRecord], Dict[str, Any]]:
    """
    过滤清洗数据，返回干净的数据集

    Args:
        records: 结算记录列表
        remove_negative: 是否移除负数金额记录
        remove_outliers: 是否移除异常值记录

    Returns:
        (清洗后的记录列表, 过滤统计)
    """
    original_count = len(records)
    clean_records = list(records)

    # 移除负数金额
    removed_negative = 0
    if remove_negative:
        before_count = len(clean_records)
        clean_records = [
            r for r in clean_records
            if r.settlement_amount >= 0 and r.insurance_payment >= 0 and r.patient_payment >= 0
        ]
        removed_negative = before_count - len(clean_records)

    # 移除异常值
    removed_outliers = 0
    if remove_outliers and clean_records:
        outlier_report = check_outlier_records(clean_records)
        outlier_indices = {o["index"] for o in outlier_report.get("outlier_records", [])}

        before_count = len(clean_records)
        clean_records = [r for i, r in enumerate(clean_records) if i not in outlier_indices]
        removed_outliers = before_count - len(clean_records)

    return clean_records, {
        "original_count": original_count,
        "final_count": len(clean_records),
        "removed_negative": removed_negative,
        "removed_outliers": removed_outliers,
        "total_removed": original_count - len(clean_records),
    }