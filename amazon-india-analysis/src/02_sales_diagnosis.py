# ===================== 0. 加载库与数据 =====================
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
plt.rcParams['font.sans-serif'] = ['SimHei']  # 中文显示
plt.rcParams['axes.unicode_minus'] = False

# 读取你刚才清洗好的数据
df = pd.read_csv("../outputs/data/cleaned_data.csv")

# 确保日期格式正确
df['Date'] = pd.to_datetime(df['Date'])
df['年月'] = df['Date'].dt.to_period('M')
# ===================== 月度销售趋势 =====================
monthly_sale = df.groupby('年月')['总销售额'].sum().reset_index()
monthly_sale['年月'] = monthly_sale['年月'].astype(str)

plt.figure(figsize=(10,4))
plt.plot(monthly_sale['年月'], monthly_sale['总销售额'], marker='o', color='#2E86AB')
plt.title('月度销售额趋势')
plt.ylabel('销售额')
plt.grid(alpha=0.3)
plt.show()

# ===================== 季度销售趋势 =====================
df['季度_str'] = df['年'].astype(str) + 'Q' + df['季度'].astype(str)
quarter_sale = df.groupby('季度_str')['总销售额'].sum().reset_index()

plt.figure(figsize=(8,4))
plt.bar(quarter_sale['季度_str'], quarter_sale['总销售额'], color='#A23B72')
plt.title('季度销售额')
plt.ylabel('销售额')
plt.show()

# ===================== 核心指标计算 =====================
# 平均订单价值 AOV
aov = df['总销售额'].mean()
print(f'✅ 平均订单价值 AOV = {aov:.2f} INR')

# 订单数、总销售额、客单价
print('\n=== 整体销售概览 ===')
print('总订单数：', len(df))
print('总销售额：', df['总销售额'].sum().round(2))
print('AOV：', aov.round(2))
# ===================== 各品类销售贡献 =====================
product_sale = df.groupby('Category').agg({
    '总销售额': 'sum',
    '利润率': 'mean',
    'Order ID': 'count'
}).rename(columns={'Order ID':'订单数'}).reset_index()

product_sale['销售额占比'] = (product_sale['总销售额'] / product_sale['总销售额'].sum() * 100).round(2)
product_sale = product_sale.sort_values('总销售额', ascending=False)

print('\n=== 产品组合表现 ===')
print(product_sale)

# 柱状图：品类销售额
plt.figure(figsize=(8,4))
plt.bar(product_sale['Category'], product_sale['总销售额'], color='#F18F01')
plt.title('各品类销售额')
plt.ylabel('销售额')
plt.show()

# ===================== 产品四象限：明星/现金牛/问题/瘦狗 =====================
# 简化版（本数据只有1个月，用订单量×销售额做四象限）
product_sale['规模'] = pd.cut(product_sale['总销售额'], bins=2, labels=['小','大'])
product_sale['热度'] = pd.cut(product_sale['订单数'], bins=2, labels=['低','高'])

def quadrant(row):
    if row['规模']=='大' and row['热度']=='高': return '⭐明星产品'
    if row['规模']=='大' and row['热度']=='低': return '💰现金牛'
    if row['规模']=='小' and row['热度']=='高': return '⚠️问题产品'
    return '🐶瘦狗产品'

product_sale['象限'] = product_sale.apply(quadrant, axis=1)
print('\n=== 产品四象限分类 ===')
print(product_sale[['Category','总销售额','订单数','象限']])
# ===================== 州销售分析：主力/低销/总览 三图+双表 =====================
import pandas as pd
import matplotlib.pyplot as plt
plt.rcParams['font.sans-serif'] = ['SimHei']
plt.rcParams['axes.unicode_minus'] = False

# 分组计算
state_sale = df.groupby('州').agg({
    '总销售额': 'sum',
    'Order ID': 'count'
}).rename(columns={'Order ID':'订单数'}).reset_index()
state_sale = state_sale.sort_values('总销售额', ascending=False)

# 分档：中位数切割
median_val = state_sale['总销售额'].median()
state_main = state_sale[state_sale['总销售额'] >= median_val].copy()
state_low  = state_sale[state_sale['总销售额'] <  median_val].copy()

# ------------------------------------------------------------------------------
# 图1：主力州销售（高于中位数，清晰大图）
# ------------------------------------------------------------------------------
plt.figure(figsize=(10, 5))
plt.barh(state_main.sort_values('总销售额', ascending=True)['州'],
         state_main.sort_values('总销售额', ascending=True)['总销售额'],
         color='#C73E1D', alpha=0.85)
plt.title('主力州销售额（高于中位数）', fontsize=14)
plt.xlabel('销售额 INR')
plt.tight_layout()
plt.show()

# ------------------------------------------------------------------------------
# 图2：低销州销售（单独放大，看得清）
# ------------------------------------------------------------------------------
if not state_low.empty:
    plt.figure(figsize=(10, 5))
    plt.barh(state_low.sort_values('总销售额', ascending=True)['州'],
             state_low.sort_values('总销售额', ascending=True)['总销售额'],
             color='#F18F01', alpha=0.85)
    plt.title('低销售额州（低于中位数）', fontsize=14)
    plt.xlabel('销售额 INR')
    plt.tight_layout()
    plt.show()

# ------------------------------------------------------------------------------
# 图3：总销售汇总图（所有州，水平长条，最清晰）
# ------------------------------------------------------------------------------
plt.figure(figsize=(12, 8))
plt.barh(state_sale.sort_values('总销售额', ascending=True)['州'],
         state_sale.sort_values('总销售额', ascending=True)['总销售额'],
         color='#2E86AB', alpha=0.85)
plt.title('各州总销售额（全量）', fontsize=14)
plt.xlabel('销售额 INR')
plt.tight_layout()
plt.show()

# ------------------------------------------------------------------------------
# 表1：低销售额州明细
# ------------------------------------------------------------------------------
print('\n' + '='*65)
print('📋 低销售额州明细（低于中位数）')
print('='*65)
print(state_low.round(2).to_string(index=False))

# ------------------------------------------------------------------------------
# 表2：全州销售总排行（最终汇总表）
# ------------------------------------------------------------------------------
print('\n' + '='*65)
print('📋 全州销售总排行（按销售额降序）')
print('='*65)
print(state_sale.round(2).to_string(index=False))
# ===================== 城市销售分析 =====================
city_sale = df.groupby('城市').agg({
    '总销售额': 'sum',
    'Order ID': 'count'
}).rename(columns={'Order ID':'订单数'}).reset_index()
city_sale = city_sale.sort_values('总销售额', ascending=False)

print('\n=== 城市TOP10 ===')
print(city_sale.head(10))

# ===================== 高潜力/衰退市场标记 =====================
def market_type(row):
    if row['总销售额'] >= state_sale['总销售额'].median():
        return '🔥高潜力市场'
    else:
        return '📉待开发/衰退市场'

state_sale['市场类型'] = state_sale.apply(market_type, axis=1)
print('\n=== 市场类型诊断 ===')
print(state_sale[['州','总销售额','订单数','市场类型']])
# 保存分析结果
product_sale.to_csv('产品组合分析.csv', index=False, encoding='utf-8-sig')
state_sale.to_csv('地理市场分析.csv', index=False, encoding='utf-8-sig')

print('\n' + '='*50)
print('🎯 任务2 销售诊断分析 - 最终结论')
print('='*50)
print(f'1. 整体销售：总订单{len(df)}，总销售额{df.总销售额.sum():.2f}，AOV={aov:.2f}')
print(f'2. 核心品类：{product_sale.iloc[0].Category} 为第一大品类，占比{product_sale.iloc[0]["销售额占比"]}%')
print(f'3. 核心区域：{state_sale.iloc[0].州} 销售额最高，为核心市场')
print(f'4. 产品结构：{product_sale[product_sale["象限"]=="⭐明星产品"]["Category"].iloc[0]} 是明星产品，建议重点投入')
print('✅ 全部图表 + 数据 + 结论已生成完成！')