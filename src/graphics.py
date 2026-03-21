"""Graphical display for Warhammer 40K engine using pygame."""
import pygame
from random import choice
from typing import List

from src.engine import Game
from src.models import Squad, Unit, Weapon, change_roll, d6


class GraphicGame:
    WIDTH = 900
    HEIGHT = 600
    BG = (20, 20, 20)
    TEAM_COLORS = [(30, 144, 255), (220, 20, 60)]

    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((self.WIDTH, self.HEIGHT))
        pygame.display.set_caption("Warhammer 40K Graphics")
        self.clock = pygame.time.Clock()
        self.game = Game()
        self.turn = 1
        self.log: List[str] = ["Click enemy units to shoot with each alive player unit."]
        self.font = pygame.font.SysFont("Consolas", 16)
        self.attacker_index = 0
        self.selected_target_index = None
        self.phase = "player_shoot"
        self.enemy_rects: List[pygame.Rect] = []

    def draw(self):
        self.screen.fill(self.BG)
        self._draw_header()
        self._draw_squad(self.game.player, 20, 60, self.TEAM_COLORS[0])
        self.enemy_rects = self._draw_squad(self.game.enemy, 470, 60, self.TEAM_COLORS[1], draw_targets=True)
        self._draw_log(20, 360)
        pygame.display.flip()

    def _draw_header(self):
        header = self.font.render(f"Turn {self.turn} - Press SPACE for next turn, ESC to exit", True, (230, 230, 230))
        self.screen.blit(header, (20, 10))

    def _draw_squad(self, squad: Squad, x: int, y: int, color, draw_targets=False):
        title = self.font.render(f"{squad.name} - {len(squad.alive_units)} alive", True, color)
        self.screen.blit(title, (x, y))
        rects = []
        alive_count = 0
        for i, unit in enumerate(squad.units):
            offset = y + 30 + i * 30
            status = "ALIVE" if unit.is_alive else "DEAD"
            row = self.font.render(f"{unit.name} ({status}) W:{unit.current_wounds}/{unit.wounds_max}", True, (240, 240, 240))
            self.screen.blit(row, (x, offset))
            if draw_targets and unit.is_alive:
                rect = pygame.Rect(x, offset, 250, 22)
                rects.append((rect, alive_count))
                pygame.draw.rect(self.screen, (80, 80, 80), rect, 1)
                alive_count += 1
            bar_w = 200
            print_w = max(0, int(bar_w * unit.current_wounds / max(1, unit.wounds_max)))
            pygame.draw.rect(self.screen, (100, 100, 100), (x + 320, offset + 4, bar_w, 10))
            pygame.draw.rect(self.screen, color, (x + 320, offset + 4, print_w, 10))
        return rects

    def _draw_log(self, x: int, y: int):
        for i, text in enumerate(self.log[-10:]):
            r = self.font.render(text, True, (220, 220, 220))
            self.screen.blit(r, (x, y + i * 18))

    def _append_log(self, text: str):
        self.log.append(text)

    def _shooting(self, attacker: Squad, defender: Squad, team_name: str):
        if attacker.is_defeated or defender.is_defeated:
            return
        self._append_log(f"{team_name} Shooting")
        for unit in attacker.alive_units:
            weapon = unit.weapons[0]
            if not defender.alive_units:
                break
            target = choice(defender.alive_units)
            hits = 0
            for _ in range(weapon.shots):
                if d6() >= weapon.ballistic_skill:
                    hits += 1
            if hits == 0:
                self._append_log(f"  {unit.name} misses.")
                continue
            wounds = 0
            wound_roll = change_roll(weapon.strength, target.toughness)
            for _ in range(hits):
                if d6() >= wound_roll:
                    wounds += 1
            unsaved = wounds
            damage = target.take_damage(unsaved * weapon.damage)
            self._append_log(f"  {unit.name} hits {target.name} for {damage}.")

    def _player_shoot(self, target_index: int):
        if self.game.player.is_defeated or self.game.enemy.is_defeated:
            return
        if self.attacker_index >= len(self.game.player.alive_units):
            return
        attacker = self.game.player.alive_units[self.attacker_index]
        if not self.game.enemy.alive_units:
            return
        if target_index < 0 or target_index >= len(self.game.enemy.alive_units):
            return
        target = self.game.enemy.alive_units[target_index]
        weapon = attacker.weapons[0]
        hits = 0
        for _ in range(weapon.shots):
            if d6() >= weapon.ballistic_skill:
                hits += 1
        if hits == 0:
            self._append_log(f"{attacker.name} misses {target.name}.")
        else:
            wounds = 0
            wound_roll = change_roll(weapon.strength, target.toughness)
            for _ in range(hits):
                if d6() >= wound_roll:
                    wounds += 1
            damage = target.take_damage(wounds * weapon.damage)
            self._append_log(f"{attacker.name} hits {target.name} for {damage}.")
        self.attacker_index += 1
        if self.attacker_index >= len(self.game.player.alive_units):
            self._enemy_turn()
            self.turn += 1
            self.attacker_index = 0
            if self.game.player.is_defeated:
                self._append_log("Imperium defeated!")
            elif self.game.enemy.is_defeated:
                self._append_log("Chaos destroyed!")

    def _enemy_turn(self):
        self._append_log("Enemy turn:")
        self._shooting(self.game.enemy, self.game.player, "Enemy")

    def simulate_turn(self):
        # Keep for compatibility: same as full automated turn
        if self.game.player.is_defeated or self.game.enemy.is_defeated:
            return
        self._append_log(f"--- Turn {self.turn} ---")
        self._shooting(self.game.player, self.game.enemy, "Player")
        self._shooting(self.game.enemy, self.game.player, "Enemy")
        self.turn += 1
        if self.game.player.is_defeated:
            self._append_log("Imperium defeated!")
        elif self.game.enemy.is_defeated:
            self._append_log("Chaos destroyed!")

    def run(self):
        running = True
        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        running = False
                    elif event.key == pygame.K_SPACE:
                        # Auto-simulate (fallback)
                        self.simulate_turn()
                    elif event.key == pygame.K_RETURN:
                        # Reset battle
                        self.__init__()
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    if self.phase == "player_shoot":
                        x, y = event.pos
                        for rect, idx in self.enemy_rects:
                            if rect.collidepoint(x, y):
                                self._player_shoot(idx)
                                break
            self.draw()
            self.clock.tick(30)
        pygame.quit()


def run_graphics():
    game = GraphicGame()
    game.run()
