# ===================== 0. 加载库与数据 =====================
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
plt.rcParams['font.sans-serif'] = ['SimHei']
plt.rcParams['axes.unicode_minus'] = False

# 读取清洗好的数据
df = pd.read_csv("../outputs/data/cleaned_data.csv")
df['Date'] = pd.to_datetime(df['Date'])

# 用当前日期作为分析基准（数据里只有2022-04-30，统一用这一天）
analyze_date = df['Date'].max()
# ===================== 1. 计算 R/F/M 指标 =====================
rfm = df.groupby('ship-city').agg({  # 用城市代替用户ID（数据无用户ID）
    'Date': lambda x: (analyze_date - x.max()).days,  # Recency
    'Order ID': 'count',                              # Frequency
    '总销售额': 'sum'                                 # Monetary
}).rename(columns={
    'Date': 'R',
    'Order ID': 'F',
    '总销售额': 'M'
}).reset_index()

# ===================== 2. R/F/M 分箱打分 1-5分 =====================
# R越小越好 → 反向打分
rfm['R_score'] = pd.qcut(rfm['R'], 5, labels=[5,4,3,2,1]).astype(int)
# F/M越大越好 → 正向打分
rfm['F_score'] = pd.qcut(rfm['F'].rank(method='first'), 5, labels=[1,2,3,4,5]).astype(int)
rfm['M_score'] = pd.qcut(rfm['M'].rank(method='first'), 5, labels=[1,2,3,4,5]).astype(int)

# ===================== 3. RFM总分 + 客户分层 =====================
rfm['RFM总分'] = rfm['R_score'] + rfm['F_score'] + rfm['M_score']

# 客户分层规则
def rfm_segment(row):
    R, F, M = row['R_score'], row['F_score'], row['M_score']
    # 高价值：R/F/M都高
    if R >=4 and F >=4 and M >=4:
        return '高价值客户'
    # 流失风险：很久没买(R低) + 曾经高价值(M高)
    elif R <=2 and M >=3:
        return '流失风险客户'
    # 新客户：最近买(R高) + 购买少(F低)
    elif R >=4 and F <=2:
        return '新客户'
    # 沉睡客户：很久没买 + 消费低
    elif R <=2 and M <=2:
        return '沉睡客户'
    else:
        return '一般客户'

rfm['客户分层'] = rfm.apply(rfm_segment, axis=1)

# ===================== 4. 输出 RFM 表格 =====================
print('='*80)
print('🎯 RFM 客户分层结果')
print('='*80)
print(rfm[['ship-city','R','F','M','R_score','F_score','M_score','RFM总分','客户分层']].head(15))

# ===================== 5. 客户分层分布图表 =====================
seg_count = rfm['客户分层'].value_counts()
plt.figure(figsize=(10,5))
plt.barh(seg_count.index, seg_count.values, color=['#2E86AB','#A23B72','#F18F01','#C73E1D','#666'])
plt.title('客户分层分布')
plt.xlabel('数量')
plt.tight_layout()
plt.show()
# ===================== 1. 工作日 vs 周末购买 =====================
df['是否周末'] = df['Date'].dt.weekday >= 5
weekend_cnt = df['是否周末'].value_counts().sort_index()
weekend_cnt.index = ['工作日','周末']

print('\n' + '='*60)
print('📅 工作日 vs 周末购买量')
print('='*60)
print(weekend_cnt)

plt.figure(figsize=(6,4))
plt.bar(weekend_cnt.index, weekend_cnt.values, color=['#4CAF50','#FF9800'])
plt.title('工作日/周末购买分布')
plt.show()

# ===================== 2. 平均订单商品数 =====================
avg_qty = df['Qty'].mean()
print(f'\n🛒 平均订单商品数：{avg_qty:.2f} 件')

# ===================== 3. 购买周期（按城市） =====================
# 计算每个城市的平均购买间隔
buy_cycle = df.groupby('ship-city')['Date'].apply(lambda x: x.sort_values().diff().dt.days.mean())
buy_cycle = buy_cycle.dropna().reset_index()
buy_cycle.rename(columns={'Date':'平均购买间隔(天)'}, inplace=True)

print('\n' + '='*60)
print('⏱️  客户平均购买周期')
print('='*60)
print(buy_cycle.head(10))
# 保存RFM分析结果
rfm_output = rfm[['ship-city','R','F','M','R_score','F_score','M_score','RFM总分','客户分层']]
rfm_output.to_csv('RFM客户分层分析.csv', index=False, encoding='utf-8-sig')

print('\n' + '='*80)
print('✅ 任务3 完成输出')
print('='*80)
print('1. RFM 客户分层表：RFM客户分层分析.csv')
print('2. 高价值/流失风险/新客户/沉睡客户 已自动划分')
print('3. 工作日/周末购买、购买周期、客单量 分析完成')
print('4. 全部图表可直接用于报告')