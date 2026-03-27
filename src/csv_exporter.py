"""
科室收益贡献指数 - CSV导出模块
将分析结果导出为CSV格式，便于进一步分析和处理
"""

import csv
import logging
from typing import List, Dict, Any, Optional
from pathlib import Path

from .models import RevenueContribution, DepartmentSummary

logger = logging.getLogger(__name__)


def export_rankings_csv(
    contributions: List[RevenueContribution],
    output_path: str
) -> str:
    """
    导出科室排名数据到CSV文件

    参数:
        contributions: 收益贡献列表（已包含排名信息）
        output_path: 输出CSV文件路径

    返回:
        导出的文件路径
    """
    if not contributions:
        logger.warning("没有排名数据可导出")
        return output_path

    fieldnames = [
        "科室名称",
        "收益贡献指数",
        "综合排名",
        "收入排名",
        "效率排名",
        "收益率排名",
        "收益率",
        "效率等级",
        "低效标记",
        "高效标记",
        "床位数",
        "人员数",
    ]

    try:
        with open(output_path, 'w', newline='', encoding='utf-8-sig') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()

            for c in contributions:
                writer.writerow({
                    "科室名称": c.department,
                    "收益贡献指数": round(c.contribution_index, 4),
                    "综合排名": c.rank,
                    "收入排名": c.revenue_rank,
                    "效率排名": c.efficiency_rank,
                    "收益率排名": c.margin_rank,
                    "收益率": f"{c.margin_rate:.2%}",
                    "效率等级": c.efficiency_label,
                    "低效标记": "是" if c.is_low_efficiency else "否",
                    "高效标记": "是" if c.is_high_efficiency else "否",
                    "床位数": c.beds,
                    "人员数": c.staff,
                })

        logger.info(f"排名数据已导出到: {output_path}")
        return output_path

    except Exception as e:
        logger.error(f"导出排名CSV失败: {e}")
        raise


def export_summary_csv(
    summaries: List[DepartmentSummary],
    output_path: str
) -> str:
    """
    导出科室汇总数据到CSV文件

    参数:
        summaries: 科室汇总列表
        output_path: 输出CSV文件路径

    返回:
        导出的文件路径
    """
    if not summaries:
        logger.warning("没有汇总数据可导出")
        return output_path

    fieldnames = [
        "科室名称",
        "总结算金额",
        "总医保支付",
        "总自付金额",
        "结算人次",
        "均次结算金额",
        "医保支付率",
        "门诊人次",
        "住院人次",
        "门诊比例",
        "DRG病组数量",
    ]

    try:
        with open(output_path, 'w', newline='', encoding='utf-8-sig') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()

            for s in summaries:
                writer.writerow({
                    "科室名称": s.department,
                    "总结算金额": round(s.total_settlement, 2),
                    "总医保支付": round(s.total_insurance, 2),
                    "总自付金额": round(s.total_patient, 2),
                    "结算人次": s.settlement_count,
                    "均次结算金额": round(s.avg_settlement, 2),
                    "医保支付率": f"{s.insurance_rate:.2%}",
                    "门诊人次": s.outpatient_count,
                    "住院人次": s.inpatient_count,
                    "门诊比例": f"{s.outpatient_ratio:.2%}",
                    "DRG病组数量": s.drg_group_count,
                })

        logger.info(f"汇总数据已导出到: {output_path}")
        return output_path

    except Exception as e:
        logger.error(f"导出汇总CSV失败: {e}")
        raise


def export_alerts_csv(
    root_cause_results: List[Any],
    output_path: str
) -> str:
    """
    导出低效科室告警数据到CSV文件

    参数:
        root_cause_results: 低效科室根因分析结果列表
        output_path: 输出CSV文件路径

    返回:
        导出的文件路径
    """
    if not root_cause_results:
        logger.warning("没有告警数据可导出")
        # 创建空文件，仅包含表头
        try:
            with open(output_path, 'w', newline='', encoding='utf-8-sig') as f:
                writer = csv.writer(f)
                writer.writerow([
                    "科室名称",
                    "严重程度",
                    "收益贡献指数",
                    "效率指数",
                    "收益率",
                    "床位数",
                    "人员数",
                    "综合排名",
                    "收入排名",
                    "低效原因",
                    "改进建议"
                ])
            logger.info(f"告警数据（空）已导出到: {output_path}")
            return output_path
        except Exception as e:
            logger.error(f"导出告警CSV失败: {e}")
            raise

    fieldnames = [
        "科室名称",
        "严重程度",
        "收益贡献指数",
        "效率指数",
        "收益率",
        "床位数",
        "人员数",
        "综合排名",
        "收入排名",
        "低效原因",
        "改进建议"
    ]

    try:
        with open(output_path, 'w', newline='', encoding='utf-8-sig') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()

            for result in root_cause_results:
                c = result.contribution

                # 计算效率指数
                if c.beds > 0 and c.staff > 0:
                    efficiency_index = c.contribution_index / (c.beds * c.staff / 10000)
                else:
                    efficiency_index = c.contribution_index

                # 格式化低效原因
                causes_text = "; ".join([
                    f"[{cause.cause_name}] {cause.description}"
                    for cause in result.causes
                ]) if result.causes else ""

                # 格式化改进建议
                suggestions_text = "; ".join([
                    f"{i+1}. {s}"
                    for i, s in enumerate(result.suggestions)
                ]) if result.suggestions else ""

                writer.writerow({
                    "科室名称": c.department,
                    "严重程度": f"{result.overall_severity:.1%}",
                    "收益贡献指数": round(c.contribution_index, 4),
                    "效率指数": round(efficiency_index, 4),
                    "收益率": f"{c.margin_rate:.2%}",
                    "床位数": c.beds,
                    "人员数": c.staff,
                    "综合排名": c.rank,
                    "收入排名": c.revenue_rank,
                    "低效原因": causes_text,
                    "改进建议": suggestions_text
                })

        logger.info(f"告警数据已导出到: {output_path}")
        return output_path

    except Exception as e:
        logger.error(f"导出告警CSV失败: {e}")
        raise


def export_all_csv(
    contributions: List[RevenueContribution],
    summaries: List[DepartmentSummary],
    root_cause_results: List[Any],
    output_dir: str
) -> Dict[str, str]:
    """
    导出所有CSV文件到指定目录

    参数:
        contributions: 收益贡献列表
        summaries: 科室汇总列表
        root_cause_results: 低效科室根因分析结果列表
        output_dir: 输出目录

    返回:
        包含导出文件路径的字典
    """
    import os

    os.makedirs(output_dir, exist_ok=True)

    results = {}

    # 导出排名
    rankings_path = os.path.join(output_dir, "科室排名数据.csv")
    results["rankings"] = export_rankings_csv(contributions, rankings_path)

    # 导出汇总
    summary_path = os.path.join(output_dir, "科室汇总数据.csv")
    results["summary"] = export_summary_csv(summaries, summary_path)

    # 导出告警
    alerts_path = os.path.join(output_dir, "低效科室告警.csv")
    results["alerts"] = export_alerts_csv(root_cause_results, alerts_path)

    return results