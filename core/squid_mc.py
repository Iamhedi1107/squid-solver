# -*- coding: utf-8 -*-
"""
鱿鱼价值引擎 —— 蒙特卡洛模拟器

用途：放开"对称"假设，估计每个玩家当鱿鱼的概率与 EV。
对称（权重相等）时应复现闭式解：P(squid)=1/P，EV=R(1-P/n)。

模型（与已确认规则一致）：
  - 全程 P 人都在发牌（坐下的人也继续抢池）。
  - 每手：以 chop_rate 概率平分（无人淘汰）；否则在所有玩家中按
    weight 抽一个赢家；若赢家还站着则坐下，已坐下则无事发生。
  - 直到只剩 1 人站着 = 鱿鱼，付其余每人 R（鱿鱼 -R(P-1)，其余 +R）。

weight 含义：每手赢下底池的相对概率。可对坐下者乘一个 seated_factor
模拟"安全后松懈/早收手"。
"""

import random
from dataclasses import dataclass, field

from core.squid_value import SquidConfig


@dataclass
class MCResult:
    squid_prob: list[float]      # 每个玩家最终当鱿鱼的概率
    ev: list[float]              # 每个玩家的期望价值（BB）
    avg_hands: float             # 平均每局手数
    trials: int

    def report(self, cfg: SquidConfig) -> str:
        lines = [f"蒙特卡洛 {self.trials} 局，平均 {self.avg_hands:.1f} 手/局",
                 f"{'玩家':>4} | {'当鱿鱼概率':>9} | {'EV(BB)':>8}"]
        lines.append("-" * 30)
        for i in range(cfg.players):
            lines.append(f"{i:>4} | {self.squid_prob[i]*100:>8.2f}% | {self.ev[i]:>8.2f}")
        return "\n".join(lines)


def simulate(cfg: SquidConfig, weights: list[float] | None = None,
             seated_factor: float = 1.0, chop_rate: float = 0.0,
             trials: int = 200_000, seed: int | None = 42) -> MCResult:
    """跑 trials 局，返回每个玩家的鱿鱼概率与 EV。

    weights[i]      : 玩家 i 每手赢底池的相对权重（默认全 1）
    seated_factor   : 坐下后权重乘数（<1 表示安全后变松懈/少抢）
    chop_rate       : 每手平分（无人淘汰）的概率
    """
    P = cfg.players
    if weights is None:
        weights = [1.0] * P
    if len(weights) != P:
        raise ValueError("weights 长度必须等于 players")
    rng = random.Random(seed)

    squid_count = [0] * P
    total_hands = 0

    def pick_winner(active_w: list[float]) -> int:
        total = sum(active_w)
        r = rng.random() * total
        upto = 0.0
        for i, w in enumerate(active_w):
            upto += w
            if r <= upto:
                return i
        return len(active_w) - 1

    for _ in range(trials):
        standing = [True] * P
        n_standing = P
        while n_standing > 1:
            total_hands += 1
            if chop_rate and rng.random() < chop_rate:
                continue
            cur_w = [weights[i] * (1.0 if standing[i] else seated_factor)
                     for i in range(P)]
            w = pick_winner(cur_w)
            if standing[w]:
                standing[w] = False
                n_standing -= 1
        squid = standing.index(True)
        squid_count[squid] += 1

    squid_prob = [c / trials for c in squid_count]
    ev = [(-cfg.reward * (P - 1)) * p + cfg.reward * (1 - p) for p in squid_prob]
    return MCResult(squid_prob, ev, total_hands / trials, trials)


if __name__ == "__main__":
    cfg = SquidConfig(6, 10.0)

    print("=== 1) 对称（权重全相等）：应复现 1/6=16.67%, EV=0 ===")
    print(simulate(cfg, trials=200_000).report(cfg))

    print("\n=== 2) 玩家0是高手（每手赢的权重 2x），其余=1 ===")
    w = [2.0] + [1.0] * 5
    print(simulate(cfg, weights=w, trials=200_000).report(cfg))

    print("\n=== 3) 坐下后松懈(seated_factor=0.3) + 10% chop ===")
    print(simulate(cfg, seated_factor=0.3, chop_rate=0.10, trials=200_000).report(cfg))
