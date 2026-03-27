"""
日志配置模块
提供统一的日志配置和管理功能
"""

import logging
import os
import sys
from typing import Optional


# 默认日志格式
DEFAULT_FORMAT = "%(asctime)s - %(levelname)s - %(name)s - %(message)s"
DEFAULT_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

# 日志级别映射
LOG_LEVEL_MAP = {
    "DEBUG": logging.DEBUG,
    "INFO": logging.INFO,
    "WARNING": logging.WARNING,
    "ERROR": logging.ERROR,
    "CRITICAL": logging.CRITICAL,
}


def get_log_level(level_str: Optional[str] = None) -> int:
    """获取日志级别

    Args:
        level_str: 日志级别字符串（如 "DEBUG", "INFO"）

    Returns:
        logging 模块的日志级别
    """
    if level_str is None:
        # 从环境变量读取
        level_str = os.environ.get("LOG_LEVEL", "INFO").upper()

    return LOG_LEVEL_MAP.get(level_str, logging.INFO)


def setup_logger(
    name: str = "dept_revenue_indexer",
    level: Optional[str] = None,
    log_file: Optional[str] = None,
    format_str: str = DEFAULT_FORMAT,
    date_format: str = DEFAULT_DATE_FORMAT,
) -> logging.Logger:
    """配置日志记录器

    Args:
        name: 日志记录器名称
        level: 日志级别字符串
        log_file: 日志文件路径（可选）
        format_str: 日志格式字符串
        date_format: 日期格式字符串

    Returns:
        配置好的日志记录器
    """
    logger = logging.getLogger(name)
    logger.setLevel(get_log_level(level))

    # 清除已有的处理器
    logger.handlers.clear()

    # 创建格式化器
    formatter = logging.Formatter(format_str, datefmt=date_format)

    # 控制台处理器
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    # 文件处理器（如果指定）
    if log_file:
        file_handler = logging.FileHandler(log_file, encoding="utf-8")
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)

    return logger


def get_logger(name: str) -> logging.Logger:
    """获取日志记录器

    Args:
        name: 日志记录器名称（通常使用 __name__）

    Returns:
        日志记录器
    """
    return logging.getLogger(name)


# 预配置的默认日志记录器
default_logger = setup_logger()
