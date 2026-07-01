# -*- coding: utf-8 -*-
"""
鱿鱼价值引擎 —— 层 1：纯数学估值（零依赖）

游戏模型（站立德州扑克 / 淘汰局）：
  - 共 P 人，全部站着开局。
  - 每打一手，只有【单独赢下底池】的人坐下、永久安全（重复获胜无额外奖励）。
  - 弃牌出局 ≠ 安全，仍需继续站着。
  - 平分底池（chop）= 没人坐下，n 不变，赏金留到下一手。
  - 最后一个还站着的人 = 鱿鱼，付给其余每人 R（BB），即鱿鱼 -R*(P-1)，其余各 +R。

对称假设：每个还站着的人赢下下一手的概率相等。
推论：当还有 n 个人站着时，这 n 个人里每人当鱿鱼的概率都是 1/n（与谁已坐下无关）。

核心公式（单位 BB）：
  EV_stand(n)  = R * (1 - P/n)            站着、还有 n 人时某人的期望价值
  EV_safe      = +R                       已坐下（安全）的人锁定价值
  bounty(n)    = R - EV_stand(n-1)        赢下当前这手的边际价值（= 额外 ante）
               = R * P / (n-1)            赢家通吃、平分不发、chop 留到下一手
  P_squid(n)   = 1/n                      站着的某人最终当鱿鱼的概率
"""

from dataclasses import dataclass


@dataclass
class SquidConfig:
    """鱿鱼局参数。默认：6 人桌，鱿鱼给每人 10BB。"""
    players: int = 6        # P：总人数
    reward: float = 10.0    # R：鱿鱼付给每个非鱿鱼的额度（BB）

    def __post_init__(self):
        if self.players < 2:
            raise ValueError("players 至少为 2")
        if self.reward <= 0:
            raise ValueError("reward 必须为正")

    @property
    def squid_penalty(self) -> float:
        """鱿鱼的总损失（BB），负数。"""
        return -self.reward * (self.players - 1)


def ev_stand(n: int, cfg: SquidConfig) -> float:
    """还有 n 人站着时，其中某个站着的人的期望价值（BB）。

    n = players 时为开局值（应为 0）；n = 1 时即鱿鱼。
    """
    if not (1 <= n <= cfg.players):
        raise ValueError(f"n 必须在 [1, {cfg.players}]，收到 {n}")
    return cfg.reward * (1 - cfg.players / n)


def ev_safe(cfg: SquidConfig) -> float:
    """已坐下的人锁定的价值（BB）。"""
    return cfg.reward


def squid_prob(n: int, cfg: SquidConfig) -> float:
    """还有 n 人站着时，某个站着的人最终当鱿鱼的概率。"""
    if not (1 <= n <= cfg.players):
        raise ValueError(f"n 必须在 [1, {cfg.players}]，收到 {n}")
    return 1.0 / n


def bounty(n: int, cfg: SquidConfig, model: str = "active") -> float:
    """还有 n 人站着时，赢下当前这手的边际价值（BB）= 额外 ante。

    赢了 -> 立刻坐下锁 +R；不赢 -> 继续站着，继续价值 V(n)（因为坐下的人
    还在打牌、还能赢底池，加上 chop，这手大概率谁都没被淘汰，你还有后续机会）。

    三种口径（model）：
      "floor"     下限 = R - V(n)        = R*P/n
                  （把"不赢"当作仍停留在 n 人池，最保守）
      "active"    真实 = 坐下的人正常抢池、对称
                  = R*P^2 / (n*(P-1))    —— 默认，本局采用
      "decisive"  上限 = R - V(n-1)      = R*P/(n-1)
                  （假设"这手不赢就必有人坐下、我立刻掉一档"，仅真单挑时成立）

    推导（active）：ΔWin = R - E[继续价值 | 不赢]，其中不赢时赢家在其余 P-1 人中
    等概率，n-1 个站着 -> 以 (n-1)/(P-1) 概率有站着的人坐下、我掉到 V(n-1)，
    否则维持 V(n)。代入 V(n)=R(1-P/n) 化简即得 R*P^2/(n*(P-1))。
    """
    if not (2 <= n <= cfg.players):
        raise ValueError(f"bounty 的 n 必须在 [2, {cfg.players}]，收到 {n}")
    R, P = cfg.reward, cfg.players
    if model == "floor":
        return R * P / n
    if model == "decisive":
        return R * P / (n - 1)
    if model == "active":
        return R * P * P / (n * (P - 1))
    raise ValueError(f"未知 model: {model!r}，应为 floor/active/decisive")


def per_hand_ante(n: int, cfg: SquidConfig) -> float:
    """每手"滴血"= 正常打 vs 这手白弃 的 EV 差 = 站着每过一手被动失血的等效 ante。

    = bounty(active) - (R - V(n)) = R*P/(n*(P-1))。P=6,R=10 时即 12/n。
    """
    if not (2 <= n <= cfg.players):
        raise ValueError(f"per_hand_ante 的 n 必须在 [2, {cfg.players}]，收到 {n}")
    return cfg.reward * cfg.players / (n * (cfg.players - 1))


def expected_hands(cfg: SquidConfig) -> float:
    """对称、全员每手都打时，从开局到决出鱿鱼的期望手数（忽略 chop）。

    n 人站着时一手淘汰一个站着的人的概率 ≈ n/P，故该档期望 P/n 手。
    """
    P = cfg.players
    return sum(P / n for n in range(2, P + 1))


def value_table(cfg: SquidConfig) -> list[dict]:
    """生成各阶段的完整价值表，n 从 players 递减到 1。"""
    rows = []
    for n in range(cfg.players, 0, -1):
        rows.append({
            "standing": n,
            "ev_stand": ev_stand(n, cfg),
            "squid_prob": squid_prob(n, cfg),
            "bounty": bounty(n, cfg) if n >= 2 else None,
        })
    return rows


if __name__ == "__main__":
    cfg = SquidConfig(players=6, reward=10.0)
    print(f"鱿鱼局：{cfg.players} 人桌，鱿鱼付每人 {cfg.reward}BB，"
          f"鱿鱼总损失 {cfg.squid_penalty}BB\n")
    print(f"{'还站着 n':>8} | {'站着EV(BB)':>10} | {'当鱿鱼概率':>10} | {'赢这手价值/ante(BB)':>18}")
    print("-" * 60)
    for row in value_table(cfg):
        b = f"{row['bounty']:.2f}" if row["bounty"] is not None else "—（鱿鱼）"
        print(f"{row['standing']:>8} | {row['ev_stand']:>10.2f} | "
              f"{row['squid_prob']*100:>9.1f}% | {b:>18}")
