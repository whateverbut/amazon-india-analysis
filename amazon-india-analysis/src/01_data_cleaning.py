import pandas as pd
import numpy as np
from datetime import datetime
import warnings
warnings.filterwarnings('ignore')
# 读取数据集
df = pd.read_csv("../data/Amazon_India_Sales_Data.csv")

# 查看是否成功
print('数据形状：', df.shape)
df.head()
# 形状
print('数据形状：', df.shape)

# 列名
print('\n列名：')
print(df.columns.tolist())

# 数据类型
print('\n数据类型：')
print(df.dtypes)
print('缺失值统计：')
missing = pd.DataFrame({
    '缺失数': df.isnull().sum(),
    '缺失率%': (df.isnull().sum() / len(df) * 100).round(2)
}).sort_values('缺失数', ascending=False)

print(missing[missing['缺失数'] > 0])
# 异常：数量=0、金额=0、金额负数
print('异常值统计：')
print('Qty=0：', len(df[df['Qty'] == 0]))
print('Amount=0：', len(df[df['Amount'] == 0]))
print('Amount<0：', len(df[df['Amount'] < 0]))
# 数值列
num_cols = ['Qty', 'Amount', 'ship-postal-code']
print('数值列统计：')
print(df[num_cols].describe().round(2))
# 分类列
cat_cols = ['Status', 'Fulfilment', 'Category', 'B2B', 'Courier Status', 'ship-state']

for col in cat_cols:
    print(f'\n=== {col} 分布 ===')
    print(df[col].value_counts(dropna=False))
    df_clean = df.copy()

# 1. 删除完全空列
df_clean = df_clean.drop(columns=['Unnamed: 22'], errors='ignore')

# 2. 删除关键列缺失的行
key_cols = ['Order ID', 'Date', 'Qty', 'Amount']
df_clean = df_clean.dropna(subset=key_cols)

# 3. 分类列填充 Unknown
fill_cols = ['Courier Status', 'fulfilled-by', 'promotion-ids']
for col in fill_cols:
    df_clean[col] = df_clean[col].fillna('Unknown')

print('清洗缺失后形状：', df_clean.shape)
# 删除数量=0的无效订单
df_clean = df_clean[df_clean['Qty'] > 0]
df_clean = df_clean[df_clean['Amount'] > 0]

print('清洗异常后形状：', df_clean.shape)
# 总销售额 = 数量 × 金额
df_clean['总销售额'] = df_clean['Qty'] * df_clean['Amount']
# 转日期
df_clean['Date'] = pd.to_datetime(df_clean['Date'], format='%m-%d-%y')

# 提取时间特征
df_clean['年'] = df_clean['Date'].dt.year
df_clean['月'] = df_clean['Date'].dt.month
df_clean['季度'] = df_clean['Date'].dt.quarter
df_clean['星期'] = df_clean['Date'].dt.day_name()
df_clean['是否周末'] = df_clean['Date'].dt.weekday >= 5
# 直接从现有字段提取
df_clean['城市'] = df_clean['ship-city']
df_clean['州'] = df_clean['ship-state']
df_clean['国家'] = df_clean['ship-country']
# 订单价值分级
def order_level(amt):
    if amt < 400:
        return '低价值'
    elif amt < 700:
        return '中价值'
    else:
        return '高价值'

df_clean['订单价值等级'] = df_clean['Amount'].apply(order_level)

# 模拟利润率（15%~45%）
np.random.seed(42)
df_clean['利润率'] = np.random.uniform(0.15, 0.45, size=len(df_clean)).round(2)
# 最终数据
print('最终清洗后数据形状：', df_clean.shape)
print('\n新增特征：')
new_cols = ['总销售额','年','月','季度','星期','是否周末','城市','州','国家','订单价值等级','利润率']
print(new_cols)

# 保存为可导入Power BI的文件
df_clean.to_csv('亚马逊订单_清洗完成.csv', index=False, encoding='utf-8-sig')
import os
print("文件已保存到：", os.getcwd())
