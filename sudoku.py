"""Command-line Sudoku. Run: python sudoku.py [easy|medium|hard]"""
import os
import random
import sys

CLUES = {"easy": 40, "medium": 32, "hard": 26}
HELP = """Commands:
  <row> <col> <value>   place a number (e.g. 3 4 7), value 0 clears the cell
  hint                  fill in one correct cell
  check                 show mistakes
  solve                 reveal the solution
  new [difficulty]      new game (easy, medium, hard)
  help                  show this help
  quit                  exit"""


def candidates(board, r, c):
    used = set(board[r]) | {board[i][c] for i in range(9)}
    br, bc = r // 3 * 3, c // 3 * 3
    used |= {board[i][j] for i in range(br, br + 3) for j in range(bc, bc + 3)}
    return [v for v in range(1, 10) if v not in used]


def find_empty(board):
    """Return the empty cell with the fewest candidates, or None if full."""
    best, best_opts = None, None
    for r in range(9):
        for c in range(9):
            if board[r][c] == 0:
                opts = candidates(board, r, c)
                if best_opts is None or len(opts) < len(best_opts):
                    best, best_opts = (r, c), opts
                    if len(opts) <= 1:
                        return best, best_opts
    return (best, best_opts) if best else None


def fill(board):
    """Fill the board with a random valid solution via backtracking."""
    found = find_empty(board)
    if not found:
        return True
    (r, c), opts = found
    random.shuffle(opts)
    for v in opts:
        board[r][c] = v
        if fill(board):
            return True
    board[r][c] = 0
    return False


def count_solutions(board, limit=2):
    found = find_empty(board)
    if not found:
        return 1
    (r, c), opts = found
    total = 0
    for v in opts:
        board[r][c] = v
        total += count_solutions(board, limit - total)
        if total >= limit:
            break
    board[r][c] = 0
    return total


def generate(difficulty):
    solution = [[0] * 9 for _ in range(9)]
    fill(solution)
    puzzle = [row[:] for row in solution]
    cells = [(r, c) for r in range(9) for c in range(9)]
    random.shuffle(cells)
    clues = 81
    for r, c in cells:
        if clues <= CLUES[difficulty]:
            break
        saved = puzzle[r][c]
        puzzle[r][c] = 0
        if count_solutions([row[:] for row in puzzle]) != 1:
            puzzle[r][c] = saved  # removal would break uniqueness
        else:
            clues -= 1
    return puzzle, solution


def render(board, given, wrong=()):
    RESET, BOLD, RED, CYAN = "\033[0m", "\033[1m", "\033[31m", "\033[36m"
    lines = ["     1 2 3   4 5 6   7 8 9", "   +-------+-------+-------+"]
    for r in range(9):
        parts = []
        for c in range(9):
            v = board[r][c]
            if v == 0:
                s = "."
            elif (r, c) in wrong:
                s = f"{RED}{v}{RESET}"
            elif given[r][c]:
                s = f"{BOLD}{v}{RESET}"
            else:
                s = f"{CYAN}{v}{RESET}"
            parts.append(s)
        row = " | ".join(" ".join(parts[i:i + 3]) for i in range(0, 9, 3))
        lines.append(f" {r + 1} | {row} |")
        if r % 3 == 2:
            lines.append("   +-------+-------+-------+")
    return "\n".join(lines)


def wrong_cells(board, given, solution):
    return {(r, c) for r in range(9) for c in range(9)
            if board[r][c] and not given[r][c] and board[r][c] != solution[r][c]}


def completed_numbers(board, solution):
    """Digits whose nine cells are all filled correctly."""
    return [n for n in range(1, 10)
            if sum(board[r][c] == n == solution[r][c]
                   for r in range(9) for c in range(9)) == 9]


class Game:
    def __init__(self, difficulty):
        self.difficulty = difficulty
        self.puzzle, self.solution = generate(difficulty)
        self.board = [row[:] for row in self.puzzle]
        self.given = [[v != 0 for v in row] for row in self.puzzle]

    def solved(self):
        return self.board == self.solution


def main():
    os.system("")  # enable ANSI colors in Windows cmd
    difficulty = sys.argv[1].lower() if len(sys.argv) > 1 else "medium"
    if difficulty not in CLUES:
        print(f"Unknown difficulty '{difficulty}'. Use: {', '.join(CLUES)}")
        return
    print("Generating puzzle...")
    game = Game(difficulty)
    msg = HELP
    wrong = set()

    while True:
        os.system("cls" if os.name == "nt" else "clear")
        print(f"Sudoku ({game.difficulty})\n")
        print(render(game.board, game.given, wrong))
        done = completed_numbers(game.board, game.solution)
        print("\nCompleted: " + (" ".join(map(str, done)) if done else "none"))
        print(f"\n{msg}\n")
        wrong, msg = set(), ""
        if game.solved():
            print("Solved! Nice work. Type 'new' for another or 'quit'.")
        try:
            parts = input("> ").strip().lower().split()
        except (EOFError, KeyboardInterrupt):
            print()
            return
        if not parts:
            continue
        cmd = parts[0]

        if cmd in ("quit", "q", "exit"):
            return
        elif cmd == "help":
            msg = HELP
        elif cmd == "new":
            d = parts[1] if len(parts) > 1 else game.difficulty
            if d not in CLUES:
                msg = f"Unknown difficulty. Use: {', '.join(CLUES)}"
                continue
            print("Generating puzzle...")
            game = Game(d)
        elif cmd == "check":
            wrong = wrong_cells(game.board, game.given, game.solution)
            msg = f"{len(wrong)} mistake(s) in red." if wrong else "No mistakes so far."
        elif cmd == "hint":
            empties = [(r, c) for r in range(9) for c in range(9)
                       if game.board[r][c] != game.solution[r][c]]
            if empties:
                r, c = random.choice(empties)
                game.board[r][c] = game.solution[r][c]
                msg = f"Hint: row {r + 1}, col {c + 1} is {game.solution[r][c]}."
        elif cmd == "solve":
            game.board = [row[:] for row in game.solution]
        elif len(parts) == 3 and all(p.isdigit() for p in parts):
            r, c, v = (int(p) for p in parts)
            if not (1 <= r <= 9 and 1 <= c <= 9 and 0 <= v <= 9):
                msg = "Row/col must be 1-9, value 0-9."
            elif game.given[r - 1][c - 1]:
                msg = "That cell is part of the puzzle."
            else:
                game.board[r - 1][c - 1] = v
        else:
            msg = "Unrecognized command. Type 'help'."


if __name__ == "__main__":
    main()
