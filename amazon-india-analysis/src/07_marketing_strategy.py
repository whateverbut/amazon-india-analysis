"""

"""

"""
=============================================================================
  市场扩张策略 — 地理分析 + 市场拓展优先级 + 高潜力区域识别
=============================================================================
功能：
  模块1：当前市场覆盖分析 — 各州市场渗透深度
  模块2：市场饱和度评估 — 高/中/低饱和度分层
  模块3：高潜力未开发区域识别 — 高利润+低销量=投资机会
  模块4：市场扩张优先级评分 — 综合模型打分排序
  模块5：扩张策略与路线图 — 各层级具体建议
  模块6：综合可视化 + 报告输出
=============================================================================
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import os
import warnings

warnings.filterwarnings('ignore')

# ===================== 全局配置 =====================
DATA_PATH = "../outputs/data/cleaned_data.csv"
OUTPUT_DIR = '../outputs'
os.makedirs(OUTPUT_DIR, exist_ok=True)

plt.rcParams['font.sans-serif'] = ['SimHei']
plt.rcParams['axes.unicode_minus'] = False


# ===================== 辅助函数 =====================
def safe_save_fig(filepath, desc=""):
    try:
        plt.tight_layout()
    except:
        pass
    try:
        plt.savefig(filepath, bbox_inches="tight", dpi=150)
    except:
        plt.savefig(filepath, dpi=150)
    plt.close()


def safe_save_csv(df, filepath, desc=""):
    if df.empty:
        print(f"  [警告] {desc} 空数据")
        return
    df.to_csv(filepath, index=False, encoding='utf-8-sig')
    print(f"  ✓ 已保存: {filepath}")


# ==============================================================================
# 模块1：当前市场覆盖分析
# ==============================================================================
def module1_market_coverage(df):
    print("\n" + "=" * 60)
    print("  模块1：当前市场覆盖分析")
    print("=" * 60)

    # 1.1 州级覆盖
    state_stats = df.groupby('州').agg(
        总销量=('Qty', 'sum'),
        总销售额=('Amount', 'sum'),
        订单数=('Order ID', 'count'),
        城市数=('ship-city', 'nunique'),
        品类数=('Category', 'nunique'),
        SKU数=('SKU', 'nunique'),
        平均利润率=('利润率', 'mean'),
        覆盖天数=('Date', 'nunique')
    ).reset_index()

    total_sales = state_stats['总销售额'].sum()
    state_stats['销售额占比%'] = (state_stats['总销售额'] / total_sales * 100).round(2)
    state_stats['销量占比%'] = (state_stats['总销量'] / state_stats['总销量'].sum() * 100).round(2)

    # 1.2 城市级覆盖
    city_stats = df.groupby(['州', 'ship-city']).agg(
        总销量=('Qty', 'sum'),
        总销售额=('Amount', 'sum'),
        订单数=('Order ID', 'count'),
        品类数=('Category', 'nunique'),
        平均利润率=('利润率', 'mean')
    ).reset_index()
    city_stats.columns = ['州', '城市', '总销量', '总销售额', '订单数', '品类数', '平均利润率']

    # 1.3 市场渗透深度 = 覆盖城市数 / 该州总城市数（简化：用订单密度衡量）
    state_stats['订单密度(单/天)'] = (state_stats['订单数'] / state_stats['覆盖天数']).round(2)

    # 按销售额排序
    state_stats = state_stats.sort_values('总销售额', ascending=False)

    print(f"\n  总覆盖州数: {len(state_stats)}")
    print(f"  总覆盖城市数: {df['ship-city'].nunique()}")
    print(f"  Top5州销售额占比: {state_stats.head(5)['销售额占比%'].sum():.1f}%")

    print("\n【各州市场覆盖统计（Top15）】")
    print(state_stats[['州','总销售额','订单数','城市数','品类数','平均利润率','订单密度(单/天)']].head(15).to_string(index=False))

    safe_save_csv(state_stats, f'{OUTPUT_DIR}/模块1_州级市场覆盖.csv', '州覆盖')
    safe_save_csv(city_stats, f'{OUTPUT_DIR}/模块1_城市级市场覆盖.csv', '城市覆盖')

    # 画图：Top15州销售额 + 城市数双轴
    fig, ax1 = plt.subplots(figsize=(14, 6))
    top15 = state_stats.head(15)
    x = range(len(top15))

    ax1.bar(x, top15['总销售额'], color='#3498db', alpha=0.8, label='销售额')
    ax1.set_ylabel('销售额', color='#3498db')
    ax1.set_xticks(x)
    ax1.set_xticklabels(top15['州'], rotation=45, ha='right')

    ax2 = ax1.twinx()
    ax2.plot(x, top15['城市数'], 'o-', color='#e74c3c', linewidth=2, markersize=6, label='覆盖城市数')
    ax2.set_ylabel('覆盖城市数', color='#e74c3c')

    ax1.set_title('各州市场覆盖情况（Top15）', fontsize=13, fontweight='bold')
    # 合并图例
    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, loc='upper right')

    safe_save_fig(f'{OUTPUT_DIR}/模块1_市场覆盖.png')
    print("✅ 模块1 完成")
    return state_stats, city_stats


# ==============================================================================
# 模块2：市场饱和度评估
# ==============================================================================
def module2_market_saturation(state_stats):
    print("\n" + "=" * 60)
    print("  模块2：市场饱和度评估")
    print("=" * 60)

    # 用多维度评分判断饱和度
    # 维度1：销售额绝对值（越高越饱和）
    # 维度2：订单密度（越高越饱和）
    # 维度3：品类覆盖（越多越饱和）
    # 维度4：城市覆盖（越多越饱和）

    # 标准化到0-1
    def norm(series):
        mn, mx = series.min(), series.max()
        if mx == mn:
            return pd.Series([0.5] * len(series), index=series.index)
        return ((series - mn) / (mx - mn)).round(3)

    state_stats['销售额_标准'] = norm(state_stats['总销售额'])
    state_stats['订单密度_标准'] = norm(state_stats['订单密度(单/天)'])
    state_stats['品类_标准'] = norm(state_stats['品类数'])
    state_stats['城市_标准'] = norm(state_stats['城市数'])

    # 加权综合饱和度（销售额权重最高）
    state_stats['饱和度评分'] = (
        state_stats['销售额_标准'] * 0.4 +
        state_stats['订单密度_标准'] * 0.3 +
        state_stats['品类_标准'] * 0.15 +
        state_stats['城市_标准'] * 0.1
    ).round(3)

    # 分层
    q75 = state_stats['饱和度评分'].quantile(0.75)
    q50 = state_stats['饱和度评分'].quantile(0.50)
    q25 = state_stats['饱和度评分'].quantile(0.25)

    def sat_level(score):
        if score >= q75:
            return '高饱和'
        elif score >= q50:
            return '中饱和'
        elif score >= q25:
            return '低饱和'
        else:
            return '未充分开发'

    state_stats['饱和度等级'] = state_stats['饱和度评分'].apply(sat_level)

    sat_summary = state_stats.groupby('饱和度等级').agg(
        州数=('州', 'count'),
        总销售额_合计=('总销售额', 'sum'),
        平均利润率=('平均利润率', 'mean'),
        平均城市数=('城市数', 'mean')
    ).reset_index().round(2)

    print("\n【市场饱和度分层统计】")
    print(sat_summary.to_string(index=False))

    print("\n【各州饱和度评分（按评分降序Top15）】")
    top15_sat = state_stats.sort_values('饱和度评分', ascending=False).head(15)
    print(top15_sat[['州','总销售额','城市数','品类数','订单密度(单/天)','饱和度评分','饱和度等级']].to_string(index=False))

    print("\n【未充分开发地区明细】")
    under = state_stats[state_stats['饱和度等级'] == '未充分开发']
    print(under[['州','总销售额','城市数','品类数','平均利润率','饱和度评分']].to_string(index=False))

    safe_save_csv(state_stats, f'{OUTPUT_DIR}/模块2_市场饱和度.csv', '饱和度')
    safe_save_csv(sat_summary, f'{OUTPUT_DIR}/模块2_饱和度汇总.csv', '饱和度汇总')

    # 画图
    fig, axes = plt.subplots(1, 2, figsize=(16, 6))

    sat_colors = {'高饱和':'#e74c3c', '中饱和':'#f39c12', '低饱和':'#3498db', '未充分开发':'#2ecc71'}

    # 饱和度分布
    sat_count = state_stats['饱和度等级'].value_counts()
    c = [sat_colors.get(l, '#999') for l in sat_count.index]
    axes[0].bar(sat_count.index, sat_count.values, color=c)
    axes[0].set_title('各饱和度等级州数', fontweight='bold')
    axes[0].set_ylabel('州数')
    for i, v in enumerate(sat_count.values):
        axes[0].text(i, v, str(v), ha='center', va='bottom', fontsize=10)

    # 饱和度评分 vs 利润率
    for level, grp in state_stats.groupby('饱和度等级'):
        axes[1].scatter(grp['饱和度评分'], grp['平均利润率'],
                        c=sat_colors.get(level,'#999'), label=level, s=60, alpha=0.7)
    axes[1].set_title('饱和度 vs 利润率', fontweight='bold')
    axes[1].set_xlabel('饱和度评分')
    axes[1].set_ylabel('平均利润率')
    axes[1].legend(fontsize=9)

    plt.suptitle('市场饱和度评估', fontsize=14, fontweight='bold')
    safe_save_fig(f'{OUTPUT_DIR}/模块2_饱和度评估.png')
    print("✅ 模块2 完成")
    return state_stats


# ==============================================================================
# 模块3：高潜力未开发区域识别
# ==============================================================================
def module3_high_potential(state_stats):
    print("\n" + "=" * 60)
    print("  模块3：高潜力未开发区域识别")
    print("=" * 60)

    # 核心逻辑：高利润率 + 低饱和度 = 高潜力未开发
    # 同时考虑：品类少(可扩展空间大) + 城市少(渗透空间大)

    median_profit = state_stats['平均利润率'].median()
    median_sat = state_stats['饱和度评分'].median()
    median_qty = state_stats['总销量'].median()

    # 分类
    def potential_class(row):
        if row['平均利润率'] >= median_profit and row['饱和度评分'] < median_sat:
            return '高潜力(高利低饱和)'
        elif row['平均利润率'] >= median_profit and row['饱和度评分'] >= median_sat:
            return '成熟市场(高利高饱和)'
        elif row['平均利润率'] < median_profit and row['饱和度评分'] < median_sat:
            return '待培育(低利低饱和)'
        else:
            return '风险市场(低利高饱和)'

    state_stats['潜力分类'] = state_stats.apply(potential_class, axis=1)

    # 高潜力区域
    high_pot = state_stats[state_stats['潜力分类'] == '高潜力(高利低饱和)'].copy()
    high_pot = high_pot.sort_values('平均利润率', ascending=False)

    print(f"\n【高潜力未开发区域（共{len(high_pot)}个州）】")
    if len(high_pot) > 0:
        print(high_pot[['州','总销量','总销售额','平均利润率','城市数','品类数','饱和度评分']].to_string(index=False))
    else:
        print("  未发现完全符合条件的高潜力区域，展示利润率Top10的未充分开发地区：")
        under = state_stats[state_stats['饱和度等级'].isin(['未充分开发','低饱和'])].sort_values('平均利润率', ascending=False).head(10)
        print(under[['州','总销量','总销售额','平均利润率','城市数','品类数','饱和度评分']].to_string(index=False))

    # 各类汇总
    pot_summary = state_stats.groupby('潜力分类').agg(
        州数=('州', 'count'),
        总销售额_合计=('总销售额', 'sum'),
        平均利润率=('平均利润率', 'mean'),
        平均饱和度=('饱和度评分', 'mean')
    ).reset_index().round(3)
    print("\n【潜力分类汇总】")
    print(pot_summary.to_string(index=False))

    safe_save_csv(state_stats, f'{OUTPUT_DIR}/模块3_潜力分类.csv', '潜力')
    safe_save_csv(pot_summary, f'{OUTPUT_DIR}/模块3_潜力汇总.csv', '潜力汇总')

    # 画图：四象限
    fig, axes = plt.subplots(1, 2, figsize=(16, 7))

    pot_colors = {
        '高潜力(高利低饱和)': '#2ecc71',
        '成熟市场(高利高饱和)': '#3498db',
        '待培育(低利低饱和)': '#f39c12',
        '风险市场(低利高饱和)': '#e74c3c'
    }

    for ptype, grp in state_stats.groupby('潜力分类'):
        axes[0].scatter(grp['总销售额'], grp['平均利润率'],
                        c=pot_colors.get(ptype,'#999'), label=ptype, s=80, alpha=0.7)
    axes[0].axhline(float(median_profit), ls='--', color='gray', alpha=0.5)
    axes[0].axvline(float(median_qty), ls='--', color='gray', alpha=0.5)
    axes[0].set_title('区域潜力四象限(销售额×利润率)', fontweight='bold')
    axes[0].set_xlabel('总销售额')
    axes[0].set_ylabel('平均利润率')
    axes[0].legend(fontsize=8)

    # 饱和度×利润率
    for ptype, grp in state_stats.groupby('潜力分类'):
        axes[1].scatter(grp['饱和度评分'], grp['平均利润率'],
                        c=pot_colors.get(ptype,'#999'), label=ptype, s=80, alpha=0.7)
    axes[1].axhline(float(median_profit), ls='--', color='gray', alpha=0.5)
    axes[1].axvline(float(median_sat), ls='--', color='gray', alpha=0.5)
    axes[1].set_title('饱和度×利润率四象限', fontweight='bold')
    axes[1].set_xlabel('饱和度评分')
    axes[1].set_ylabel('平均利润率')
    axes[1].legend(fontsize=8)

    plt.suptitle('高潜力未开发区域识别', fontsize=14, fontweight='bold')
    safe_save_fig(f'{OUTPUT_DIR}/模块3_高潜力区域.png')
    print("✅ 模块3 完成")
    return state_stats


# ==============================================================================
# 模块4：市场扩张优先级评分
# ==============================================================================
def module4_expansion_priority(state_stats):
    print("\n" + "=" * 60)
    print("  模块4：市场扩张优先级评分")
    print("=" * 60)

    # 综合评分模型（0-100分）
    # 维度1：利润率吸引力（高利润 → 分数高）权重30%
    # 维度2：市场空白度（低饱和 → 扩张空间大）权重25%
    # 维度3：增长空间（品类少/SKU少 → 可扩展空间大）权重20%
    # 维度4：现有规模基础（有一定销量基础 → 不是零市场）权重15%
    # 维度5：城市渗透空间（城市少 → 可扩展城市多）权重10%

    def norm(series):
        mn, mx = series.min(), series.max()
        if mx == mn:
            return pd.Series([50.0] * len(series), index=series.index)
        return ((series - mn) / (mx - mn) * 100).round(1)

    # 利润率：越高越好
    state_stats['利润率得分'] = norm(state_stats['平均利润率'])
    # 饱和度：越低越好（反转）
    state_stats['空白度得分'] = 100 - norm(state_stats['饱和度评分'])
    # 品类少 = 可扩展空间大（反转）
    state_stats['扩展性得分'] = 100 - norm(state_stats['品类数'])
    # 现有销量基础（中等最好，不是0也不是极高）
    state_stats['基础得分'] = norm(state_stats['总销量'])
    # 城市渗透空间（城市少 = 空间大，反转）
    state_stats['渗透空间得分'] = 100 - norm(state_stats['城市数'])

    # 综合评分
    state_stats['扩张优先级'] = (
        state_stats['利润率得分'] * 0.30 +
        state_stats['空白度得分'] * 0.25 +
        state_stats['扩展性得分'] * 0.20 +
        state_stats['基础得分'] * 0.15 +
        state_stats['渗透空间得分'] * 0.10
    ).round(1)

    state_stats = state_stats.sort_values('扩张优先级', ascending=False)

    # 优先级分层
    p75 = state_stats['扩张优先级'].quantile(0.75)
    p50 = state_stats['扩张优先级'].quantile(0.50)
    p25 = state_stats['扩张优先级'].quantile(0.25)

    def priority_level(score):
        if score >= p75:
            return '第一优先'
        elif score >= p50:
            return '第二优先'
        elif score >= p25:
            return '第三优先'
        else:
            return '暂缓扩张'

    state_stats['扩张等级'] = state_stats['扩张优先级'].apply(priority_level)

    print("\n【市场扩张优先级排行（Top15）】")
    print(state_stats[['州','扩张优先级','扩张等级','平均利润率','饱和度评分','城市数','品类数']].head(15).to_string(index=False))

    priority_summary = state_stats.groupby('扩张等级').agg(
        州数=('州','count'),
        平均优先级=('扩张优先级','mean'),
        平均利润率=('平均利润率','mean'),
        平均饱和度=('饱和度评分','mean')
    ).reset_index().round(2)
    print("\n【扩张等级汇总】")
    print(priority_summary.to_string(index=False))

    safe_save_csv(state_stats, f'{OUTPUT_DIR}/模块4_扩张优先级.csv', '优先级')
    safe_save_csv(priority_summary, f'{OUTPUT_DIR}/模块4_优先级汇总.csv', '优先级汇总')

    # 画图
    fig, axes = plt.subplots(1, 2, figsize=(16, 7))

    level_colors = {'第一优先':'#2ecc71', '第二优先':'#3498db', '第三优先':'#f39c12', '暂缓扩张':'#e74c3c'}

    # Top15优先级
    top15 = state_stats.head(15)
    bar_c = [level_colors.get(l,'#999') for l in top15['扩张等级']]
    axes[0].barh(top15['州'][::-1], top15['扩张优先级'][::-1], color=bar_c[::-1])
    axes[0].set_title('市场扩张优先级Top15', fontweight='bold')
    axes[0].set_xlabel('扩张优先级评分')

    # 饱和度 vs 优先级
    for level, grp in state_stats.groupby('扩张等级'):
        axes[1].scatter(grp['饱和度评分'], grp['扩张优先级'],
                        c=level_colors.get(level,'#999'), label=level, s=60, alpha=0.7)
    axes[1].set_title('饱和度 vs 扩张优先级', fontweight='bold')
    axes[1].set_xlabel('饱和度评分')
    axes[1].set_ylabel('扩张优先级')
    axes[1].legend(fontsize=9)

    plt.suptitle('市场扩张优先级评分', fontsize=14, fontweight='bold')
    safe_save_fig(f'{OUTPUT_DIR}/模块4_扩张优先级.png')
    print("✅ 模块4 完成")
    return state_stats


# ==============================================================================
# 模块5：扩张策略与路线图
# ==============================================================================
def module5_expansion_strategy(state_stats, city_stats, df):
    print("\n" + "=" * 60)
    print("  模块5：扩张策略与路线图")
    print("=" * 60)

    # 各优先级的策略
    strategy_map = {
        '第一优先': {
            '策略': '立即扩张 — 优先投入资源',
            '具体行动': [
                '① 加大广告投放预算(建议占总量30%)',
                '② 扩充品类覆盖，引入当地偏好SKU',
                '③ 增加仓库/配送点，缩短物流时效',
                '④ 开展本地化营销(节日促销/语言适配)',
                '⑤ 招募本地运营团队'
            ]
        },
        '第二优先': {
            '策略': '选择性扩张 — 试点验证',
            '具体行动': [
                '① 选择1-2个核心城市做深度试点',
                '② 定向广告投放测试(小预算验证ROI)',
                '③ 引入已有品类的热销SKU',
                '④ 监控3个月数据，验证后决定加注',
                '⑤ 建立本地客服/售后'
            ]
        },
        '第三优先': {
            '策略': '观望培育 — 长线布局',
            '具体行动': [
                '① 保持基础曝光(品牌广告低预算)',
                '② 关注竞品动态和市场变化',
                '③ 跨境电商合作试水',
                '④ 收集当地消费者偏好数据',
                '⑤ 每季度重新评估优先级'
            ]
        },
        '暂缓扩张': {
            '策略': '保守运营 — 维持现状',
            '具体行动': [
                '① 维持现有SKU和库存水平',
                '② 不增加广告投放',
                '③ 考虑与第三方平台合作降低成本',
                '④ 定期评估是否退出'
            ]
        }
    }

    # 对第一优先级，给出更细的城市级建议
    first_priority = state_stats[state_stats['扩张等级'] == '第一优先']

    lines = []
    lines.append("=" * 60)
    lines.append("市场扩张策略与路线图")
    lines.append("=" * 60)

    for level in ['第一优先', '第二优先', '第三优先', '暂缓扩张']:
        states = state_stats[state_stats['扩张等级'] == level]
        info = strategy_map[level]
        lines.append(f"\n【{level}（共{len(states)}个州）】")
        lines.append(f"  策略: {info['策略']}")
        for action in info['具体行动']:
            lines.append(f"    {action}")
        if len(states) > 0:
            show = ', '.join(states['州'].tolist()[:8])
            if len(states) > 8:
                show += f'...等{len(states)}个'
            lines.append(f"  涉及州: {show}")

    # 第一优先级的城市级深入建议
    if len(first_priority) > 0:
        lines.append("\n" + "=" * 60)
        lines.append("【第一优先级 — 城市级扩张建议】")
        for _, state_row in first_priority.iterrows():
            state_name = state_row['州']
            state_cities = city_stats[city_stats['州'] == state_name].sort_values('总销售额', ascending=False)
            lines.append(f"\n  {state_name} (已覆盖{len(state_cities)}城, 利润率{state_row['平均利润率']:.2f})")

            if len(state_cities) > 0:
                top_cities = state_cities.head(3)
                lines.append(f"    核心城市: {', '.join(top_cities['城市'].tolist())}")
                lines.append(f"    建议: 在核心城市加深渗透 + 向周边城市辐射")

                # 该州的热销品类
                state_cats = df[df['州'] == state_name].groupby('Category')['Qty'].sum().sort_values(ascending=False)
                lines.append(f"    热销品类: {', '.join(state_cats.head(3).index.tolist())}")
                lines.append(f"    可扩展品类: 建议引入 {', '.join(state_cats.index[3:6].tolist()) if len(state_cats) > 3 else '其他热门品类'}")

    # 时间路线图
    lines.append("\n" + "=" * 60)
    lines.append("【扩张路线图】")
    lines.append("  短期(1-3月): 第一优先级州 → 加大广告投放 + 品类扩充")
    lines.append("  中期(3-6月): 第二优先级州 → 试点城市验证 + 供应链准备")
    lines.append("  长期(6-12月): 第三优先级州 → 观望培育 + 低成本试水")
    lines.append("  持续: 每月更新数据，重新评估优先级")
    lines.append("=" * 60)

    text = "\n".join(lines)
    print(text)

    with open(f'{OUTPUT_DIR}/市场扩张策略路线图.txt', 'w', encoding='utf-8') as f:
        f.write(text)
    print(f"\n  ✓ 路线图已保存: {OUTPUT_DIR}/市场扩张策略路线图.txt")

    safe_save_csv(state_stats, f'{OUTPUT_DIR}/模块5_扩张策略明细.csv', '策略明细')

    print("✅ 模块5 完成")
    return strategy_map


# ==============================================================================
# 模块6：综合可视化
# ==============================================================================
def module6_visualization(state_stats, city_stats, df):
    print("\n" + "=" * 60)
    print("  模块6：综合可视化")
    print("=" * 60)

    # ==================== 图1：综合策略看板 ====================
    fig, axes = plt.subplots(2, 2, figsize=(18, 14))

    # 1. 扩张优先级排行
    level_colors = {'第一优先':'#2ecc71', '第二优先':'#3498db', '第三优先':'#f39c12', '暂缓扩张':'#e74c3c'}
    top12 = state_stats.head(12)
    bar_c = [level_colors.get(l,'#999') for l in top12['扩张等级']]
    axes[0,0].barh(top12['州'][::-1], top12['扩张优先级'][::-1], color=bar_c[::-1])
    axes[0,0].set_title('扩张优先级排行', fontweight='bold')
    axes[0,0].set_xlabel('评分')

    # 2. 饱和度分布
    sat_colors = {'高饱和':'#e74c3c', '中饱和':'#f39c12', '低饱和':'#3498db', '未充分开发':'#2ecc71'}
    sat_count = state_stats['饱和度等级'].value_counts()
    c = [sat_colors.get(l,'#999') for l in sat_count.index]
    axes[0,1].bar(sat_count.index, sat_count.values, color=c)
    axes[0,1].set_title('市场饱和度分布', fontweight='bold')
    axes[0,1].set_ylabel('州数')
    for i, v in enumerate(sat_count.values):
        axes[0,1].text(i, v, str(v), ha='center', va='bottom', fontsize=10)

    # 3. 潜力四象限
    pot_colors = {
        '高潜力(高利低饱和)':'#2ecc71',
        '成熟市场(高利高饱和)':'#3498db',
        '待培育(低利低饱和)':'#f39c12',
        '风险市场(低利高饱和)':'#e74c3c'
    }
    for ptype, grp in state_stats.groupby('潜力分类'):
        axes[1,0].scatter(grp['饱和度评分'], grp['平均利润率'],
                          c=pot_colors.get(ptype,'#999'), label=ptype, s=80, alpha=0.7)
    axes[1,0].set_title('潜力×饱和度四象限', fontweight='bold')
    axes[1,0].set_xlabel('饱和度评分')
    axes[1,0].set_ylabel('平均利润率')
    axes[1,0].legend(fontsize=8)

    # 4. 扩张等级饼图
    level_count = state_stats['扩张等级'].value_counts()
    pie_c = [level_colors.get(l,'#999') for l in level_count.index]
    axes[1,1].pie(level_count.values, labels=level_count.index, autopct='%1.1f%%',
                  colors=pie_c, startangle=90)
    axes[1,1].set_title('扩张等级分布', fontweight='bold')

    plt.suptitle('市场扩张策略 — 综合看板', fontsize=16, fontweight='bold')
    safe_save_fig(f'{OUTPUT_DIR}/综合策略看板.png')

    # ==================== 图2：城市级热力（Top30州×品类） ====================
    top_states = state_stats.head(30)['州'].tolist()
    heat_data = df[df['州'].isin(top_states)].groupby(['州','Category'])['Qty'].sum().reset_index()
    heat_pivot = heat_data.pivot_table(index='州', columns='Category', values='Qty', fill_value=0)
    # 按优先级排序
    state_order = state_stats[state_stats['州'].isin(top_states)]
    existing = [s for s in state_order['州'] if s in heat_pivot.index]
    heat_pivot = heat_pivot.reindex(existing)

    fig, ax = plt.subplots(figsize=(14, 10))
    im = ax.imshow(heat_pivot.values, cmap='YlOrRd', aspect='auto')
    ax.set_xticks(range(len(heat_pivot.columns)))
    ax.set_xticklabels(heat_pivot.columns, rotation=45, ha='right', fontsize=9)
    ax.set_yticks(range(len(heat_pivot.index)))
    ax.set_yticklabels(heat_pivot.index, fontsize=8)
    ax.set_title('Top30州×品类销量热力图', fontsize=14, fontweight='bold')
    plt.colorbar(im, ax=ax, shrink=0.6, label='销量')

    # 在格子里写数字
    for i in range(len(heat_pivot.index)):
        for j in range(len(heat_pivot.columns)):
            val = heat_pivot.values[i, j]
            if val > 0:
                ax.text(j, i, f'{int(val)}', ha='center', va='center', fontsize=6,
                        color='white' if val > heat_pivot.values.max()*0.5 else 'black')

    safe_save_fig(f'{OUTPUT_DIR}/州品类热力图.png')

    # ==================== 图3：扩张等级×城市数×销售额 气泡图 ====================
    fig, ax = plt.subplots(figsize=(12, 7))
    for level, grp in state_stats.groupby('扩张等级'):
        ax.scatter(grp['城市数'], grp['总销售额'],
                   s=grp['平均利润率'] * 500 + 30,
                   c=level_colors.get(level,'#999'), label=level, alpha=0.7)
    ax.set_title('扩张等级: 城市覆盖×销售额(气泡=利润率)', fontweight='bold', fontsize=13)
    ax.set_xlabel('覆盖城市数')
    ax.set_ylabel('总销售额')
    ax.legend(fontsize=9)

    safe_save_fig(f'{OUTPUT_DIR}/扩张等级气泡图.png')
    print("✅ 模块6 完成")


# ==============================================================================
# 主程序
# ==============================================================================
if __name__ == '__main__':
    print("\n" + "=" * 60)
    print("  市场扩张策略 — 地理分析+优先级+高潜力区域识别")
    print("=" * 60)

    # 加载数据
    print("\n加载数据...")
    try:
        df = pd.read_csv(DATA_PATH)
        print(f"  CSV格式: {df.shape[0]}行 × {df.shape[1]}列")
    except:
        df = pd.read_excel(DATA_PATH, engine='openpyxl')
        print(f"  Excel格式: {df.shape[0]}行 × {df.shape[1]}列")

    df['Date'] = pd.to_datetime(df['Date'])
    # 统一州名
    df['州'] = df['州'].str.strip().str.upper()
    df['ship-city'] = df['ship-city'].str.strip().str.upper()

    print(f"  日期范围: {df['Date'].min().date()} ~ {df['Date'].max().date()}")
    print(f"  覆盖州数: {df['州'].nunique()}")
    print(f"  覆盖城市数: {df['ship-city'].nunique()}")

    # 执行6大模块
    state_stats, city_stats = module1_market_coverage(df)
    state_stats = module2_market_saturation(state_stats)
    state_stats = module3_high_potential(state_stats)
    state_stats = module4_expansion_priority(state_stats)
    strategy_map = module5_expansion_strategy(state_stats, city_stats, df)
    module6_visualization(state_stats, city_stats, df)

    print("\n" + "=" * 60)
    print("✅ 市场扩张策略全部完成！结果保存在:", OUTPUT_DIR)
    print("=" * 60)
