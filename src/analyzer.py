"""
科室收益贡献指数计算机 - 主报告生成模块
整合所有模块，生成完整的分析报告
"""

import os
import logging
from typing import List, Dict, Any, Optional
from pathlib import Path

from .models import SettlementRecord, DepartmentSummary, RevenueContribution, DepartmentResource, RankingMatrix
from .data_loader import load_settlement_data, load_department_resources
from .data_quality import get_comprehensive_quality_report, filter_clean_records
from .aggregator import aggregate_by_department, get_summary_statistics
from .contribution import calculate_contribution_index, get_contribution_summary
from .ranker import generate_ranking_matrix, get_ranking_summary
from .report_generator import generate_html_report
from .trend_analyzer import analyze_trends_by_department, get_trend_summary
from .drg_analyzer import analyze_drg
from .root_cause import analyze_low_efficiency_depts, get_root_cause_summary

logger = logging.getLogger(__name__)


class DepartmentRevenueAnalyzer:
    """
    科室收益贡献分析器

    整合数据加载、聚合、计算、排名和报告生成，提供端到端的分析流程。
    """

    def __init__(self, output_dir: str = "output"):
        """
        初始化分析器

        Args:
            output_dir: 输出目录路径
        """
        self.output_dir = output_dir
        self._records: List[SettlementRecord] = []
        self._summaries: List[DepartmentSummary] = []
        self._contributions: List[RevenueContribution] = []
        self._ranking_matrix: Optional[RankingMatrix] = None
        self._summary_stats: Dict[str, Any] = {}
        self._ranking_summary: Dict[str, Any] = {}
        self._trend_results: Dict[str, Dict[str, Any]] = {}
        self._trend_summary: Dict[str, Any] = {}
        self._drg_results: Dict[str, Any] = {}
        self._root_cause_results: List = []
        self._root_cause_summary: Dict[str, Any] = {}

    def analyze(
        self,
        settlement_csv: str,
        resources_csv: Optional[str] = None,
        output_dir: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        端到端分析流程

        Args:
            settlement_csv: 医保结算明细CSV文件路径
            resources_csv: 科室资源配置CSV文件路径（可选）
            output_dir: 输出目录路径（可选，会覆盖初始化时的设置）

        Returns:
            分析结果摘要字典
        """
        if output_dir:
            self.output_dir = output_dir

        # 确保输出目录存在
        os.makedirs(self.output_dir, exist_ok=True)

        logger.info("=" * 50)
        logger.info("开始科室收益贡献分析")
        logger.info("=" * 50)

        # Step 1: 加载数据
        logger.info(f"正在加载结算数据: {settlement_csv}")
        self._records = load_settlement_data(settlement_csv)
        logger.info(f"成功加载 {len(self._records)} 条结算记录")

        # Step 2: 加载科室资源配置
        resources: Dict[str, DepartmentResource] = {}
        if resources_csv:
            logger.info(f"正在加载科室资源配置: {resources_csv}")
            resources_dict = load_department_resources(resources_csv)
            resources = {
                dept: DepartmentResource(department=dept, beds=data["beds"], staff=data["staff"])
                for dept, data in resources_dict.items()
            }
            logger.info(f"成功加载 {len(resources)} 个科室的资源配置")

        # Step 3: 数据质量检查
        logger.info("正在进行数据质量检查...")
        quality_report = get_comprehensive_quality_report(self._records)
        if quality_report.get("issues"):
            for issue in quality_report.get("all_issues", []):
                logger.warning(f"数据质量问题: {issue}")
        else:
            logger.info("数据质量检查通过，未发现问题")

        # 数据清洗：移除无效记录
        self._records, filter_stats = filter_clean_records(self._records, remove_negative=True, remove_outliers=False)
        if filter_stats["total_removed"] > 0:
            logger.info(f"数据清洗: 移除 {filter_stats['removed_negative']} 条负数金额记录")
        logger.info(f"数据质量报告: 总记录数={quality_report['total_records']}, 问题数={quality_report['issue_count']}")

        # Step 4: 按科室聚合
        logger.info("正在按科室聚合数据...")
        self._summaries = aggregate_by_department(self._records)
        logger.info(f"聚合完成，共 {len(self._summaries)} 个科室")

        # Step 5: 计算汇总统计
        self._summary_stats = get_summary_statistics(self._summaries)
        logger.info(f"汇总统计: 全院总结算金额={self._summary_stats['total_settlement']:,.2f}")

        # Step 6: 计算收益贡献指数
        total_settlement = self._summary_stats["total_settlement"]
        logger.info("正在计算收益贡献指数...")
        self._contributions = calculate_contribution_index(
            self._summaries,
            resources,
            total_settlement
        )
        logger.info(f"计算完成，共 {len(self._contributions)} 个科室的贡献指数")

        # Step 7: 生成分类排名
        logger.info("正在生成多维排名矩阵...")
        self._ranking_matrix = generate_ranking_matrix(self._contributions, self._summaries)
        self._ranking_summary = get_ranking_summary(self._contributions)
        logger.info(f"排名矩阵生成完成")

        # Step 8: 时序趋势分析
        logger.info("正在进行时序趋势分析...")
        self._trend_results = analyze_trends_by_department(self._records)
        self._trend_summary = get_trend_summary(self._trend_results)
        logger.info(f"趋势分析完成: {self._trend_summary.get('rising_count', 0)} 个上升, "
                    f"{self._trend_summary.get('falling_count', 0)} 个下降, "
                    f"{self._trend_summary.get('stable_count', 0)} 个平稳")

        # Step 9: DRG病组分析
        logger.info("正在进行DRG病组分析...")
        drg_analysis_result = analyze_drg(self._records)
        self._drg_results = {
            "drg_summaries": drg_analysis_result.drg_summaries,
            "dept_drg_contributions": drg_analysis_result.dept_drg_contributions,
            "high_value_drgs": drg_analysis_result.high_value_drgs,
            "total_settlement": drg_analysis_result.total_settlement,
            "total_drgs": drg_analysis_result.total_drgs
        }
        logger.info(f"DRG分析完成: 共 {drg_analysis_result.total_drgs} 个病组，"
                    f"识别到 {len(drg_analysis_result.high_value_drgs)} 个高价值DRG")

        # Step 10: 低效科室根因分析
        logger.info("正在进行低效科室根因分析...")
        self._root_cause_results = analyze_low_efficiency_depts(self._contributions, self._summaries)
        self._root_cause_summary = get_root_cause_summary(self._root_cause_results)
        logger.info(f"根因分析完成: 共识别 {len(self._root_cause_results)} 个低效科室，"
                    f"平均严重程度 {self._root_cause_summary.get('avg_severity', 0):.2f}")

        # Step 10: 生成HTML报告
        logger.info("正在生成HTML报告...")
        html_path = os.path.join(self.output_dir, "科室收益贡献分析报告.html")
        generate_html_report(
            contributions=self._contributions,
            summaries=self._summaries,
            output_path=html_path,
            title="科室收益贡献指数分析报告",
            trend_results=self._trend_results,
            drg_results=self._drg_results
        )
        logger.info(f"HTML报告已生成: {html_path}")

        logger.info("=" * 50)
        logger.info("分析完成!")
        logger.info("=" * 50)

        return self._get_analysis_result()

    def generate_summary_report(self) -> str:
        """
        生成摘要统计报告

        Returns:
            格式化的摘要报告文本
        """
        if not self._summary_stats:
            return "错误: 请先运行 analyze() 方法"

        report_lines = [
            "=" * 60,
            "科室收益贡献指数分析 - 摘要报告",
            "=" * 60,
            "",
            f"分析科室数: {self._summary_stats.get('total_departments', 0)}",
            f"全院总结算金额: {self._summary_stats.get('total_settlement', 0):,.2f} 元",
            f"全院总医保支付: {self._summary_stats.get('total_insurance', 0):,.2f} 元",
            f"全院总自付金额: {self._summary_stats.get('total_patient', 0):,.2f} 元",
            f"总结算人次: {self._summary_stats.get('total_settlement_count', 0)}",
            f"平均结算人次/科室: {self._summary_stats.get('avg_count_per_dept', 0):.0f}",
            f"全院医保支付率: {self._summary_stats.get('insurance_rate', 0)*100:.2f}%",
            "",
        ]

        # 效率统计
        if self._ranking_summary:
            low_count = self._ranking_summary.get("low_efficiency_count", 0)
            high_count = self._ranking_summary.get("high_efficiency_count", 0)
            total = self._ranking_summary.get("total_departments", 0)

            report_lines.extend([
                "效率分布:",
                f"  高效科室: {high_count} 个 ({high_count/total*100:.1f}%)" if total > 0 else "  高效科室: 0",
                f"  正常科室: {total - low_count - high_count} 个 ({(total - low_count - high_count)/total*100:.1f}%)" if total > 0 else "  正常科室: 0",
                f"  低效科室: {low_count} 个 ({low_count/total*100:.1f}%)" if total > 0 else "  低效科室: 0",
                "",
            ])

        # Top 3 科室
        if self._ranking_summary:
            report_lines.extend([
                "收益贡献 Top 3:",
            ])
            for i, dept in enumerate(self._ranking_summary.get("top_3_contribution", []), 1):
                report_lines.append(f"  {i}. {dept}")

            report_lines.extend([
                "",
                "收入 Top 3:",
            ])
            for i, dept in enumerate(self._ranking_summary.get("top_3_revenue", []), 1):
                report_lines.append(f"  {i}. {dept}")

        report_lines.append("")
        report_lines.append("=" * 60)

        return "\n".join(report_lines)

    def generate_rankings_report(self) -> str:
        """
        生成排名报告

        Returns:
            格式化的排名报告文本
        """
        if not self._contributions:
            return "错误: 请先运行 analyze() 方法"

        report_lines = [
            "=" * 80,
            "科室收益贡献指数分析 - 排名报告",
            "=" * 80,
            "",
            f"{'科室名称':<15} {'综合排名':>8} {'收入排名':>8} {'效率排名':>8} {'收益率排名':>10} {'效率等级':>8}",
            "-" * 80,
        ]

        # 按综合排名排序
        sorted_contributions = sorted(self._contributions, key=lambda x: x.rank)

        for c in sorted_contributions:
            label = c.efficiency_label
            report_lines.append(
                f"{c.department:<15} {c.rank:>8} {c.revenue_rank:>8} {c.efficiency_rank:>8} "
                f"{c.margin_rank:>10} {label:>8}"
            )

        report_lines.append("")
        report_lines.append("=" * 80)

        return "\n".join(report_lines)

    def generate_alert_report(self) -> str:
        """
        生成低效科室告警报告

        Returns:
            格式化的告警报告文本
        """
        if not self._contributions:
            return "错误: 请先运行 analyze() 方法"

        # 获取低效科室
        low_efficiency_depts = [c for c in self._contributions if c.is_low_efficiency]

        report_lines = [
            "=" * 70,
            "科室收益贡献指数分析 - 低效科室告警报告",
            "=" * 70,
            "",
        ]

        if not low_efficiency_depts:
            report_lines.append("恭喜！当前没有低效科室。")
        else:
            report_lines.append(f"检测到 {len(low_efficiency_depts)} 个低效科室")
            if self._root_cause_summary:
                top_causes = self._root_cause_summary.get("top_causes", [])
                if top_causes:
                    report_lines.append("")
                    report_lines.append("主要低效原因分布:")
                    for cause in top_causes:
                        cause_names = {
                            "low_avg_amount": "均次结算金额偏低",
                            "low_volume": "结算人次偏少",
                            "high_rejection": "医保拒付率偏高",
                            "low_inpatient_ratio": "住院占比偏低",
                        }
                        name = cause_names.get(cause["type"], cause["type"])
                        report_lines.append(f"  - {name}: {cause['count']} 个科室")
            report_lines.append("")

            # 使用根因分析结果进行排序（按严重程度）
            if self._root_cause_results:
                sorted_root_causes = sorted(self._root_cause_results, key=lambda x: x.overall_severity, reverse=True)
            else:
                sorted_root_causes = []

            for root_cause in sorted_root_causes:
                c = root_cause.contribution
                # 计算效率指数用于显示
                if c.beds > 0 and c.staff > 0:
                    efficiency_index = c.contribution_index / (c.beds * c.staff / 10000)
                else:
                    efficiency_index = c.contribution_index

                report_lines.extend([
                    "-" * 50,
                    f"【{c.department}】 严重程度: {root_cause.overall_severity:.1%}",
                    f"  收益贡献指数: {c.contribution_index:.2f}",
                    f"  效率指数: {efficiency_index:.2f}",
                    f"  收益率: {c.margin_rate*100:.2f}%",
                    f"  床位数: {c.beds}",
                    f"  人员数: {c.staff}",
                    f"  综合排名: 第{c.rank}名",
                    f"  收入排名: 第{c.revenue_rank}名",
                    "",
                    "  低效原因:",
                ])

                for cause in root_cause.causes:
                    report_lines.append(f"    [{cause.cause_name}] {cause.description}")

                report_lines.append("")
                report_lines.append("  改进建议:")
                for i, suggestion in enumerate(root_cause.suggestions, 1):
                    report_lines.append(f"    {i}. {suggestion}")

                report_lines.append("")

            # 如果没有根因分析结果，降级使用旧的简要分析
            if not sorted_root_causes:
                sorted_depts = sorted(low_efficiency_depts, key=lambda x: x.contribution_index)
                for c in sorted_depts:
                    # 计算效率指数用于显示
                    if c.beds > 0 and c.staff > 0:
                        efficiency_index = c.contribution_index / (c.beds * c.staff / 10000)
                    else:
                        efficiency_index = c.contribution_index

                    report_lines.extend([
                        "-" * 50,
                        f"【{c.department}】",
                        f"  收益贡献指数: {c.contribution_index:.2f}",
                        f"  效率指数: {efficiency_index:.2f}",
                        f"  收益率: {c.margin_rate*100:.2f}%",
                        f"  床位数: {c.beds}",
                        f"  人员数: {c.staff}",
                        f"  综合排名: 第{c.rank}名",
                        f"  收入排名: 第{c.revenue_rank}名",
                        "",
                        "  可能原因:",
                    ])

                    reasons = self._analyze_low_efficiency_reasons(c)
                    for reason in reasons:
                        report_lines.append(f"    - {reason}")

                    report_lines.append("")

        report_lines.append("=" * 70)

        return "\n".join(report_lines)

    def _analyze_low_efficiency_reasons(self, contribution: RevenueContribution) -> List[str]:
        """
        分析低效原因

        Args:
            contribution: 收益贡献对象

        Returns:
            可能原因列表
        """
        reasons = []

        # 获取对应的summary
        summary = None
        for s in self._summaries:
            if s.department == contribution.department:
                summary = s
                break

        if not summary:
            return ["数据不足，无法分析"]

        # 分析原因
        if summary.avg_settlement < 500:
            reasons.append("均次结算金额过低（低于500元），建议检查诊疗路径和收费规范")

        if summary.settlement_count < 50:
            reasons.append("结算人次过少，可能存在患者流失或服务范围受限问题")

        if contribution.margin_rate < 0.6:
            reasons.append("收益率偏低（低于60%），医保支付比例过高，建议优化费用结构")

        if contribution.beds > 0 and contribution.staff > 0:
            per_bed_revenue = summary.total_settlement / contribution.beds
            if per_bed_revenue < 50000:
                reasons.append(f"床均效益偏低（{per_bed_revenue:.0f}元），建议提升床位利用率")

            per_staff_revenue = summary.total_settlement / contribution.staff
            if per_staff_revenue < 100000:
                reasons.append(f"人均效益偏低（{per_staff_revenue:.0f}元），建议优化人员配置")

        if summary.drg_group_count < 5 and summary.settlement_count > 100:
            reasons.append("DRG病组数量过少，可能存在诊疗范围单一或分组不准确问题")

        if not reasons:
            reasons.append("综合效率偏低，建议关注资源配置和服务产出比")

        return reasons

    def _get_analysis_result(self) -> Dict[str, Any]:
        """
        获取分析结果摘要

        Returns:
            分析结果字典
        """
        return {
            "total_departments": self._summary_stats.get("total_departments", 0),
            "total_settlement": self._summary_stats.get("total_settlement", 0),
            "total_insurance": self._summary_stats.get("total_insurance", 0),
            "total_patient": self._summary_stats.get("total_patient", 0),
            "total_settlement_count": self._summary_stats.get("total_settlement_count", 0),
            "avg_settlement_per_dept": self._summary_stats.get("avg_settlement_per_dept", 0),
            "insurance_rate": self._summary_stats.get("insurance_rate", 0),
            "low_efficiency_count": self._ranking_summary.get("low_efficiency_count", 0),
            "high_efficiency_count": self._ranking_summary.get("high_efficiency_count", 0),
            "output_dir": self.output_dir,
        }

    @property
    def contributions(self) -> List[RevenueContribution]:
        """获取收益贡献列表"""
        return self._contributions

    @property
    def summaries(self) -> List[DepartmentSummary]:
        """获取科室汇总列表"""
        return self._summaries

    @property
    def ranking_matrix(self) -> Optional[RankingMatrix]:
        """获取排名矩阵"""
        return self._ranking_matrix
