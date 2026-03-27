"""
科室收益贡献指数计算机 - CSV数据读取模块
从医保结算明细CSV文件读取数据，支持多种编码和格式
"""

import csv
import logging
from typing import List, Dict, Optional, Tuple
from pathlib import Path

from .models import SettlementRecord, SettlementType
from .config import (
    COLUMN_MAPPING,
    SUPPORTED_ENCODINGS,
    DEPARTMENT_STANDARDIZATION,
    SETTLEMENT_TYPE_MAPPING,
    CALCULATION_PARAMS,
)

logger = logging.getLogger(__name__)


class DataLoadError(Exception):
    """数据加载异常"""
    pass


def _detect_encoding(file_path: str) -> str:
    """
    自动检测文件编码

    Args:
        file_path: CSV文件路径

    Returns:
        检测到的编码格式

    Raises:
        DataLoadError: 无法检测到有效编码
    """
    for encoding in SUPPORTED_ENCODINGS:
        try:
            with open(file_path, "r", encoding=encoding) as f:
                f.read(1024)  # 尝试读取一小段
            logger.info(f"检测到文件编码: {encoding}")
            return encoding
        except (UnicodeDecodeError, LookupError):
            continue

    raise DataLoadError(f"无法检测到有效编码，支持的格式: {SUPPORTED_ENCODINGS}")


def _find_column_name(headers: List[str], target_field: str) -> Optional[str]:
    """
    在CSV表头中查找对应标准字段的列名

    Args:
        headers: CSV表头列表
        target_field: 标准字段名

    Returns:
        找到的列名，如果未找到返回None
    """
    # 精确匹配（不区分大小写）
    headers_lower = {h.lower().strip(): h for h in headers}

    # 尝试直接匹配
    if target_field.lower() in headers_lower:
        return headers_lower[target_field.lower()]

    # 在映射表中查找可能的列名
    possible_names = COLUMN_MAPPING.get(target_field, [])
    for name in possible_names:
        name_lower = name.lower().strip()
        if name_lower in headers_lower:
            return headers_lower[name_lower]

    return None


def _build_column_mapping(headers: List[str]) -> Dict[str, str]:
    """
    构建CSV列名到标准字段名的映射

    Args:
        headers: CSV表头列表

    Returns:
        {标准字段名: CSV列名} 的映射
    """
    mapping = {}
    for field in COLUMN_MAPPING.keys():
        col_name = _find_column_name(headers, field)
        if col_name:
            mapping[field] = col_name
        else:
            logger.warning(f"未找到字段 '{field}' 对应的列名")

    return mapping


def _standardize_department_name(dept_name: str) -> str:
    """
    标准化科室名称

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


def _parse_settlement_type(value: str) -> SettlementType:
    """
    解析结算类型

    Args:
        value: 原始值

    Returns:
        SettlementType枚举
    """
    if not value:
        return SettlementType.OUTPATIENT  # 默认门诊

    value = str(value).strip()

    # 查找映射
    mapped = SETTLEMENT_TYPE_MAPPING.get(value)
    if mapped:
        return SettlementType[mapped]

    # 模糊匹配
    if "住院" in value or "inpatient" in value.lower():
        return SettlementType.INPATIENT
    elif "门诊" in value or "outpatient" in value.lower():
        return SettlementType.OUTPATIENT

    return SettlementType.OUTPATIENT  # 默认门诊


def _clean_numeric(value: any, field_name: str = "金额") -> float:
    """
    清洗数值字段

    Args:
        value: 原始值
        field_name: 字段名（用于日志）

    Returns:
        清洗后的数值，异常值返回0.0
    """
    if value is None or value == "":
        return 0.0

    try:
        # 转换为字符串后清洗
        str_value = str(value).strip()
        # 移除可能的货币符号和千分位
        str_value = str_value.replace("¥", "").replace(",", "").replace(" ", "")
        return float(str_value)
    except (ValueError, TypeError):
        logger.warning(f"无法解析{field_name}字段值: {value}，使用0.0代替")
        return 0.0


def _validate_record(record: SettlementRecord) -> bool:
    """
    验证单条记录的有效性

    Args:
        record: 结算记录

    Returns:
        记录是否有效
    """
    # 检查结算金额是否为负数
    if record.settlement_amount < 0:
        logger.debug(f"过滤负数结算金额记录: {record.department}, {record.settlement_amount}")
        return False

    # 检查科室名是否为空
    if not record.department or not record.department.strip():
        logger.debug("过滤空科室名记录")
        return False

    return True


def load_settlement_data(csv_path: str) -> List[SettlementRecord]:
    """
    读取医保结算明细CSV文件

    Args:
        csv_path: CSV文件路径

    Returns:
        SettlementRecord列表

    Raises:
        DataLoadError: 文件读取或解析失败
    """
    file_path = Path(csv_path)

    if not file_path.exists():
        raise DataLoadError(f"文件不存在: {csv_path}")

    if not file_path.is_file():
        raise DataLoadError(f"路径不是文件: {csv_path}")

    # 检测编码
    encoding = _detect_encoding(str(file_path))

    # 读取CSV
    try:
        with open(file_path, "r", encoding=encoding, newline="") as f:
            reader = csv.DictReader(f)
            headers = reader.fieldnames

            if not headers:
                raise DataLoadError("CSV文件表头为空")

            logger.info(f"CSV表头: {headers}")

            # 构建列名映射
            column_mapping = _build_column_mapping(headers)

            # 检查必需字段
            required_fields = ["department", "settlement_amount", "insurance_payment"]
            missing_fields = [f for f in required_fields if f not in column_mapping]
            if missing_fields:
                raise DataLoadError(f"缺少必需字段: {missing_fields}")

            # 解析记录
            records = []
            invalid_count = 0

            for row_num, row in enumerate(reader, start=2):  # start=2 因为第1行是表头
                try:
                    # 提取并映射字段值
                    dept = row.get(column_mapping.get("department", ""), "").strip()
                    settlement_amount = _clean_numeric(
                        row.get(column_mapping.get("settlement_amount", ""), 0),
                        "结算金额"
                    )
                    insurance_payment = _clean_numeric(
                        row.get(column_mapping.get("insurance_payment", ""), 0),
                        "医保支付"
                    )
                    patient_payment = _clean_numeric(
                        row.get(column_mapping.get("patient_payment", ""), 0),
                        "患者自付"
                    )

                    # 可选字段
                    diagnosis = row.get(column_mapping.get("diagnosis", ""), "").strip()
                    surgery = row.get(column_mapping.get("surgery", ""), "").strip() or None
                    drg_group = row.get(column_mapping.get("drg_group", ""), "").strip() or "未分组"

                    # 结算类型
                    settlement_type_str = row.get(column_mapping.get("settlement_type", ""), "")
                    settlement_type = _parse_settlement_type(settlement_type_str)

                    # 标准化科室名
                    dept = _standardize_department_name(dept)

                    # 创建记录
                    record = SettlementRecord(
                        department=dept,
                        diagnosis=diagnosis,
                        surgery=surgery,
                        settlement_amount=settlement_amount,
                        insurance_payment=insurance_payment,
                        patient_payment=patient_payment,
                        drg_group=drg_group,
                        settlement_type=settlement_type,
                    )

                    # 验证记录
                    if _validate_record(record):
                        records.append(record)
                    else:
                        invalid_count += 1

                except Exception as e:
                    logger.warning(f"第{row_num}行解析失败: {e}")
                    invalid_count += 1
                    continue

            total_rows = len(records) + invalid_count
            logger.info(f"成功加载 {len(records)} 条记录，共处理 {total_rows} 行，无效记录 {invalid_count} 条")

            if not records:
                raise DataLoadError("没有有效的结算记录")

            return records

    except csv.Error as e:
        raise DataLoadError(f"CSV解析错误: {e}")
    except DataLoadError:
        raise
    except Exception as e:
        raise DataLoadError(f"文件读取失败: {e}")


def load_department_resources(csv_path: str) -> Dict[str, Dict[str, int]]:
    """
    读取科室资源配置CSV文件

    Args:
        csv_path: CSV文件路径

    Returns:
        {科室名: {"beds": 床位数, "staff": 人员数}} 的字典
    """
    file_path = Path(csv_path)

    if not file_path.exists():
        logger.warning(f"科室资源配置文件不存在: {csv_path}，使用默认配置")
        return {}

    encoding = _detect_encoding(str(file_path))

    try:
        with open(file_path, "r", encoding=encoding, newline="") as f:
            reader = csv.DictReader(f)
            headers = reader.fieldnames

            if not headers:
                return {}

            # 查找科室名、床位数、人员数列
            dept_col = _find_column_name(headers, "department")
            beds_col = _find_column_name(headers, "bed_count")
            staff_col = _find_column_name(headers, "staff_count")

            if not dept_col:
                logger.warning("未找到科室名列，使用默认配置")
                return {}

            resources = {}

            for row in reader:
                dept = _standardize_department_name(row.get(dept_col, "").strip())
                if not dept:
                    continue

                beds = 0
                if beds_col:
                    try:
                        beds = int(float(row.get(beds_col, 0)))
                    except (ValueError, TypeError):
                        pass

                staff = 0
                if staff_col:
                    try:
                        staff = int(float(row.get(staff_col, 0)))
                    except (ValueError, TypeError):
                        pass

                resources[dept] = {"beds": beds, "staff": staff}

            logger.info(f"加载了 {len(resources)} 个科室的资源配置")
            return resources

    except Exception as e:
        logger.warning(f"读取科室资源配置失败: {e}，使用默认配置")
        return {}


def get_data_quality_report(records: List[SettlementRecord]) -> Dict[str, any]:
    """
    生成数据质量报告

    Args:
        records: 结算记录列表

    Returns:
        数据质量统计
    """
    if not records:
        return {"total_records": 0, "issues": []}

    total = len(records)
    departments = set(r.department for r in records)
    zero_amount_count = sum(1 for r in records if r.settlement_amount == 0)
    zero_insurance_count = sum(1 for r in records if r.insurance_payment == 0)

    issues = []

    if zero_amount_count / total > CALCULATION_PARAMS.get("max_missing_rate", 0.3):
        issues.append(f"警告: {zero_amount_count} 条记录结算金额为0 ({zero_amount_count/total*100:.1f}%)")

    if zero_insurance_count / total > CALCULATION_PARAMS.get("max_missing_rate", 0.3):
        issues.append(f"警告: {zero_insurance_count} 条记录医保支付为0 ({zero_insurance_count/total*100:.1f}%)")

    return {
        "total_records": total,
        "unique_departments": len(departments),
        "zero_amount_records": zero_amount_count,
        "zero_insurance_records": zero_insurance_count,
        "issues": issues,
    }
