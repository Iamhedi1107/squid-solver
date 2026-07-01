# -*- coding: utf-8 -*-
import random


def simulate_stand_up_game(k_standing, hero_folds_first=False, total_players=6, penalty=50):
    standing = list(range(k_standing))
    hand_count = 0
    while len(standing) > 1:
        if hand_count == 0 and hero_folds_first:
            winner = random.choice(range(1, total_players))
        else:
            winner = random.choice(range(total_players))
        if winner in standing:
            standing.remove(winner)
        hand_count += 1
    if 0 in standing:
        return -penalty
    else:
        return penalty / (total_players - 1)


def run_monte_carlo(k_standing, iterations=100000):
    normal_ev_sum = 0
    fold_ev_sum = 0
    for _ in range(iterations):
        normal_ev_sum += simulate_stand_up_game(k_standing, hero_folds_first=False)
        fold_ev_sum += simulate_stand_up_game(k_standing, hero_folds_first=True)
    normal_ev = normal_ev_sum / iterations
    fold_ev = fold_ev_sum / iterations
    bleed = normal_ev - fold_ev
    print(f"--- 当前 {k_standing} 人站立 ---")
    print(f"模拟正常 EV: {normal_ev:.4f} (理论值: {10 - 60/k_standing:.4f})")
    print(f"模拟弃牌 EV: {fold_ev:.4f} (理论值: {10 - 72/k_standing:.4f})")
    print(f"每手牌 EV 滴血 (等效 Anti): {bleed:.4f} (理论值: {12/k_standing:.4f})\n")


if __name__ == "__main__":
    random.seed(42)
    for k in range(6, 1, -1):
        run_monte_carlo(k, 100000)
