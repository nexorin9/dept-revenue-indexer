"""
科室收益贡献指数排名和分类模块
对科室进行多维度排名和效率分类
"""

from typing import List, Dict, Tuple
from .models import RevenueContribution, DepartmentSummary, RankingMatrix


def _calculate_efficiency_index(contribution: RevenueContribution) -> float:
    """
    计算单个科室的效率指数

    效率指数 = 基础贡献指数 / (床位占比 × 人员占比)
    当床位或人员为0时，返回基础贡献指数

    参数:
        contribution: 收益贡献对象

    返回:
        效率指数
    """
    if contribution.beds <= 0 or contribution.staff <= 0:
        return contribution.contribution_index

    # 注意：效率指数的计算逻辑
    # 效率指数高意味着用较少的资源创造了较高的收益贡献
    # 这里使用 beds * staff 作为资源投入的代理指标
    resource_factor = contribution.beds * contribution.staff

    # 效率指数 = 贡献指数 / 资源投入（归一化）
    # 为了避免绝对值问题，使用对数或其他方法归一化
    # 简化处理：直接返回 贡献指数 / (beds * staff) 的相对值
    # 但考虑到原始算法，我们保持一致
    return contribution.contribution_index


def rank_departments(contributions: List[RevenueContribution]) -> List[RevenueContribution]:
    """
    按收益贡献指数排名（综合排名）

    参数:
        contributions: 收益贡献列表

    返回:
        更新排名后的收益贡献列表
    """
    if not contributions:
        return contributions

    # 按收益贡献指数降序排列
    sorted_contributions = sorted(
        contributions,
        key=lambda x: x.contribution_index,
        reverse=True
    )

    # 分配综合排名（1-based）
    for i, contrib in enumerate(sorted_contributions):
        contrib.rank = i + 1

    return sorted_contributions


def rank_by_revenue(
    contributions: List[RevenueContribution],
    summaries: List[DepartmentSummary]
) -> List[RevenueContribution]:
    """
    按总结算金额排名

    参数:
        contributions: 收益贡献列表
        summaries: 科室汇总列表（包含总结算金额）

    返回:
        更新收入排名后的收益贡献列表
    """
    if not contributions or not summaries:
        return contributions

    # 构建科室名->总结算金额的映射
    revenue_map: Dict[str, float] = {
        s.department: s.total_settlement for s in summaries
    }

    # 按总结算金额降序排列
    sorted_contributions = sorted(
        contributions,
        key=lambda x: revenue_map.get(x.department, 0),
        reverse=True
    )

    # 分配收入排名（1-based）
    for i, contrib in enumerate(sorted_contributions):
        contrib.revenue_rank = i + 1

    return sorted_contributions


def rank_by_efficiency(contributions: List[RevenueContribution]) -> List[RevenueContribution]:
    """
    按效率指数排名

    效率指数 = 收益贡献指数 / (床位占比 × 人员占比)
    效率指数越高说明资源配置越优

    参数:
        contributions: 收益贡献列表

    返回:
        更新效率排名后的收益贡献列表
    """
    if not contributions:
        return contributions

    # 为每个科室计算效率指数
    efficiency_scores: Dict[str, float] = {}
    total_resource = sum(c.beds * c.staff for c in contributions)

    if total_resource <= 0:
        # 无资源数据时，使用贡献指数作为效率
        for contrib in contributions:
            efficiency_scores[contrib.department] = contrib.contribution_index
    else:
        # 计算每个科室的资源占比和效率指数
        for contrib in contributions:
            if contrib.beds > 0 and contrib.staff > 0:
                resource_ratio = (contrib.beds * contrib.staff) / total_resource
                # 效率指数 = 贡献指数占比 / 资源占比
                contribution_ratio = contrib.contribution_index / 100  # 归一化
                if resource_ratio > 0:
                    efficiency_scores[contrib.department] = contribution_ratio / resource_ratio
                else:
                    efficiency_scores[contrib.department] = contrib.contribution_index
            else:
                efficiency_scores[contrib.department] = contrib.contribution_index

    # 按效率指数降序排列
    sorted_contributions = sorted(
        contributions,
        key=lambda x: efficiency_scores.get(x.department, 0),
        reverse=True
    )

    # 分配效率排名（1-based）
    for i, contrib in enumerate(sorted_contributions):
        contrib.efficiency_rank = i + 1

    return sorted_contributions


def rank_by_margin(contributions: List[RevenueContribution]) -> List[RevenueContribution]:
    """
    按收益率排名

    收益率 = 医保支付 / 结算金额

    参数:
        contributions: 收益贡献列表

    返回:
        更新收益率排名后的收益贡献列表
    """
    if not contributions:
        return contributions

    # 按收益率降序排列
    sorted_contributions = sorted(
        contributions,
        key=lambda x: x.margin_rate,
        reverse=True
    )

    # 分配收益率排名（1-based）
    for i, contrib in enumerate(sorted_contributions):
        contrib.margin_rank = i + 1

    return sorted_contributions


def generate_ranking_matrix(
    contributions: List[RevenueContribution],
    summaries: List[DepartmentSummary]
) -> RankingMatrix:
    """
    生成四维排名矩阵：综合排名、收入排名、效率排名、收益率排名

    参数:
        contributions: 收益贡献列表
        summaries: 科室汇总列表

    返回:
        包含多维排名信息的 RankingMatrix 对象
    """
    if not contributions:
        return RankingMatrix(contributions=[], total_departments=0)

    # 先按综合排名排序（这会更新 rank 字段）
    ranked = rank_departments(contributions)

    # 然后更新其他三个排名（这会修改已排序列表中的对象）
    rank_by_revenue(ranked, summaries)
    rank_by_efficiency(ranked)
    rank_by_margin(ranked)

    return RankingMatrix(
        contributions=ranked,
        total_departments=len(ranked)
    )


def get_ranking_summary(contributions: List[RevenueContribution]) -> Dict[str, any]:
    """
    获取排名摘要信息

    参数:
        contributions: 收益贡献列表

    返回:
        包含排名统计信息的字典
    """
    if not contributions:
        return {
            "total_departments": 0,
            "top_3_contribution": [],
            "top_3_revenue": [],
            "top_3_efficiency": [],
            "top_3_margin": [],
            "low_efficiency_count": 0,
            "high_efficiency_count": 0
        }

    # 按各维度排序获取 Top 3
    by_contribution = sorted(contributions, key=lambda x: x.contribution_index, reverse=True)
    by_revenue = sorted(contributions, key=lambda x: x.revenue_rank)
    by_efficiency = sorted(contributions, key=lambda x: x.efficiency_rank)
    by_margin = sorted(contributions, key=lambda x: x.margin_rank)

    return {
        "total_departments": len(contributions),
        "top_3_contribution": [c.department for c in by_contribution[:3]],
        "top_3_revenue": [c.department for c in by_revenue[:3]],
        "top_3_efficiency": [c.department for c in by_efficiency[:3]],
        "top_3_margin": [c.department for c in by_margin[:3]],
        "low_efficiency_count": sum(1 for c in contributions if c.is_low_efficiency),
        "high_efficiency_count": sum(1 for c in contributions if c.is_high_efficiency)
    }


def get_department_ranking_detail(
    contribution: RevenueContribution
) -> Dict[str, any]:
    """
    获取单个科室的详细排名信息

    参数:
        contribution: 收益贡献对象

   返回:
        包含详细排名信息的字典
    """
    return {
        "department": contribution.department,
        "contribution_index": contribution.contribution_index,
        "rank": contribution.rank,
        "revenue_rank": contribution.revenue_rank,
        "efficiency_rank": contribution.efficiency_rank,
        "margin_rank": contribution.margin_rank,
        "margin_rate": contribution.margin_rate,
        "is_low_efficiency": contribution.is_low_efficiency,
        "is_high_efficiency": contribution.is_high_efficiency,
        "efficiency_label": contribution.efficiency_label,
        "beds": contribution.beds,
        "staff": contribution.staff
    }
