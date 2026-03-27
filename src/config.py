"""
科室收益贡献指数计算机 - 配置文件
定义数据字段映射和计算参数
"""

# 数据字段映射：标准字段名 -> 常见列名变体
COLUMN_MAPPING = {
    "department": [
        "科室", "科室名", "科室名称", "开单科室", "执行科室",
        "department", "dept_name", "dept", "department_name"
    ],
    "settlement_amount": [
        "结算金额", "总金额", "医疗费用", "费用总额", "发生金额",
        "settlement_amount", "total_amount", "amount", "fee_total"
    ],
    "insurance_payment": [
        "医保支付", "医保支付金额", "报销金额", "统筹支付",
        "insurance_payment", "insurance_pay", "pool_pay"
    ],
    "patient_payment": [
        "患者自付", "自付金额", "自付", "个人负担", "自费金额",
        "patient_payment", "self_payment", "out_of_pocket"
    ],
    "diagnosis": [
        "诊断", "诊断名称", "诊断大类", "疾病诊断", "主要诊断",
        "diagnosis", "diagnosis_name", "main_diagnosis"
    ],
    "surgery": [
        "手术", "手术名称", "手术操作",
        "surgery", "operation", "procedure"
    ],
    "drg_group": [
        "DRG组", "DRG分组", "病组", "DRG", "病组名称",
        "drg_group", "drg", "drg_name"
    ],
    "settlement_type": [
        "结算类型", "就诊类型", "类别", "类型", "门诊住院", "住院/门诊",
        "settlement_type", "visit_type", "type"
    ],
    "bed_count": [
        "床位数", "编制床位", "开放床位",
        "beds", "bed_count"
    ],
    "staff_count": [
        "人员数", "职工人数", "在岗人数",
        "staff", "staff_count"
    ]
}

# 计算参数
CALCULATION_PARAMS = {
    # 效率指数阈值
    "low_efficiency_threshold": 0.8,   # 效率指数 < 0.8 标记为低效
    "high_efficiency_threshold": 1.2,  # 效率指数 > 1.2 标记为高效

    # 加权因子
    "revenue_weight": 0.4,             # 收入贡献权重
    "efficiency_weight": 0.4,          # 效率权重
    "margin_weight": 0.2,              # 收益率权重

    # 高级模型参数
    "bed_utilization_rate": 0.85,      # 预期床位使用率
    "outpatient_weight": 0.3,          # 门诊权重（相对于住院）
    "drg_diversity_weight": 0.1,        # DRG多样性权重

    # 数据质量阈值
    "max_missing_rate": 0.3,           # 最大缺失率（超过则警告）
    "outlier_iqr_multiplier": 1.5,     # IQR方法异常值倍数
}

# 支持的编码格式
SUPPORTED_ENCODINGS = ["utf-8", "gbk", "gb2312", "gb18030", "utf-8-sig"]

# 科室名称标准化规则
DEPARTMENT_STANDARDIZATION = {
    # 常见别名映射
    "心内科": "心血管内科",
    "神内科": "神经内科",
    "消内科": "消化内科",
    "呼内科": "呼吸内科",
    "泌尿外科": "泌尿外科",
    "骨外科": "骨科",
    "普外科": "普通外科",
    "肿瘤科": "肿瘤内科",
    "传染科": "感染科",
    "胸外科": "胸心外科",
    "ICU": "重症医学科",
    "CCU": "心血管重症监护室",
}

# 结算类型映射
SETTLEMENT_TYPE_MAPPING = {
    "门诊": "OUTPATIENT",
    "住院": "INPATIENT",
    "outpatient": "OUTPATIENT",
    "inpatient": "INPATIENT",
    "1": "OUTPATIENT",
    "2": "INPATIENT",
}
