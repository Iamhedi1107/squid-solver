# -*- coding: utf-8 -*-
"""
鱿鱼价值引擎 —— 折算成「等效底池 / 等效 SPR / 全下所需胜率」

思路：鱿鱼赏金 bounty(n) 是一笔【赢家通吃】的死钱，把它折进底池，
这手就该当成一个更大的底池来打。给出三个能直接在桌上用的量：

  1. 等效底池  pot_eq = blinds + bounty(n)        （开打前已在中间的死钱，BB）
  2. 等效 SPR  spr_eq = eff_stack / pot_eq          （越小越该承诺/全下）
  3. 全下所需胜率 p* = eff_stack / (2*eff_stack + dead)
     —— 你压上 S 去博「对手的 S + 死钱」，盈亏平衡胜率。
        无赏金时 ≈50%；赏金越大，所需胜率越低 -> 越能放宽全下范围。

注：赏金赢家通吃、平分不发，所以上面把它当死钱是「能赢下时」的口径，
    实战中要打成独赢（逼弃牌）而非冒平分摊牌，赏金才真正到手。
"""

from core.squid_value import SquidConfig, bounty

BLINDS = 1.5  # SB(0.5) + BB(1) 的正常死钱，单位 BB


def equivalent_pot(n: int, cfg: SquidConfig, blinds: float = BLINDS) -> float:
    """等效起始底池（BB）= 正常大小盲死钱 + 鱿鱼赏金。"""
    return blinds + bounty(n, cfg)


def equivalent_spr(n: int, eff_stack: float, cfg: SquidConfig,
                   blinds: float = BLINDS) -> float:
    """等效 SPR = 有效筹码 / 等效底池。"""
    return eff_stack / equivalent_pot(n, cfg, blinds)


def required_equity_allin(n: int, eff_stack: float, cfg: SquidConfig,
                          blinds: float = BLINDS) -> float:
    """全下盈亏平衡所需胜率：压 S 博「对手 S + 死钱(含赏金)」。"""
    dead = equivalent_pot(n, cfg, blinds)
    return eff_stack / (2 * eff_stack + dead)


def _pot_label(spr: float) -> str:
    """用常见底池类型给 SPR 一个直觉标签。"""
    if spr >= 10:
        return "≈ 普通单加注底池(松)"
    if spr >= 5.5:
        return "≈ 单加注底池"
    if spr >= 2.5:
        return "≈ 3bet 底池"
    if spr >= 1.2:
        return "≈ 4bet 底池(临界承诺)"
    return "≈ 全下/已承诺"


if __name__ == "__main__":
    cfg = SquidConfig(players=6, reward=10.0)
    stacks = [100, 50, 25]
    print(f"鱿鱼局 {cfg.players} 人桌、鱿鱼付每人 {cfg.reward}BB，正常死钱 {BLINDS}BB\n")

    print("【等效底池 & SPR】")
    header = f"{'n':>3} | {'赏金':>6} | {'等效底池':>8} | " + \
        " | ".join(f"SPR@{s}BB" for s in stacks) + "  | 决赛圈打法感觉"
    print(header)
    print("-" * len(header))
    for n in range(cfg.players, 1, -1):
        b = bounty(n, cfg)
        pot = equivalent_pot(n, cfg)
        sprs = [equivalent_spr(n, s, cfg) for s in stacks]
        label = _pot_label(equivalent_spr(n, 100, cfg))  # 以 100BB 深给标签
        spr_str = " | ".join(f"{v:>6.1f} " for v in sprs)
        print(f"{n:>3} | {b:>6.1f} | {pot:>8.1f} | {spr_str} | {label}")

    print("\n【全下所需胜率 p*（越低越能放宽全下范围）】")
    header2 = f"{'n':>3} | " + " | ".join(f"{s}BB深" for s in stacks)
    print(header2)
    print("-" * len(header2))
    for n in range(cfg.players, 1, -1):
        eqs = [required_equity_allin(n, s, cfg) * 100 for s in stacks]
        eq_str = " | ".join(f"{v:>5.1f}%" for v in eqs)
        print(f"{n:>3} | {eq_str}")
