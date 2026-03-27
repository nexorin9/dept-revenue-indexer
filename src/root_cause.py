"""
科室收益贡献指数计算机 - 低效科室根因分析模块
对低效科室进行根因分析，识别低效原因并生成改进建议
"""

import logging
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Tuple
from collections import defaultdict

from .models import SettlementRecord, RevenueContribution, DepartmentSummary, SettlementType
from .config import CALCULATION_PARAMS

logger = logging.getLogger(__name__)


@dataclass
class LowEfficiencyCause:
    """
    低效原因
    """
    cause_type: str           # 原因类型：low_avg_amount / low_volume / high_rejection
    cause_name: str           # 原因名称
    description: str          # 原因描述
    severity: float           # 严重程度 0-1，1最严重
    evidence: Dict            # 支持证据


@dataclass
class DepartmentRootCause:
    """
    科室根因分析结果
    """
    department: str                     # 科室名
    contribution: RevenueContribution  # 收益贡献指标
    causes: List[LowEfficiencyCause]     # 低效原因列表
    suggestions: List[str]             # 改进建议列表
    overall_severity: float            # 总体严重程度 0-1

    @property
    def primary_cause(self) -> Optional[LowEfficiencyCause]:
        """主要低效原因（ severity 最高）"""
        if not self.causes:
            return None
        return max(self.causes, key=lambda c: c.severity)


def _calculate_avg_amount_threshold(summaries: List[DepartmentSummary]) -> float:
    """
    计算均次结算金额阈值（使用中位数 * 0.7 作为低阈值）

    Args:
        summaries: 科室汇总列表

    Returns:
        均次结算金额低阈值
    """
    if not summaries:
        return 5000.0  # 默认阈值

    avg_amounts = [s.avg_settlement for s in summaries if s.avg_settlement > 0]
    if not avg_amounts:
        return 5000.0

    median = sorted(avg_amounts)[len(avg_amounts) // 2]
    return median * 0.7


def _calculate_volume_threshold(summaries: List[DepartmentSummary]) -> float:
    """
    计算结算人次阈值（使用中位数 * 0.5 作为低阈值）

    Args:
        summaries: 科室汇总列表

    Returns:
        结算人次低阈值
    """
    if not summaries:
        return 10.0

    counts = [s.settlement_count for s in summaries]
    if not counts:
        return 10.0

    median = sorted(counts)[len(counts) // 2]
    return median * 0.5


def _analyze_low_avg_amount(
    summary: DepartmentSummary,
    threshold: float,
    all_summaries: List[DepartmentSummary]
) -> Optional[LowEfficiencyCause]:
    """
    分析均次结算金额是否过低

    Args:
        summary: 科室汇总
        threshold: 低阈值
        all_summaries: 所有科室汇总（用于对比）

    Returns:
        低效原因或None
    """
    if summary.avg_settlement >= threshold:
        return None

    # 计算严重程度：差距越大越严重
    if threshold > 0:
        gap_ratio = (threshold - summary.avg_settlement) / threshold
        severity = min(gap_ratio, 1.0)
    else:
        severity = 0.5

    # 计算全院平均用于对比
    all_avg = sum(s.avg_settlement for s in all_summaries) / len(all_summaries) if all_summaries else 0

    evidence = {
        "dept_avg": round(summary.avg_settlement, 2),
        "threshold": round(threshold, 2),
        "hospital_avg": round(all_avg, 2),
        "gap": round(threshold - summary.avg_settlement, 2),
        "gap_percent": round(gap_ratio * 100, 1) if threshold > 0 else 0,
    }

    return LowEfficiencyCause(
        cause_type="low_avg_amount",
        cause_name="均次结算金额偏低",
        description=f"该科室均次结算金额为{summary.avg_settlement:.2f}元，低于阈值{threshold:.2f}元，低于全院平均{all_avg:.2f}元",
        severity=severity,
        evidence=evidence
    )


def _analyze_low_volume(
    summary: DepartmentSummary,
    threshold: float,
    all_summaries: List[DepartmentSummary]
) -> Optional[LowEfficiencyCause]:
    """
    分析结算人次是否过少

    Args:
        summary: 科室汇总
        threshold: 低阈值
        all_summaries: 所有科室汇总（用于对比）

    Returns:
        低效原因或None
    """
    if summary.settlement_count >= threshold:
        return None

    # 计算严重程度
    if threshold > 0:
        gap_ratio = (threshold - summary.settlement_count) / threshold
        severity = min(gap_ratio, 1.0)
    else:
        severity = 0.5

    # 全院平均
    all_count = sum(s.settlement_count for s in all_summaries) if all_summaries else 0
    all_avg = all_count / len(all_summaries) if all_summaries else 0

    evidence = {
        "dept_count": summary.settlement_count,
        "threshold": threshold,
        "hospital_avg": round(all_avg, 1),
        "gap": threshold - summary.settlement_count,
    }

    return LowEfficiencyCause(
        cause_type="low_volume",
        cause_name="结算人次偏少",
        description=f"该科室结算人次为{summary.settlement_count}，低于阈值{int(threshold)}，低于全院平均{all_avg:.1f}",
        severity=severity,
        evidence=evidence
    )


def _analyze_high_rejection(
    summary: DepartmentSummary,
    all_summaries: List[DepartmentSummary]
) -> Optional[LowEfficiencyCause]:
    """
    分析医保拒付率是否偏高（通过 margin_rate 判断）

    Args:
        summary: 科室汇总
        all_summaries: 所有科室汇总（用于对比）

    Returns:
        低效原因或None
    """
    # 计算全院平均收益率
    if not all_summaries:
        return None

    all_margin_rates = [s.margin_rate for s in all_summaries if s.margin_rate > 0]
    if not all_margin_rates:
        return None

    hospital_avg_margin = sum(all_margin_rates) / len(all_margin_rates)

    # 如果科室收益率明显低于全院平均（低于85%），认为有拒付问题
    if summary.margin_rate >= hospital_avg_margin * 0.85:
        return None

    # 计算严重程度
    if hospital_avg_margin > 0:
        gap_ratio = (hospital_avg_margin * 0.85 - summary.margin_rate) / (hospital_avg_margin * 0.85)
        severity = min(max(gap_ratio, 0), 1.0)
    else:
        severity = 0.5

    # 估算拒付率
    estimated_rejection_rate = max(0, (hospital_avg_margin - summary.margin_rate) / hospital_avg_margin)

    evidence = {
        "dept_margin_rate": round(summary.margin_rate, 4),
        "hospital_avg_margin": round(hospital_avg_margin, 4),
        "estimated_rejection_rate": round(estimated_rejection_rate, 4),
        "gap": round(hospital_avg_margin - summary.margin_rate, 4),
    }

    return LowEfficiencyCause(
        cause_type="high_rejection",
        cause_name="医保拒付率偏高",
        description=f"该科室收益率为{summary.margin_rate*100:.1f}%，低于全院平均{hospital_avg_margin*100:.1f}%，估算拒付率约{estimated_rejection_rate*100:.1f}%",
        severity=severity,
        evidence=evidence
    )


def _analyze_low_inpatient_ratio(
    summary: DepartmentSummary,
    all_summaries: List[DepartmentSummary]
) -> Optional[LowEfficiencyCause]:
    """
    分析住院占比是否过低（住院收益通常高于门诊）

    Args:
        summary: 科室汇总
        all_summaries: 所有科室汇总（用于对比）

    Returns:
        低效原因或None
    """
    if summary.settlement_count == 0:
        return None

    inpatient_ratio = summary.inpatient_count / summary.settlement_count

    # 全院平均住院比
    all_inpatient_ratios = []
    for s in all_summaries:
        if s.settlement_count > 0:
            all_inpatient_ratios.append(s.inpatient_count / s.settlement_count)

    if not all_inpatient_ratios:
        return None

    hospital_avg_inpatient = sum(all_inpatient_ratios) / len(all_inpatient_ratios)

    # 如果住院比低于全院平均的60%，认为住院占比偏低
    if inpatient_ratio >= hospital_avg_inpatient * 0.6:
        return None

    # 计算严重程度
    if hospital_avg_inpatient > 0:
        gap_ratio = (hospital_avg_inpatient * 0.6 - inpatient_ratio) / (hospital_avg_inpatient * 0.6)
        severity = min(max(gap_ratio, 0), 1.0)
    else:
        severity = 0.3

    evidence = {
        "dept_inpatient_ratio": round(inpatient_ratio, 4),
        "hospital_avg_inpatient_ratio": round(hospital_avg_inpatient, 4),
        "inpatient_count": summary.inpatient_count,
        "outpatient_count": summary.outpatient_count,
    }

    return LowEfficiencyCause(
        cause_type="low_inpatient_ratio",
        cause_name="住院占比偏低",
        description=f"该科室住院占比{inpatient_ratio*100:.1f}%，低于全院平均{hospital_avg_inpatient*100:.1f}%，住院收益通常高于门诊",
        severity=severity,
        evidence=evidence
    )


def _generate_suggestions(
    causes: List[LowEfficiencyCause],
    summary: DepartmentSummary,
    contribution: RevenueContribution
) -> List[str]:
    """
    根据低效原因生成改进建议

    Args:
        causes: 低效原因列表
        summary: 科室汇总
        contribution: 收益贡献

    Returns:
        改进建议列表
    """
    suggestions = []

    for cause in causes:
        if cause.cause_type == "low_avg_amount":
            # 均次金额偏低
            suggestions.append("优化病种结构：提高疑难杂症、手术类项目的收治比例")
            suggestions.append("提升均次费用：合理增加必要的检查和治疗项目")
            suggestions.append("DRG成本管控：加强DRG病组成本分析，优化诊疗路径")

        elif cause.cause_type == "low_volume":
            # 人次偏少
            suggestions.append("扩大门诊来源：加强与基层医疗机构转诊对接")
            suggestions.append("提升服务能力：增加特色门诊、专病门诊吸引患者")
            suggestions.append("缩短住院周期：提高床位周转率，增加收治容量")

        elif cause.cause_type == "high_rejection":
            # 拒付率高
            suggestions.append("病历规范整改：加强病案首页书写和诊断准确性")
            suggestions.append("审核前置：完善医保审核规则，减少拒付发生")
            suggestions.append("申诉材料准备：建立医保申诉材料快速响应机制")

        elif cause.cause_type == "low_inpatient_ratio":
            # 住院占比低
            suggestions.append("住院资源扩容：增加住院床位或开设日间病房")
            suggestions.append("转住院引导：评估门诊患者转住院的必要性和可行性")
            suggestions.append("绩效激励调整：适度提高住院绩效分配比例")

    # 通用建议
    if len(causes) >= 2:
        suggestions.append("综合诊断：建议该科室进行系统性运营分析，制定综合改进方案")

    if contribution.beds > 0 and contribution.staff > 0:
        bed_per_staff = contribution.beds / contribution.staff
        if bed_per_staff < 1:
            suggestions.append("资源配置优化：科室床位与人员配比偏低，建议优化人力资源配置")

    return suggestions[:5]  # 最多返回5条建议


def analyze_low_efficiency_depts(
    contributions: List[RevenueContribution],
    summaries: List[DepartmentSummary]
) -> List[DepartmentRootCause]:
    """
    对低效科室进行根因分析

    Args:
        contributions: 科室收益贡献列表
        summaries: 科室汇总列表

    Returns:
        低效科室根因分析结果列表
    """
    if not contributions or not summaries:
        logger.warning("没有收益贡献数据或科室汇总数据可分析")
        return []

    # 计算阈值
    avg_amount_threshold = _calculate_avg_amount_threshold(summaries)
    volume_threshold = _calculate_volume_threshold(summaries)

    logger.info(f"分析阈值：均次金额<{avg_amount_threshold:.2f}，人次<{volume_threshold:.0f}")

    # 构建科室汇总字典
    summary_dict = {s.department: s for s in summaries}

    # 筛选低效科室并分析
    results = []
    for contribution in contributions:
        if not contribution.is_low_efficiency:
            continue

        summary = summary_dict.get(contribution.department)
        if not summary:
            logger.warning(f"未找到科室 {contribution.department} 的汇总数据")
            continue

        # 分析低效原因
        causes = []

        # 1. 均次结算金额偏低
        cause = _analyze_low_avg_amount(summary, avg_amount_threshold, summaries)
        if cause:
            causes.append(cause)

        # 2. 结算人次偏少
        cause = _analyze_low_volume(summary, volume_threshold, summaries)
        if cause:
            causes.append(cause)

        # 3. 医保拒付率偏高
        cause = _analyze_high_rejection(summary, summaries)
        if cause:
            causes.append(cause)

        # 4. 住院占比偏低
        cause = _analyze_low_inpatient_ratio(summary, summaries)
        if cause:
            causes.append(cause)

        if not causes:
            # 没有找到明显原因，可能是因为效率指数计算公式本身的问题
            causes.append(LowEfficiencyCause(
                cause_type="unknown",
                cause_name="待进一步分析",
                description="未发现明显异常，可能与资源配置结构有关",
                severity=0.3,
                evidence={}
            ))

        # 计算总体严重程度
        overall_severity = sum(c.severity for c in causes) / len(causes) if causes else 0

        # 生成改进建议
        suggestions = _generate_suggestions(causes, summary, contribution)

        result = DepartmentRootCause(
            department=contribution.department,
            contribution=contribution,
            causes=causes,
            suggestions=suggestions,
            overall_severity=round(overall_severity, 3)
        )
        results.append(result)

    # 按严重程度排序
    results.sort(key=lambda x: x.overall_severity, reverse=True)

    logger.info(f"完成低效科室根因分析，共分析 {len(results)} 个低效科室")
    return results


def get_root_cause_summary(
    root_causes: List[DepartmentRootCause]
) -> Dict:
    """
    获取低效科室根因分析的汇总信息

    Args:
        root_causes: 根因分析结果列表

    Returns:
        汇总统计信息
    """
    if not root_causes:
        return {
            "total_low_efficiency": 0,
            "avg_severity": 0,
            "top_causes": [],
        }

    total = len(root_causes)
    avg_severity = sum(r.overall_severity for r in root_causes) / total

    # 统计原因类型分布
    cause_types = defaultdict(int)
    for rc in root_causes:
        for cause in rc.causes:
            cause_types[cause.cause_type] += 1

    # 排序并获取前3
    top_causes = sorted(cause_types.items(), key=lambda x: x[1], reverse=True)[:3]

    return {
        "total_low_efficiency": total,
        "avg_severity": round(avg_severity, 3),
        "top_causes": [
            {"type": ct, "count": count} for ct, count in top_causes
        ],
    }
