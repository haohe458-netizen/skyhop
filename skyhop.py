"""
SKYHOP - an incremental text adventure about JUMPING.
Run with:  python skyhop.py

Built with basic Python only: variables, lists, dicts, loops, functions,
conditionals, string handling and json for saving.
"""
import json
import os
import random
import time

SAVE_FILE = "skyhop_save.json"
FAST = os.environ.get("SKYHOP_FAST") == "1"   # skips animation delays (testing)
WIDTH = 40
HEIGHT = 12

# ====================== GAME DATA ======================

TITLE = r"""
  ___ _  ____   _  _  ___  ___
 / __| |/ /\ \ / /| || |/ _ \| _ \
 \__ \ ' <  \ V / | __ | (_) |  _/
 |___/_|\_\  |_|  |_||_|\___/|_|
        ~ a game about jumping ~
"""

AREAS = [
    {"name": "Meadow", "height": 0, "ground": "^", "sprinkle": "v", "count": 4,
     "text": "A sunny meadow. Flowers sway. Time to hop!",
     "art": [r"  \ | /  ", r" -- O -- ", r"  / | \  "]},
    {"name": "Cliffs", "height": 100, "ground": "#", "sprinkle": "~", "count": 6,
     "text": "Rocky cliffs! The wind whistles past your ears.",
     "art": [r"    /\       ", r"   /  \  /\  ", r"  /    \/  \ "]},
    {"name": "Clouds", "height": 500, "ground": "~", "sprinkle": ".", "count": 8,
     "text": "You bounce on fluffy clouds. So soft!",
     "art": [r"  .--.      ", r" (    ).--. ", r"  `--(    ) ", r"      `--'  "]},
    {"name": "Moon", "height": 2000, "ground": "o.", "sprinkle": ".*", "count": 14,
     "text": "The Moon! Low gravity. Your jumps feel amazing.",
     "art": [r"   _---_   ", r"  /  o  \  ", r" |  o    | ", r"  \   o /  ", r"   `---'   "]},
    {"name": "Stars", "height": 8000, "ground": "* ", "sprinkle": "*+.", "count": 30,
     "text": "Among the stars. Nothing can stop you now.",
     "art": [r"    *    ", r"   ***   ", r" ******* ", r"   ***   ", r"  * * *  "]},
]

# item: [cost, power gained, area height needed, description]
SHOP = {
    "springs": [10, 1, 0, "Springy shoes (+1 jump power)"],
    "rocket": [150, 5, 100, "Rocket boots (+5 jump power)"],
    "balloon": [800, 20, 500, "Giant balloon (+20 jump power)"],
    "wings": [4000, 60, 2000, "Feathered wings (+60 jump power)"],
}

FROG_GROUND = [r" (o o) ", r"(  v  )", r" /| |\ "]
FROG_AIR = [r"\(o o)/", r" ( v ) ", r"  / \  "]

ACHIEVEMENTS = {
    "first_jump": "First Hop - jump once",
    "hundred": "Century - jump 100 times",
    "shopper": "Window Shopper - buy an item",
    "parent": "Frog Parent - own 5 tadpoles",
    "cliffs": "Rock Climber - reach the Cliffs",
    "clouds": "Head in the Clouds - reach the Clouds",
    "moon": "One Small Hop - reach the Moon",
    "stars": "Star Hopper - reach the Stars",
    "games": "Game Pro - win 5 minigames",
    "secrets": "Curious Frog - find 3 secrets",
    "explorer": "Explorer - visit every area",
}

SECRET_TOTAL = 6


# ====================== STATE / SAVING ======================

def new_game():
    return {
        "height": 0, "coins": 0, "power": 1, "jumps": 0, "tadpoles": 0,
        "inventory": [], "secrets": [], "achievements": [],
        "visited": ["Meadow"], "area": 0, "wins": 0,
        "animations": not FAST, "finished": False,
    }


def save_game(state):
    with open(SAVE_FILE, "w") as f:
        json.dump(state, f)
    print("\nGame saved!")


def load_game():
    if not os.path.exists(SAVE_FILE):
        print("No save file found. Starting a new game.")
        return new_game()
    try:
        with open(SAVE_FILE) as f:
            saved = json.load(f)
    except (ValueError, OSError):
        print("Save file was  damaged. Starting a new game.")
        return new_game()
    state = new_game()
    state.update(saved)      # missing keys keep their defaults
    print("Save loaded. Welcome back!")
    return state


# ====================== DRAWING ======================

def clear():
    if not FAST:
        os.system("cls" if os.name == "nt" else "clear")
    else:
        print("\n" + "-" * 20)


def pause(seconds):
    if not FAST:
        time.sleep(seconds)


def put(canvas, lines, row, col):
    """Draw ASCII lines onto the canvas. Spaces are see-through."""
    for r, line in enumerate(lines):
        for c, ch in enumerate(line):
            y, x = row + r, col + c
            if ch != " " and 0 <= y < HEIGHT and 0 <= x < WIDTH:
                canvas[y][x] = ch


def build_frog(state, airborne):
    body = list(FROG_AIR if airborne else FROG_GROUND)
    if "wings" in state["inventory"]:
        body[1] = "<<( v )>>"
    top = []
    if "balloon" in state["inventory"]:
        top += [r"  .-.  ", r" (   ) ", r"  `|'  "]
    if "crown" in state["inventory"]:
        top += [r" \WWW/ "]
    sprite = [line.center(9) for line in top + body]
    if airborne and "rocket" in state["inventory"]:
        sprite += ["   ^^^   ", "    ^    "]
    return sprite


def draw_scene(state, offset=0, message=""):
    area = AREAS[state["area"]]
    clear()
    canvas = [[" "] * WIDTH for _ in range(HEIGHT)]
    rng = random.Random(state["area"])          # same sky every time
    for _ in range(area["count"]):
        put(canvas, [rng.choice(area["sprinkle"])], rng.randint(0, HEIGHT - 4), rng.randint(0, WIDTH - 1))
    put(canvas, area["art"], 1, 24)             # landmark
    sprite = build_frog(state, offset > 0)
    frog_rows = len(sprite) - (2 if (offset > 0 and "rocket" in state["inventory"]) else 0)
    put(canvas, sprite, HEIGHT - frog_rows - offset, 15)

    print("=" * WIDTH)
    print(" " + area["name"].upper() + " | " + str(state["height"]) + "m | coins: " + str(state["coins"]))
    print(" " + progress_bar(state))
    print("=" * WIDTH)
    for row in canvas:
        print("".join(row))
    print((area["ground"] * WIDTH)[:WIDTH])
    print((area["ground"][::-1] * WIDTH)[1:WIDTH + 1])
    if message:
        print("\n" + message)


def progress_bar(state):
    for a in AREAS:
        if a["height"] > state["height"]:
            prev = AREAS[AREAS.index(a) - 1]["height"]
            filled = int(15 * (state["height"] - prev) / (a["height"] - prev))
            return "[" + "#" * filled + "-" * (15 - filled) + "] -> " + a["name"] + " @" + str(a["height"]) + "m"
    return "[###############] MAX - you own the sky!"


def banner(text):
    line = "*" * (len(text) + 6)
    print("\n" + line + "\n*  " + text + "  *\n" + line)


# ====================== CORE MECHANICS ======================

def coin_multiplier(state):
    return 1.25 if "crown" in state["inventory"] else 1.0


def minigame_scale(state):
    return max(1, state["power"] // 3)


def add_height(state, amount):
    old = state["height"]
    state["height"] += amount
    for i, a in enumerate(AREAS):
        if old < a["height"] <= state["height"]:
            banner("NEW AREA UNLOCKED: " + a["name"].upper())
            state["area"] = i
            if a["name"] not in state["visited"]:
                state["visited"].append(a["name"])
    if state["height"] >= 10000 and not state["finished"]:
        finale(state)


def finale(state):
    state["finished"] = True
    banner("YOU REACHED 10,000 METRES!")
    print("The little frog looks down at the tiny meadow far below.")
    print("Nobody believed a frog could jump this high.")
    print("You did it. You are the greatest jumper of all time!")
    print("(You can keep playing to find every secret.)")
    input("\nPress Enter to continue...")


def jump(state):
    gain = state["power"]
    coins = int(gain * coin_multiplier(state))
    if state["animations"]:
        for off in [1, 2, 3, 2, 1]:
            draw_scene(state, off)
            pause(0.07)
    add_height(state, gain)
    state["coins"] += coins
    state["jumps"] += 1
    draw_scene(state, 2 if not state["animations"] else 0, "BOING! +" + str(gain) + "m  +" + str(coins) + " coins")


def tick(state):
    """Passive income: tadpoles hop for you every turn."""
    if state["tadpoles"] > 0:
        gain = state["tadpoles"]
        add_height(state, gain)
        state["coins"] += gain
        print("Your tadpoles hopped for +" + str(gain) + "m and +" + str(gain) + " coins.")


def check_achievements(state):
    done = {
        "first_jump": state["jumps"] >= 1,
        "hundred": state["jumps"] >= 100,
        "shopper": len([i for i in state["inventory"] if i != "crown"]) >= 1,
        "parent": state["tadpoles"] >= 5,
        "cliffs": state["height"] >= 100,
        "clouds": state["height"] >= 500,
        "moon": state["height"] >= 2000,
        "stars": state["height"] >= 8000,
        "games": state["wins"] >= 5,
        "secrets": len(state["secrets"]) >= 3,
        "explorer": len(state["visited"]) >= len(AREAS),
    }
    for key in done:
        if done[key] and key not in state["achievements"]:
            state["achievements"].append(key)
            print("\n >> ACHIEVEMENT UNLOCKED: " + ACHIEVEMENTS[key] + " <<")
            if key == "hundred":
                found_secret(state, "toad", "A tiny toad hops by: 'Respect.' (+50 coins)", 50)


def found_secret(state, key, message, reward):
    if key in state["secrets"]:
        return False
    state["secrets"].append(key)
    state["coins"] += reward
    print("\n ?? SECRET FOUND (" + str(len(state["secrets"])) + "/" + str(SECRET_TOTAL) + "): " + message)
    if len(state["secrets"]) == 3:
        print(" ?? A mysterious new item appeared in the shop...")
    return True


# ====================== SCREENS ======================

def shop(state):
    while True:
        print("\n--- SHOP --- coins: " + str(state["coins"]))
        names = []
        for name in SHOP:
            cost, power, need, desc = SHOP[name]
            if state["height"] >= need:
                names.append(name)
                tag = "  [OWNED]" if name in state["inventory"] else ""
                print("  " + str(len(names)) + ") " + name + " - " + str(cost) + " coins - " + desc + tag)
            else:
                print("  ?) locked - reach " + str(need) + "m to see this item")
        if len(state["secrets"]) >= 3:
            names.append("crown")
            tag = "  [OWNED]" if "crown" in state["inventory"] else ""
            print("  " + str(len(names)) + ") ??? golden crown - FREE - 25% more coins" + tag)
        choice = input("Buy which? (enter to leave) ").strip()
        if not choice:
            return
        if not choice.isdigit() or not 1 <= int(choice) <= len(names):
            print("Not an option.")
            continue
        name = names[int(choice) - 1]
        if name in state["inventory"]:
            print("You already own that!")
        elif name == "crown":
            state["inventory"].append("crown")
            print("You put on the golden crown. Fancy!")
        elif state["coins"] < SHOP[name][0]:
            print("Not enough coins.")
        else:
            state["coins"] -= SHOP[name][0]
            state["power"] += SHOP[name][1]
            state["inventory"].append(name)
            print("Bought " + name + "! Jump power is now " + str(state["power"]))
            check_achievements(state)


def nursery(state):
    cost = int(50 * 1.25 ** state["tadpoles"])
    print("\n--- TADPOLE NURSERY ---")
    print("Tadpoles hop for you every turn: +1m and +1 coin each.")
    print("You have " + str(state["tadpoles"]) + " tadpoles. Next one costs " + str(cost) + " coins.")
    print("   o~  o~  o~")
    if input("Adopt a tadpole? (y/n) ").strip().lower() == "y":
        if state["coins"] >= cost:
            state["coins"] -= cost
            state["tadpoles"] += 1
            print("Welcome to the family, little one!")
        else:
            print("Not enough coins.")


def travel(state):
    print("\n--- TRAVEL (level select) ---")
    unlocked = [a for a in AREAS if state["height"] >= a["height"]]
    for i, a in enumerate(unlocked, 1):
        print("  " + str(i) + ") " + a["name"])
    for a in AREAS[len(unlocked):]:
        print("  ?) ??? (reach " + str(a["height"]) + "m)")
    choice = input("Go where? (enter to stay) ").strip()
    if choice.isdigit() and 1 <= int(choice) <= len(unlocked):
        area = unlocked[int(choice) - 1]
        state["area"] = AREAS.index(area)
        print("\n" + area["text"])
        if area["name"] not in state["visited"]:
            state["visited"].append(area["name"])
        bonus = 25 * (state["area"] + 1)
        if "bonus_" + area["name"] not in state["secrets"] and state["area"] > 0:
            state["secrets"].append("bonus_" + area["name"])  # tracked, not counted as a secret
            state["coins"] += bonus
            print("First visit bonus: +" + str(bonus) + " coins!")
        draw_scene(state)


def inventory(state):
    print("\n--- INVENTORY & STATS ---")
    print("Height: " + str(state["height"]) + "m   Coins: " + str(state["coins"]))
    print("Jump power: " + str(state["power"]) + "   Tadpoles: " + str(state["tadpoles"]))
    print("Total jumps: " + str(state["jumps"]) + "   Minigame wins: " + str(state["wins"]))
    items = state["inventory"]
    print("Items: " + (", ".join(items) if items else "(none yet - visit the shop!)"))
    real_secrets = [s for s in state["secrets"] if not s.startswith("bonus_")]
    print("Secrets found: " + str(len(real_secrets)) + "/" + str(SECRET_TOTAL))
    print("Areas visited: " + str(len(state["visited"])) + "/" + str(len(AREAS)))


def show_achievements(state):
    print("\n--- ACHIEVEMENTS (" + str(len(state["achievements"])) + "/" + str(len(ACHIEVEMENTS)) + ") ---")
    for key in ACHIEVEMENTS:
        mark = "[X] " if key in state["achievements"] else "[ ] "
        print(mark + ACHIEVEMENTS[key])


def settings(state):
    print("\n--- SETTINGS ---")
    print("1) Animations: " + ("ON" if state["animations"] else "OFF"))
    print("2) Delete save file")
    choice = input("> ").strip()
    if choice == "1":
        state["animations"] = not state["animations"]
        print("Animations " + ("ON" if state["animations"] else "OFF"))
    elif choice == "2":
        if os.path.exists(SAVE_FILE) and input("Really delete? (y/n) ").lower() == "y":
            os.remove(SAVE_FILE)
            print("Save deleted.")


def help_screen():
    print("\n--- HELP ---")
    print("Jump to climb. Coins buy upgrades and tadpoles. Climb to unlock")
    print("new areas, shop items and minigames. Press Enter to jump fast.")
    print("Rumour says certain words have power when typed at the menu...")


# ====================== MINIGAMES ======================

def reward(state, amount, label):
    total = amount * minigame_scale(state)
    state["coins"] += total
    print(label + " You earned " + str(total) + " coins!")
    return total


def hurdle_run(state):
    print("\n=== HURDLE RUN ===")
    print("Type j to JUMP when a | is next. Just press Enter to run.")
    track = [random.choice([" ", " ", "|"]) for _ in range(15)]
    lives, earned = 3, 0
    for pos in range(len(track)):
        lane = "".join(track[pos:pos + 12]).ljust(12).replace(" ", "_")
        print("\n o" + lane + "   lives: " + "<3 " * lives)
        move = input("> ").strip().lower()
        if track[pos] == "|":
            if move == "j":
                earned += 5
                print("  Whoosh! Cleared it. +5")
            else:
                lives -= 1
                print("  OUCH! You hit the hurdle.")
        else:
            earned += 1
        if lives == 0:
            print("Out of lives!")
            break
    if lives > 0:
        state["wins"] += 1
    reward(state, earned, "Run finished.")


def cliff_climb(state):
    print("\n=== CLIFF CLIMB ===")
    print("Pick the safe ledge (l or r). One is crumbly! Type c to cash out.")
    pot = 0
    for level in range(1, 9):
        crumbly = random.choice(["l", "r"])
        print("\nLevel " + str(level) + "/8   pot: " + str(pot))
        print("   [ L ]   [ R ]")
        print("   ####### #######")
        choice = ""
        while choice not in ("l", "r", "c"):
            choice = input("Left, right or cash out? ").strip().lower()
        if choice == "c":
            break
        if choice == crumbly:
            print("  CRACK! The ledge crumbles. You fall and lose the pot!")
            pot = 0
            break
        pot += 4 * level
        print("  Safe! Pot is now " + str(pot))
    else:
        pot *= 2
        print("\nYou reached the top! Pot doubled!")
    if pot > 0:
        state["wins"] += 1
        reward(state, pot, "You climbed away with the loot.")
    else:
        print("Better luck next time.")


def cloud_hop(state):
    print("\n=== CLOUD HOP ===")
    print("A cloud is hiding at a height from 1-50. Guess it in 6 tries!")
    secret = random.randint(1, 50)
    for tries_left in range(6, 0, -1):
        guess = input("\nTries left: " + str(tries_left) + "  Your guess: ").strip()
        if not guess.isdigit():
            print("Numbers only! (that cost you a try)")
            continue
        guess = int(guess)
        if guess == secret:
            state["wins"] += 1
            reward(state, 10 * tries_left, "FOUND IT!")
            return
        print("  (  ) Too " + ("low, hop higher!" if guess < secret else "high, hop lower!"))
    print("\nThe cloud drifted away. It was at " + str(secret) + ".")


def minigames(state):
    print("\n--- MINIGAMES ---")
    games = [("Hurdle Run", 50, hurdle_run), ("Cliff Climb", 100, cliff_climb), ("Cloud Hop", 500, cloud_hop)]
    available = []
    for name, need, func in games:
        if state["height"] >= need:
            available.append(func)
            print("  " + str(len(available)) + ") " + name)
        else:
            print("  ?) locked - reach " + str(need) + "m")
    choice = input("Play which? (enter to go back) ").strip()
    if choice.isdigit() and 1 <= int(choice) <= len(available):
        available[int(choice) - 1](state)


# ====================== EASTER EGGS ======================

def easter_egg(state, word):
    if word == "boing":
        found_secret(state, "boing", "You said the magic word! (+20 coins)", 20) or print("BOING!")
    elif word == "ribbit":
        found_secret(state, "ribbit", "The frog ribbits back proudly. (+10 coins)", 10) or print("Ribbit.")
    elif word == "konami":
        found_secret(state, "konami", "UP UP DOWN DOWN LEFT RIGHT LEFT RIGHT B A (+100 coins)", 100) or print("30 lives already.")
    elif word == "xyzzy":
        found_secret(state, "xyzzy", "A hollow voice says 'Fool.' Nothing happens... (+30 coins)", 30) or print("Nothing happens.")
    elif word == "candy":
        found_secret(state, "candy", "Wrong game! But here is a lollipop. (+15 coins)", 15) or print("Mmm, candy.")
    elif word == "jump":
        print(r"""
     _ _   _ __  __ ____  _
    | | | | |  \/  |  _ \| |
 _  | | | | | |\/| | |_) | |
| |_| | |_| | |  | |  __/|_|
 \___/ \___/|_|  |_|_|   (_)
""")
        found_secret(state, "jump", "You typed the theme! (+25 coins)", 25)
    else:
        return False
    return True


# ====================== MAIN LOOP ======================

MENU = ("\n[1] Jump  [2] Shop  [3] Nursery  [4] Travel  [5] Minigames\n"
        "[6] Inventory  [7] Achievements  [8] Save  [9] Settings  [h] Help  [0] Quit")


def main():
    print(TITLE)
    print(" 1) New game\n 2) Load game")
    state = load_game() if input("> ").strip() == "2" else new_game()
    draw_scene(state, 0, AREAS[state["area"]]["text"])
    while True:
        print(MENU)
        choice = input("> ").strip().lower()
        if choice in ("1", "", "j"):
            jump(state)
        elif choice == "2":
            shop(state)
        elif choice == "3":
            nursery(state)
        elif choice == "4":
            travel(state)
        elif choice == "5":
            minigames(state)
        elif choice == "6":
            inventory(state)
        elif choice == "7":
            show_achievements(state)
        elif choice == "8":
            save_game(state)
        elif choice == "9":
            settings(state)
        elif choice == "h":
            help_screen()
        elif choice == "0":
            if input("Save before quitting? (y/n) ").strip().lower() == "y":
                save_game(state)
            print("Thanks for playing SKYHOP! Ribbit!")
            break
        elif not easter_egg(state, choice):
            print("Unknown command. Type h for help.")
        tick(state)
        check_achievements(state)


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\nGoodbye!")
