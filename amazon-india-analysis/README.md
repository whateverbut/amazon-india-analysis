# 亚马逊印度站电商数据分析

> 基于 10 万+ 真实订单数据的全链路电商运营分析，从数据清洗到商业策略输出

**作者：** 夏梓豪（202307050118）
**GitHub：** [whateverbut](https://github.com/whateverbut/amazon-india-analysis)

---

## 项目简介

本项目以亚马逊印度站（Amazon.in）91 天的真实订单数据为基础，完成了从数据清洗、销售诊断、客户价值分层到商业策略输出的完整分析流程。涵盖六大分析模块，最终产出覆盖产品策略、库存管理、精准营销和市场扩张的可量化建议。

### 数据规模
| 指标 | 数值 |
|------|------|
| 原始数据量 | 128,975 条 |
| 清洗后有效数据 | 118,806 条 |
| 时间跨度 | 91 天（2022.03.31 - 2022.06.29） |
| 分析工具 | Python (Pandas / NumPy / Matplotlib / Scikit-learn) |

---

## 核心发现

1. **销售趋势**：4-6 月销售额环比下降 18%，但 AOV 逆势上升 5.9%，呈"量降价升"结构性变化
2. **产品结构**：Set + Kurta 贡献 77% 销售额，Kurta+Set 为最强关联购买组合（851 次共现）
3. **客户分层**：高价值活跃客户占 26.5%（均消费 ₹17,318），流失风险 + 沉睡客户合计占 30.2%
4. **地理格局**：Top 5 州贡献 56% 销售额，30 个州处于低饱和/未开发状态
5. **库存洞察**：大码（3XL-6XL）客单价高出标准码 26%，属于低竞争高回报方向
6. **营销效果**：促销订单平均金额比无促销高 12.3%，促销在拉升量级而非单纯降价

---

## 项目结构

```
amazon-india-analysis/
├── README.md                        # 项目说明（本文件）
├── requirements.txt                 # Python 依赖
├── src/                             # 分析代码（按模块拆分）
│   ├── 01_data_cleaning.py          # 数据清洗
│   ├── 02_sales_diagnosis.py        # 销售诊断分析
│   ├── 03_rfm_analysis.py           # RFM 客户价值分层
│   ├── 04_data_explore.py           # 数据探索
│   ├── 05_product_association.py    # 产品关联分析
│   ├── 06_inventory_analysis.py     # 库存管理分析
│   ├── 07_marketing_strategy.py     # 精准营销策略
│   └── 08_market_expansion.py       # 市场扩张策略
├── notebooks/
│   └── analysis.ipynb               # Jupyter Notebook（完整分析流程）
├── outputs/
│   ├── figures/                     # 可视化图表
│   └── data/                        # 中间数据文件（CSV）
└── report/
    └── 亚马逊印度站销售数据分析与商业策略报告.docx  # 完整分析报告
```

---

## 可视化图表

### 销售诊断
![月度销售趋势](outputs/figures/01_月度销售趋势.png)
![每日销售趋势](outputs/figures/02_每日销售趋势.png)

### 产品分析
![品类销售占比](outputs/figures/03_产品品类分析.png)
![BCG 矩阵](outputs/figures/04_产品BCG矩阵.png)
![关联购买热力图](outputs/figures/05_关联购买热力图.png)

### 地理市场
![地理市场分析](outputs/figures/06_地理市场分析.png)
![城市销售排行](outputs/figures/07_城市销售排行.png)

### 客户分析
![RFM 客户分层](outputs/figures/08_RFM客户分层.png)
![购买时间模式](outputs/figures/09_购买时间模式.png)

### 策略输出
![品类价格分布](outputs/figures/10_品类价格分布.png)
![库存管理分析](outputs/figures/11_库存管理分析.png)
![精准营销](outputs/figures/12_精准营销_时间与促销.png)
![市场扩张](outputs/figures/13_市场扩张策略.png)
![州品类热力图](outputs/figures/14_州品类热力图.png)
![订单状态与渠道](outputs/figures/15_订单状态与渠道分析.png)
![履约与尺码](outputs/figures/16_履约与尺码分析.png)

---

## 运行方式

### 环境要求
- Python 3.9+

### 安装依赖
```bash
pip install -r requirements.txt
```

### 运行分析

**方式一：分模块运行**
```bash
cd src
python 01_data_cleaning.py     # 第一步：数据清洗
python 02_sales_diagnosis.py   # 第二步：销售诊断
python 03_rfm_analysis.py      # 第三步：RFM 分析
# ... 依次执行
```

**方式二：Jupyter Notebook（推荐）**
```bash
cd notebooks
jupyter notebook analysis.ipynb
```

---

## 技术栈

| 工具 | 用途 |
|------|------|
| Python 3.9+ | 主语言 |
| Pandas | 数据处理 |
| NumPy | 数值计算 |
| Matplotlib | 数据可视化 |
| Scikit-learn | 数据标准化（MinMaxScaler） |
| Jupyter Notebook | 交互式分析 |

---

## 数据说明

由于数据涉及版权和隐私，本项目不包含原始数据集。如需复现，请从 Kaggle 下载 [Amazon India Sales Data](https://www.kaggle.com/datasets) 并放置于 `data/` 目录下。

---

## License

MIT
