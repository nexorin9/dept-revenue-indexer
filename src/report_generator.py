"""
科室收益贡献指数计算机 - HTML可视化报告生成器
使用ECharts生成交互式HTML科室收益贡献分析报告
"""

import os
import logging
from typing import List, Dict, Any, Optional
from .models import RevenueContribution, DepartmentSummary, RankingMatrix
from .aggregator import get_summary_statistics

logger = logging.getLogger(__name__)


def generate_html_report(
    contributions: List[RevenueContribution],
    summaries: List[DepartmentSummary],
    output_path: str,
    title: str = "科室收益贡献指数分析报告",
    trend_results: Optional[Dict[str, Any]] = None,
    drg_results: Optional[Dict[str, Any]] = None
) -> str:
    """
    生成交互式HTML分析报告

    参数:
        contributions: 收益贡献列表
        summaries: 科室汇总列表
        output_path: 输出HTML文件路径
        title: 报告标题
        trend_results: 可选的时序趋势分析结果
        drg_results: 可选的DRG分析结果

    返回:
        生成的HTML文件路径
    """
    if not contributions:
        raise ValueError("收益贡献数据为空，无法生成报告")

    # 准备图表数据
    chart_data = _prepare_chart_data(contributions, summaries, trend_results, drg_results)

    # 生成HTML内容
    html_content = _generate_html_template(title, chart_data, contributions)

    # 确保输出目录存在
    os.makedirs(os.path.dirname(output_path) if os.path.dirname(output_path) else ".", exist_ok=True)

    # 写入文件
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(html_content)

    logger.info(f"HTML报告已生成: {output_path}")
    return output_path


def _prepare_chart_data(
    contributions: List[RevenueContribution],
    summaries: List[DepartmentSummary],
    trend_results: Optional[Dict[str, Any]] = None,
    drg_results: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """准备图表数据"""
    # 构建科室名->summary的映射
    summary_map = {s.department: s for s in summaries}

    # 按综合排名排序
    sorted_contributions = sorted(contributions, key=lambda x: x.rank)

    departments = [c.department for c in sorted_contributions]

    # 1. 收益贡献指数数据（柱状图）
    contribution_values = [round(c.contribution_index, 2) for c in sorted_contributions]

    # 2. 效率指数散点图数据
    # 效率指数 = 贡献指数 / (床位占比 × 人员占比)
    total_beds = sum(c.beds for c in contributions)
    total_staff = sum(c.staff for c in contributions)
    scatter_data = []
    for c in sorted_contributions:
        if c.beds > 0 and c.staff > 0 and total_beds > 0 and total_staff > 0:
            bed_ratio = c.beds / total_beds
            staff_ratio = c.staff / total_staff
            if bed_ratio * staff_ratio > 0:
                efficiency_index = c.contribution_index / (bed_ratio * staff_ratio)
            else:
                efficiency_index = c.contribution_index
        else:
            efficiency_index = c.contribution_index
        scatter_data.append({
            "name": c.department,
            "value": [c.contribution_index, efficiency_index],
            "efficiency_label": c.efficiency_label,
            "is_low_efficiency": c.is_low_efficiency,
            "is_high_efficiency": c.is_high_efficiency
        })

    # 3. 收益率对比雷达图数据
    # 雷达图维度：收益贡献指数、效率指数、收益率、收入排名（反向）、均次结算
    margin_rates = [round(c.margin_rate * 100, 2) for c in sorted_contributions]

    # 4. 收益分布饼图数据
    # 按科室汇总金额分组
    settlement_by_dept = [(c.department, summary_map.get(c.department, None)) for c in sorted_contributions]
    pie_data = []
    for dept, summary in settlement_by_dept:
        if summary:
            pie_data.append({
                "name": dept,
                "value": round(summary.total_settlement, 2)
            })

    # 5. 科室类型分布（高效/正常/低效）
    efficiency_counts = {
        "高效": sum(1 for c in contributions if c.is_high_efficiency),
        "正常": sum(1 for c in contributions if not c.is_high_efficiency and not c.is_low_efficiency),
        "低效": sum(1 for c in contributions if c.is_low_efficiency)
    }

    # 6. 各科室详细表格数据
    table_data = []
    for c in sorted_contributions:
        summary = summary_map.get(c.department)
        table_data.append({
            "department": c.department,
            "contribution_index": round(c.contribution_index, 2),
            "rank": c.rank,
            "revenue_rank": c.revenue_rank,
            "efficiency_rank": c.efficiency_rank,
            "margin_rank": c.margin_rank,
            "margin_rate": round(c.margin_rate * 100, 2),
            "efficiency_label": c.efficiency_label,
            "total_settlement": round(summary.total_settlement, 2) if summary else 0,
            "total_insurance": round(summary.total_insurance, 2) if summary else 0,
            "avg_settlement": round(summary.avg_settlement, 2) if summary else 0,
            "settlement_count": summary.settlement_count if summary else 0,
            "beds": c.beds,
            "staff": c.staff,
            "is_low_efficiency": c.is_low_efficiency,
            "is_high_efficiency": c.is_high_efficiency
        })

    # 摘要统计
    summary_stats = get_summary_statistics(summaries) if summaries else {}

    # 时序趋势数据
    trend_chart_data = None
    trend_summary = None
    if trend_results:
        from .trend_analyzer import prepare_trend_chart_data, get_trend_summary
        trend_chart_data = prepare_trend_chart_data(trend_results)
        trend_summary = get_trend_summary(trend_results)

    # DRG图表数据
    drg_chart_data = None
    drg_summary_stats = None
    if drg_results:
        from .drg_analyzer import prepare_drg_chart_data, get_drg_summary_stats
        drg_chart_data = prepare_drg_chart_data(drg_results.get("drg_summaries", []))
        drg_summary_stats = get_drg_summary_stats(drg_results.get("drg_summaries", []))

    return {
        "departments": departments,
        "contribution_values": contribution_values,
        "scatter_data": scatter_data,
        "margin_rates": margin_rates,
        "pie_data": pie_data,
        "efficiency_counts": efficiency_counts,
        "table_data": table_data,
        "summary_stats": summary_stats,
        "total_departments": len(contributions),
        "trend_chart_data": trend_chart_data,
        "trend_summary": trend_summary,
        "drg_chart_data": drg_chart_data,
        "drg_summary_stats": drg_summary_stats
    }


def _generate_html_template(
    title: str,
    chart_data: Dict[str, Any],
    contributions: List[RevenueContribution]
) -> str:
    """生成HTML报告模板"""
    import json

    departments_json = json.dumps(chart_data["departments"], ensure_ascii=False)
    contribution_values_json = json.dumps(chart_data["contribution_values"])
    scatter_data_json = json.dumps(chart_data["scatter_data"], ensure_ascii=False)
    margin_rates_json = json.dumps(chart_data["margin_rates"])
    pie_data_json = json.dumps(chart_data["pie_data"], ensure_ascii=False)
    efficiency_counts_json = json.dumps(chart_data["efficiency_counts"], ensure_ascii=False)
    table_data_json = json.dumps(chart_data["table_data"], ensure_ascii=False)

    # 时序趋势数据
    trend_chart_data = chart_data.get("trend_chart_data")
    trend_summary = chart_data.get("trend_summary")
    trend_data_json = json.dumps(trend_chart_data, ensure_ascii=False) if trend_chart_data else "null"

    # DRG图表数据
    drg_chart_data = chart_data.get("drg_chart_data")
    drg_summary_stats = chart_data.get("drg_summary_stats")
    drg_data_json = json.dumps(drg_chart_data, ensure_ascii=False) if drg_chart_data else "null"

    # 生成趋势图表HTML
    if trend_chart_data:
        trend_chart_section = f'''
        <div class="chart-container full-width" style="margin-bottom: 24px;">
            <div class="chart-title">科室收益月度趋势分析</div>
            <div id="chart-trend" class="chart" style="height: 400px;"></div>
        </div>
        '''
        trend_legend = f'''
        <div class="trend-summary" style="margin-bottom: 16px; padding: 12px; background: #f5f7fa; border-radius: 8px;">
            <span style="margin-right: 20px;"><strong>上升趋势科室:</strong> {trend_summary.get("rising_count", 0)} 个</span>
            <span style="margin-right: 20px;"><strong>下降趋势科室:</strong> {trend_summary.get("falling_count", 0)} 个</span>
            <span style="margin-right: 20px;"><strong>平稳科室:</strong> {trend_summary.get("stable_count", 0)} 个</span>
            <span><strong>具季节性波动:</strong> {trend_summary.get("seasonal_count", 0)} 个</span>
        </div>
        '''
    else:
        trend_chart_section = ""
        trend_legend = ""

    # 生成DRG图表HTML
    if drg_chart_data:
        drg_chart_section = f'''
        <div class="section-divider" style="margin: 24px 0; border-top: 2px solid #409eff;"></div>
        <h2 style="margin-bottom: 16px; color: #303133;">DRG病组分析</h2>
        <div class="summary-cards" style="margin-bottom: 16px;">
            <div class="summary-card">
                <div class="label">DRG病组总数</div>
                <div class="value highlight">{drg_summary_stats.get("total_drgs", 0)}</div>
            </div>
            <div class="summary-card">
                <div class="label">DRG结算总额</div>
                <div class="value highlight">{drg_summary_stats.get("total_settlement", 0):,.2f}</div>
            </div>
            <div class="summary-card">
                <div class="label">均次结算(DRG)</div>
                <div class="value">{drg_summary_stats.get("avg_settlement", 0):,.2f}</div>
            </div>
            <div class="summary-card">
                <div class="label">平均科室数/DRG</div>
                <div class="value">{drg_summary_stats.get("avg_depts_per_drg", 0):.1f}</div>
            </div>
        </div>
        <div class="charts-grid">
            <div class="chart-container">
                <div class="chart-title">DRG病组结算金额排名（Top 15）</div>
                <div id="chart-drg-settlement" class="chart"></div>
            </div>
            <div class="chart-container">
                <div class="chart-title">DRG病组结算人次分布</div>
                <div id="chart-drg-count" class="chart"></div>
            </div>
        </div>
        '''
        drg_table_section = f'''
        <div class="data-table" style="margin-top: 24px;">
            <h3>DRG病组详细数据</h3>
            <table id="drg-table">
                <thead>
                    <tr>
                        <th>DRG组</th>
                        <th>结算金额</th>
                        <th>医保支付</th>
                        <th>患者自付</th>
                        <th>结算人次</th>
                        <th>均次结算</th>
                        <th>涉及科室数</th>
                    </tr>
                </thead>
                <tbody id="drg-table-body">
                </tbody>
            </table>
        </div>
        '''
    else:
        drg_chart_section = ""
        drg_legend = ""
        drg_table_section = ""

    # 颜色配置
    low_efficiency_color = "#f56c6c"  # 红色
    high_efficiency_color = "#67c23a"  # 绿色
    normal_color = "#409eff"  # 蓝色

    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{title}</title>
    <script src="https://cdn.jsdelivr.net/npm/echarts@5.4.3/dist/echarts.min.js"></script>
    <style>
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}
        body {{
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
            background-color: #f5f7fa;
            color: #303133;
            padding: 20px;
        }}
        .container {{
            max-width: 1400px;
            margin: 0 auto;
        }}
        .header {{
            background: linear-gradient(135deg, #409eff 0%, #337ecc 100%);
            color: white;
            padding: 30px;
            border-radius: 12px;
            margin-bottom: 24px;
            box-shadow: 0 4px 12px rgba(64, 158, 255, 0.3);
        }}
        .header h1 {{
            font-size: 28px;
            margin-bottom: 8px;
        }}
        .header .subtitle {{
            font-size: 14px;
            opacity: 0.9;
        }}
        .summary-cards {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 16px;
            margin-bottom: 24px;
        }}
        .summary-card {{
            background: white;
            padding: 20px;
            border-radius: 8px;
            box-shadow: 0 2px 8px rgba(0, 0, 0, 0.08);
        }}
        .summary-card .label {{
            font-size: 13px;
            color: #909399;
            margin-bottom: 8px;
        }}
        .summary-card .value {{
            font-size: 24px;
            font-weight: 600;
            color: #303133;
        }}
        .summary-card .value.highlight {{
            color: #409eff;
        }}
        .summary-card .value.warning {{
            color: #e6a23c;
        }}
        .summary-card .value.danger {{
            color: #f56c6c;
        }}
        .summary-card .value.success {{
            color: #67c23a;
        }}
        .filter-section {{
            background: white;
            padding: 16px 20px;
            border-radius: 8px;
            margin-bottom: 24px;
            box-shadow: 0 2px 8px rgba(0, 0, 0, 0.08);
        }}
        .filter-section label {{
            font-size: 14px;
            color: #606266;
            margin-right: 8px;
        }}
        .filter-section select {{
            padding: 8px 12px;
            border: 1px solid #dcdfe6;
            border-radius: 4px;
            font-size: 14px;
            margin-right: 16px;
            cursor: pointer;
        }}
        .filter-section select:focus {{
            outline: none;
            border-color: #409eff;
        }}
        .charts-grid {{
            display: grid;
            grid-template-columns: repeat(2, 1fr);
            gap: 24px;
            margin-bottom: 24px;
        }}
        @media (max-width: 1024px) {{
            .charts-grid {{
                grid-template-columns: 1fr;
            }}
        }}
        .chart-container {{
            background: white;
            padding: 20px;
            border-radius: 8px;
            box-shadow: 0 2px 8px rgba(0, 0, 0, 0.08);
        }}
        .chart-title {{
            font-size: 16px;
            font-weight: 600;
            color: #303133;
            margin-bottom: 16px;
            padding-bottom: 12px;
            border-bottom: 1px solid #ebeef5;
        }}
        .chart {{
            height: 350px;
        }}
        .full-width {{
            grid-column: 1 / -1;
        }}
        .data-table {{
            background: white;
            padding: 20px;
            border-radius: 8px;
            box-shadow: 0 2px 8px rgba(0, 0, 0, 0.08);
            margin-bottom: 24px;
            overflow-x: auto;
        }}
        .data-table h3 {{
            font-size: 16px;
            font-weight: 600;
            color: #303133;
            margin-bottom: 16px;
        }}
        table {{
            width: 100%;
            border-collapse: collapse;
            font-size: 13px;
        }}
        th {{
            background-color: #f5f7fa;
            color: #606266;
            font-weight: 600;
            text-align: left;
            padding: 12px 8px;
            border-bottom: 1px solid #ebeef5;
            white-space: nowrap;
        }}
        td {{
            padding: 10px 8px;
            border-bottom: 1px solid #ebeef5;
            color: #303133;
        }}
        tr:hover {{
            background-color: #f5f7fa;
        }}
        .tag {{
            display: inline-block;
            padding: 2px 8px;
            border-radius: 4px;
            font-size: 12px;
        }}
        .tag.high {{
            background-color: #f0f9eb;
            color: #67c23a;
        }}
        .tag.normal {{
            background-color: #ecf5ff;
            color: #409eff;
        }}
        .tag.low {{
            background-color: #fef0f0;
            color: #f56c6c;
        }}
        .legend {{
            display: flex;
            gap: 20px;
            margin-top: 12px;
            font-size: 12px;
            color: #606266;
        }}
        .legend-item {{
            display: flex;
            align-items: center;
            gap: 6px;
        }}
        .legend-dot {{
            width: 10px;
            height: 10px;
            border-radius: 50%;
        }}
        .legend-dot.high {{ background-color: {high_efficiency_color}; }}
        .legend-dot.normal {{ background-color: {normal_color}; }}
        .legend-dot.low {{ background-color: {low_efficiency_color}; }}
        .footer {{
            text-align: center;
            padding: 20px;
            color: #909399;
            font-size: 12px;
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>{title}</h1>
            <div class="subtitle">生成时间: <span id="generated-time"></span></div>
        </div>

        <div class="summary-cards">
            <div class="summary-card">
                <div class="label">分析科室数</div>
                <div class="value highlight">{chart_data["total_departments"]}</div>
            </div>
            <div class="summary-card">
                <div class="label">高效科室数</div>
                <div class="value success">{chart_data["efficiency_counts"]["高效"]}</div>
            </div>
            <div class="summary-card">
                <div class="label">低效科室数</div>
                <div class="value danger">{chart_data["efficiency_counts"]["低效"]}</div>
            </div>
            <div class="summary-card">
                <div class="label">正常科室数</div>
                <div class="value">{chart_data["efficiency_counts"]["正常"]}</div>
            </div>
            <div class="summary-card">
                <div class="label">全院总结算金额</div>
                <div class="value highlight">{chart_data["summary_stats"].get("total_settlement", 0):,.2f}</div>
            </div>
            <div class="summary-card">
                <div class="label">平均结算人次/科室</div>
                <div class="value">{chart_data["summary_stats"].get("avg_count_per_dept", 0):,.0f}</div>
            </div>
        </div>

        <div class="filter-section">
            <label>筛选条件:</label>
            <select id="efficiency-filter" onchange="filterTable()">
                <option value="all">全部科室</option>
                <option value="high">高效科室</option>
                <option value="normal">正常科室</option>
                <option value="low">低效科室</option>
            </select>
            <label>排序:</label>
            <select id="sort-by" onchange="sortTable()">
                <option value="rank">按综合排名</option>
                <option value="contribution">按收益贡献指数</option>
                <option value="revenue_rank">按收入排名</option>
                <option value="efficiency_rank">按效率排名</option>
                <option value="margin_rank">按收益率排名</option>
            </select>
        </div>

        <div class="charts-grid">
            <div class="chart-container">
                <div class="chart-title">科室收益贡献指数排名</div>
                <div id="chart-contribution" class="chart"></div>
            </div>
            <div class="chart-container">
                <div class="chart-title">效率指数散点分析</div>
                <div class="legend">
                    <div class="legend-item"><div class="legend-dot high"></div>高效</div>
                    <div class="legend-item"><div class="legend-dot normal"></div>正常</div>
                    <div class="legend-item"><div class="legend-dot low"></div>低效</div>
                </div>
                <div id="chart-scatter" class="chart"></div>
            </div>
            <div class="chart-container">
                <div class="chart-title">收益率对比（%）</div>
                <div id="chart-margin" class="chart"></div>
            </div>
            <div class="chart-container">
                <div class="chart-title">科室收益分布</div>
                <div id="chart-pie" class="chart"></div>
            </div>
        </div>

        {trend_chart_section}

        {drg_chart_section}

        <!-- 报告解读指南 -->
        <div class="explanation-section" style="background: white; padding: 24px; border-radius: 8px; margin-bottom: 24px; box-shadow: 0 2px 8px rgba(0, 0, 0, 0.08);">
            <h2 style="margin-bottom: 16px; color: #303133; font-size: 18px; border-bottom: 2px solid #409eff; padding-bottom: 8px;">报告解读指南</h2>

            <!-- 核心指标解释 -->
            <div class="explanation-block" style="margin-bottom: 20px;">
                <h3 style="color: #409eff; font-size: 15px; margin-bottom: 12px;">📊 核心指标说明</h3>
                <div class="term-grid" style="display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 12px;">
                    <div class="term-item" style="background: #f5f7fa; padding: 12px; border-radius: 6px; border-left: 3px solid #409eff;">
                        <div style="font-weight: 600; color: #303133; margin-bottom: 4px;">收益贡献指数</div>
                        <div style="font-size: 13px; color: #606266; line-height: 1.5;">
                            衡量科室对全院收益的相对贡献程度。计算公式：<br>
                            <code style="background: #ecf5ff; padding: 2px 4px; border-radius: 3px;">贡献指数 = 科室结算金额 / 全院结算金额 × 100</code>
                        </div>
                    </div>
                    <div class="term-item" style="background: #f5f7fa; padding: 12px; border-radius: 6px; border-left: 3px solid #67c23a;">
                        <div style="font-weight: 600; color: #303133; margin-bottom: 4px;">效率指数</div>
                        <div style="font-size: 13px; color: #606266; line-height: 1.5;">
                            衡量科室资源利用效率。计算公式：<br>
                            <code style="background: #ecf5ff; padding: 2px 4px; border-radius: 3px;">效率指数 = 贡献指数 / (床位占比 × 人员占比)</code>
                        </div>
                    </div>
                    <div class="term-item" style="background: #f5f7fa; padding: 12px; border-radius: 6px; border-left: 3px solid #e6a23c;">
                        <div style="font-weight: 600; color: #303133; margin-bottom: 4px;">收益率</div>
                        <div style="font-size: 13px; color: #606266; line-height: 1.5;">
                            医保支付占结算金额的比例。<br>
                            <code style="background: #ecf5ff; padding: 2px 4px; border-radius: 3px;">收益率 = 医保支付 / 结算金额 × 100%</code>
                        </div>
                    </div>
                    <div class="term-item" style="background: #f5f7fa; padding: 12px; border-radius: 6px; border-left: 3px solid #909399;">
                        <div style="font-weight: 600; color: #303133; margin-bottom: 4px;">均次结算金额</div>
                        <div style="font-size: 13px; color: #606266; line-height: 1.5;">
                            每个结算人次平均产生的结算金额。<br>
                            <code style="background: #ecf5ff; padding: 2px 4px; border-radius: 3px;">均次 = 总结算金额 / 结算人次</code>
                        </div>
                    </div>
                </div>
            </div>

            <!-- 效率等级阈值说明 -->
            <div class="explanation-block" style="margin-bottom: 20px;">
                <h3 style="color: #409eff; font-size: 15px; margin-bottom: 12px;">🎯 效率等级划分标准</h3>
                <div class="threshold-box" style="background: linear-gradient(135deg, #f5f7fa 0%, #ecf5ff 100%); padding: 16px; border-radius: 8px;">
                    <div style="display: flex; flex-wrap: wrap; gap: 16px; margin-bottom: 12px;">
                        <div style="flex: 1; min-width: 200px;">
                            <div style="display: flex; align-items: center; gap: 8px; margin-bottom: 6px;">
                                <span style="background: #67c23a; color: white; padding: 2px 10px; border-radius: 4px; font-size: 12px;">高效</span>
                                <span style="color: #303133; font-weight: 500;">效率指数 &gt; 1.2</span>
                            </div>
                            <div style="font-size: 13px; color: #606266;">资源利用效率高于平均水平，可作为标杆科室</div>
                        </div>
                        <div style="flex: 1; min-width: 200px;">
                            <div style="display: flex; align-items: center; gap: 8px; margin-bottom: 6px;">
                                <span style="background: #409eff; color: white; padding: 2px 10px; border-radius: 4px; font-size: 12px;">正常</span>
                                <span style="color: #303133; font-weight: 500;">0.8 ≤ 效率指数 ≤ 1.2</span>
                            </div>
                            <div style="font-size: 13px; color: #606266;">资源利用效率处于正常范围</div>
                        </div>
                        <div style="flex: 1; min-width: 200px;">
                            <div style="display: flex; align-items: center; gap: 8px; margin-bottom: 6px;">
                                <span style="background: #f56c6c; color: white; padding: 2px 10px; border-radius: 4px; font-size: 12px;">低效</span>
                                <span style="color: #303133; font-weight: 500;">效率指数 &lt; 0.8</span>
                            </div>
                            <div style="font-size: 13px; color: #606266;">资源利用效率低于平均水平，需要重点关注</div>
                        </div>
                    </div>
                    <div style="font-size: 12px; color: #909399; padding-top: 8px; border-top: 1px dashed #dcdfe6;">
                        <strong>阈值依据：</strong>效率指数反映科室资源（床位、人员）占比与收益贡献占比的比值。当效率指数=1时，表示科室的资源占比与收益贡献占比相当；&gt;1表示高效利用，&lt;1表示低效利用。0.8和1.2阈值参考行业标准，用于识别显著偏离正常范围的科室。
                    </div>
                </div>
            </div>

            <!-- 图表阅读指南 -->
            <div class="explanation-block" style="margin-bottom: 20px;">
                <h3 style="color: #409eff; font-size: 15px; margin-bottom: 12px;">📈 图表阅读指南</h3>
                <div class="chart-guide" style="display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 12px;">
                    <div class="guide-item" style="background: #f5f7fa; padding: 12px; border-radius: 6px;">
                        <div style="font-weight: 600; color: #303133; margin-bottom: 6px;">1️⃣ 科室收益贡献指数柱状图</div>
                        <div style="font-size: 13px; color: #606266; line-height: 1.5;">
                            展示各科室收益贡献指数的排名。颜色区分效率等级（绿=高效，蓝=正常，红=低效）。<br>
                            <strong>阅读建议：</strong>数值越高表示该科室对全院收益贡献越大
                        </div>
                    </div>
                    <div class="guide-item" style="background: #f5f7fa; padding: 12px; border-radius: 6px;">
                        <div style="font-weight: 600; color: #303133; margin-bottom: 6px;">2️⃣ 效率指数散点图</div>
                        <div style="font-size: 13px; color: #606266; line-height: 1.5;">
                            X轴为收益贡献指数，Y轴为效率指数。右上角科室为"高贡献+高效率"。<br>
                            <strong>阅读建议：</strong>位于对角线右上方为优质科室，左下方需重点关注
                        </div>
                    </div>
                    <div class="guide-item" style="background: #f5f7fa; padding: 12px; border-radius: 6px;">
                        <div style="font-weight: 600; color: #303133; margin-bottom: 6px;">3️⃣ 收益率对比折线图</div>
                        <div style="font-size: 13px; color: #606266; line-height: 1.5;">
                            展示各科室医保支付占总结算金额的比例（收益率）。<br>
                            <strong>阅读建议：</strong>收益率越高表示医保结算效率越好，但需结合业务特点分析
                        </div>
                    </div>
                    <div class="guide-item" style="background: #f5f7fa; padding: 12px; border-radius: 6px;">
                        <div style="font-weight: 600; color: #303133; margin-bottom: 6px;">4️⃣ 科室收益分布饼图</div>
                        <div style="font-size: 13px; color: #606266; line-height: 1.5;">
                            展示各科室结算金额占全院的比例分布。<br>
                            <strong>阅读建议：</strong>可识别主要收益来源科室，辅助资源配置决策
                        </div>
                    </div>
                </div>
            </div>

            <!-- 数据来源和口径说明 -->
            <div class="explanation-block">
                <h3 style="color: #409eff; font-size: 15px; margin-bottom: 12px;">📋 数据来源与口径说明</h3>
                <div class="data-source-box" style="background: #f5f7fa; padding: 16px; border-radius: 8px;">
                    <div style="font-size: 13px; color: #606266; line-height: 1.8;">
                        <p style="margin-bottom: 8px;"><strong>数据来源：</strong></p>
                        <ul style="margin-left: 20px; margin-bottom: 12px;">
                            <li>结算数据来源于医保结算明细表（CSV格式）</li>
                            <li>科室资源配置数据（床位数、人员数）来源于 department_resources.csv</li>
                        </ul>
                        <p style="margin-bottom: 8px;"><strong>计算口径：</strong></p>
                        <ul style="margin-left: 20px; margin-bottom: 12px;">
                            <li><strong>结算金额：</strong>指该科室发生的所有医保结算金额合计</li>
                            <li><strong>医保支付：</strong>指医保基金实际支付金额</li>
                            <li><strong>患者自付：</strong>指患者个人负担金额（含起付线和自付比例）</li>
                            <li><strong>DRG组：</strong>按疾病诊断相关分组编码统计</li>
                            <li><strong>住院/门诊：</strong>按结算记录的类型标记区分</li>
                        </ul>
                        <p style="margin-bottom: 8px;"><strong>注意事项：</strong></p>
                        <ul style="margin-left: 20px;">
                            <li>本报告数据为模拟示例数据，实际使用时请替换真实数据</li>
                            <li>效率指数受科室业务特点影响（如急诊科、ICU等特殊科室需单独分析）</li>
                            <li>建议结合科室业务定位和发展阶段综合评估</li>
                        </ul>
                    </div>
                </div>
            </div>
        </div>

        <div class="data-table">
            <h3>科室详细指标</h3>
            <table id="data-table">
                <thead>
                    <tr>
                        <th>排名</th>
                        <th>科室名称</th>
                        <th>效率等级</th>
                        <th>贡献指数</th>
                        <th>收益率(%)</th>
                        <th>总结算金额</th>
                        <th>均次结算</th>
                        <th>结算人次</th>
                        <th>床位数</th>
                        <th>人员数</th>
                        <th>收入排名</th>
                        <th>效率排名</th>
                    </tr>
                </thead>
                <tbody id="table-body">
                </tbody>
            </table>
        </div>

        <div class="footer">
            <p>科室收益贡献指数计算机 | 数据仅供参考，请以实际业务数据为准</p>
        </div>
    </div>

    <script>
        // 数据
        const departments = {departments_json};
        const contributionValues = {contribution_values_json};
        const scatterData = {scatter_data_json};
        const marginRates = {margin_rates_json};
        const pieData = {pie_data_json};
        const tableData = {table_data_json};
        const trendData = {trend_data_json};
        const drgData = {drg_data_json};

        // 设置生成时间
        document.getElementById('generated-time').textContent = new Date().toLocaleString('zh-CN');

        // 图表颜色
        const lowColor = '{low_efficiency_color}';
        const highColor = '{high_efficiency_color}';
        const normalColor = '{normal_color}';

        // 渲染表格
        function renderTable(data) {{
            const tbody = document.getElementById('table-body');
            tbody.innerHTML = '';
            data.forEach(row => {{
                const tr = document.createElement('tr');
                let tagClass = row.is_high_efficiency ? 'high' : (row.is_low_efficiency ? 'low' : 'normal');
                let tagText = row.is_high_efficiency ? '高效' : (row.is_low_efficiency ? '低效' : '正常');
                tr.innerHTML = `
                    <td>${{row.rank}}</td>
                    <td><strong>${{row.department}}</strong></td>
                    <td><span class="tag ${{tagClass}}">${{tagText}}</span></td>
                    <td>${{row.contribution_index.toFixed(2)}}</td>
                    <td>${{row.margin_rate.toFixed(2)}}%</td>
                    <td>${{row.total_settlement.toLocaleString()}}</td>
                    <td>${{row.avg_settlement.toLocaleString()}}</td>
                    <td>${{row.settlement_count}}</td>
                    <td>${{row.beds}}</td>
                    <td>${{row.staff}}</td>
                    <td>${{row.revenue_rank}}</td>
                    <td>${{row.efficiency_rank}}</td>
                `;
                tbody.appendChild(tr);
            }});
        }}

        // 筛选功能
        function filterTable() {{
            const filterValue = document.getElementById('efficiency-filter').value;
            let filtered = tableData;
            if (filterValue === 'high') {{
                filtered = tableData.filter(d => d.is_high_efficiency);
            }} else if (filterValue === 'low') {{
                filtered = tableData.filter(d => d.is_low_efficiency);
            }} else if (filterValue === 'normal') {{
                filtered = tableData.filter(d => !d.is_high_efficiency && !d.is_low_efficiency);
            }}
            renderTable(filtered);
        }}

        // 排序功能
        function sortTable() {{
            const sortBy = document.getElementById('sort-by').value;
            let sorted = [...tableData];
            switch(sortBy) {{
                case 'rank': sorted.sort((a, b) => a.rank - b.rank); break;
                case 'contribution': sorted.sort((a, b) => b.contribution_index - a.contribution_index); break;
                case 'revenue_rank': sorted.sort((a, b) => a.revenue_rank - b.revenue_rank); break;
                case 'efficiency_rank': sorted.sort((a, b) => a.efficiency_rank - b.efficiency_rank); break;
                case 'margin_rank': sorted.sort((a, b) => a.margin_rank - b.margin_rank); break;
            }}
            renderTable(sorted);
        }}

        // 初始化表格
        renderTable(tableData);

        // 图表1: 收益贡献指数柱状图
        const chartContribution = echarts.init(document.getElementById('chart-contribution'));
        const barColor = tableData.map(d => d.is_high_efficiency ? highColor : (d.is_low_efficiency ? lowColor : normalColor));
        chartContribution.setOption({{
            tooltip: {{ trigger: 'axis', axisPointer: {{ type: 'shadow' }} }},
            grid: {{ left: '3%', right: '4%', bottom: '3%', containLabel: true }},
            xAxis: {{
                type: 'category',
                data: departments,
                axisLabel: {{ rotate: 45, fontSize: 11 }}
            }},
            yAxis: {{ type: 'value', name: '贡献指数' }},
            series: [{{
                name: '收益贡献指数',
                type: 'bar',
                data: contributionValues,
                itemStyle: {{
                    color: function(params) {{
                        return barColor[params.dataIndex];
                    }},
                    borderRadius: [4, 4, 0, 0]
                }},
                label: {{ show: true, position: 'top', fontSize: 10 }}
            }}]
        }});

        // 图表2: 效率指数散点图
        const chartScatter = echarts.init(document.getElementById('chart-scatter'));
        chartScatter.setOption({{
            tooltip: {{
                trigger: 'item',
                formatter: function(params) {{
                    return params.data.name + '<br/>' +
                           '收益贡献指数: ' + params.data.value[0].toFixed(2) + '<br/>' +
                           '效率指数: ' + params.data.value[1].toFixed(2);
                }}
            }},
            grid: {{ left: '3%', right: '10%', bottom: '3%', containLabel: true }},
            xAxis: {{ type: 'value', name: '收益贡献指数', min: 0 }},
            yAxis: {{ type: 'value', name: '效率指数', min: 0 }},
            series: [{{
                type: 'scatter',
                symbolSize: 15,
                data: scatterData.map(d => ({{
                    name: d.name,
                    value: d.value,
                    itemStyle: {{
                        color: d.is_high_efficiency ? highColor : (d.is_low_efficiency ? lowColor : normalColor)
                    }}
                }}))
            }}]
        }});

        // 图表3: 收益率对比
        const chartMargin = echarts.init(document.getElementById('chart-margin'));
        chartMargin.setOption({{
            tooltip: {{ trigger: 'axis' }},
            grid: {{ left: '3%', right: '4%', bottom: '3%', containLabel: true }},
            xAxis: {{
                type: 'category',
                data: departments,
                axisLabel: {{ rotate: 45, fontSize: 11 }}
            }},
            yAxis: {{ type: 'value', name: '收益率(%)' }},
            series: [{{
                name: '收益率',
                type: 'line',
                data: marginRates,
                smooth: true,
                itemStyle: {{ color: '#409eff' }},
                areaStyle: {{ color: 'rgba(64, 158, 255, 0.1)' }},
                label: {{ show: true, position: 'top', fontSize: 10, formatter: '{{c}}%' }}
            }}]
        }});

        // 图表4: 收益分布饼图
        const chartPie = echarts.init(document.getElementById('chart-pie'));
        chartPie.setOption({{
            tooltip: {{ trigger: 'item', formatter: '{{b}}: {{c}} ({{d}}%)' }},
            legend: {{ orient: 'vertical', right: '5%', top: 'center' }},
            series: [{{
                name: '收益分布',
                type: 'pie',
                radius: ['40%', '70%'],
                center: ['35%', '50%'],
                avoidLabelOverlap: false,
                itemStyle: {{
                    borderRadius: 6,
                    borderColor: '#fff',
                    borderWidth: 2
                }},
                label: {{ show: false }},
                emphasis: {{
                    label: {{ show: true, fontSize: 14, fontWeight: 'bold' }}
                }},
                data: pieData
            }}]
        }});

        // 响应式调整
        window.addEventListener('resize', function() {{
            chartContribution.resize();
            chartScatter.resize();
            chartMargin.resize();
            chartPie.resize();
            if (trendData) {{
                chartTrend.resize();
            }}
            if (drgData) {{
                chartDrgSettlement.resize();
                chartDrgCount.resize();
            }}
        }});

        // 趋势图表初始化
        if (trendData) {{
            const chartTrend = echarts.init(document.getElementById('chart-trend'));
            const trendSeries = trendData.series.map(s => {{
                return {{
                    ...s,
                    smooth: true,
                    lineStyle: {{ width: 2 }},
                    areaStyle: {{ opacity: 0.1 }},
                    emphasis: {{ focus: 'series' }}
                }};
            }});
            chartTrend.setOption({{
                tooltip: {{
                    trigger: 'axis',
                    axisPointer: {{ type: 'cross' }}
                }},
                legend: {{
                    data: trendData.departments,
                    textStyle: {{ fontSize: 11 }},
                    top: 10
                }},
                grid: {{
                    left: '3%',
                    right: '4%',
                    bottom: '15%',
                    top: 50,
                    containLabel: true
                }},
                xAxis: {{
                    type: 'category',
                    boundaryGap: false,
                    data: trendData.months,
                    axisLabel: {{ rotate: 0, fontSize: 11 }}
                }},
                yAxis: {{
                    type: 'value',
                    name: '结算金额',
                    axisLabel: {{
                        formatter: function(value) {{
                            return (value / 10000).toFixed(1) + '万';
                        }}
                    }}
                }},
                series: trendSeries
            }});
        }}

        // DRG图表初始化
        if (drgData) {{
            // DRG结算金额柱状图
            const chartDrgSettlement = echarts.init(document.getElementById('chart-drg-settlement'));
            chartDrgSettlement.setOption({{
                tooltip: {{ trigger: 'axis', axisPointer: {{ type: 'shadow' }} }},
                grid: {{ left: '3%', right: '4%', bottom: '3%', containLabel: true }},
                xAxis: {{
                    type: 'category',
                    data: drgData.drg_names,
                    axisLabel: {{ rotate: 45, fontSize: 10 }}
                }},
                yAxis: {{
                    type: 'value',
                    name: '结算金额',
                    axisLabel: {{
                        formatter: function(value) {{
                            return (value / 10000).toFixed(1) + '万';
                        }}
                    }}
                }},
                series: [{{
                    name: '结算金额',
                    type: 'bar',
                    data: drgData.settlement_values,
                    itemStyle: {{
                        color: '#409eff',
                        borderRadius: [4, 4, 0, 0]
                    }},
                    label: {{ show: true, position: 'top', fontSize: 9, formatter: function(p) {{ return (p.value / 10000).toFixed(1) + '万'; }} }}
                }}]
            }});

            // DRG结算人次分布
            const chartDrgCount = echarts.init(document.getElementById('chart-drg-count'));
            chartDrgCount.setOption({{
                tooltip: {{ trigger: 'axis', axisPointer: {{ type: 'shadow' }} }},
                grid: {{ left: '3%', right: '4%', bottom: '3%', containLabel: true }},
                xAxis: {{
                    type: 'category',
                    data: drgData.drg_names,
                    axisLabel: {{ rotate: 45, fontSize: 10 }}
                }},
                yAxis: {{ type: 'value', name: '结算人次' }},
                series: [{{
                    name: '结算人次',
                    type: 'bar',
                    data: drgData.count_values,
                    itemStyle: {{
                        color: '#67c23a',
                        borderRadius: [4, 4, 0, 0]
                    }},
                    label: {{ show: true, position: 'top', fontSize: 9 }}
                }}]
            }});

            // DRG表格渲染
            const drgTableBody = document.getElementById('drg-table-body');
            if (drgTableBody) {{
                drgTableBody.innerHTML = '';
                for (let i = 0; i < drgData.drg_names.length; i++) {{
                    const tr = document.createElement('tr');
                    tr.innerHTML = `
                        <td><strong>${{drgData.drg_names[i]}}</strong></td>
                        <td>${{drgData.settlement_values[i].toLocaleString()}}</td>
                        <td>${{drgData.insurance_values[i].toLocaleString()}}</td>
                        <td>${{drgData.avg_values[i] > 0 ? (drgData.settlement_values[i] - drgData.insurance_values[i]).toLocaleString() : 0}}</td>
                        <td>${{drgData.count_values[i]}}</td>
                        <td>${{drgData.avg_values[i].toLocaleString()}}</td>
                        <td>${{drgData.dept_count_values[i]}}</td>
                    `;
                    drgTableBody.appendChild(tr);
                }}
            }}
        }}
    </script>
</body>
</html>"""
    return html
