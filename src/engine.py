"""Game engine with turn logic and campaign flow."""
from __future__ import annotations
import json
import os
from random import choice
from typing import Optional

from src.models import (  # type: ignore
    Squad,
    Unit,
    Weapon,
    TerrainFeature,
    d6,
    change_roll,
)


class Game:
    """Newest edition tabletop game engine."""

    def __init__(self, points_cap: int = 500, build_roster: bool = True):
        self.grid_width = 8
        self.grid_height = 6
        self.points_cap = points_cap
        if build_roster:
            units = self._build_player_roster(points_cap)
            self.player = Squad(name="Ultramarines", points=self.points_cap, units=units)
        else:
            self.player = self._create_ultramarines()
        self.enemy = self._create_chaos()
        self.turn_number = 1
        self.command_points = 2
        self.stratagem_active: Optional[str] = None
        self.stratagem_cooldowns: dict[str, int] = {}
        self.stratagems: dict[str, dict] = {
            "Tactical Precision": {"cost": 1, "cooldown": 2, "desc": "+1 BS this turn"},
            "Shield Wall": {"cost": 1, "cooldown": 3, "desc": "Armor save +1 this turn"},
            "Rapid Redeploy": {"cost": 2, "cooldown": 4, "desc": "Extra move for player units"},
        }
        self.unit_cover_map: dict[str, bool] = {}
        self.unit_positions: dict[str, tuple[int, int]] = {}
        self.terrain = [TerrainFeature("Open Ground", False), TerrainFeature("Light Cover", True), TerrainFeature("Dense Cover", True)]
        self._deploy_units()

    def _deploy_units(self):
        y = 0
        for u in self.player.alive_units:
            self.unit_positions[u.name] = (0, y)
            y += 1
        y = 0
        for u in self.enemy.alive_units:
            self.unit_positions[u.name] = (self.grid_width - 1, y)
            y += 1

    def _unit_templates(self) -> list[tuple[Unit, int]]:
        return [
            (Unit(name="Intercessor", movement=6, weapon_skill=3, ballistic_skill=3, strength=4, toughness=4, wounds_max=2, attacks=2, leadership=7, armor_save=3, weapons=[Weapon("Bolt Rifle", range=24, ballistic_skill=3, strength=4, ap=-1, damage=1)]), 90),
            (Unit(name="Tactical Marine", movement=6, weapon_skill=3, ballistic_skill=3, strength=4, toughness=4, wounds_max=1, attacks=1, leadership=7, armor_save=3, weapons=[Weapon("Boltgun", range=24, ballistic_skill=3, strength=4, ap=-1, damage=1)]), 50),
            (Unit(name="Assault Marine", movement=8, weapon_skill=3, ballistic_skill=3, strength=4, toughness=4, wounds_max=1, attacks=2, leadership=7, armor_save=3, weapons=[Weapon("Chainsword", range=1, ballistic_skill=0, strength=4, ap=-1, damage=1), Weapon("Bolt Pistol", range=12, ballistic_skill=3, strength=4, ap=-1, damage=1)]), 70),
            (Unit(name="Devastator", movement=6, weapon_skill=3, ballistic_skill=3, strength=4, toughness=4, wounds_max=2, attacks=1, leadership=7, armor_save=3, weapons=[Weapon("Heavy Bolter", range=36, ballistic_skill=3, strength=4, ap=-1, damage=2)]), 100),
            (Unit(name="Captain", movement=6, weapon_skill=2, ballistic_skill=2, strength=4, toughness=4, wounds_max=4, attacks=3, leadership=9, armor_save=3, weapons=[Weapon("Power Sword", range=1, ballistic_skill=0, strength=4, ap=-3, damage=1), Weapon("Bolt Pistol", range=12, ballistic_skill=3, strength=4, ap=-1, damage=1)], is_leader=True), 130),
            (Unit(name="Dreadnought", movement=5, weapon_skill=3, ballistic_skill=3, strength=8, toughness=8, wounds_max=8, attacks=3, leadership=8, armor_save=2, weapons=[Weapon("Assault Cannon", range=24, ballistic_skill=3, strength=6, ap=-1, damage=2)]), 150),
        ]

    def _build_player_roster(self, points_cap: int) -> list[Unit]:
        available = self._unit_templates()
        selected: list[Unit] = []
        total = 0
        print(f"Build your roster (points cap {points_cap}).")
        while total < points_cap:
            print(f"Current points: {total}/{points_cap}")
            for i, (unit, cost) in enumerate(available, 1):
                print(f" {i}) {unit.name} (cost {cost})")
            print(f" {len(available)+1}) Finish roster")
            try:
                choice_idx = int(input("Choose unit to add: "))
            except (ValueError, EOFError):
                print("Using default roster build.")
                break
            if choice_idx == len(available) + 1:
                break
            if 1 <= choice_idx <= len(available):
                unit_template, cost = available[choice_idx - 1]
                if total + cost > points_cap:
                    print("Not enough points for that unit.")
                    continue
                clone = Unit(**{**unit_template.__dict__})
                clone.weapons = [Weapon(w.name, w.range, w.ballistic_skill, w.strength, w.ap, w.damage) for w in unit_template.weapons]
                selected.append(clone)
                total += cost
                print(f"Added {clone.name}. Total points {total}/{points_cap}.")
            else:
                print("Invalid selection.")
        if not selected:
            print("No units selected, using default Ultramarines roster.")
            return self._create_ultramarines().units
        return selected

    def _post_battle_rewards(self):
        self.command_points = min(self.command_points + 1, 5)
        for unit in self.player.alive_units:
            unit.current_wounds = min(unit.wounds_max, unit.current_wounds + 1)
        print("Victory rewards: +1 command point (cap 5), heal living units by 1.")

    @staticmethod
    def _create_ultramarines() -> Squad:
        return Squad(
            name="Ultramarines",
            points=500,
            units=[
                Unit(
                    name="Captain",
                    movement=6,
                    weapon_skill=2,
                    ballistic_skill=2,
                    strength=4,
                    toughness=4,
                    wounds_max=4,
                    attacks=3,
                    leadership=9,
                    armor_save=3,
                    weapons=[
                        Weapon("Power Sword", range=1, ballistic_skill=0, strength=4, ap=-3, damage=1),
                        Weapon("Bolt Pistol", range=12, ballistic_skill=3, strength=4, ap=-1, damage=1),
                    ],
                    is_leader=True,
                ),
                Unit(
                    name="Intercessor",
                    movement=6,
                    weapon_skill=3,
                    ballistic_skill=3,
                    strength=4,
                    toughness=4,
                    wounds_max=2,
                    attacks=2,
                    leadership=7,
                    armor_save=3,
                    weapons=[Weapon("Bolt Rifle", range=24, ballistic_skill=3, strength=4, ap=-1, damage=1)],
                ),
                Unit(
                    name="Dreadnought",
                    movement=5,
                    weapon_skill=3,
                    ballistic_skill=3,
                    strength=8,
                    toughness=8,
                    wounds_max=8,
                    attacks=3,
                    leadership=8,
                    armor_save=2,
                    weapons=[Weapon("Assault Cannon", range=24, ballistic_skill=3, strength=6, ap=-1, damage=2)],
                ),
            ],
        )

    @staticmethod
    def _create_chaos() -> Squad:
        return Squad(
            name="Chaos Marines",
            points=500,
            units=[
                Unit(
                    name="Chaos Lord",
                    movement=6,
                    weapon_skill=2,
                    ballistic_skill=3,
                    strength=4,
                    toughness=4,
                    wounds_max=4,
                    attacks=3,
                    leadership=9,
                    armor_save=3,
                    weapons=[
                        Weapon("Chainaxe", range=1, ballistic_skill=0, strength=4, ap=-2, damage=1),
                        Weapon("Boltgun", range=24, ballistic_skill=3, strength=4, ap=-1, damage=1),
                    ],
                    is_leader=True,
                ),
                Unit(
                    name="Chaos Marine",
                    movement=6,
                    weapon_skill=3,
                    ballistic_skill=3,
                    strength=4,
                    toughness=4,
                    wounds_max=2,
                    attacks=2,
                    leadership=7,
                    armor_save=3,
                    weapons=[Weapon("Boltgun", range=24, ballistic_skill=3, strength=4, ap=-1, damage=1)],
                ),
                Unit(
                    name="Havoc Cultist",
                    movement=6,
                    weapon_skill=4,
                    ballistic_skill=4,
                    strength=3,
                    toughness=3,
                    wounds_max=1,
                    attacks=1,
                    leadership=6,
                    armor_save=5,
                    weapons=[Weapon("Autogun", range=24, ballistic_skill=4, strength=3, ap=0, damage=1)],
                ),
            ],
        )

    def _tick_stratagem_cooldowns(self):
        for strat, cd in list(self.stratagem_cooldowns.items()):
            if cd <= 1:
                self.stratagem_cooldowns.pop(strat, None)
            else:
                self.stratagem_cooldowns[strat] = cd - 1

    def _distance(self, a: tuple[int, int], b: tuple[int, int]) -> int:
        return abs(a[0] - b[0]) + abs(a[1] - b[1])

    def _move_unit(self, unit: Unit, dx: int, dy: int):
        pos = self.unit_positions.get(unit.name)
        if not pos:
            return
        nx = min(max(0, pos[0] + dx), self.grid_width - 1)
        ny = min(max(0, pos[1] + dy), self.grid_height - 1)
        self.unit_positions[unit.name] = (nx, ny)

    def _print_map(self):
        grid = [[".." for _ in range(self.grid_width)] for _ in range(self.grid_height)]
        for squad in (self.player, self.enemy):
            marker = "P" if squad is self.player else "E"
            for unit in squad.alive_units:
                pos = self.unit_positions.get(unit.name)
                if pos:
                    x, y = pos
                    if 0 <= x < self.grid_width and 0 <= y < self.grid_height:
                        grid[y][x] = marker + str(min(9, len(unit.name)))
        print("Map:")
        for row in grid:
            print(" ".join(row))

    def _command_phase(self):
        leader = next((u for u in self.player.alive_units if u.is_leader), None)
        if leader:
            print(f"Command Phase: {leader.name} grants reroll on one roll.")
        self._tick_stratagem_cooldowns()
        available = [name for name, data in self.stratagems.items() if self.stratagem_cooldowns.get(name, 0) == 0 and data["cost"] <= self.command_points]
        if available:
            print("Stratagems available:")
            for i, name in enumerate(available, 1):
                print(f"  {i}. {name} (cost {self.stratagems[name]['cost']}, cd {self.stratagems[name]['cooldown']}) - {self.stratagems[name]['desc']}")
            print(f"  {len(available)+1}. Skip")
            choice = self._ask_for_int("Choose stratagem: ", 1, len(available)+1)
            if choice <= len(available):
                strat = available[choice-1]
                self.command_points -= self.stratagems[strat]["cost"]
                self.stratagem_active = strat
                self.stratagem_cooldowns[strat] = self.stratagems[strat]["cooldown"]
                print(f"Activated stratagem: {strat}.")
            else:
                self.stratagem_active = None
        else:
            self.stratagem_active = None

    def _movement_phase(self):
        print("Movement Phase: Your squads advance.")
        self.unit_cover_map = {}
        for u in self.player.alive_units + self.enemy.alive_units:
            turf = choice(self.terrain)
            self.unit_cover_map[u.name] = turf.cover
            if turf.cover:
                print(f"  {u.name} takes position in cover ({turf.name}).")
            move = u.movement + (2 if self.stratagem_active == "Rapid Redeploy" and u in self.player.alive_units else 0)
            dx = 1 if u in self.player.alive_units else -1
            dy = 0
            self._move_unit(u, dx, dy)
            if self.stratagem_active == "Rapid Redeploy" and u in self.player.alive_units:
                self._move_unit(u, dx, 0)
        self._print_map()

    def _shooting_phase(self, attacker: Squad, defender: Squad, ai: bool = False):
        if attacker.is_defeated or defender.is_defeated:
            return
        print(f"{attacker.name} Shooting Phase")
        for unit in attacker.alive_units:
            if not unit.weapons or defender.is_defeated:
                continue
            weapon = unit.weapons[0]
            if ai:
                if defender.alive_units:
                    target = choice(defender.alive_units)
                    result = weapon.attack_result(unit, target)
                    print(f"  {result}")
            else:
                if not defender.alive_units:
                    continue
                print(f"  {unit.name} can fire {weapon.name}.")
                print("    Select target:")
                for i, t in enumerate(defender.alive_units, 1):
                    pos_unit = self.unit_positions.get(unit.name, (0, 0))
                    pos_target = self.unit_positions.get(t.name, (0, 0))
                    dist = self._distance(pos_unit, pos_target)
                    print(f"      {i}. {t.name} W:{t.wound_status()} D:{dist}")
                choice_idx = self._ask_for_int("    Target number: ", 1, len(defender.alive_units))
                target = defender.alive_units[min(choice_idx - 1, len(defender.alive_units) - 1)]
                pos_unit = self.unit_positions.get(unit.name, (0, 0))
                pos_target = self.unit_positions.get(target.name, (0, 0))
                dist = self._distance(pos_unit, pos_target)
                if dist > weapon.range:
                    print(f"  Target out of range ({dist} > {weapon.range}).")
                    continue
                bs_bonus = 1 if self.stratagem_active == "Tactical Precision" else 0
                cover = self.unit_cover_map.get(target.name, False)
                result = weapon.attack_result(unit, target, ballistic_bonus=bs_bonus, defender_cover=cover)
                if self.stratagem_active == "Shield Wall" and attacker is self.player:
                    result += " (Shield Wall active)"
                print(f"  {result}")

    def _charge_phase(self, attacker: Squad, defender: Squad, ai: bool = False):
        if attacker.is_defeated or defender.is_defeated:
            return
        print(f"{attacker.name} Charge Phase")
        if ai:
            return
        for unit in attacker.alive_units:
            if unit.attacks <= 0:
                continue
            can_charge = d6() + unit.movement >= 8
            print(f"  {unit.name}: charge roll? {'Success' if can_charge else 'Fail'}")

    def _fight_phase(self, attacker: Squad, defender: Squad, ai: bool = False):
        if attacker.is_defeated or defender.is_defeated:
            return
        print(f"{attacker.name} Fight Phase")
        for unit in attacker.alive_units:
            if defender.is_defeated:
                break
            target = choice(defender.alive_units)
            total_attacks = unit.attacks
            hits = 0
            for _ in range(total_attacks):
                roll = d6()
                if roll >= unit.weapon_skill:
                    hits += 1
            wound_roll = change_roll(unit.strength, target.toughness)
            unsaved = 0
            wounds = 0
            for _ in range(hits):
                if d6() >= wound_roll:
                    wounds += 1
            for _ in range(wounds):
                save_needed = max(target.armor_save - 1, 2)
                if d6() < save_needed:
                    unsaved += 1
            damage_done = target.take_damage(unsaved)
            if hits > 0:
                print(f"  {unit.name} fights {target.name}: hits {hits} wounds {wounds} unsaved {unsaved} damage {damage_done}")

    def _morale_phase(self, squad: Squad):
        if squad.is_defeated:
            return
        lost = len([u for u in squad.units if not u.is_alive])
        if lost == 0:
            return
        morale_roll = d6() + squad.alive_units[0].leadership
        if morale_roll < 7:
            casualty = choice(squad.alive_units)
            casualty.take_damage(1)
            print(f"{squad.name} fails morale, {casualty.name} takes 1 damage.")

    def _display_armies(self):
        print(self.player)
        for i, u in enumerate(self.player.alive_units, 1):
            leader = "(L)" if u.is_leader else ""
            print(f"  P{i}: {u.name}{leader} W:{u.wound_status()} M:{u.movement} WS:{u.weapon_skill} BS:{u.ballistic_skill}")

        print(self.enemy)
        for i, u in enumerate(self.enemy.alive_units, 1):
            leader = "(L)" if u.is_leader else ""
            print(f"  E{i}: {u.name}{leader} W:{u.wound_status()} M:{u.movement} WS:{u.weapon_skill} BS:{u.ballistic_skill}")

    @staticmethod
    def _ask_for_int(prompt: str, low: int, high: int) -> int:
        while True:
            try:
                value = int(input(prompt))
                if low <= value <= high:
                    return value
            except EOFError:
                print("No input available; selecting default target 1.")
                return low
            except ValueError:
                pass
            print(f"Please enter a number between {low} and {high}.")

    def play(self):
        print("Warhammer 40K New Edition CLI")
        print("Build an army, command your units, and play phases.")

        while not self.player.is_defeated and not self.enemy.is_defeated:
            print(f"\n-- Turn {self.turn_number} --")
            self._print_map()
            self._display_armies()
            self._command_phase()
            self._movement_phase()
            self._shooting_phase(self.player, self.enemy)
            if self.enemy.is_defeated:
                break
            self._charge_phase(self.player, self.enemy)
            self._fight_phase(self.player, self.enemy)
            self._shooting_phase(self.enemy, self.player, ai=True)
            self._charge_phase(self.enemy, self.player, ai=True)
            self._fight_phase(self.enemy, self.player, ai=True)
            self._morale_phase(self.player)
            self._morale_phase(self.enemy)
            self.turn_number += 1

        if self.player.is_defeated:
            print("\nThe Imperium falls. Chaos triumphs.")
        else:
            print("\nVictory! The forces of the Imperium stand strong.")


class Campaign:
    """Simple campaign progression with battles and upgrade points."""

    def __init__(self):
        self.commander = Game()
        self.saves = 0
        self.battle_number = 1

    def save_campaign(self):
        data = {
            "battle_number": self.battle_number,
            "saves": self.saves,
            "commander_wounds": [{"name": u.name, "wounds": u.current_wounds} for u in self.commander.player.units],
        }
        with open("campaign_save.json", "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
        print("Campaign saved to campaign_save.json.")

    def load_campaign(self):
        if not os.path.exists("campaign_save.json"):
            return
        try:
            with open("campaign_save.json", "r", encoding="utf-8") as f:
                data = json.load(f)
            self.battle_number = data.get("battle_number", 1)
            self.saves = data.get("saves", 0)
            print(f"Loaded campaign from save: Battle {self.battle_number}, saves {self.saves}.")
        except Exception:
            print("Could not load campaign save; starting fresh.")

    def run(self):
        print("Warhammer 40K Campaign")
        self.load_campaign()
        while True:
            print(f"\n=== Battle {self.battle_number} ===")
            self.commander = Game()
            self.commander.play()
            if self.commander.player.is_defeated:
                print("Campaign lost. Your force was destroyed.")
                break
            self.battle_number += 1
            self.saves += 1
            self.commander._post_battle_rewards()
            self.save_campaign()
            cont = input("Continue campaign? [y/N]: ").strip().lower()
            if cont != "y":
                print("Campaign ended.")
                break
