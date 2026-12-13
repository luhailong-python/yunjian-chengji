#!/usr/bin/env python3
"""
《云间城记》（OpenSC2K）10,000 局蒙特卡洛守城数值平衡仿真脚本（纯标准库，可复现种子）。
数值与规则严格对齐 battle/internal/sim/strategy.go 与 battle/internal/actor/defense_actor.go。

输出两层诊断：
  1. Live Baseline（10,000 局）：1:1 复现当前线上 Go 数值（Coop 1P / Coop 2P / 瑞兽迎春）。
  2. Stress Probe（默认 3,000 局，5.0x 血量 / 1.50x 移速 / 3.0x 撞击伤）：解除满胜率天花板效应，暴露 5 大阵法与 3 大塔流派在高压/无尽波次下的真实强度差。

用法:
    python scripts/sim_defense_balance.py
    python scripts/sim_defense_balance.py --matches 10000 --stress-matches 3000 --seed 20261213
"""

from __future__ import annotations

import argparse
import json
import math
import random
import statistics
import time
from collections import defaultdict
from dataclasses import dataclass

# === 1. 与 battle/internal/sim/strategy.go 1:1 对齐的静态表 ===
# Tuple layout: (cost, range, damage, cooldown_ms, splash_rad, slow_ms)
TOWER_SPECS = {
    "thunder": (40, 4.5, 46, 750, 0.0, 0),
    "water": (35, 4.0, 18, 1000, 1.8, 2600),
    "fire": (45, 3.8, 36, 1000, 2.2, 0),
}

# Tuple layout: (max_hp, speed_tiles_ps, core_damage, kill_spirit, kill_score)
ENEMY_SPECS = {
    "imp": (80, 2.3, 6, 14, 15),
    "golem": (240, 1.15, 16, 26, 35),
    "boss": (760, 0.85, 36, 75, 120),
    "nian_boss": (1120, 0.72, 42, 120, 220),
}

FORMATIONS = ("tianfu", "dizai", "fengyang", "yunchui", "huyi")
FORMATION_NAMES = {
    "tianfu": "天覆阵（金）",
    "dizai": "地载阵（土）",
    "fengyang": "风扬阵（木）",
    "yunchui": "云垂阵（水）",
    "huyi": "虎翼阵（火）",
}

WEEKLY_AFFIXES = ("metal", "wood", "water", "fire", "earth")
WEEKLY_AFFIX_NAMES = {
    "metal": "金·锋芒破阵周",
    "wood": "木·灵脉涤尘周",
    "water": "水·蓄势聚灵周",
    "fire": "火·烈焰连携周",
    "earth": "土·玄玉守御周",
}

BLESSING_IDS = (
    "boon_metal_splash",
    "boon_wood_spread",
    "boon_water_echo",
    "boon_fire_shield_blast",
    "boon_earth_clutch_shield",
    "thunder_chain",
    "water_frost",
    "fire_blazing",
    "spirit_spring",
    "jade_bastion",
    "fortune_gold",
)

STRATEGIES = ("thunder_heavy", "water_fire", "balanced")
STRATEGY_PREFS = {
    "thunder_heavy": {
        "boon_metal_splash": 5, "thunder_chain": 4, "spirit_spring": 4,
        "boon_earth_clutch_shield": 3, "jade_bastion": 3,
    },
    "water_fire": {
        "fire_blazing": 5, "water_frost": 5, "boon_wood_spread": 4,
        "spirit_spring": 4, "boon_earth_clutch_shield": 3,
    },
    "balanced": {
        "thunder_chain": 5, "fire_blazing": 5, "water_frost": 4,
        "boon_metal_splash": 4, "spirit_spring": 4,
    },
}

# 默认 24x24 道路（对齐 defense_actor.go:defaultRoadPath，总长 17.0 格）
ROAD_PATH = (
    (2.0, 10.0),
    (6.0, 10.0),
    (10.0, 10.0),
    (14.0, 10.0),
    (10.0, 7.0),
)
SEG_LENS = tuple(
    math.hypot(ROAD_PATH[i + 1][0] - ROAD_PATH[i][0], ROAD_PATH[i + 1][1] - ROAD_PATH[i][1])
    for i in range(len(ROAD_PATH) - 1)
)
LAST_ROAD_IDX = len(ROAD_PATH) - 1

# 沿路可建阵眼候选格（核心高覆盖位 vs 次优外围位）
CORE_SLOTS = (
    (9, 9), (11, 9), (10, 8), (8, 9), (12, 9),
    (7, 11), (9, 11), (11, 11), (6, 9), (13, 9),
)
OUTER_SLOTS = (
    (4, 9), (5, 11), (13, 11), (3, 11), (15, 9),
    (8, 7), (12, 7), (4, 12), (14, 12), (6, 12),
)


def coop_wave_plan(wave: int) -> tuple[tuple[str, int], ...]:
    if wave == 1:
        return (("imp", 5),)
    if wave == 2:
        return (("imp", 6), ("golem", 2))
    if wave == 3:
        return (("imp", 6), ("golem", 4))
    if wave == 4:
        return (("golem", 4), ("imp", 6), ("boss", 1))
    return (("golem", 4), ("boss", 2), ("imp", 6))


def scaled_coop_wave_plan(wave: int, defender_count: int) -> list[tuple[str, int]]:
    base = coop_wave_plan(wave)
    if defender_count <= 1:
        return list(base)
    dc = min(defender_count, 4)
    scale_pct = 100 + (dc - 1) * 45
    out: list[tuple[str, int]] = []
    for kind, cnt in base:
        scaled = (cnt * scale_pct + 99) // 100
        scaled = min(scaled, 5 if kind == "boss" else 24)
        out.append((kind, scaled))
    return out


def festival_beast_wave_plan(wave: int, defender_count: int) -> list[tuple[str, int]]:
    dc = max(1, min(defender_count, 4))
    extra = dc - 1
    if wave == 1:
        return [("imp", 5 + extra * 2), ("golem", 1 + extra)]
    if wave == 2:
        return [("golem", 3 + extra), ("imp", 6 + extra * 2)]
    return [("nian_boss", 1), ("imp", 4 + extra * 2), ("golem", 2 + extra)]


def pick_two_blessings(seed: int, active: set[str]) -> tuple[str, str]:
    pool = [b for b in BLESSING_IDS if b not in active]
    if len(pool) < 2:
        pool = list(BLESSING_IDS)
    s = abs(seed)
    i1 = s % len(pool)
    i2 = (i1 + 1 + ((s // 7) % (len(pool) - 1))) % len(pool)
    if i2 == i1:
        i2 = (i1 + 1) % len(pool)
    return pool[i1], pool[i2]


def choose_tower_kind(strategy: str, c_th: int, c_wa: int, c_fi: int, rng: random.Random) -> str:
    if strategy == "thunder_heavy":
        total = c_th + c_wa + c_fi
        if total == 0 or rng.random() < 0.85:
            return "thunder"
        return "water" if rng.random() < 0.6 else "fire"
    if strategy == "water_fire":
        return "water" if c_wa <= c_fi * 0.6 else "fire"
    # balanced: 水 -> 雷 -> 火 均衡轮转
    if c_wa <= c_th and c_wa <= c_fi:
        return "water"
    if c_th <= c_fi:
        return "thunder"
    return "fire"


@dataclass
class MatchOutcome:
    mode: str
    formation: str
    strategy: str
    affix: str
    victory: bool
    duration_sec: float
    waves_cleared: int
    hp_ratio: float
    total_kills: int
    leaks: int
    combos: int
    parries: int
    spirit_earned: int
    spirit_spent: int


def simulate_match(
    mode: str,
    defender_count: int,
    formation: str,
    strategy: str,
    affix: str,
    rng: random.Random,
    enemy_hp_mult: float = 1.0,
    enemy_speed_mult: float = 1.0,
    core_dmg_mult: float = 1.0,
) -> MatchOutcome:
    # 采样真实玩家城建加成与操作水平（新手 30% / 常规 48% / 老手 22%，零付费数值）
    tier = rng.random()
    if tier < 0.30:
        power_bonus = rng.randint(0, 20)
        water_bonus = rng.randint(0, 20)
        thunder_haste = rng.randint(0, 5)
        water_slow_syn = rng.randint(0, 5)
        repair_boost = rng.randint(0, 10)
        start_spirit_bonus = rng.randint(0, 10)
        max_hp_bonus = rng.randint(0, 20)
        action_cadence_ms = rng.randint(2400, 4200)
        max_towers_cap = rng.randint(3, 5)
        core_slot_prob = 0.45
        parry_skill_prob = 0.40
        skill_cd_ms = rng.randint(14000, 22000)
        opening_delay_ms = rng.randint(2500, 6000)
    elif tier < 0.78:
        power_bonus = rng.randint(15, 55)
        water_bonus = rng.randint(15, 55)
        thunder_haste = rng.randint(0, 12)
        water_slow_syn = rng.randint(0, 12)
        repair_boost = rng.randint(0, 18)
        start_spirit_bonus = rng.randint(0, 25)
        max_hp_bonus = rng.randint(10, 50)
        action_cadence_ms = rng.randint(1300, 2600)
        max_towers_cap = rng.randint(5, 8)
        core_slot_prob = 0.75
        parry_skill_prob = 0.70
        skill_cd_ms = rng.randint(11000, 17000)
        opening_delay_ms = rng.randint(800, 2800)
    else:
        power_bonus = rng.randint(45, 90)
        water_bonus = rng.randint(45, 90)
        thunder_haste = rng.randint(8, 22)
        water_slow_syn = rng.randint(8, 22)
        repair_boost = rng.randint(10, 30)
        start_spirit_bonus = rng.randint(15, 45)
        max_hp_bonus = rng.randint(30, 90)
        action_cadence_ms = rng.randint(700, 1500)
        max_towers_cap = rng.randint(7, 11)
        core_slot_prob = 0.92
        parry_skill_prob = 0.90
        skill_cd_ms = rng.randint(9000, 14000)
        opening_delay_ms = rng.randint(200, 1200)

    is_festival = (mode == "festival_beast")
    max_waves = 3 if is_festival else 5
    remain_ms = 240000 if is_festival else 210000
    max_hp = 240 + power_bonus + water_bonus + max_hp_bonus
    city_hp = max_hp
    core_shield = 40 if formation == "dizai" else 0
    shield_ms = 0
    reinforce_ms = 0
    clutch_shield_used = False
    skill_cast_count = 0

    init_spirit = 140 + power_bonus // 2 + start_spirit_bonus
    spirits = [init_spirit] * defender_count
    spirit_earned = init_spirit * defender_count
    spirit_spent = 0
    action_timers = [opening_delay_ms + rng.randint(0, 600) for _ in range(defender_count)]
    skill_timers = [rng.randint(3000, 8000) for _ in range(defender_count)]

    core_pool = list(CORE_SLOTS)
    outer_pool = list(OUTER_SLOTS)
    rng.shuffle(core_pool)
    rng.shuffle(outer_pool)
    slot_queue: list[tuple[int, int]] = []
    while core_pool or outer_pool:
        if core_pool and (not outer_pool or rng.random() < core_slot_prob):
            slot_queue.append(core_pool.pop())
        else:
            slot_queue.append(outer_pool.pop())

    # Tower list entry: [kind, x, y, level, cooldown_ms, rng_sq]
    towers: list[list] = []
    c_th = c_wa = c_fi = 0
    # Enemy list entry: [kind, x, y, hp, max_hp, path_idx, seg_prog, slow_ms, base_speed, core_dmg, kill_spirit]
    enemies: list[list] = []
    pending_spawns: list[str] = []

    current_wave = 0
    wave_cooldown_ms = 1200
    spawn_cooldown_ms = 0
    spirit_regen_acc_ms = 0
    wood_regen_acc_ms = 0
    telegraph_cd_ms = 4500
    telegraph_rem_ms = 0
    telegraph_dmg_acc = 0
    parry_count = 0
    total_kills = 0
    leaks = 0
    combo_count = 0
    active_blessings: set[str] = set()
    blessing_seed = rng.randint(17, 1000000)
    pref_map = STRATEGY_PREFS[strategy]

    cost_pct = 100 - (20 if formation == "yunchui" else 0) - (20 if affix == "water" else 0)
    if cost_pct < 50:
        cost_pct = 50
    shield_cost = max(10, 35 * cost_pct // 100)
    repair_cost = max(10, 40 * cost_pct // 100)
    reinforce_cost = max(10, 30 * cost_pct // 100)

    is_tianfu = (formation == "tianfu")
    is_dizai = (formation == "dizai")
    is_fengyang = (formation == "fengyang")
    is_yunchui = (formation == "yunchui")
    is_huyi = (formation == "huyi")
    is_metal_aff = (affix == "metal")
    is_wood_aff = (affix == "wood")
    is_water_aff = (affix == "water")
    is_fire_aff = (affix == "fire")
    is_earth_aff = (affix == "earth")

    def complete_parry() -> None:
        nonlocal telegraph_rem_ms, telegraph_dmg_acc, telegraph_cd_ms, parry_count, spirit_earned
        telegraph_rem_ms = 0
        telegraph_dmg_acc = 0
        telegraph_cd_ms = 7000
        parry_count += 1
        for i in range(defender_count):
            before = spirits[i]
            spirits[i] = min(400, before + 30)
            spirit_earned += spirits[i] - before
        for e in enemies:
            if e[0] == "nian_boss" and e[3] > 0:
                if e[7] < 3000:
                    e[7] = 3000
                break

    def damage_enemy(e: list, dmg: int, slow_ms: int) -> None:
        nonlocal telegraph_dmg_acc, total_kills, spirit_earned
        if e[3] <= 0:
            return
        was_slowed = e[7] > 0
        e[3] -= dmg
        if slow_ms > 0 and slow_ms > e[7]:
            e[7] = slow_ms
        if is_festival and e[0] == "nian_boss" and telegraph_rem_ms > 0:
            telegraph_dmg_acc += dmg
            if telegraph_dmg_acc >= 180:
                complete_parry()
        if e[3] <= 0:
            if was_slowed and "boon_wood_spread" in active_blessings:
                ex, ey = e[1], e[2]
                for other in enemies:
                    if other is not e and other[3] > 0:
                        dx = other[1] - ex
                        dy = other[2] - ey
                        if dx * dx + dy * dy <= 6.25 and other[7] < 2000:
                            other[7] = 2000
            total_kills += 1
            gain = e[10]
            for i in range(defender_count):
                before = spirits[i]
                spirits[i] = min(400, before + gain)
                spirit_earned += spirits[i] - before

    def trigger_shield_blast() -> None:
        for e in enemies:
            if e[3] > 0:
                damage_enemy(e, 120, 0)

    def apply_core_damage(raw_dmg: int) -> bool:
        nonlocal city_hp, core_shield, shield_ms, clutch_shield_used
        dmg = raw_dmg
        if is_earth_aff:
            dmg = dmg * 110 // 100
        if is_dizai:
            dmg = max(1, dmg * 90 // 100)
        if shield_ms > 0:
            dmg = max(1, dmg // 2)
        if core_shield > 0:
            if core_shield >= dmg:
                core_shield -= dmg
                dmg = 0
            else:
                dmg -= core_shield
                core_shield = 0
            if core_shield == 0 and "boon_fire_shield_blast" in active_blessings:
                trigger_shield_blast()
        city_hp = max(0, city_hp - dmg)
        if (
            city_hp > 0
            and city_hp * 100 <= max_hp * 35
            and "boon_earth_clutch_shield" in active_blessings
            and not clutch_shield_used
        ):
            clutch_shield_used = True
            core_shield += 60
            if shield_ms < 3000:
                shield_ms = 3000
        return city_hp <= 0

    def cast_skill(p_idx: int, skill: str) -> bool:
        nonlocal shield_ms, core_shield, city_hp, reinforce_ms, skill_cast_count, spirit_spent, spirit_earned
        if skill == "shield":
            if spirits[p_idx] < shield_cost:
                return False
            spirits[p_idx] -= shield_cost
            spirit_spent += shield_cost
            dur = 9000 if "jade_bastion" in active_blessings else 6000
            if shield_ms < dur:
                shield_ms = dur
            if is_earth_aff:
                core_shield += 35
            if is_festival and telegraph_rem_ms > 0:
                complete_parry()
        elif skill == "repair":
            if spirits[p_idx] < repair_cost:
                return False
            spirits[p_idx] -= repair_cost
            spirit_spent += repair_cost
            heal = (55 + water_bonus // 4) * (100 + repair_boost) // 100
            city_hp = min(max_hp, city_hp + heal)
        elif skill == "reinforce":
            if spirits[p_idx] < reinforce_cost:
                return False
            spirits[p_idx] -= reinforce_cost
            spirit_spent += reinforce_cost
            reinforce_ms = 6000
            for i in range(defender_count):
                before = spirits[i]
                spirits[i] = min(400, before + 28)
                spirit_earned += spirits[i] - before
        else:
            return False

        if is_wood_aff:
            before = spirits[p_idx]
            spirits[p_idx] = min(400, before + 12)
            spirit_earned += spirits[p_idx] - before
        skill_cast_count += 1
        if "boon_water_echo" in active_blessings and skill_cast_count % 3 == 0:
            if skill == "shield":
                shield_ms += 3300
                core_shield += 25
            elif skill == "repair":
                city_hp = min(max_hp, city_hp + 35)
            elif skill == "reinforce":
                for i in range(defender_count):
                    before = spirits[i]
                    spirits[i] = min(400, before + 16)
                    spirit_earned += spirits[i] - before
        return True

    dt_ms = 100
    dt_sec = 0.1
    elapsed_ms = 0
    victory = False
    max_sim_ms = remain_ms + 60000
    base_def_regen = 5 + power_bonus // 25 + (2 if is_fengyang else 0)
    thunder_cd_base = max(320, 750 * (100 - thunder_haste) // 100) if thunder_haste > 0 else 750

    while elapsed_ms < max_sim_ms:
        elapsed_ms += dt_ms

        # 0. 玩家建塔 / 升级 / 主动技能决策
        for p_idx in range(defender_count):
            skill_timers[p_idx] -= dt_ms
            if skill_timers[p_idx] <= 0:
                casted = False
                if is_festival and telegraph_rem_ms > 0 and rng.random() < parry_skill_prob:
                    casted = cast_skill(p_idx, "shield")
                elif city_hp * 100 <= max_hp * 68 and spirits[p_idx] >= repair_cost:
                    casted = cast_skill(p_idx, "repair")
                elif len(enemies) >= 4 and shield_ms == 0 and any(e[5] >= 3 for e in enemies) and spirits[p_idx] >= shield_cost:
                    casted = cast_skill(p_idx, "shield")
                elif len(enemies) >= 4 and len(towers) >= 3 and reinforce_ms == 0 and spirits[p_idx] >= reinforce_cost + 20:
                    casted = cast_skill(p_idx, "reinforce")
                skill_timers[p_idx] = skill_cd_ms if casted else 800

            action_timers[p_idx] -= dt_ms
            if action_timers[p_idx] <= 0:
                action_timers[p_idx] = action_cadence_ms
                want_kind = choose_tower_kind(strategy, c_th, c_wa, c_fi, rng)
                want_spec = TOWER_SPECS[want_kind]
                want_cost = want_spec[0]
                need_upgrade = (
                    len(towers) >= max_towers_cap * defender_count
                    or not slot_queue
                    or (len(towers) >= 3 * defender_count and rng.random() < 0.35)
                )
                if not need_upgrade and spirits[p_idx] >= want_cost:
                    sx, sy = slot_queue.pop(0)
                    spirits[p_idx] -= want_cost
                    spirit_spent += want_cost
                    r_val = want_spec[1] + (0.5 if (want_kind == "thunder" and is_tianfu) else 0.0)
                    towers.append([want_kind, float(sx), float(sy), 1, 0, r_val * r_val])
                    if want_kind == "thunder":
                        c_th += 1
                    elif want_kind == "water":
                        c_wa += 1
                    else:
                        c_fi += 1
                else:
                    best_t = None
                    best_key = (99, 99)
                    sp_now = spirits[p_idx]
                    for t in towers:
                        lvl = t[3]
                        if lvl < 3:
                            t_cost = TOWER_SPECS[t[0]][0]
                            if sp_now >= t_cost:
                                key = (lvl, 0 if t[0] != "water" else 1)
                                if key < best_key:
                                    best_key = key
                                    best_t = t
                    if best_t is not None:
                        u_cost = TOWER_SPECS[best_t[0]][0]
                        spirits[p_idx] -= u_cost
                        spirit_spent += u_cost
                        best_t[3] += 1

        # 1. 倒计时与灵力自然回复
        prev_shield = shield_ms
        if shield_ms > 0:
            shield_ms = max(0, shield_ms - dt_ms)
            if prev_shield > 0 and shield_ms == 0 and "boon_fire_shield_blast" in active_blessings:
                trigger_shield_blast()
        if reinforce_ms > 0:
            reinforce_ms = max(0, reinforce_ms - dt_ms)
        remain_ms = max(0, remain_ms - dt_ms)

        spirit_regen_acc_ms += dt_ms
        if spirit_regen_acc_ms >= 1000:
            spirit_regen_acc_ms -= 1000
            def_regen = base_def_regen + (2 if "spirit_spring" in active_blessings else 0)
            for i in range(defender_count):
                before = spirits[i]
                spirits[i] = min(400, before + def_regen)
                spirit_earned += spirits[i] - before

        # 1.5 木·灵脉涤尘周：石傀/妖将每 5 秒自愈 3%
        if is_wood_aff and enemies:
            wood_regen_acc_ms += dt_ms
            if wood_regen_acc_ms >= 5000:
                wood_regen_acc_ms -= 5000
                for e in enemies:
                    if e[3] > 0 and e[0] != "imp":
                        heal = max(1, e[4] * 3 // 100)
                        e[3] = min(e[4], e[3] + heal)

        # 2. 波次推进与波间奇策二选一
        if not pending_spawns and not enemies:
            if current_wave >= max_waves:
                victory = True
                break
            if current_wave > 0 and wave_cooldown_ms > 400:
                b1, b2 = pick_two_blessings(blessing_seed + current_wave * 31, active_blessings)
                s1 = pref_map.get(b1, 1)
                s2 = pref_map.get(b2, 1)
                chosen_b = b1 if (s1 > s2 or (s1 == s2 and rng.random() < 0.5)) else b2
                active_blessings.add(chosen_b)
                if chosen_b == "spirit_spring":
                    for i in range(defender_count):
                        before = spirits[i]
                        spirits[i] = min(400, before + 45)
                        spirit_earned += spirits[i] - before
                elif chosen_b == "jade_bastion":
                    city_hp = min(max_hp, city_hp + 55)
                wave_cooldown_ms = 400
            wave_cooldown_ms -= dt_ms
            if wave_cooldown_ms <= 0:
                current_wave += 1
                plan = (
                    festival_beast_wave_plan(current_wave, defender_count)
                    if is_festival
                    else scaled_coop_wave_plan(current_wave, defender_count)
                )
                for kind, cnt in plan:
                    pending_spawns.extend([kind] * cnt)
                wave_cooldown_ms = 6000

        # 3. 按 550ms 节拍出怪
        if pending_spawns:
            spawn_cooldown_ms -= dt_ms
            if spawn_cooldown_ms <= 0:
                kind = pending_spawns.pop(0)
                base_hp, base_spd, c_dmg, k_spirit, _ = ENEMY_SPECS[kind]
                scale = 1.0 + 0.14 * max(0, current_wave - 1)
                hp = int(base_hp * scale * enemy_hp_mult)
                if is_metal_aff:
                    hp = hp * 110 // 100
                enemies.append([
                    kind,
                    ROAD_PATH[0][0],
                    ROAD_PATH[0][1],
                    hp,
                    hp,
                    0,
                    0.0,
                    0,
                    base_spd * enemy_speed_mult,
                    max(1, int(round(c_dmg * core_dmg_mult))),
                    k_spirit,
                ])
                spawn_cooldown_ms = 550

        # 4. 阵塔开火与元素联动
        if enemies and towers:
            speed_mult = (1.4 if reinforce_ms > 0 else 1.0) * (1.2 if is_fengyang else 1.0)
            cd_step = int(dt_ms * speed_mult)
            earth_boost = is_earth_aff and shield_ms > 0
            has_fire_blazing = "fire_blazing" in active_blessings
            has_water_frost = "water_frost" in active_blessings
            has_thunder_chain = "thunder_chain" in active_blessings
            has_metal_splash = "boon_metal_splash" in active_blessings

            for t in towers:
                if t[4] > 0:
                    t[4] -= cd_step
                    if t[4] > 0:
                        continue
                kind = t[0]
                tx = t[1]
                ty = t[2]
                rng_sq = t[5]

                target = None
                best_prog = -1.0
                for e in enemies:
                    if e[3] <= 0:
                        continue
                    dx = e[1] - tx
                    dy = e[2] - ty
                    if dx * dx + dy * dy <= rng_sq:
                        prog = e[5] + e[6]
                        if prog > best_prog:
                            best_prog = prog
                            target = e
                if target is None:
                    continue

                _, _, base_dmg, base_cd, splash_rad, slow_ms = TOWER_SPECS[kind]
                dmg = int(base_dmg * (1.0 + 0.35 * (t[3] - 1)))

                if kind == "thunder":
                    if is_tianfu:
                        dmg = dmg * 115 // 100
                    if is_metal_aff:
                        dmg = dmg * 115 // 100
                    t[4] = thunder_cd_base
                elif kind == "fire":
                    if has_fire_blazing:
                        dmg = dmg * 130 // 100
                    if is_huyi:
                        dmg = dmg * 125 // 100
                    if is_fire_aff:
                        dmg = dmg * 120 // 100
                    t[4] = base_cd
                else:
                    t[4] = base_cd
                    if water_slow_syn > 0:
                        slow_ms = slow_ms * (100 + water_slow_syn) // 100
                    if is_yunchui:
                        slow_ms = slow_ms * 135 // 100
                    if is_water_aff:
                        slow_ms = slow_ms * 125 // 100
                    if has_water_frost:
                        slow_ms = slow_ms * 140 // 100
                        splash_rad += 0.5

                if earth_boost:
                    dmg = dmg * 110 // 100

                if kind == "thunder" and target[7] > 0:
                    dmg = dmg * (160 if has_thunder_chain else 135) // 100
                    combo_count += 1

                if splash_rad > 0.0:
                    sp_sq = splash_rad * splash_rad
                    targ_x, targ_y = target[1], target[2]
                    triggered_scorch = False
                    scorch_pct = (140 if has_fire_blazing else 125) + (15 if is_huyi else 0)
                    for e in enemies:
                        if e[3] <= 0:
                            continue
                        dx = e[1] - targ_x
                        dy = e[2] - targ_y
                        if dx * dx + dy * dy <= sp_sq:
                            hit_dmg = dmg
                            if kind == "fire" and e[7] > 0:
                                hit_dmg = hit_dmg * scorch_pct // 100
                                triggered_scorch = True
                            damage_enemy(e, hit_dmg, slow_ms)
                    if triggered_scorch:
                        combo_count += 1
                else:
                    damage_enemy(target, dmg, slow_ms)
                    if kind == "thunder" and has_metal_splash:
                        splash_dmg = max(1, dmg * 40 // 100)
                        targ_x, targ_y = target[1], target[2]
                        for other in enemies:
                            if other is not target and other[3] > 0:
                                dx = other[1] - targ_x
                                dy = other[2] - targ_y
                                if dx * dx + dy * dy <= 9.0:
                                    damage_enemy(other, splash_dmg, 0)
                                    break

        # 4.5 瑞兽迎春重踏预警判定
        if is_festival:
            has_nian = any(e[0] == "nian_boss" and e[3] > 0 for e in enemies)
            if not has_nian:
                telegraph_rem_ms = 0
                telegraph_dmg_acc = 0
            elif telegraph_rem_ms > 0:
                telegraph_rem_ms = max(0, telegraph_rem_ms - dt_ms)
                if telegraph_rem_ms == 0:
                    telegraph_dmg_acc = 0
                    if apply_core_damage(max(1, int(round(28 * core_dmg_mult)))):
                        victory = False
                        break
                    telegraph_cd_ms = 6500
            else:
                telegraph_cd_ms -= dt_ms
                if telegraph_cd_ms <= 0:
                    telegraph_rem_ms = 2500
                    telegraph_dmg_acc = 0

        # 5. 推进敌军并结算撞击城防
        if enemies:
            alive: list[list] = []
            lost = False
            for e in enemies:
                if e[3] <= 0:
                    continue
                if e[7] > 0:
                    e[7] = max(0, e[7] - dt_ms)
                spd = e[8]
                if is_water_aff:
                    spd *= 1.08
                if is_fire_aff and (e[0] == "boss" or e[0] == "nian_boss") and e[3] * 100 <= e[4] * 60:
                    spd *= 1.18
                if e[7] > 0:
                    spd *= 0.55

                step = spd * dt_sec
                idx = e[5]
                prog = e[6]
                while step > 0.0 and idx < LAST_ROAD_IDX:
                    seg_len = SEG_LENS[idx]
                    rem = seg_len * (1.0 - prog)
                    if step >= rem:
                        step -= rem
                        idx += 1
                        prog = 0.0
                        e[1], e[2] = ROAD_PATH[idx]
                    else:
                        prog += step / seg_len
                        p0 = ROAD_PATH[idx]
                        p1 = ROAD_PATH[idx + 1]
                        e[1] = p0[0] + (p1[0] - p0[0]) * prog
                        e[2] = p0[1] + (p1[1] - p0[1]) * prog
                        step = 0.0
                e[5] = idx
                e[6] = prog

                if idx >= LAST_ROAD_IDX:
                    leaks += 1
                    if apply_core_damage(e[9]):
                        lost = True
                        break
                else:
                    alive.append(e)
            enemies = alive
            if lost:
                victory = False
                break

        # 6. 击退全部波次胜利
        if current_wave >= max_waves and not pending_spawns and not enemies:
            victory = True
            break

    waves_cleared = current_wave if victory else max(0, current_wave - 1)
    return MatchOutcome(
        mode=mode,
        formation=formation,
        strategy=strategy,
        affix=affix,
        victory=victory,
        duration_sec=elapsed_ms / 1000.0,
        waves_cleared=waves_cleared,
        hp_ratio=city_hp / max_hp if max_hp > 0 else 0.0,
        total_kills=total_kills,
        leaks=leaks,
        combos=combo_count,
        parries=parry_count,
        spirit_earned=spirit_earned,
        spirit_spent=spirit_spent,
    )


def agg_outcomes(items: list[MatchOutcome]) -> dict:
    n = len(items)
    if n == 0:
        return {}
    wins = sum(1 for x in items if x.victory)
    durs = sorted(x.duration_sec for x in items)
    return {
        "matches": n,
        "wins": wins,
        "win_rate_pct": round(100.0 * wins / n, 2),
        "avg_duration_sec": round(statistics.mean(durs), 2),
        "p95_duration_sec": round(durs[int(0.95 * (n - 1))], 2),
        "avg_hp_ratio_pct": round(100.0 * statistics.mean(x.hp_ratio for x in items), 2),
        "avg_leaks": round(statistics.mean(x.leaks for x in items), 2),
        "avg_kills": round(statistics.mean(x.total_kills for x in items), 2),
        "avg_combos": round(statistics.mean(x.combos for x in items), 2),
        "avg_parries": round(statistics.mean(x.parries for x in items), 2),
        "avg_spirit_earned": round(statistics.mean(x.spirit_earned for x in items), 1),
        "avg_spirit_spent": round(statistics.mean(x.spirit_spent for x in items), 1),
    }


def summarize(outcomes: list[MatchOutcome]) -> dict:
    by_mode = defaultdict(list)
    by_formation = defaultdict(list)
    by_strategy = defaultdict(list)
    by_affix = defaultdict(list)
    by_mode_formation = defaultdict(list)
    by_mode_strategy = defaultdict(list)

    for o in outcomes:
        by_mode[o.mode].append(o)
        by_formation[o.formation].append(o)
        by_strategy[o.strategy].append(o)
        by_affix[o.affix].append(o)
        by_mode_formation[(o.mode, o.formation)].append(o)
        by_mode_strategy[(o.mode, o.strategy)].append(o)

    formation_stats = {f: agg_outcomes(by_formation[f]) for f in FORMATIONS}
    form_rates = [formation_stats[f]["win_rate_pct"] for f in FORMATIONS]
    overall_form_spread = round(max(form_rates) - min(form_rates), 2)

    strategy_stats = {s: agg_outcomes(by_strategy[s]) for s in STRATEGIES}
    strat_rates = [strategy_stats[s]["win_rate_pct"] for s in STRATEGIES]
    overall_strat_spread = round(max(strat_rates) - min(strat_rates), 2)

    mode_stats = {}
    for m in ("coop_1p", "coop_2p", "festival_beast"):
        if not by_mode[m]:
            continue
        f_rates = [agg_outcomes(by_mode_formation[(m, f)])["win_rate_pct"] for f in FORMATIONS]
        s_rates = [agg_outcomes(by_mode_strategy[(m, s)])["win_rate_pct"] for s in STRATEGIES]
        mode_stats[m] = {
            **agg_outcomes(by_mode[m]),
            "formation_spread_pct": round(max(f_rates) - min(f_rates), 2),
            "strategy_spread_pct": round(max(s_rates) - min(s_rates), 2),
            "by_formation": {f: agg_outcomes(by_mode_formation[(m, f)]) for f in FORMATIONS},
            "by_strategy": {s: agg_outcomes(by_mode_strategy[(m, s)]) for s in STRATEGIES},
        }

    return {
        "overall": agg_outcomes(outcomes),
        "formation_spread_pct": overall_form_spread,
        "strategy_spread_pct": overall_strat_spread,
        "formation_spread_pass": overall_form_spread <= 8.0,
        "by_mode": mode_stats,
        "by_formation": formation_stats,
        "by_strategy": strategy_stats,
        "by_affix": {a: agg_outcomes(by_affix[a]) for a in WEEKLY_AFFIXES},
    }


def run_batch(
    total_matches: int,
    rng: random.Random,
    enemy_hp_mult: float = 1.0,
    enemy_speed_mult: float = 1.0,
    core_dmg_mult: float = 1.0,
) -> list[MatchOutcome]:
    # 对 10,000 局精准分配：3,375 coop_1p + 3,375 coop_2p + 3,250 festival_beast
    # 保证 5 套阵法各精确 2,000 局、5 周常词缀各精确 2,000 局
    if total_matches == 10000:
        counts = (("coop_1p", 1, 3375), ("coop_2p", 2, 3375), ("festival_beast", 1, 3250))
    else:
        m1 = total_matches // 3
        m2 = total_matches // 3
        m3 = total_matches - m1 - m2
        counts = (("coop_1p", 1, m1), ("coop_2p", 2, m2), ("festival_beast", 1, m3))

    # 让 (formation, affix) 周期为 25（整除 3375 与 3250），strategy 轮转步进避免周期对齐偏差
    outcomes: list[MatchOutcome] = []
    global_idx = 0
    for mode_key, def_cnt, count in counts:
        for i in range(count):
            formation = FORMATIONS[i % 5]
            affix = WEEKLY_AFFIXES[(i // 5) % 5]
            strategy = STRATEGIES[global_idx % 3]
            global_idx += 1
            actual_dc = (1 if (i % 2 == 0) else 2) if mode_key == "festival_beast" else def_cnt
            sim_mode = "festival_beast" if mode_key == "festival_beast" else "coop_wave"
            out = simulate_match(
                sim_mode,
                actual_dc,
                formation,
                strategy,
                affix,
                rng,
                enemy_hp_mult=enemy_hp_mult,
                enemy_speed_mult=enemy_speed_mult,
                core_dmg_mult=core_dmg_mult,
            )
            out.mode = mode_key
            outcomes.append(out)
    return outcomes


def print_summary(title: str, report: dict) -> None:
    ov = report["overall"]
    print(f"=== {title} ===")
    print(
        f"Matches: {ov['matches']} | Clear Rate: {ov['win_rate_pct']:.2f}% | "
        f"Avg Duration: {ov['avg_duration_sec']:.2f}s (P95: {ov['p95_duration_sec']:.2f}s) | "
        f"Avg HP Left: {ov['avg_hp_ratio_pct']:.2f}% | Avg Leaks: {ov['avg_leaks']:.2f}"
    )
    print(
        f"Economy: Avg Spirit Earned={ov['avg_spirit_earned']:.1f}, Spent={ov['avg_spirit_spent']:.1f} "
        f"({100.0 * ov['avg_spirit_spent'] / max(1.0, ov['avg_spirit_earned']):.1f}% spent)"
    )
    print(
        f"Max Formation Win-Rate Spread: {report['formation_spread_pct']:.2f}% "
        f"({'PASS <= 8%' if report['formation_spread_pass'] else 'WARN > 8%'}) | "
        f"Max Strategy Spread: {report['strategy_spread_pct']:.2f}%\n"
    )

    print("--- By Mode ---")
    for m, ms in report["by_mode"].items():
        extra = f" | parries={ms['avg_parries']:.2f}" if m == "festival_beast" else ""
        print(
            f"  {m:15s} n={ms['matches']:4d} | clear={ms['win_rate_pct']:6.2f}% | "
            f"dur={ms['avg_duration_sec']:5.2f}s | hp={ms['avg_hp_ratio_pct']:5.2f}% | "
            f"leaks={ms['avg_leaks']:4.2f} | form_spread={ms['formation_spread_pct']:5.2f}% | "
            f"strat_spread={ms['strategy_spread_pct']:5.2f}%{extra}"
        )

    print("\n--- By Formation ---")
    for f in FORMATIONS:
        fs = report["by_formation"][f]
        print(
            f"  {f:10s} ({FORMATION_NAMES[f]}) n={fs['matches']:4d} | clear={fs['win_rate_pct']:6.2f}% | "
            f"dur={fs['avg_duration_sec']:5.2f}s | hp={fs['avg_hp_ratio_pct']:5.2f}% | "
            f"leaks={fs['avg_leaks']:4.2f} | combos={fs['avg_combos']:5.2f}"
        )

    print("\n--- By Tower Strategy ---")
    for s in STRATEGIES:
        ss = report["by_strategy"][s]
        print(
            f"  {s:14s} n={ss['matches']:4d} | clear={ss['win_rate_pct']:6.2f}% | "
            f"dur={ss['avg_duration_sec']:5.2f}s | hp={ss['avg_hp_ratio_pct']:5.2f}% | "
            f"leaks={ss['avg_leaks']:4.2f} | combos={ss['avg_combos']:5.2f}"
        )

    print("\n--- By Weekly WuXing Affix ---")
    for a in WEEKLY_AFFIXES:
        ax = report["by_affix"][a]
        print(
            f"  {a:8s} ({WEEKLY_AFFIX_NAMES[a]}) n={ax['matches']:4d} | clear={ax['win_rate_pct']:6.2f}% | "
            f"dur={ax['avg_duration_sec']:5.2f}s | hp={ax['avg_hp_ratio_pct']:5.2f}% | leaks={ax['avg_leaks']:4.2f}"
        )

    print("\n--- Mode x Strategy Detail ---")
    for m, ms in report["by_mode"].items():
        row = " | ".join(f"{s}={ms['by_strategy'][s]['win_rate_pct']:5.2f}%" for s in STRATEGIES)
        print(f"  {m:15s}: {row}")

    print("\n--- Mode x Formation Detail ---")
    for m, ms in report["by_mode"].items():
        row = " | ".join(f"{f}={ms['by_formation'][f]['win_rate_pct']:5.2f}%" for f in FORMATIONS)
        print(f"  {m:15s}: {row}")
    print()


def main() -> None:
    parser = argparse.ArgumentParser(description="OpenSC2K 10,000-game Monte Carlo defense balance simulator")
    parser.add_argument("--matches", type=int, default=10000, help="Live-baseline simulated matches (default: 10000)")
    parser.add_argument(
        "--stress-matches",
        type=int,
        default=3000,
        help="High-pressure sensitivity probe matches at 5.0x HP / 1.50x speed / 3.0x core dmg (0 to skip)",
    )
    parser.add_argument("--seed", type=int, default=20261213, help="Deterministic RNG seed")
    parser.add_argument("--json-out", type=str, default="", help="Optional path to write full JSON summary")
    args = parser.parse_args()

    t0 = time.perf_counter()
    rng = random.Random(args.seed)
    live_outcomes = run_batch(args.matches, rng, enemy_hp_mult=1.0, enemy_speed_mult=1.0, core_dmg_mult=1.0)
    live_report = summarize(live_outcomes)

    stress_report = None
    if args.stress_matches > 0:
        stress_outcomes = run_batch(
            args.stress_matches,
            rng,
            enemy_hp_mult=5.0,
            enemy_speed_mult=1.50,
            core_dmg_mult=3.0,
        )
        stress_report = summarize(stress_outcomes)

    elapsed = time.perf_counter() - t0

    print(f"Seed: {args.seed} | Total Elapsed: {elapsed:.2f}s\n")
    print_summary(f"Live Baseline ({args.matches} Matches, 1.0x HP / 1.0x Speed / 1.0x CoreDmg)", live_report)
    if stress_report is not None:
        print_summary(
            f"Heroic/Endless Pressure Probe ({args.stress_matches} Matches, 5.0x HP / 1.50x Speed / 3.0x CoreDmg)",
            stress_report,
        )

    if args.json_out:
        payload = {
            "meta": {
                "seed": args.seed,
                "live_matches": args.matches,
                "stress_matches": args.stress_matches,
                "elapsed_sec": round(elapsed, 2),
            },
            "live_baseline": live_report,
            "stress_probe": stress_report,
        }
        with open(args.json_out, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
