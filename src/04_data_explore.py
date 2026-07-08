"""

"""

import pandas as pd

# 1. 读取你的完整数据集
df = pd.read_csv("../data/Amazon_India_Sales_Data.csv")  

# 2. 转为标准日期格式
df['Date'] = pd.to_datetime(df['Date'], errors='coerce')

# 3. 计算最早、最晚日期
start_date = df['Date'].min()
end_date = df['Date'].max()
days_span = (end_date - start_date).days

# 4. 打印结果
print("数据最早日期：", start_date.date())
print("数据最晚日期：", end_date.date())
print("时间总跨度：", days_span, "天")