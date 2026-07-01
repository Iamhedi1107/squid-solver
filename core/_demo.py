# -*- coding: utf-8 -*-
from core.squid_value import SquidConfig, ev_stand, bounty, squid_prob, expected_hands
from core.squid_pot import equivalent_pot, equivalent_spr, required_equity_allin

cfg = SquidConfig(6, 10.0)
print(f"期望总手数 ≈ {expected_hands(cfg):.1f} 手（远超 5 手，与“十几局”吻合）\n")

print("【三口径赏金对比 (BB)】坐下的人正常抢池 -> 取 active=72/n")
print(f"{'n':>3} | {'站着EV':>7} | {'鱿鱼概率':>7} | {'下限60/n':>9} | {'真实(active)':>12} | {'上限60/(n-1)':>12}")
print("-" * 70)
for n in range(6, 1, -1):
    print(f"{n:>3} | {ev_stand(n,cfg):>7.1f} | {squid_prob(n,cfg)*100:>6.1f}% | "
          f"{bounty(n,cfg,'floor'):>9.1f} | {bounty(n,cfg,'active'):>12.1f} | "
          f"{bounty(n,cfg,'decisive'):>12.1f}")

print("\n【修正后 等效底池 / SPR / 全下所需胜率】(active 口径)")
stacks = [100, 50, 25]
print(f"{'n':>3} | {'赏金':>5} | {'等效底池':>7} | "
      + " | ".join(f"SPR@{s}" for s in stacks) + " || "
      + " | ".join(f"p*@{s}" for s in stacks))
print("-" * 78)
for n in range(6, 1, -1):
    b = bounty(n, cfg)
    pot = equivalent_pot(n, cfg)
    sprs = " | ".join(f"{equivalent_spr(n,s,cfg):>5.1f}" for s in stacks)
    eqs = " | ".join(f"{required_equity_allin(n,s,cfg)*100:>4.0f}%" for s in stacks)
    print(f"{n:>3} | {b:>5.1f} | {pot:>7.1f} | {sprs} || {eqs}")
