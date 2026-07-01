# -*- coding: utf-8 -*-
"""
蒙特卡洛可靠性检验：10 万次够不够？怎么验证？

三种验证手段：
  1. 解析标准误 SE = σ/√N，σ = R*P*√(p(1-p))，p=1/k —— 直接告诉你误差量级。
  2. 多种子实测：跑 M 个独立种子，看 M 个均值的散布（经验 SE）是否 ≈ 解析 SE。
  3. 覆盖检验：因为我们有精确解，检查估计是否落在理论值 ±1.96·SE 内。
"""

import math
import random
import statistics

R, P = 10.0, 6
PENALTY = R * (P - 1)   # 50


def play_once(k, rng):
    standing = list(range(k))
    while len(standing) > 1:
        w = rng.randrange(P)
        if w in standing:
            standing.remove(w)
    return -PENALTY if 0 in standing else R


def batch_mean(k, n, seed):
    rng = random.Random(seed)
    s = sum(play_once(k, rng) for _ in range(n))
    return s / n


def analytic_se(k, n):
    p = 1.0 / k
    sigma = R * P * math.sqrt(p * (1 - p))
    return sigma / math.sqrt(n)


def required_n(k, target_half_ci):
    """要让 95% 置信区间半宽 ≤ target_half_ci，需要多少次。"""
    p = 1.0 / k
    sigma = R * P * math.sqrt(p * (1 - p))
    return math.ceil((1.96 * sigma / target_half_ci) ** 2)


if __name__ == "__main__":
    N = 100_000
    M = 12  # 独立种子数

    print(f"N={N:,}，每个 k 用 {M} 个独立种子\n")
    print(f"{'k':>2} | {'理论EV':>7} | {'解析SE':>7} | {'95%CI半宽':>9} | "
          f"{'实测均值':>8} | {'实测SE(种子散布)':>14} | {'落在CI内':>7}")
    print("-" * 78)
    for k in range(6, 1, -1):
        theory = 10 - 60 / k
        se = analytic_se(k, N)
        half = 1.96 * se
        means = [batch_mean(k, N, seed=1000 + j) for j in range(M)]
        emp_mean = statistics.mean(means)
        emp_se = statistics.pstdev(means)  # M 个均值的标准差 ≈ 单次估计的 SE
        inside = sum(1 for m in means if abs(m - theory) <= half)
        print(f"{k:>2} | {theory:>7.2f} | {se:>7.4f} | {half:>9.4f} | "
              f"{emp_mean:>8.3f} | {emp_se:>14.4f} | {inside}/{M}")

    print("\n要达到不同精度需要多少次（以最难的 k=2 为准，σ 最大）：")
    for target in (0.5, 0.1, 0.05, 0.01):
        print(f"  95%CI 半宽 ≤ {target:>4} BB  ->  N ≥ {required_n(2, target):>12,} 次")
