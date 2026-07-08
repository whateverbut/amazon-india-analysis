"""
=============================================================================
  库存管理改进 - 各地区各产品销量分析代码
=============================================================================
功能概述：
  1. 各地区各产品销量统计与可视化
  2. 销量趋势分析（按月/季度维度）
  3. 销量波动分析（标准差、变异系数 → 识别安全库存需求）
  4. 分地区库存配置建议
  5. 识别需要安全库存的产品（高波动 + 高销量）
  6. 识别可降低库存水平的产品（低波动 + 低销量）

数据源：Amazon India 电商销售数据
关键列说明：
  - Date       : 订单日期
  - Category   : 产品品类（kurta / Top / Set）
  - SKU        : 具体产品编码
  - Qty        : 销售数量
  - Amount     : 销售金额
  - 州          : 发货州（相当于"地区"维度）
  - 城市        : 发货城市
  - 年/月/季度  : 已提取的时间维度字段
  - 利润率      : 订单利润率
  - 订单价值等级: 高价值/中价值/低价值

使用方法：
  1. 修改下方 DATA_PATH 为你的 CSV 文件路径
  2. 运行本脚本，所有结果将输出到控制台 + 保存为 CSV 文件
  3. 图表将保存为 PNG 文件
=============================================================================
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import warnings
import os

warnings.filterwarnings('ignore')

# ============================================================
# 0. 全局配置
# ============================================================
# ---- 数据文件路径（请根据实际位置修改）----
DATA_PATH = "../outputs/data/cleaned_data.csv"

# ---- 输出目录 ----
OUTPUT_DIR = '销量分析结果'
os.makedirs(OUTPUT_DIR, exist_ok=True)

# ---- 中文字体设置（解决 matplotlib 中文显示问题）----
plt.rcParams['font.sans-serif'] = ['SimHei', 'DejaVu Sans', 'Arial Unicode MS']
plt.rcParams['axes.unicode_minus'] = False

# ---- 安全库存判定阈值（可根据业务需要调整）----
CV_THRESHOLD_HIGH = 0.5       # 变异系数高于此值视为"高波动"
CV_THRESHOLD_LOW = 0.3        # 变异系数低于此值视为"低波动"
QTY_PERCENTILE_HIGH = 0.75    # 销量高于 75 分位数视为"高销量"
QTY_PERCENTILE_LOW = 0.25     # 销量低于 25 分位数视为"低销量"
SAFETY_STOCK_FACTOR = 1.5     # 安全库存系数（Z值 × 标准差的近似系数）


# ============================================================
# 1. 数据加载与预处理
# ============================================================
def load_and_preprocess(filepath):
    """
    加载 CSV 数据并进行预处理：
      - 日期格式转换
      - 去除 Qty <= 0 的异常记录
      - 统一州名大小写
      - 填充可能的缺失值
    """
    print("=" * 70)
    print("1. 数据加载与预处理")
    print("=" * 70)

    # ✅ 修复：CSV 文件用 read_csv
    df = pd.read_csv(filepath, encoding='utf-8')

    # 日期列确保为 datetime 类型
    df['Date'] = pd.to_datetime(df['Date'], errors='coerce')

    # 过滤无效销量记录
    df = df[df['Qty'] > 0].copy()

    # 州名统一大写（城市名同理）
    df['州'] = df['州'].str.strip().str.upper()
    df['城市'] = df['城市'].str.strip().str.upper()

    # 如果年/月/季度列缺失，从 Date 中提取
    if '年' not in df.columns or df['年'].isna().all():
        df['年'] = df['Date'].dt.year
    if '月' not in df.columns or df['月'].isna().all():
        df['月'] = df['Date'].dt.month
    if '季度' not in df.columns or df['季度'].isna().all():
        df['季度'] = df['Date'].dt.quarter

    # 生成年月字段，用于趋势分析
    df['年月'] = df['Date'].dt.to_period('M')

    print(f"  数据维度: {df.shape[0]} 行 × {df.shape[1]} 列")
    print(f"  日期范围: {df['Date'].min().date()} ~ {df['Date'].max().date()}")
    print(f"  产品品类: {df['Category'].unique().tolist()}")
    print(f"  地区(州): {df['州'].unique().tolist()}")
    print(f"  SKU数量:  {df['SKU'].nunique()}")
    print()

    return df


# ============================================================
# 2. 各地区各产品销量统计
# ============================================================
def regional_product_sales(df):
    """
    统计各地区各产品的销量和销售额，生成透视表。
    """
    print("=" * 70)
    print("2. 各地区各产品销量统计")
    print("=" * 70)

    # 2.1 按地区 × 产品的销量透视表
    qty_pivot = df.pivot_table(
        values='Qty', index='州', columns='Category',
        aggfunc='sum', fill_value=0, margins=True, margins_name='合计'
    )
    print("\n【各地区各产品销量透视表】")
    print(qty_pivot.to_string())

    # 2.2 按地区 × 产品的销售额透视表
    amount_pivot = df.pivot_table(
        values='Amount', index='州', columns='Category',
        aggfunc='sum', fill_value=0, margins=True, margins_name='合计'
    )
    print("\n【各地区各产品销售额透视表】")
    print(amount_pivot.to_string())

    # 2.3 按 SKU × 地区的销量明细
    sku_region = df.groupby(['州', 'Category', 'SKU'])['Qty'].sum().reset_index()
    sku_region.columns = ['地区', '品类', 'SKU', '销量']
    print("\n【各地区各SKU销量明细】")
    print(sku_region.to_string(index=False))

    # 保存结果
    qty_pivot.to_csv(f'{OUTPUT_DIR}/地区产品销量透视表.csv', encoding='utf-8-sig')
    amount_pivot.to_csv(f'{OUTPUT_DIR}/地区产品销售额透视表.csv', encoding='utf-8-sig')
    sku_region.to_csv(f'{OUTPUT_DIR}/地区SKU销量明细.csv', index=False, encoding='utf-8-sig')

    # 2.4 可视化：各地区各产品销量柱状图
    fig, axes = plt.subplots(1, 2, figsize=(16, 6))

    # 销量柱状图（去掉合计行）
    qty_plot = qty_pivot.drop('合计', errors='ignore').drop(columns='合计', errors='ignore')
    qty_plot.plot(kind='bar', ax=axes[0], rot=45)
    axes[0].set_title('各地区各产品销量')
    axes[0].set_ylabel('销量 (Qty)')
    axes[0].set_xlabel('地区(州)')
    axes[0].legend(title='品类')

    # 销售额柱状图
    amt_plot = amount_pivot.drop('合计', errors='ignore').drop(columns='合计', errors='ignore')
    amt_plot.plot(kind='bar', ax=axes[1], rot=45)
    axes[1].set_title('各地区各产品销售额')
    axes[1].set_ylabel('销售额 (Amount)')
    axes[1].set_xlabel('地区(州)')
    axes[1].legend(title='品类')

    plt.tight_layout()
    plt.savefig(f'{OUTPUT_DIR}/地区产品销量对比.png', dpi=150, bbox_inches='tight')
    plt.close()
    print(f"\n  ✓ 图表已保存: {OUTPUT_DIR}/地区产品销量对比.png")

    return qty_pivot, amount_pivot, sku_region


# ============================================================
# 3. 销量趋势分析（按时间维度）
# ============================================================
def sales_trend_analysis(df):
    """
    按月/季度分析销量趋势，识别增长/下降趋势。
    """
    print("\n" + "=" * 70)
    print("3. 销量趋势分析")
    print("=" * 70)

    # 3.1 按月的整体销量趋势
    monthly = df.groupby('年月').agg(
        总销量=('Qty', 'sum'),
        总销售额=('Amount', 'sum'),
        订单数=('Order ID', 'nunique')
    ).reset_index()
    monthly['年月'] = monthly['年月'].astype(str)
    print("\n【月度销量趋势】")
    print(monthly.to_string(index=False))

    # 3.2 按季度的整体销量趋势
    quarterly = df.groupby(['年', '季度']).agg(
        总销量=('Qty', 'sum'),
        总销售额=('Amount', 'sum'),
        订单数=('Order ID', 'nunique')
    ).reset_index()
    quarterly['年季'] = quarterly['年'].astype(str) + '-Q' + quarterly['季度'].astype(str)
    print("\n【季度销量趋势】")
    print(quarterly.to_string(index=False))

    # 3.3 按地区 × 月的销量趋势
    region_monthly = df.groupby(['州', '年月'])['Qty'].sum().reset_index()
    region_monthly['年月'] = region_monthly['年月'].astype(str)
    print("\n【各地区月度销量趋势】")
    print(region_monthly.to_string(index=False))

    # 3.4 按产品 × 月的销量趋势
    product_monthly = df.groupby(['Category', '年月'])['Qty'].sum().reset_index()
    product_monthly['年月'] = product_monthly['年月'].astype(str)
    print("\n【各产品月度销量趋势】")
    print(product_monthly.to_string(index=False))

    # 保存结果
    monthly.to_csv(f'{OUTPUT_DIR}/月度销量趋势.csv', index=False, encoding='utf-8-sig')
    quarterly.to_csv(f'{OUTPUT_DIR}/季度销量趋势.csv', index=False, encoding='utf-8-sig')
    region_monthly.to_csv(f'{OUTPUT_DIR}/地区月度销量趋势.csv', index=False, encoding='utf-8-sig')

    # 3.5 可视化：趋势折线图（仅当有多个月份时绘制）
    unique_months = df['年月'].nunique()
    if unique_months >= 2:
        fig, axes = plt.subplots(2, 1, figsize=(14, 10))

        # 月度整体趋势
        axes[0].plot(monthly['年月'], monthly['总销量'], marker='o', linewidth=2)
        axes[0].set_title('月度总销量趋势')
        axes[0].set_ylabel('销量')
        axes[0].tick_params(axis='x', rotation=45)
        axes[0].grid(True, alpha=0.3)

        # 各地区月度趋势
        for region in region_monthly['州'].unique():
            rdata = region_monthly[region_monthly['州'] == region]
            axes[1].plot(rdata['年月'], rdata['Qty'], marker='o', label=region)
        axes[1].set_title('各地区月度销量趋势')
        axes[1].set_ylabel('销量')
        axes[1].legend(title='地区')
        axes[1].tick_params(axis='x', rotation=45)
        axes[1].grid(True, alpha=0.3)

        plt.tight_layout()
        plt.savefig(f'{OUTPUT_DIR}/销量趋势图.png', dpi=150, bbox_inches='tight')
        plt.close()
        print(f"\n  ✓ 图表已保存: {OUTPUT_DIR}/销量趋势图.png")
    else:
        print(f"\n  ⚠ 数据仅包含 {unique_months} 个月份，无法绘制趋势图。建议使用更多历史数据。")

    # 3.6 计算环比增长率
    if len(monthly) >= 2:
        monthly['销量环比增长率'] = monthly['总销量'].pct_change()
        monthly['销售额环比增长率'] = monthly['总销售额'].pct_change()
        print("\n【环比增长率】")
        print(monthly[['年月', '总销量', '销量环比增长率', '总销售额', '销售额环比增长率']].to_string(index=False))

    return monthly, quarterly


# ============================================================
# 4. 销量波动分析（标准差、变异系数）
# ============================================================
def volatility_analysis(df):
    """
    分析各产品在各地区的销量波动情况：
      - 计算月度销量的均值、标准差、变异系数(CV)
      - 变异系数 = 标准差 / 均值，反映相对波动程度
      - 高 CV → 需求不稳定 → 需要安全库存
      - 低 CV → 需求稳定 → 可降低库存
    """
    print("\n" + "=" * 70)
    print("4. 销量波动分析")
    print("=" * 70)

    # 4.1 按产品（Category）× 地区 计算月度销量波动
    monthly_detail = df.groupby(['Category', '州', '年月'])['Qty'].sum().reset_index()

    volatility = monthly_detail.groupby(['Category', '州']).agg(
        月均销量=('Qty', 'mean'),
        销量标准差=('Qty', 'std'),
        最大月销量=('Qty', 'max'),
        最小月销量=('Qty', 'min'),
        月份数=('Qty', 'count')
    ).reset_index()

    # 变异系数（CV）= 标准差 / 均值
    volatility['变异系数_CV'] = volatility.apply(
        lambda row: row['销量标准差'] / row['月均销量']
        if row['月均销量'] > 0 else 0, axis=1
    )
    volatility.loc[volatility['月份数'] <= 1, ['销量标准差', '变异系数_CV']] = np.nan

    print("\n【各地区各产品销量波动分析】")
    print(volatility.to_string(index=False))

    # 4.2 按产品（Category）整体的波动
    monthly_product = df.groupby(['Category', '年月'])['Qty'].sum().reset_index()
    vol_product = monthly_product.groupby('Category').agg(
        月均销量=('Qty', 'mean'),
        销量标准差=('Qty', 'std'),
        最大月销量=('Qty', 'max'),
        最小月销量=('Qty', 'min'),
        月份数=('Qty', 'count')
    ).reset_index()
    vol_product['变异系数_CV'] = vol_product.apply(
        lambda row: row['销量标准差'] / row['月均销量'] if row['月均销量'] > 0 else 0, axis=1
    )
    vol_product.loc[vol_product['月份数'] <= 1, ['销量标准差', '变异系数_CV']] = np.nan

    print("\n【各产品整体销量波动分析】")
    print(vol_product.to_string(index=False))

    # 4.3 按 SKU 级别的波动
    monthly_sku = df.groupby(['SKU', 'Category', '年月'])['Qty'].sum().reset_index()
    vol_sku = monthly_sku.groupby(['SKU', 'Category']).agg(
        月均销量=('Qty', 'mean'),
        销量标准差=('Qty', 'std'),
        最大月销量=('Qty', 'max'),
        最小月销量=('Qty', 'min'),
        月份数=('Qty', 'count')
    ).reset_index()
    vol_sku['变异系数_CV'] = vol_sku.apply(
        lambda row: row['销量标准差'] / row['月均销量'] if row['月均销量'] > 0 else 0, axis=1
    )
    vol_sku.loc[vol_sku['月份数'] <= 1, ['销量标准差', '变异系数_CV']] = np.nan

    print("\n【各SKU销量波动分析】")
    print(vol_sku.to_string(index=False))

    # 保存结果
    volatility.to_csv(f'{OUTPUT_DIR}/地区产品波动分析.csv', index=False, encoding='utf-8-sig')
    vol_product.to_csv(f'{OUTPUT_DIR}/产品整体波动分析.csv', index=False, encoding='utf-8-sig')
    vol_sku.to_csv(f'{OUTPUT_DIR}/SKU波动分析.csv', index=False, encoding='utf-8-sig')

    # 4.4 可视化：变异系数对比图
    valid_vol = volatility.dropna(subset=['变异系数_CV'])
    if len(valid_vol) > 0:
        fig, ax = plt.subplots(figsize=(12, 6))
        x_labels = valid_vol['Category'] + ' - ' + valid_vol['州']
        bars = ax.bar(range(len(x_labels)), valid_vol['变异系数_CV'],
                       color=['#e74c3c' if v > CV_THRESHOLD_HIGH
                              else '#2ecc71' if v < CV_THRESHOLD_LOW
                              else '#f39c12' for v in valid_vol['变异系数_CV']])
        ax.set_xticks(range(len(x_labels)))
        ax.set_xticklabels(x_labels, rotation=45, ha='right')
        ax.axhline(y=CV_THRESHOLD_HIGH, color='red', linestyle='--', label=f'高波动阈值(CV={CV_THRESHOLD_HIGH})')
        ax.axhline(y=CV_THRESHOLD_LOW, color='green', linestyle='--', label=f'低波动阈值(CV={CV_THRESHOLD_LOW})')
        ax.set_title('各地区各产品变异系数(CV) — 需求波动性分析')
        ax.set_ylabel('变异系数 (CV)')
        ax.legend()
        plt.tight_layout()
        plt.savefig(f'{OUTPUT_DIR}/变异系数对比图.png', dpi=150, bbox_inches='tight')
        plt.close()
        print(f"\n  ✓ 图表已保存: {OUTPUT_DIR}/变异系数对比图.png")
    else:
        print("\n  ⚠ 数据月份不足，无法计算有效的变异系数，跳过波动可视化。")

    return volatility, vol_product, vol_sku


# ============================================================
# 5. 分地区库存配置建议
# ============================================================
def regional_inventory_recommendation(df, qty_pivot, volatility):
    """
    基于各地区销量占比和波动情况，给出库存配置建议
    """
    print("\n" + "=" * 70)
    print("5. 分地区库存配置建议")
    print("=" * 70)

    # 5.1 计算各地区销量占比
    total_qty = df['Qty'].sum()
    region_share = df.groupby('州')['Qty'].sum().reset_index()
    region_share.columns = ['地区', '总销量']
    region_share['销量占比'] = region_share['总销量'] / total_qty
    region_share['建议库存占比'] = region_share['销量占比']

    # 5.2 考虑波动调整
    region_cv = volatility.groupby('州')['变异系数_CV'].mean().reset_index()
    region_cv.columns = ['地区', '平均变异系数']
    region_rec = region_share.merge(region_cv, on='地区', how='left')

    region_rec['波动调整系数'] = region_rec['平均变异系数'].apply(
        lambda cv: 1.2 if pd.notna(cv) and cv > CV_THRESHOLD_HIGH
        else (0.9 if pd.notna(cv) and cv < CV_THRESHOLD_LOW else 1.0)
    )
    region_rec['调整后库存占比'] = region_rec['建议库存占比'] * region_rec['波动调整系数']
    region_rec['调整后库存占比'] = region_rec['调整后库存占比'] / region_rec['调整后库存占比'].sum()

    print("\n【分地区库存配置建议】")
    print(region_rec.to_string(index=False))

    # 5.3 按地区 × 产品的库存配置
    product_region_share = df.groupby(['州', 'Category'])['Qty'].sum().reset_index()
    product_region_share.columns = ['地区', '品类', '销量']
    product_region_total = df.groupby('州')['Qty'].sum().reset_index()
    product_region_total.columns = ['地区', '地区总销量']
    product_region_share = product_region_share.merge(product_region_total, on='地区')
    product_region_share['地区内品类占比'] = product_region_share['销量'] / product_region_share['地区总销量']

    print("\n【各地区内品类库存占比】")
    print(product_region_share.to_string(index=False))

    # 5.4 建议库存量
    days_in_data = (df['Date'].max() - df['Date'].min()).days + 1
    days_in_data = max(days_in_data, 1)

    region_rec['日均销量'] = region_rec['总销量'] / days_in_data
    region_rec['目标库存天数'] = 30
    region_rec['基础库存量'] = region_rec['日均销量'] * region_rec['目标库存天数']
    region_rec['安全库存量'] = (region_rec['日均销量'] * region_rec['波动调整系数']
                               * region_rec['目标库存天数'] * (SAFETY_STOCK_FACTOR - 1))
    region_rec['建议总库存量'] = region_rec['基础库存量'] + region_rec['安全库存量']

    print("\n【分地区建议库存量（目标30天）】")
    print(region_rec[['地区', '日均销量', '基础库存量', '安全库存量', '建议总库存量']].to_string(index=False))

    # 保存
    region_rec.to_csv(f'{OUTPUT_DIR}/分地区库存配置建议.csv', index=False, encoding='utf-8-sig')
    product_region_share.to_csv(f'{OUTPUT_DIR}/地区品类库存占比.csv', index=False, encoding='utf-8-sig')

    # 可视化
    fig, axes = plt.subplots(1, 2, figsize=(16, 6))
    x = range(len(region_rec))
    width = 0.35
    axes[0].bar([i - width/2 for i in x], region_rec['销量占比'], width, label='销量占比(原始)', color='#3498db')
    axes[0].bar([i + width/2 for i in x], region_rec['调整后库存占比'], width, label='调整后库存占比', color='#e67e22')
    axes[0].set_xticks(x)
    axes[0].set_xticklabels(region_rec['地区'], rotation=45, ha='right')
    axes[0].set_title('各地区库存占比: 销量占比 vs 波动调整后占比')
    axes[0].set_ylabel('占比')
    axes[0].legend()

    axes[1].barh(region_rec['地区'], region_rec['基础库存量'], label='基础库存', color='#2ecc71')
    axes[1].barh(region_rec['地区'], region_rec['安全库存量'], left=region_rec['基础库存量'], label='安全库存', color='#e74c3c')
    axes[1].set_title('各地区建议库存量构成 (30天目标)')
    axes[1].set_xlabel('库存量')
    axes[1].legend()

    plt.tight_layout()
    plt.savefig(f'{OUTPUT_DIR}/库存配置建议图.png', dpi=150, bbox_inches='tight')
    plt.close()
    print(f"\n  ✓ 图表已保存: {OUTPUT_DIR}/库存配置建议图.png")

    return region_rec, product_region_share


# ============================================================
# 6. 识别需要安全库存的产品
# ============================================================
def identify_safety_stock_products(vol_sku, vol_product):
    print("\n" + "=" * 70)
    print("6. 识别需要安全库存的产品")
    print("=" * 70)

    sku_analysis = vol_sku.copy()
    high_qty_threshold = sku_analysis['月均销量'].quantile(QTY_PERCENTILE_HIGH)
    low_qty_threshold = sku_analysis['月均销量'].quantile(QTY_PERCENTILE_LOW)

    print(f"  高销量阈值: {high_qty_threshold:.2f}")
    print(f"  低销量阈值: {low_qty_threshold:.2f}")

    sku_analysis['波动等级'] = sku_analysis['变异系数_CV'].apply(
        lambda cv: '高波动' if pd.notna(cv) and cv > CV_THRESHOLD_HIGH
        else ('低波动' if pd.notna(cv) and cv < CV_THRESHOLD_LOW else '中波动')
    )
    sku_analysis['销量等级'] = sku_analysis['月均销量'].apply(
        lambda q: '高销量' if q > high_qty_threshold else ('低销量' if q < low_qty_threshold else '中销量')
    )

    sku_analysis['需要安全库存'] = sku_analysis.apply(
        lambda row: row['波动等级'] == '高波动' or (row['波动等级'] == '中波动' and row['销量等级'] == '高销量'), axis=1
    )

    LEAD_TIME_MONTHS = 1
    Z_SCORE = 1.65
    sku_analysis['安全库存量'] = sku_analysis.apply(
        lambda row: Z_SCORE * row['销量标准差'] * np.sqrt(LEAD_TIME_MONTHS)
        if row['需要安全库存'] and pd.notna(row['销量标准差']) else 0, axis=1
    )

    safety_stock_items = sku_analysis[sku_analysis['需要安全库存']]
    print(f"\n【需要安全库存的SKU（共 {len(safety_stock_items)} 个）】")
    if len(safety_stock_items) > 0:
        print(safety_stock_items[['SKU', 'Category', '月均销量', '变异系数_CV', '波动等级', '销量等级', '安全库存量']].to_string(index=False))

    # 品类级别
    product_analysis = vol_product.copy()
    if len(product_analysis) > 0:
        high_qty_p = product_analysis['月均销量'].quantile(QTY_PERCENTILE_HIGH)
        low_qty_p = product_analysis['月均销量'].quantile(QTY_PERCENTILE_LOW)
        product_analysis['波动等级'] = product_analysis['变异系数_CV'].apply(
            lambda cv: '高波动' if pd.notna(cv) and cv > CV_THRESHOLD_HIGH
            else ('低波动' if pd.notna(cv) and cv < CV_THRESHOLD_LOW else '中波动')
        )
        product_analysis['销量等级'] = product_analysis['月均销量'].apply(
            lambda q: '高销量' if q > high_qty_p else ('低销量' if q < low_qty_p else '中销量')
        )
        product_analysis['需要安全库存'] = product_analysis.apply(
            lambda row: row['波动等级'] == '高波动' or (row['波动等级'] == '中波动' and row['销量等级'] == '高销量'), axis=1
        )
        product_analysis['安全库存量'] = product_analysis.apply(
            lambda row: Z_SCORE * row['销量标准差'] * np.sqrt(LEAD_TIME_MONTHS)
            if row['需要安全库存'] and pd.notna(row['销量标准差']) else 0, axis=1
        )

    safety_stock_products = product_analysis[product_analysis['需要安全库存']]
    print(f"\n【需要安全库存的品类（共 {len(safety_stock_products)} 个）】")
    if len(safety_stock_products) > 0:
        print(safety_stock_products[['Category', '月均销量', '变异系数_CV', '波动等级', '销量等级', '安全库存量']].to_string(index=False))

    sku_analysis.to_csv(f'{OUTPUT_DIR}/SKU安全库存分析.csv', index=False, encoding='utf-8-sig')
    product_analysis.to_csv(f'{OUTPUT_DIR}/品类安全库存分析.csv', index=False, encoding='utf-8-sig')

    # 四象限图
    valid = sku_analysis.dropna(subset=['变异系数_CV'])
    if len(valid) > 0:
        fig, ax = plt.subplots(figsize=(10, 8))
        colors = {'高波动': '#e74c3c', '中波动': '#f39c12', '低波动': '#2ecc71'}
        for vol_level, color in colors.items():
            subset = valid[valid['波动等级'] == vol_level]
            if len(subset) > 0:
                ax.scatter(subset['月均销量'], subset['变异系数_CV'], c=color, label=vol_level, s=100, alpha=0.7)
        ax.axhline(CV_THRESHOLD_HIGH, c='r', ls='--', alpha=0.5)
        ax.axhline(CV_THRESHOLD_LOW, c='g', ls='--', alpha=0.5)
        ax.axvline(high_qty_threshold, c='r', ls=':', alpha=0.5)
        ax.axvline(low_qty_threshold, c='g', ls=':', alpha=0.5)
        ax.set_title('SKU波动-销量四象限图')
        ax.set_xlabel('月均销量')
        ax.set_ylabel('变异系数')
        ax.legend()
        plt.tight_layout()
        plt.savefig(f'{OUTPUT_DIR}/波动销量四象限图.png', dpi=150, bbox_inches='tight')
        plt.close()
        print(f"\n  ✓ 图表已保存")

    return sku_analysis, product_analysis


# ============================================================
# 7. 识别可降低库存的产品
# ============================================================
def identify_reduce_stock_products(sku_analysis, product_analysis):
    print("\n" + "=" * 70)
    print("7. 识别可降低库存水平的产品")
    print("=" * 70)

    reducible_sku = sku_analysis[(sku_analysis['波动等级'] == '低波动') & (sku_analysis['销量等级'] == '低销量')].copy()
    reducible_sku['建议措施'] = '可降低库存 - 需求稳定且销量低'
    reducible_sku['建议库存天数'] = 15

    print(f"\n【可降低库存的SKU（共 {len(reducible_sku)} 个）】")
    if len(reducible_sku) > 0:
        print(reducible_sku[['SKU', 'Category', '月均销量', '变异系数_CV', '波动等级', '销量等级']].to_string(index=False))

    reducible_product = product_analysis[(product_analysis['波动等级'] == '低波动') & (product_analysis['销量等级'] == '低销量')].copy()
    print(f"\n【可降低库存的品类（共 {len(reducible_product)} 个）】")
    if len(reducible_product) > 0:
        print(reducible_product[['Category', '月均销量', '变异系数_CV', '波动等级', '销量等级']].to_string(index=False))

    reducible_sku.to_csv(f'{OUTPUT_DIR}/可降低库存SKU.csv', index=False, encoding='utf-8-sig')
    reducible_product.to_csv(f'{OUTPUT_DIR}/可降低库存品类.csv', index=False, encoding='utf-8-sig')

    # 综合策略
    def classify_strategy(row):
        if row['波动等级'] == '高波动' and row['销量等级'] == '高销量':
            return '⚠ 紧急关注 - 高波动高销量'
        elif row['波动等级'] == '高波动':
            return '⚡ 需安全库存'
        elif row['波动等级'] == '低波动' and row['销量等级'] == '低销量':
            return '✅ 可降库存'
        elif row['波动等级'] == '低波动' and row['销量等级'] == '高销量':
            return '📦 稳定备货'
        else:
            return '📊 正常管理'

    sku_analysis['库存策略建议'] = sku_analysis.apply(classify_strategy, axis=1)
    sku_analysis.to_csv(f'{OUTPUT_DIR}/SKU库存策略综合建议.csv', index=False, encoding='utf-8-sig')

    return reducible_sku, reducible_product


# ============================================================
# 8. 综合报告
# ============================================================
def generate_summary_report(df, region_rec, sku_analysis, product_analysis):
    print("\n" + "=" * 70)
    print("8. 综合报告")
    print("=" * 70)

    report = f"""
库存管理改进 - 综合分析报告
数据时间：{df['Date'].min().date()} ~ {df['Date'].max().date()}
总订单数：{df['Order ID'].nunique()}
总销量：{df['Qty'].sum()}
总销售额：{df['Amount'].sum():.2f}
SKU数量：{df['SKU'].nunique()}
地区数量：{df['州'].nunique()}

核心建议：
1. 高波动 + 高销量 → 必须设置安全库存
2. 低波动 + 低销量 → 可降低库存、JIT供货
3. 库存按地区销量占比分配，高波动地区上调20%
4. 建议每月更新一次数据重新分析
"""
    print(report)

    with open(f'{OUTPUT_DIR}/库存管理改进综合报告.txt', 'w', encoding='utf-8') as f:
        f.write(report)
    print(f"✅ 报告已保存")


# ============================================================
# 主程序
# ============================================================
if __name__ == '__main__':
    print("\n" + "🔧 库存管理改进 - 销量分析系统")
    print("=" * 70)

    df = load_and_preprocess(DATA_PATH)
    qty_pivot, amount_pivot, sku_region = regional_product_sales(df)
    monthly, quarterly = sales_trend_analysis(df)
    volatility, vol_product, vol_sku = volatility_analysis(df)
    region_rec, product_region_share = regional_inventory_recommendation(df, qty_pivot, volatility)
    sku_analysis, product_analysis = identify_safety_stock_products(vol_sku, vol_product)
    reducible_sku, reducible_product = identify_reduce_stock_products(sku_analysis, product_analysis)
    generate_summary_report(df, region_rec, sku_analysis, product_analysis)

    print("\n" + "=" * 70)
    print("✅ 分析完成！所有结果已保存至目录:", OUTPUT_DIR)
    print("=" * 70)