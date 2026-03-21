"""Game models: weapons, units, squads, terrain"""
from __future__ import annotations
from dataclasses import dataclass, field
from random import randint
from typing import List


def d6() -> int:
    return randint(1, 6)


def change_roll(strength: int, toughness: int) -> int:
    if strength >= toughness * 2:
        return 2
    if strength > toughness:
        return 3
    if strength == toughness:
        return 4
    if strength * 2 <= toughness:
        return 6
    return 5


@dataclass
class Weapon:
    name: str
    range: int
    ballistic_skill: int
    strength: int
    ap: int
    damage: int
    shots: int = 1

    def attack_result(self, attacker: Unit, defender: Unit, ballistic_bonus: int = 0, defender_cover: bool = False) -> str:
        hits = 0
        target_score = max(2, self.ballistic_skill - ballistic_bonus)
        for _ in range(self.shots):
            roll = d6()
            if roll >= target_score:
                hits += 1
        if hits == 0:
            return f"{attacker.name} shoots {self.name} and misses."

        wounds = 0
        wound_roll = change_roll(self.strength, defender.toughness)
        for _ in range(hits):
            roll = d6()
            if roll >= wound_roll:
                wounds += 1
        saves = 0
        for _ in range(wounds):
            armor = defender.armor_save
            if defender_cover:
                armor = max(2, armor + 1)
            save_needed = max(armor - self.ap, 2)
            roll = d6()
            if roll < save_needed:
                saves += 1
        unsaved = max(wounds - saves, 0)
        damage_done = defender.take_damage(unsaved * self.damage)
        return (f"{attacker.name} fires {self.name}: hits {hits}, wounds {wounds}, "
                f"unsaved {unsaved} => damage {damage_done}")


@dataclass
class Unit:
    name: str
    movement: int
    weapon_skill: int
    ballistic_skill: int
    strength: int
    toughness: int
    wounds_max: int
    attacks: int
    leadership: int
    armor_save: int
    weapons: List[Weapon]
    current_wounds: int = field(init=False)
    is_leader: bool = False

    def __post_init__(self):
        self.current_wounds = self.wounds_max

    @property
    def is_alive(self) -> bool:
        return self.current_wounds > 0

    def take_damage(self, damage: int) -> int:
        before = self.current_wounds
        self.current_wounds = max(self.current_wounds - damage, 0)
        return before - self.current_wounds

    def wound_status(self) -> str:
        return f"{self.current_wounds}/{self.wounds_max}"


@dataclass
class Squad:
    name: str
    units: List[Unit]
    points: int

    @property
    def alive_units(self) -> List[Unit]:
        return [u for u in self.units if u.is_alive]

    @property
    def is_defeated(self) -> bool:
        return len(self.alive_units) == 0

    def total_wounds(self) -> int:
        return sum(u.current_wounds for u in self.alive_units)

    def __str__(self):
        alive = len(self.alive_units)
        return f"{self.name} ({alive} units, {self.total_wounds()} wounds)"


class TerrainFeature:
    def __init__(self, name: str, cover: bool):
        self.name = name
        self.cover = cover
