"""A simple Warhammer 40K-inspired tabletop game CLI and graphics launcher."""
from src.game import Campaign, Game
from src.graphics import run_graphics


def main():
    print("Warhammer 40K CLI")
    print("1) Quick battle")
    print("2) Build roster battle")
    print("3) Campaign")
    print("4) Graphics mode")
    choice = input("Select mode [1/2/3/4]: ").strip()
    if choice == "2":
        game = Game(points_cap=500, build_roster=True)
        game.play()
    elif choice == "3":
        campaign = Campaign()
        campaign.run()
    elif choice == "4":
        run_graphics()
    else:
        game = Game()
        game.play()


if __name__ == "__main__":
    main()
