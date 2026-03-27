"""
科室收益贡献指数计算机 - CLI命令行入口
支持参数配置，生成科室收益贡献分析报告
"""

import argparse
import sys
import os
import logging
from pathlib import Path

# 添加项目根目录到 Python 路径，以便导入 src 模块
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.analyzer import DepartmentRevenueAnalyzer
from src.csv_exporter import export_all_csv


def setup_logging(verbose: bool = False):
    """配置日志"""
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s - %(levelname)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )


def parse_args():
    """解析命令行参数"""
    parser = argparse.ArgumentParser(
        prog="dept-revenue-indexer",
        description="科室收益贡献指数计算机 - 从医保结算数据计算科室收益贡献指数，生成分析报告",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例用法:
  %(prog)s --settlement data/sample_settlement.csv --resources data/department_resources.csv
  %(prog)s --settlement data/settlement.csv --output report_output/
  %(prog)s --settlement data/settlement.csv --format html --top 5
  %(prog)s --settlement data/settlement.csv --model advanced --verbose
  %(prog)s --settlement data/settlement.csv --export-csv

如未提供 --resources，系统将使用结算数据中的科室配置信息进行分析。
        """
    )

    parser.add_argument(
        "--settlement",
        required=True,
        help="医保结算明细CSV文件路径（必需）"
    )

    parser.add_argument(
        "--resources",
        default=None,
        help="科室资源配置CSV文件路径（可选）"
    )

    parser.add_argument(
        "--output",
        default="output",
        help="输出目录路径（默认: output）"
    )

    parser.add_argument(
        "--model",
        choices=["simple", "advanced"],
        default="simple",
        help="计算模型选择：simple（简单模型）或 advanced（高级模型）（默认: simple）"
    )

    parser.add_argument(
        "--top",
        type=int,
        default=None,
        help="显示 Top N 低效/高效科室（如: --top 5）"
    )

    parser.add_argument(
        "--format",
        choices=["html", "csv", "json", "all"],
        default="html",
        help="输出格式：html（HTML报告）、csv（CSV排名）、json（JSON格式）、all（全部格式）（默认: html）"
    )

    parser.add_argument(
        "--verbose",
        "-v",
        action="store_true",
        help="显示详细日志信息"
    )

    parser.add_argument(
        "--version",
        action="version",
        version="%(prog)s 1.0.0"
    )

    parser.add_argument(
        "--export-csv",
        action="store_true",
        help="导出CSV格式的排名、汇总和告警数据"
    )

    return parser.parse_args()


def validate_args(args):
    """验证命令行参数"""
    errors = []

    # 检查结算文件是否存在
    if not os.path.exists(args.settlement):
        errors.append(f"结算文件不存在: {args.settlement}")

    # 检查资源配置文件（如果指定了）
    if args.resources and not os.path.exists(args.resources):
        errors.append(f"资源配置文件不存在: {args.resources}")

    # 检查输出目录（如果已存在且不是目录）
    if os.path.exists(args.output) and not os.path.isdir(args.output):
        errors.append(f"输出路径不是目录: {args.output}")

    return errors


def main():
    """主函数"""
    args = parse_args()

    # 配置日志
    setup_logging(args.verbose)
    logger = logging.getLogger(__name__)

    # 验证参数
    errors = validate_args(args)
    if errors:
        logger.error("参数验证失败:")
        for error in errors:
            logger.error(f"  - {error}")
        logger.error("使用 --help 查看帮助信息")
        sys.exit(1)

    # 创建输出目录
    os.makedirs(args.output, exist_ok=True)

    logger.info("=" * 60)
    logger.info("科室收益贡献指数计算机")
    logger.info("=" * 60)
    logger.info(f"结算数据: {args.settlement}")
    logger.info(f"资源配置: {args.resources or '未提供（使用默认配置）'}")
    logger.info(f"输出目录: {args.output}")
    logger.info(f"计算模型: {args.model}")
    logger.info(f"输出格式: {args.format}")

    try:
        # 初始化分析器
        analyzer = DepartmentRevenueAnalyzer(output_dir=args.output)

        # 执行分析
        result = analyzer.analyze(
            settlement_csv=args.settlement,
            resources_csv=args.resources,
            output_dir=args.output
        )

        # 输出报告
        if args.format in ["html", "all"]:
            logger.info("\n" + analyzer.generate_summary_report())

        if args.format in ["html", "all"]:
            logger.info("\n" + analyzer.generate_rankings_report())

        if args.format in ["html", "all"]:
            logger.info("\n" + analyzer.generate_alert_report())

        # 输出 Top N
        if args.top:
            contributions = analyzer.contributions
            if contributions:
                # 计算效率指数的辅助函数
                def get_efficiency_index(c):
                    """计算效率指数（与 report_generator.py 保持一致）"""
                    if c.beds > 0 and c.staff > 0:
                        # 从 summaries 中获取对应科室的总结算金额来计算床位人员占比
                        summary = None
                        for s in analyzer.summaries:
                            if s.department == c.department:
                                summary = s
                                break
                        if summary:
                            total_settlement = sum(s.total_settlement for s in analyzer.summaries)
                            dept_revenue_ratio = summary.total_settlement / total_settlement if total_settlement > 0 else 0
                            bed_ratio = c.beds / sum(s.beds for s in contributions if s.beds > 0) if sum(s.beds for s in contributions if s.beds > 0) > 0 else 0
                            staff_ratio = c.staff / sum(s.staff for s in contributions if s.staff > 0) if sum(s.staff for s in contributions if s.staff > 0) > 0 else 0
                            if bed_ratio * staff_ratio > 0:
                                return c.contribution_index / (bed_ratio * staff_ratio)
                        return c.contribution_index / (c.beds * c.staff / 10000)
                    return c.contribution_index

                # 高效科室
                high_efficiency = sorted(
                    [c for c in contributions if c.is_high_efficiency],
                    key=lambda x: get_efficiency_index(x),
                    reverse=True
                )[:args.top]

                # 低效科室
                low_efficiency = sorted(
                    [c for c in contributions if c.is_low_efficiency],
                    key=lambda x: get_efficiency_index(x)
                )[:args.top]

                logger.info("\n" + "=" * 60)
                logger.info(f"Top {args.top} 高效科室:")
                logger.info("=" * 60)
                if high_efficiency:
                    for i, c in enumerate(high_efficiency, 1):
                        logger.info(f"  {i}. {c.department}: 贡献指数={c.contribution_index:.2f}, 收益率={c.margin_rate*100:.1f}%")
                else:
                    logger.info("  无高效科室")

                logger.info("\n" + "=" * 60)
                logger.info(f"Top {args.top} 低效科室:")
                logger.info("=" * 60)
                if low_efficiency:
                    for i, c in enumerate(low_efficiency, 1):
                        logger.info(f"  {i}. {c.department}: 贡献指数={c.contribution_index:.2f}, 收益率={c.margin_rate*100:.1f}%")
                else:
                    logger.info("  无低效科室")

        # 打印输出路径
        logger.info("\n" + "=" * 60)
        logger.info("分析完成！")
        logger.info(f"HTML报告: {os.path.join(args.output, '科室收益贡献分析报告.html')}")

        # 导出CSV文件
        if args.export_csv:
            csv_results = export_all_csv(
                contributions=analyzer.contributions,
                summaries=analyzer.summaries,
                root_cause_results=analyzer._root_cause_results,
                output_dir=args.output
            )
            logger.info("\nCSV导出完成:")
            for key, path in csv_results.items():
                logger.info(f"  {key}: {path}")

        logger.info("=" * 60)

        return 0

    except FileNotFoundError as e:
        logger.error(f"文件未找到: {e}")
        logger.error("请检查文件路径是否正确")
        return 1
    except ValueError as e:
        logger.error(f"数据格式错误: {e}")
        logger.error("请检查CSV文件格式是否正确")
        return 1
    except Exception as e:
        logger.error(f"分析过程出错: {e}")
        if args.verbose:
            import traceback
            traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
