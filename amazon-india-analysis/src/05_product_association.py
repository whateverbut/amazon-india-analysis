import pandas as pd
from itertools import combinations

# 1. 读取数据，替换成你的文件路径
df = pd.read_csv("../outputs/data/cleaned_data.csv")

# 2. 只保留订单号+商品ID，去重（同一订单同一商品多条只算一次）
order_product = df[["Order ID", "Category"]].drop_duplicates()

# 3. 按订单号分组，取出每个订单里的所有商品
order_group = order_product.groupby("Order ID")["Category"].apply(list).reset_index()

# 4. 筛选：只保留购买2件及以上商品的订单（才有凑单组合）
order_group = order_group[order_group["Category"].apply(lambda x: len(x) >= 2)]

# 5. 生成两两组合的搭配商品
pair_list = []
for goods in order_group["Category"]:
    # 生成该订单内所有商品两两组合
    for p1, p2 in combinations(sorted(goods), 2):
        pair_list.append([p1, p2])

# 6. 转为DataFrame，并统计组合出现次数
pair_df = pd.DataFrame(pair_list, columns=["产品A", "产品B"])
pair_count = pair_df.groupby(["产品A", "产品B"]).size().reset_index(name="共购买次数")

# 7. 按搭配频次降序排列（最常一起购买的在前）
pair_count = pair_count.sort_values("共购买次数", ascending=False)

# 8. 输出前20个热门搭配 & 保存全部结果
print("===== 热门一起购买商品组合（Top20）=====")
print(pair_count.head(20))

# 保存为CSV方便分析
pair_count.to_csv("商品关联购买组合.csv", index=False, encoding="utf-8-sig")