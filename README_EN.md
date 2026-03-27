# Department Revenue Contribution Index Calculator

Calculates the marginal revenue contribution index for each department from medical insurance settlement data, identifies low-efficiency and high-efficiency revenue-generating departments, and generates department revenue contribution rankings with HTML visualization reports. Helps hospital directors and medical insurance offices quantify department performance and optimize resource allocation.

## Features

- **Data Reading**: Supports CSV format medical insurance settlement data, auto-detects encoding (UTF-8/GBK)
- **Department Aggregation**: Automatically aggregates settlement data by department, calculates summary statistics
- **Revenue Contribution Index**: Calculates base revenue contribution index and efficiency index, identifies low/high efficiency departments
- **Multi-dimensional Ranking**: Four-dimensional matrix including overall ranking, revenue ranking, efficiency ranking, and profit margin ranking
- **Data Quality Check**: Missing rate, negative amount, and outlier detection
- **DRG Group Analysis**: Analyzes department revenue structure by DRG group dimension
- **Time Series Trend Analysis**: Calculates monthly revenue trends and seasonal fluctuations by department
- **Root Cause Analysis**: Analyzes reasons for low-efficiency departments and provides improvement suggestions
- **HTML Visualization Report**: ECharts interactive charts
- **CSV Export**: Structured ranking data and alert data export

## Project Structure

```
dept-revenue-indexer/
├── .gitignore
├── README.md
├── README_EN.md
├── buymeacoffee.png
├── requirements.txt
├── .env.example
├── data/
│   ├── sample_settlement.csv       # Sample settlement data
│   └── department_resources.csv      # Department resource allocation
└── src/
    ├── models.py                    # Data model definitions
    ├── config.py                   # Configuration parameters
    ├── data_loader.py              # Data loading module
    ├── aggregator.py               # Department aggregation module
    ├── contribution.py             # Revenue contribution index calculation
    ├── ranker.py                   # Ranking and classification
    ├── data_quality.py             # Data quality check
    ├── trend_analyzer.py           # Time series trend analysis
    ├── drg_analyzer.py             # DRG group analysis
    ├── root_cause.py               # Root cause analysis
    ├── advanced_model.py            # Advanced efficiency model
    ├── csv_exporter.py             # CSV export
    ├── report_generator.py         # HTML report generation
    ├── analyzer.py                 # Main analysis module
    ├── logger.py                   # Logging configuration
    └── main.py                     # CLI entry point
```

## Quick Start

### 5-Step Setup

1. **Install dependencies**: `pip install -r requirements.txt`
2. **Prepare data**: Prepare settlement data CSV and department resources CSV (see format below)
3. **Run analysis**: `python main.py --settlement <settlement_data> --resources <resource_data> --output output/`
4. **View report**: Open `output/report.html` to view visualization analysis results
5. **Export data**: `python main.py ... --format csv` to export structured data

### Environment Requirements

- Python 3.9+
- pandas
- matplotlib
- jinja2

### Install Dependencies

```bash
pip install -r requirements.txt
```

### Prepare Data

1. Medical insurance settlement data CSV with fields including:
   - Department name, settlement amount, medical insurance payment, patient out-of-pocket amount
   - Diagnosis category, DRG group, inpatient/outpatient marker

2. Department resource allocation CSV with fields including:
   - Department name, bed count, staff count

### Run Analysis

```bash
# Run with sample data
python main.py \
    --settlement data/sample_settlement.csv \
    --resources data/department_resources.csv \
    --output output/

# Specify output format
python main.py \
    --settlement data/sample_settlement.csv \
    --resources data/department_resources.csv \
    --output output/ \
    --format html,csv,json

# View help
python main.py --help
```

## Example Input/Output

### Example Input: Settlement Data (sample_settlement.csv)

| Department | Settlement Amount | Insurance Payment | Out-of-Pocket | Diagnosis Category | DRG Group | Inpatient/Outpatient |
|------------|-------------------|-------------------|---------------|---------------------|-----------|----------------------|
| Cardiology | 5230.50 | 4184.40 | 1046.10 | Circulatory System | FL25 | Inpatient |
| Orthopedics | 8750.00 | 7000.00 | 1750.00 | Musculoskeletal | IJ39 | Inpatient |
| Respiratory | 4100.80 | 3280.64 | 820.16 | Respiratory System | EJ15 | Inpatient |

### Example Input: Department Resources (department_resources.csv)

| Department | Beds | Staff |
|------------|------|-------|
| Cardiology | 50 | 25 |
| Orthopedics | 40 | 20 |
| Respiratory | 45 | 22 |

### Example Output: Rankings (rankings.csv)

| Department | Revenue Contribution Index | Efficiency Index | Profit Margin | Low Efficiency Flag | Overall Rank |
|------------|---------------------------|------------------|---------------|---------------------|--------------|
| Cardiology | 0.28 | 1.35 | 0.80 | High Efficiency | 1 |
| Orthopedics | 0.25 | 1.10 | 0.80 | Normal | 2 |
| Respiratory | 0.22 | 0.85 | 0.80 | Low Efficiency | 3 |

### Example Output: Alerts (alerts.csv)

| Department | Efficiency Index | Main Issue | Improvement Suggestion |
|------------|------------------|------------|------------------------|
| Respiratory | 0.85 | Low average settlement amount per case | Suggested to optimize patient admission structure |

## FAQ

### Q: What to do if settlement data encoding error occurs?
A: The program automatically detects UTF-8 and GBK encoding. If issues persist, use `iconv` to convert: `iconv -f GBK -t UTF-8 input.csv > output.csv`

### Q: What if department names don't match causing aggregation failure?
A: The program automatically standardizes department names (removes spaces, unifies naming format). If differences remain, check the department name list in logs after data loading.

### Q: What if bed count or staff count data is missing?
A: If department resource allocation is incomplete, the program will use default values (beds=20, staff=10) but will output a warning.

### Q: How to adjust efficiency thresholds?
A: Modify `LOW_EFFICIENCY_THRESHOLD` (default 0.8) and `HIGH_EFFICIENCY_THRESHOLD` (default 1.2) in `src/config.py`.

### Q: Does it support Excel format input?
A: Current version only supports CSV format. Please save as CSV in Excel first, or use `pandas.read_excel()` for conversion.

### Q: Do inpatient and outpatient data need to be analyzed separately?
A: The program calculates by default with mixed data. If separate analysis is needed, prepare separate settlement data for inpatient and outpatient and run separately.

## Output Report Interpretation

### HTML Report Structure

1. **Revenue Contribution Index Bar Chart**: Department revenue contribution index ranking - higher index means greater contribution to hospital revenue
2. **Efficiency Index Scatter Plot**: X-axis is revenue contribution index, Y-axis is efficiency index; departments in upper-right are high-efficiency revenue generators
3. **Profit Margin Radar Chart**: Multi-dimensional comparison of department profit margin, contribution level, and resource utilization efficiency
4. **Revenue Distribution Pie Chart**: Shows proportion of each department's revenue to total hospital revenue
5. **Department Detail Table**: Contains multi-dimensional indicators and rankings for all departments
6. **Low Efficiency Department Alerts**: Lists departments with efficiency index below 0.8 and their improvement suggestions

### Indicator Interpretation

- **Revenue Contribution Index > 0.3**: Indicates the department makes significant contribution to hospital revenue
- **Efficiency Index > 1.2**: High-efficiency revenue-generating department with excellent resource-to-revenue ratio
- **Efficiency Index < 0.8**: Low-efficiency revenue-generating department requiring attention to resource utilization or revenue structure optimization
- **Profit Margin > 0.75**: Normal proportion of medical insurance payment to settlement amount; too high may indicate insufficient self-pay items

## Output Description

### HTML Report

- Department revenue contribution index bar chart
- Efficiency index scatter plot
- Profit margin comparison radar chart
- Revenue distribution pie chart
- Department detail table (multi-dimensional ranking)
- Low efficiency department alerts and improvement suggestions

### CSV Export

- `rankings.csv`: Department multi-dimensional ranking data
- `summary.csv`: Department summary statistics
- `alerts.csv`: Low efficiency department alert data

## Indicator Description

| Indicator | Description |
|-----------|------------|
| Revenue Contribution Index | Weighted value of department settlement amount as proportion of hospital total |
| Efficiency Index | Revenue Contribution Index / Resource proportion (beds x staff) |
| Profit Margin | Department medical insurance payment / Department settlement amount |
| Low Efficiency Threshold | Efficiency Index < 0.8 |
| High Efficiency Threshold | Efficiency Index > 1.2 |

## Configuration

Configurable via `.env` file or command line parameters:

```bash
cp .env.example .env
# Edit .env to fill in configuration
```
