import os
import random
from itertools import combinations

# ---------- Utilities ----------
def clear_screen():
    """Cross-platform terminal clear."""
    os.system('cls' if os.name == 'nt' else 'clear')

def get_int(prompt, default=None, min_val=None, max_val=None):
    while True:
        s = input(prompt).strip()
        if s == "" and default is not None:
            return default
        try:
            val = int(s)
            if (min_val is not None and val < min_val) or (max_val is not None and val > max_val):
                print("Invalid amount.")
                continue
            return val
        except:
            print("Enter a whole number (or blank for default).")

# ---------- Deck ----------
class Deck:
    def __init__(self):
        self.reset()

    def reset(self):
        ranks = "23456789TJQKA"
        suits = "CDHS"
        self.cards = [r + s for r in ranks for s in suits]
        self.shuffle()

    def shuffle(self):
        random.shuffle(self.cards)

    def draw(self):
        if not self.cards:
            self.reset()
        return self.cards.pop()

# ---------- Hand evaluation ----------
RANKS = "23456789TJQKA"
RANK_TO_VALUE = {r: i for i, r in enumerate(RANKS, start=2)}
VALUE_TO_RANK = {v: r for r, v in RANK_TO_VALUE.items()}

def card_value(card):
    return RANK_TO_VALUE[card[0]]

def evaluate_5card(hand5):
    vals = sorted([card_value(c) for c in hand5], reverse=True)
    suits = [c[1] for c in hand5]
    counts = {}
    for v in vals:
        counts[v] = counts.get(v, 0) + 1
    counts_sorted = sorted(counts.items(), key=lambda x: (-x[1], -x[0]))
    is_flush = len(set(suits)) == 1

    unique_vals = sorted(set(vals), reverse=True)
    is_straight = False
    top_straight = None
    if len(unique_vals) == 5:
        if unique_vals[0] - unique_vals[4] == 4:
            is_straight = True
            top_straight = unique_vals[0]
        elif unique_vals == [14, 5, 4, 3, 2]:
            is_straight = True
            top_straight = 5

    # Straight flush
    if is_straight and is_flush:
        return (8, (top_straight,))
    # Four of a kind
    if counts_sorted[0][1] == 4:
        four = counts_sorted[0][0]
        kicker = max(v for v in vals if v != four)
        return (7, (four, kicker))
    # Full house
    if counts_sorted[0][1] == 3 and len(counts_sorted) > 1 and counts_sorted[1][1] == 2:
        return (6, (counts_sorted[0][0], counts_sorted[1][0]))
    # Flush
    if is_flush:
        return (5, tuple(vals))
    # Straight
    if is_straight:
        return (4, (top_straight,))
    # Three of a kind
    if counts_sorted[0][1] == 3:
        three = counts_sorted[0][0]
        kickers = tuple(sorted((v for v in vals if v != three), reverse=True))
        return (3, (three,) + kickers)
    # Two pair
    if len(counts_sorted) >= 2 and counts_sorted[0][1] == 2 and counts_sorted[1][1] == 2:
        high_pair = counts_sorted[0][0]
        low_pair = counts_sorted[1][0]
        kicker = max(v for v in vals if v != high_pair and v != low_pair)
        return (2, (high_pair, low_pair, kicker))
    # One pair
    if counts_sorted[0][1] == 2:
        pair = counts_sorted[0][0]
        kickers = tuple(sorted((v for v in vals if v != pair), reverse=True))
        return (1, (pair,) + kickers)
    # High card
    return (0, tuple(vals))

def best_hand_from_seven(seven_cards):
    best_score = None
    best_combo = None
    for combo in combinations(seven_cards, 5):
        score = evaluate_5card(combo)
        if best_score is None or score > best_score:
            best_score = score
            best_combo = combo
    return best_score, list(best_combo)

def hand_name_from_score(score):
    cat = score[0]
    tb = score[1]
    def rank(v): return VALUE_TO_RANK[v]

    if cat == 8:
        return f"Straight Flush ({rank(tb[0])}-high)"
    if cat == 7:
        return f"Four of a Kind ({rank(tb[0])}s)"
    if cat == 6:
        return f"Full House ({rank(tb[0])}s full of {rank(tb[1])}s)"
    if cat == 5:
        return f"Flush ({rank(tb[0])}-high)"
    if cat == 4:
        return f"Straight ({rank(tb[0])}-high)"
    if cat == 3:
        return f"Three of a Kind ({rank(tb[0])}s)"
    if cat == 2:
        return f"Two Pair ({rank(tb[0])}s & {rank(tb[1])}s)"
    if cat == 1:
        return f"One Pair of {rank(tb[0])}s"
    # high card
    highranks = " ".join(rank(v) for v in tb[:5])
    return f"High Card ({highranks})"

# ---------- Betting ----------
def betting_round(order, wallets, contributions, active, community, stage_name):
    """
    order: list of players in turn order (starts with player after dealer)
    wallets: dict player->chips (modified)
    contributions: dict player->chips already put into this street (modified)
    active: set of players still in the hand (modified when fold)
    community & stage_name used only for display to the acting player
    Returns True if hand continues, False if only one player remains (hand ends).
    """
    current_bet = max(contributions.values()) if contributions else 0

    # Check quick end
    if len(active) == 1:
        return False

    idx = 0
    players = list(order)
    # Loop until all active players either matched current_bet or are all-in
    while True:
        if len([p for p in active]) == 1:
            return False

        p = players[idx % len(players)]
        idx += 1
        if p not in active:
            continue

        # If player has already matched current_bet or is all-in with no chips, they still may be revisited if a raise happens.
        to_call = current_bet - contributions[p]

        # Skip players who have folded
        # If player has zero wallet and contribution == current_bet, they are effectively done
        if wallets[p] == 0 and contributions[p] >= current_bet:
            # nothing to do for this player
            # Check termination:
            if all((pl not in active) or contributions[pl] >= current_bet or wallets[pl] == 0 for pl in active):
                break
            continue

        # Present current stage info to acting player
        clear_screen()
        print(f"--- {stage_name} ---")
        print("Community:", " ".join(community) if community else "(no community yet)")
        print(f"Pot so far (not including this street): ${sum(contributions.values())}")
        print(f"Player: {p}    Wallet: ${wallets[p]}    Your contribution this street: ${contributions[p]}")
        if to_call > 0:
            print(f"Amount to call: ${to_call}")

        # Show player's hole cards for their private view
        show = input(f"{p}, press Enter to view your hole cards (no peeking by others)").strip()
        # (We assume hole cards provided externally in caller; here just prompting)
        # Player will type their action
        if to_call <= 0:
            action = input(f"{p}, action? ([C]heck / [B]et amount / [F]old): ").strip().lower()
            if action == "f" or action == "fold":
                active.remove(p)
                print(f"{p} folds.")
                input("Press Enter to continue.")
                if len(active) == 1:
                    return False
                continue
            elif action == "b" or action == "bet":
                # any bet up to their wallet
                amt = get_int(f"Enter bet amount (≤ your wallet ${wallets[p]}): ", min_val=1, max_val=wallets[p])
                contributions[p] += amt
                wallets[p] -= amt
                current_bet = contributions[p]
                print(f"{p} bets ${amt}. Current bet is now ${current_bet}.")
                input("Press Enter to continue.")
            else:
                print(f"{p} checks.")
                input("Press Enter to continue.")
        else:
            action = input(f"{p}, action? ([C]all ${to_call} / [R]aise amount / [F]old): ").strip().lower()
            if action == "f" or action == "fold":
                active.remove(p)
                print(f"{p} folds.")
                input("Press Enter to continue.")
                if len(active) == 1:
                    return False
                continue
            elif action == "c" or action == "call":
                pay = min(to_call, wallets[p])
                contributions[p] += pay
                wallets[p] -= pay
                print(f"{p} calls ${pay}.")
                input("Press Enter to continue.")
            elif action == "r" or action == "raise":
                # raise by any positive amount (total contribution becomes contributions[p] + raise_amt)
                min_raise = 1
                max_raise = wallets[p]
                amt = get_int(f"Enter raise amount (you will put this extra from your wallet, 1 - {max_raise}): ", min_val=1, max_val=max_raise)
                contributions[p] += amt
                wallets[p] -= amt
                current_bet = contributions[p]
                print(f"{p} raises, now contributing ${contributions[p]}. Current bet is ${current_bet}.")
                input("Press Enter to continue.")
            else:
                print("Invalid action, treated as fold.")
                active.remove(p)
                input("Press Enter to continue.")
                if len(active) == 1:
                    return False

        # Termination check: all active players either have contributions >= current_bet or are all-in (wallet 0)
        if all((pl not in active) or contributions[pl] >= current_bet or wallets[pl] == 0 for pl in active):
            break

    return True

# ---------- Poker game ----------
class PokerGame:
    def __init__(self, player_names):
        self.players = player_names[:]  # seat order
        self.wallets = {p: 500 for p in self.players}
        self.deck = Deck()
        self.dealer_idx = 0  # index in self.players

    def rotate_dealer(self):
        self.dealer_idx = (self.dealer_idx + 1) % len(self.players)

    def get_order_starting_after_dealer(self, seated):
        dealer = self.players[self.dealer_idx]
        if dealer in seated:
            start = seated.index(dealer)
            order = seated[start+1:] + seated[:start+1]
        else:
            order = seated[:]  # fallback
        return order

    def play_round(self):
        # remove players with no chips
        seated = [p for p in self.players if self.wallets[p] > 0]
        if len(seated) < 2:
            print("Not enough players with chips. Game over.")
            return False

        # Prepare
        pot = 0
        self.deck.reset()
        hole = {p: [self.deck.draw(), self.deck.draw()] for p in seated}
        community = []
        active = set(seated)

        # contributions track for each street
        # We'll reset contributions each street, but accumulate pot after each street
        # Pre-flop
        contributions = {p: 0 for p in seated}
        order = self.get_order_starting_after_dealer(seated)

        # Private reveal of hole cards (pass-the-keyboard)
        for p in seated:
            clear_screen()
            input(f"{p}, press Enter to view your hole cards (no peeking).")
            print(f"{p}, your cards: {hole[p][0]} {hole[p][1]}")
            input("Press Enter to clear and pass to next player.")
            clear_screen()

        # PRE-FLOP betting
        if not betting_round(order, self.wallets, contributions, active, community, "Pre-flop"):
            # only one left
            winner = next(iter(active))
            print(f"{winner} wins (everyone folded).")
            # collect contributions into pot
            pot += sum(contributions.values())
            self.wallets[winner] += pot
            return True
        pot += sum(contributions.values())

        # FLOP
        self.deck.draw()  # burn
        community = [self.deck.draw() for _ in range(3)]
        clear_screen()
        print("=== Flop revealed ===")
        print("Community:", " ".join(community))
        input("Press Enter to continue to flop betting (pass the keyboard).")
        contributions = {p: 0 for p in seated}
        order = self.get_order_starting_after_dealer(seated)
        if not betting_round(order, self.wallets, contributions, active, community, "Flop"):
            winner = next(iter(active))
            print(f"{winner} wins (everyone folded).")
            pot += sum(contributions.values())
            self.wallets[winner] += pot
            return True
        pot += sum(contributions.values())

        # TURN
        self.deck.draw()
        community.append(self.deck.draw())
        clear_screen()
        print("=== Turn revealed ===")
        print("Community:", " ".join(community))
        input("Press Enter to continue to turn betting.")
        contributions = {p: 0 for p in seated}
        order = self.get_order_starting_after_dealer(seated)
        if not betting_round(order, self.wallets, contributions, active, community, "Turn"):
            winner = next(iter(active))
            print(f"{winner} wins (everyone folded).")
            pot += sum(contributions.values())
            self.wallets[winner] += pot
            return True
        pot += sum(contributions.values())

        # RIVER
        self.deck.draw()
        community.append(self.deck.draw())
        clear_screen()
        print("=== River revealed ===")
        print("Community:", " ".join(community))
        input("Press Enter to continue to river betting.")
        contributions = {p: 0 for p in seated}
        order = self.get_order_starting_after_dealer(seated)
        if not betting_round(order, self.wallets, contributions, active, community, "River"):
            winner = next(iter(active))
            print(f"{winner} wins (everyone folded).")
            pot += sum(contributions.values())
            self.wallets[winner] += pot
            return True
        pot += sum(contributions.values())

        # SHOWDOWN
        clear_screen()
        print("=== Showdown ===")
        scores = {}
        for p in active:
            full = hole[p] + community
            score, best5 = best_hand_from_seven(full)
            scores[p] = (score, best5)

        # Reveal each player's cards (pass-the-keyboard)
        for p in seated:
            clear_screen()
            input(f"{p}, press Enter to reveal your hole cards for showdown.")
            print(f"{p}: {' '.join(hole[p])}")
            if p in scores:
                score, best5 = scores[p]
                nm = hand_name_from_score(score)
                print("Best 5:", " ".join(best5), "|", nm)
            else:
                print("(folded)")
            input("Press Enter to continue.")
        # Determine winners and split pot
        best_score = max(scores[p][0] for p in scores)
        winners = [p for p in scores if scores[p][0] == best_score]
        share = pot // len(winners) if pot > 0 else 0
        for w in winners:
            self.wallets[w] += share
        clear_screen()
        print(f"Winners: {', '.join(winners)} split the pot. Each gets ${share}.")
        print("Wallets now:", self.wallets)
        self.rotate_dealer()
        return True

# ---------- Run ----------
if __name__ == "__main__":
    print("Pass-the-keyboard Texas Hold'em — humans only. Everyone starts with $500.")
    num = get_int("How many players? (2-6): ", min_val=2, max_val=6)
    names = []
    for i in range(num):
        nm = input(f"Enter name for Player {i+1}: ").strip() or f"Player{i+1}"
        names.append(nm)
    game = PokerGame(names)

    while True:
        clear_screen()
        print("Current wallets:", game.wallets)
        cont = input("Deal a round? (y/n): ").strip().lower()
        if cont != "y":
            print("Bye. gg.")
            break
        ok = game.play_round()
        if not ok:
            break
