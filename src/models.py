"""
科室收益贡献指数计算机 - 核心数据模型
定义结算记录、科室汇总、收益贡献等数据结构
"""

from dataclasses import dataclass
from typing import Optional, List
from enum import Enum


class SettlementType(Enum):
    """结算类型：门诊或住院"""
    OUTPATIENT = "门诊"
    INPATIENT = "住院"


@dataclass
class SettlementRecord:
    """
    单条医保结算记录
    """
    department: str           # 科室名
    diagnosis: str            # 诊断
    surgery: Optional[str]   # 手术（可选）
    settlement_amount: float # 结算金额
    insurance_payment: float # 医保支付金额
    patient_payment: float   # 患者自付金额
    drg_group: str            # DRG组
    settlement_type: SettlementType  # 住院/门诊标记

    def __post_init__(self):
        """数据验证"""
        if self.settlement_amount < 0:
            raise ValueError(f"结算金额不能为负数: {self.settlement_amount}")
        if not self.department:
            raise ValueError("科室名不能为空")


@dataclass
class DepartmentSummary:
    """
    科室汇总统计数据
    """
    department: str              # 科室名
    total_settlement: float      # 总结算金额
    total_insurance: float       # 总医保支付
    total_patient: float         # 总自付
    settlement_count: int        # 结算人次
    avg_settlement: float        # 均次结算金额
    outpatient_count: int = 0    # 门诊人次
    inpatient_count: int = 0     # 住院人次
    drg_group_count: int = 0     # DRG病组数量
    outpatient_ratio: float = 0.0  # 门诊比例

    @property
    def insurance_rate(self) -> float:
        """医保支付率"""
        if self.total_settlement == 0:
            return 0.0
        return self.total_insurance / self.total_settlement

    @property
    def margin_rate(self) -> float:
        """收益率 = 医保支付 / 结算金额"""
        if self.total_settlement == 0:
            return 0.0
        return self.total_insurance / self.total_settlement


@dataclass
class RevenueContribution:
    """
    科室收益贡献指标
    """
    department: str              # 科室名
    contribution_index: float   # 收益贡献指数
    is_low_efficiency: bool      # 低效标记
    is_high_efficiency: bool     # 高效标记
    margin_rate: float           # 收益率
    revenue_per_hundred_yuan: float  # 百元资产收益（预留）
    rank: int = 0                # 综合排名
    revenue_rank: int = 0        # 收入排名
    efficiency_rank: int = 0     # 效率排名
    margin_rank: int = 0         # 收益率排名
    beds: int = 0                # 床位数
    staff: int = 0               # 人员数

    @property
    def efficiency_label(self) -> str:
        """效率标签"""
        if self.is_high_efficiency:
            return "高效"
        elif self.is_low_efficiency:
            return "低效"
        else:
            return "正常"


@dataclass
class DepartmentResource:
    """
    科室资源配置
    """
    department: str      # 科室名
    beds: int           # 床位数
    staff: int          # 人员数


@dataclass
class RankingMatrix:
    """
    多维排名矩阵
    """
    contributions: List[RevenueContribution]
    total_departments: int

    def get_top_n(self, n: int, by: str = "contribution") -> List[RevenueContribution]:
        """获取 Top N 科室"""
        if by == "contribution":
            sorted_list = sorted(self.contributions, key=lambda x: x.contribution_index, reverse=True)
        elif by == "revenue":
            sorted_list = sorted(self.contributions, key=lambda x: x.margin_rate, reverse=True)
        elif by == "efficiency":
            sorted_list = sorted(self.contributions, key=lambda x: x.is_high_efficiency, reverse=True)
        else:
            sorted_list = self.contributions
        return sorted_list[:n]

    def get_low_efficiency_depts(self) -> List[RevenueContribution]:
        """获取低效科室列表"""
        return [c for c in self.contributions if c.is_low_efficiency]

    def get_high_efficiency_depts(self) -> List[RevenueContribution]:
        """获取高效科室列表"""
        return [c for c in self.contributions if c.is_high_efficiency]
