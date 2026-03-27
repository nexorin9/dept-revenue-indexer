# 科室收益贡献指数计算机

从医保结算数据分层计算每个科室的边际收益贡献指数，识别低效创收和高效创收科室，生成科室收益贡献排行榜和 HTML 可视化报告。帮助院长和医保办量化科室绩效，优化资源配置。

## 功能特性

- **数据读取**：支持 CSV 格式医保结算数据，自动检测编码（UTF-8/GBK）
- **科室聚合**：按科室自动聚合结算数据，计算汇总统计
- **收益贡献指数**：计算基础收益贡献指数和效率指数，识别低效/高效科室
- **多维排名**：综合排名、收入排名、效率排名、收益率排名四维矩阵
- **数据质量检查**：缺失率、负数金额、异常值检测
- **DRG 病组分析**：按 DRG 病组维度分析科室收益结构
- **时序趋势分析**：计算科室收益月度趋势和季节性波动
- **根因分析**：低效科室原因分析，提供改进建议
- **HTML 可视化报告**：ECharts 交互式图表
- **CSV 导出**：结构化排名数据和告警数据导出

## 项目结构

```
dept-revenue-indexer/
├── .gitignore
├── README.md
├── buymeacoffee.png
├── requirements.txt
├── .env.example
├── data/
│   ├── sample_settlement.csv       # 示例结算数据
│   └── department_resources.csv    # 科室资源配置
└── src/
    ├── models.py                   # 数据模型定义
    ├── config.py                   # 配置参数
    ├── data_loader.py              # 数据读取模块
    ├── aggregator.py               # 科室汇总模块
    ├── contribution.py             # 收益贡献指数计算
    ├── ranker.py                   # 排名和分类
    ├── data_quality.py             # 数据质量检查
    ├── trend_analyzer.py           # 时序趋势分析
    ├── drg_analyzer.py             # DRG 病组分析
    ├── root_cause.py               # 根因分析
    ├── advanced_model.py           # 高级效率模型
    ├── csv_exporter.py             # CSV 导出
    ├── report_generator.py         # HTML 报告生成
    ├── analyzer.py                 # 主分析模块
    ├── logger.py                   # 日志配置
    └── main.py                     # CLI 入口
```

## 快速开始

### 5步上手

1. **安装依赖**：`pip install -r requirements.txt`
2. **准备数据**：准备结算数据 CSV 和科室资源 CSV（格式见下方示例）
3. **运行分析**：`python main.py --settlement <结算数据> --resources <资源配置> --output output/`
4. **查看报告**：打开 `output/report.html` 查看可视化分析结果
5. **导出数据**：`python main.py ... --format csv` 导出结构化数据

### 环境要求

- Python 3.9+
- pandas
- matplotlib
- jinja2

### 安装依赖

```bash
pip install -r requirements.txt
```

### 准备数据

1. 医保结算数据 CSV，字段包含：
   - 科室名、结算金额、医保支付金额、患者自付金额
   - 诊断大类、DRG 组、住院/门诊标记

2. 科室资源配置 CSV，字段包含：
   - 科室名、床位数、人员数

### 运行分析

```bash
# 使用示例数据运行
python main.py \
    --settlement data/sample_settlement.csv \
    --resources data/department_resources.csv \
    --output output/

# 指定输出格式
python main.py \
    --settlement data/sample_settlement.csv \
    --resources data/department_resources.csv \
    --output output/ \
    --format html,csv,json

# 查看帮助
python main.py --help
```

## 示例输入输出

### 示例输入：结算数据 (sample_settlement.csv)

| 科室名 | 结算金额 | 医保支付 | 自付金额 | 诊断大类 | DRG组 | 住院/门诊 |
|--------|----------|----------|----------|----------|-------|-----------|
| 心内科 | 5230.50 | 4184.40 | 1046.10 | 循环系统 | FL25 | 住院 |
| 骨科 | 8750.00 | 7000.00 | 1750.00 | 肌肉骨骼 | IJ39 | 住院 |
| 呼吸科 | 4100.80 | 3280.64 | 820.16 | 呼吸系统 | EJ15 | 住院 |

### 示例输入：科室资源 (department_resources.csv)

| 科室名 | 床位数 | 人员数 |
|--------|--------|--------|
| 心内科 | 50 | 25 |
| 骨科 | 40 | 20 |
| 呼吸科 | 45 | 22 |

### 示例输出：排名数据 (rankings.csv)

| 科室名 | 收益贡献指数 | 效率指数 | 收益率 | 低效标记 | 综合排名 |
|--------|-------------|----------|--------|----------|----------|
| 心内科 | 0.28 | 1.35 | 0.80 | 高效 | 1 |
| 骨科 | 0.25 | 1.10 | 0.80 | 正常 | 2 |
| 呼吸科 | 0.22 | 0.85 | 0.80 | 低效 | 3 |

### 示例输出：告警数据 (alerts.csv)

| 科室名 | 效率指数 | 主要问题 | 改进建议 |
|--------|----------|----------|----------|
| 呼吸科 | 0.85 | 均次结算金额偏低 | 建议优化收治结构 |

## 常见问题

### Q: 结算数据编码报错怎么办？
A: 程序自动检测 UTF-8 和 GBK 编码，如仍有问题，可使用 `iconv` 转换：`iconv -f GBK -t UTF-8 input.csv > output.csv`

### Q: 科室名不一致导致聚合失败？
A: 程序会自动标准化科室名（去除空格、统一命名格式）。如仍有差异，可在加载数据后检查日志中的科室名列表。

### Q: 缺少床位数或人员数数据？
A: 如科室资源配置不完整，程序会使用默认值（床位数=20，人员数=10），但会输出警告提示。

### Q: 如何调整效率阈值？
A: 可在 `src/config.py` 中修改 `LOW_EFFICIENCY_THRESHOLD`（默认0.8）和 `HIGH_EFFICIENCY_THRESHOLD`（默认1.2）。

### Q: 支持 Excel 格式输入吗？
A: 当前版本仅支持 CSV 格式。请先用 Excel 另存为 CSV，或使用 `pandas.read_excel()` 自行转换。

### Q: 住院和门诊数据需要分开分析吗？
A: 程序默认混合计算，如需分开分析，可分别准备住院和门诊的结算数据后分别运行。

## 输出报告解读

### HTML 报告结构

1. **收益贡献指数柱状图**：各科室收益贡献指数排名，指数越高表示对全院收益贡献越大
2. **效率指数散点图**：横轴为收益贡献指数，纵轴为效率指数，右上角科室为高效创收科室
3. **收益率雷达图**：多维度对比各科室收益率、贡献度、资源利用效率
4. **收益分布饼图**：展示各科室收益占全院总收入的比例
5. **科室详情表格**：包含所有科室的多维指标和排名
6. **低效科室告警**：列出效率指数低于0.8的科室及其改进建议

### 指标解读

- **收益贡献指数 > 0.3**：表示该科室对全院收益有较大贡献
- **效率指数 > 1.2**：高效创收科室，资源配置与收益产出比优秀
- **效率指数 < 0.8**：低效创收科室，需要关注资源利用或收入结构优化
- **收益率 > 0.75**：医保支付占结算金额比例正常，过高可能存在自费项目偏少

## 输出说明

### HTML 报告

- 科室收益贡献指数柱状图
- 效率指数散点图
- 收益率对比雷达图
- 收益分布饼图
- 科室详情表格（多维排名）
- 低效科室告警和改进建议

### CSV 导出

- `rankings.csv`：科室多维排名数据
- `summary.csv`：科室汇总统计数据
- `alerts.csv`：低效科室告警数据

## 指标说明

| 指标 | 说明 |
|------|------|
| 收益贡献指数 | 科室结算金额占全院比例的加权值 |
| 效率指数 | 收益贡献指数 / 资源占比（床位×人员） |
| 收益率 | 科室医保支付 / 科室结算金额 |
| 低效阈值 | 效率指数 < 0.8 |
| 高效阈值 | 效率指数 > 1.2 |

## 配置

可通过 `.env` 文件或命令行参数配置：

```bash
cp .env.example .env
# 编辑 .env 填写配置
```

---

## 支持作者

如果您觉得这个项目对您有帮助，欢迎打赏支持！
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |