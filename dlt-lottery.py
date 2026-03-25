#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
大乐透开奖查询与分析工具
用法：python3 dlt-lottery.py [模式] [期数]
模式：query(查询) | analyze(分析) | predict(预测) | backtest(回测)
"""

import sys
import urllib.request
import random
from collections import Counter

MODE = sys.argv[1] if len(sys.argv) > 1 else "query"
NUM_ISSUES = int(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[2].isdigit() else 50

# 前区和值合理范围（基于历史数据统计）
FRONT_SUM_MIN = 60
FRONT_SUM_MAX = 120


def fetch_lottery_data(limit=None):
    """获取大乐透开奖数据（index 0 为最新期）"""
    data = []
    try:
        url = "https://data.17500.cn/dlt_desc.txt"
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=30) as response:
            lines = response.read().decode('utf-8').strip().split('\n')

        n = limit if limit else len(lines)
        for line in lines[:n]:
            parts = line.strip().split()
            if len(parts) >= 9:
                issue = parts[0]
                date = parts[1]
                front = [int(parts[i]) for i in range(2, 7)]
                back = [int(parts[i]) for i in range(7, 9)]
                data.append({
                    'issue': issue,
                    'date': date,
                    'front': sorted(front),
                    'back': sorted(back)
                })
    except Exception:
        pass

    return data


def calc_scores(data):
    """计算前区和后区综合评分"""
    all_front = []
    all_back = []
    for d in data:
        all_front.extend(d['front'])
        all_back.extend(d['back'])

    front_freq = Counter(all_front)
    back_freq = Counter(all_back)

    # 遗漏值：从 data[0]（最新期）往后找，某号码上次出现后连续未出现的期数
    front_missing = {}
    for i in range(1, 36):
        front_missing[i] = 0
        for d in data:          # data[0] 最新 → data[-1] 最旧
            if i in d['front']:
                break
            front_missing[i] += 1

    back_missing = {}
    for i in range(1, 13):
        back_missing[i] = 0
        for d in data:
            if i in d['back']:
                break
            back_missing[i] += 1

    # 连号特征：统计每个号码与相邻号码同期出现的频次
    consec_front = {i: 0 for i in range(1, 36)}
    for d in data:
        for n in d['front']:
            if (n - 1) in d['front'] or (n + 1) in d['front']:
                consec_front[n] += 1

    # 综合评分（前区）
    front_scores = {}
    for i in range(1, 36):
        freq_score    = front_freq.get(i, 0) * 2.0
        missing_score = min(front_missing[i] * 0.5, 10)
        recent_bonus  = sum((20 - j) * 0.3
                            for j, d in enumerate(data[:20])
                            if i in d['front'])
        consec_bonus  = consec_front[i] * 0.4
        front_scores[i] = freq_score + missing_score + recent_bonus + consec_bonus

    # 综合评分（后区）
    back_scores = {}
    for i in range(1, 13):
        freq_score    = back_freq.get(i, 0) * 2.5
        missing_score = min(back_missing[i] * 0.8, 12)
        recent_bonus  = sum((20 - j) * 0.5
                            for j, d in enumerate(data[:20])
                            if i in d['back'])
        back_scores[i] = freq_score + missing_score + recent_bonus

    return front_scores, back_scores, front_missing, back_missing


def do_query(data):
    """查询模式：显示开奖结果"""
    print(f"## 超级大乐透近 {len(data)} 期开奖结果\n")
    print("| 期号 | 开奖日期 | 前区号码 | 后区号码 |")
    print("|------|----------|----------|----------|")

    for d in data:
        front_str = ' '.join(f'{x:02d}' for x in d['front'])
        back_str  = ' '.join(f'{x:02d}' for x in d['back'])
        print(f"| {d['issue']} | {d['date']} | {front_str} | {back_str} |")

    print("\n**数据来源：** [乐彩网](https://www.17500.cn/)")
    print("\n**温馨提示：**")
    print("- 大乐透开奖时间：每周一、三、六 21:25")
    print("- 前区号码范围：01-35，后区号码范围：01-12")
    print("- 彩票有风险，购买需谨慎")


def do_analyze(data):
    """分析模式：统计分析"""
    all_front = []
    all_back  = []
    for d in data:
        all_front.extend(d['front'])
        all_back.extend(d['back'])

    front_freq = Counter(all_front)
    back_freq  = Counter(all_back)

    front_scores, back_scores, front_missing, back_missing = calc_scores(data)

    print("## 大乐透数据统计分析\n")
    print(f"基于近 {len(data)} 期开奖数据进行统计分析\n")

    print("### 频率统计")
    print("| 类型 | 号码 |")
    print("|------|------|")
    hot_front  = [x[0] for x in front_freq.most_common(5)]
    cold_front = [x[0] for x in front_freq.most_common()[-5:]]
    hot_back   = [x[0] for x in back_freq.most_common(3)]
    cold_back  = [x[0] for x in back_freq.most_common()[-3:]]
    print(f"| 前区热号 | {' '.join(f'{x:02d}' for x in hot_front)} |")
    print(f"| 前区冷号 | {' '.join(f'{x:02d}' for x in cold_front)} |")
    print(f"| 后区热号 | {' '.join(f'{x:02d}' for x in hot_back)} |")
    print(f"| 后区冷号 | {' '.join(f'{x:02d}' for x in cold_back)} |")

    print("\n### 遗漏统计（从最新期往前连续未出现）")
    front_missing_top = sorted(front_missing.items(), key=lambda x: x[1], reverse=True)[:5]
    back_missing_top  = sorted(back_missing.items(),  key=lambda x: x[1], reverse=True)[:3]
    print(f"前区遗漏 Top5: {[f'{x[0]:02d}({x[1]}期)' for x in front_missing_top]}")
    print(f"后区遗漏 Top3: {[f'{x[0]:02d}({x[1]}期)' for x in back_missing_top]}")

    print("\n### 区间分布")
    zones      = [(1, 7), (8, 14), (15, 21), (22, 28), (29, 35)]
    zone_names = ["一区(1-7)", "二区(8-14)", "三区(15-21)", "四区(22-28)", "五区(29-35)"]
    total = len(all_front)
    for i, (start, end) in enumerate(zones):
        count = sum(1 for x in all_front if start <= x <= end)
        print(f"- {zone_names[i]}: {count}次 ({count/total*100:.1f}%)")

    print("\n### 奇偶比例")
    front_odd  = sum(1 for x in all_front if x % 2 == 1)
    front_even = len(all_front) - front_odd
    back_odd   = sum(1 for x in all_back if x % 2 == 1)
    back_even  = len(all_back) - back_odd
    print(f"- 前区: 奇数 {front_odd}次 ({front_odd/len(all_front)*100:.1f}%), 偶数 {front_even}次 ({front_even/len(all_front)*100:.1f}%)")
    print(f"- 后区: 奇数 {back_odd}次 ({back_odd/len(all_back)*100:.1f}%), 偶数 {back_even}次 ({back_even/len(all_back)*100:.1f}%)")

    print("\n### 和值分布（前区）")
    sums = [sum(d['front']) for d in data]
    print(f"- 最小值: {min(sums)}, 最大值: {max(sums)}, 平均值: {sum(sums)/len(sums):.1f}")
    in_range = sum(1 for s in sums if FRONT_SUM_MIN <= s <= FRONT_SUM_MAX)
    print(f"- 落在 {FRONT_SUM_MIN}~{FRONT_SUM_MAX} 区间: {in_range}/{len(sums)} 期 ({in_range/len(sums)*100:.1f}%)")


def build_candidate_pool(front_scores, back_scores):
    """构建候选池分层"""
    front_sorted = sorted(front_scores.items(), key=lambda x: x[1], reverse=True)
    back_sorted  = sorted(back_scores.items(),  key=lambda x: x[1], reverse=True)

    tiers = {
        'S': [x[0] for x in front_sorted[:7]],
        'A': [x[0] for x in front_sorted[7:14]],
        'B': [x[0] for x in front_sorted[14:21]],
        'C': [x[0] for x in front_sorted[21:28]],
        'D': [x[0] for x in front_sorted[28:]],
    }
    back_tiers = {
        'S': [x[0] for x in back_sorted[:3]],
        'A': [x[0] for x in back_sorted[3:6]],
        'B': [x[0] for x in back_sorted[6:9]],
        'C': [x[0] for x in back_sorted[9:]],
    }
    return tiers, back_tiers


def pick_front_balanced(tiers, strategy, rng, max_attempts=200):
    """
    生成满足约束的前区号码：
    1. 按策略分层取号
    2. 和值在 FRONT_SUM_MIN ~ FRONT_SUM_MAX 之间
    3. 5个区间至少覆盖3个区间（防止号码扎堆）
    """
    zones = [(1, 7), (8, 14), (15, 21), (22, 28), (29, 35)]

    def zone_count(nums):
        return sum(1 for start, end in zones
                   if any(start <= n <= end for n in nums))

    all_candidates = tiers['S'] + tiers['A'] + tiers['B'] + tiers['C'] + tiers['D']

    for _ in range(max_attempts):
        selected = []
        for tier_key in ['S', 'A', 'B', 'C']:
            need = strategy.get(tier_key, 0)
            pool = [x for x in tiers[tier_key] if x not in selected]
            selected += rng.sample(pool, min(need, len(pool)))

        # 补齐到5个
        for x in all_candidates:
            if len(selected) >= 5:
                break
            if x not in selected:
                selected.append(x)

        selected = sorted(selected[:5])

        s = sum(selected)
        if FRONT_SUM_MIN <= s <= FRONT_SUM_MAX and zone_count(selected) >= 3:
            return selected

    # 兜底：直接从评分最高的号码中取和值合法的组合
    top = [x[0] for x in sorted(tiers['S'] + tiers['A'] + tiers['B'],
                                  key=lambda n: n)]
    for _ in range(500):
        cand = sorted(rng.sample(all_candidates[:20], 5))
        if FRONT_SUM_MIN <= sum(cand) <= FRONT_SUM_MAX and zone_count(cand) >= 3:
            return cand
    return sorted(rng.sample(all_candidates, 5))


def pick_back(back_tiers, tier_key, rng):
    """选取后区2个号码"""
    pool = back_tiers.get(tier_key, back_tiers['A'])
    selected = rng.sample(pool, min(2, len(pool)))
    if len(selected) < 2:
        remaining = [x for x in (back_tiers['S'] + back_tiers['A'] + back_tiers['B'])
                     if x not in selected]
        selected += rng.sample(remaining, 2 - len(selected))
    return sorted(selected)


def generate_combo(tiers, back_tiers, strategy_idx, seed_base):
    """生成单组号码（使用固定种子保证可复现）"""
    strategies = [
        {'S': 3, 'A': 1, 'B': 1, 'C': 0, 'back': 'S'},
        {'S': 2, 'A': 2, 'B': 1, 'C': 0, 'back': 'A'},
        {'S': 2, 'A': 1, 'B': 2, 'C': 0, 'back': 'S'},
        {'S': 1, 'A': 3, 'B': 1, 'C': 0, 'back': 'B'},
        {'S': 2, 'A': 1, 'B': 1, 'C': 1, 'back': 'A'},
    ]
    strategy = strategies[strategy_idx % len(strategies)]
    rng = random.Random(seed_base + strategy_idx * 31)

    front = pick_front_balanced(tiers, strategy, rng)
    back  = pick_back(back_tiers, strategy['back'], rng)
    return front, back


def do_predict(data):
    """预测模式：生成推荐号码"""
    front_scores, back_scores, front_missing, back_missing = calc_scores(data)
    tiers, back_tiers = build_candidate_pool(front_scores, back_scores)

    front_sorted = sorted(front_scores.items(), key=lambda x: x[1], reverse=True)
    back_sorted  = sorted(back_scores.items(),  key=lambda x: x[1], reverse=True)

    # 用最新期号作为随机种子，保证同一份数据结果稳定
    seed_base = int(data[0]['issue'])

    print("## 大乐透预测报告\n")
    print(f"数据范围：{data[-1]['date']} ~ {data[0]['date']}")
    print(f"分析期数：{len(data)} 期")
    print(f"随机种子：{seed_base}（结果可复现）\n")

    print("### 号码分层")
    print(f"S 级（最热）: {' '.join(f'{x:02d}' for x in tiers['S'])}")
    print(f"A 级（次热）: {' '.join(f'{x:02d}' for x in tiers['A'])}")
    print(f"后区 S 级：{' '.join(f'{x:02d}' for x in back_tiers['S'])}")
    print(f"后区 A 级：{' '.join(f'{x:02d}' for x in back_tiers['A'])}\n")

    strategies_desc = ["热号主导型", "平衡搭配型", "中段发力型", "博冷策略型", "均衡配置型"]

    print("### 推荐 5 组号码\n")
    print("| 序号 | 前区号码 | 后区号码 | 和值 | 策略 |")
    print("|------|----------|----------|------|------|")

    for i in range(5):
        front, back = generate_combo(tiers, back_tiers, i, seed_base)
        front_str = ' '.join(f'{x:02d}' for x in front)
        back_str  = ' '.join(f'{x:02d}' for x in back)
        print(f"| {i+1} | {front_str} | {back_str} | {sum(front)} | {strategies_desc[i]} |")

    print("\n⚠️ **免责声明**：彩票是随机游戏，任何分析方法都不能保证中奖。以上分析仅供娱乐参考，请理性购彩。")


def do_backtest(data, window=50, test_count=20):
    """
    回测模式：用过去 window 期数据预测下一期，统计命中率
    test_count：回测的期数（从最新往旧滚动）
    """
    all_data = fetch_lottery_data(limit=window + test_count + 10)
    if len(all_data) < window + test_count:
        print("数据不足，无法回测")
        return

    print(f"## 回测报告（滚动窗口={window}期，回测={test_count}期）\n")
    print("| 期号 | 实际前区 | 命中前区 | 实际后区 | 命中后区 |")
    print("|------|----------|----------|----------|----------|")

    total_front_hits = []
    total_back_hits  = []

    for t in range(test_count):
        # 用 [t+1 ... t+window] 期预测第 t 期
        train = all_data[t + 1: t + 1 + window]
        actual = all_data[t]

        front_scores, back_scores, _, _ = calc_scores(train)
        tiers, back_tiers = build_candidate_pool(front_scores, back_scores)
        seed_base = int(train[0]['issue'])

        # 取5组预测结果，合并所有推荐号码池
        pred_front_pool = set()
        pred_back_pool  = set()
        for i in range(5):
            f, b = generate_combo(tiers, back_tiers, i, seed_base)
            pred_front_pool.update(f)
            pred_back_pool.update(b)

        actual_front = set(actual['front'])
        actual_back  = set(actual['back'])
        front_hits   = actual_front & pred_front_pool
        back_hits    = actual_back  & pred_back_pool

        total_front_hits.append(len(front_hits))
        total_back_hits.append(len(back_hits))

        af_str = ' '.join(f'{x:02d}' for x in sorted(actual_front))
        ab_str = ' '.join(f'{x:02d}' for x in sorted(actual_back))
        fh_str = ' '.join(f'{x:02d}' for x in sorted(front_hits)) or '-'
        bh_str = ' '.join(f'{x:02d}' for x in sorted(back_hits))  or '-'
        print(f"| {actual['issue']} | {af_str} | {fh_str} | {ab_str} | {bh_str} |")

    avg_f = sum(total_front_hits) / len(total_front_hits)
    avg_b = sum(total_back_hits)  / len(total_back_hits)
    print(f"\n**平均前区命中（5组合并池）：{avg_f:.2f}/5 个**")
    print(f"**平均后区命中（5组合并池）：{avg_b:.2f}/2 个**")
    print("\n> 注：命中数基于5组推荐号码合并后的号码池，仅供算法评估参考。")


# 主程序
if __name__ == "__main__":
    data = fetch_lottery_data(limit=NUM_ISSUES)

    if not data:
        print("数据获取失败，请稍后重试。")
        print("\n**可能原因：**")
        print("- 网络连接问题")
        print("- 乐彩网站暂时维护")
        print("- 数据源格式变化")
    else:
        if MODE == "query":
            do_query(data)
        elif MODE == "analyze":
            do_analyze(data)
        elif MODE == "predict":
            do_predict(data)
        elif MODE == "backtest":
            do_backtest(data)
        else:
            do_query(data)
