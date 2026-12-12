from time import perf_counter

import sweepstone


class Player(sweepstone.Player):
    NAME = "Leave the least"
    AUTHOR = "Felice-1"
    POLITO_ID = "s352344"

    def game_start(self, status: sweepstone.Status) -> None:
        pass

    def play(self, status: sweepstone.Status) -> sweepstone.Move:
        deadline = perf_counter() + 0.30
        hand = status.hand

        def capture_points(capture: set[int]) -> int:
            return sum(status.deck[card] for card in capture)

        captures = {
            card: sweepstone.determine_capture(status.table, card)
            for card in hand
        }
        gains = {card: capture_points(capture) for card, capture in captures.items()}
        best_gain = max(gains.values())
        fallback = min(card for card, gain in gains.items() if gain == best_gain)

        # If the history has odd length, the opponent has played one more card.
        opponent_hand_size = len(hand) - len(status.history) % 2
        candidates = [card for card, gain in gains.items() if gain >= best_gain - 8]
        if len(candidates) == 1 or len(hand) == 1 or opponent_hand_size == 0:
            return fallback

        unseen = status.deck.keys() - hand - set(status.history)

        def opponent_replies(card: int) -> tuple[float, list[tuple[float, set[int]]]]:
            capture = captures[card]
            table = status.table - capture if capture else status.table | {card}
            replies = []
            for reply in unseen:
                caught = sweepstone.determine_capture(table, reply)
                replies.append((capture_points(caught), reply, caught))
            replies.sort(key=lambda reply: (-reply[0], reply[1]))

            # The opponent plays its highest-scoring card, breaking ties by card number.
            # Each unseen hand of the right size is equally likely.
            probability_no_better_reply = 1.0
            risk = 0.0
            branches = []
            for index, (points, reply, caught) in enumerate(replies):
                remaining = len(replies) - index
                probability_in_hand = opponent_hand_size / remaining
                probability = probability_no_better_reply * probability_in_hand
                risk += probability * max(0, points)
                if index < 4:
                    # Estimate our next capture after the four highest-ranked replies.
                    next_table = table - caught if caught else table | {reply}
                    branches.append((probability, next_table))
                if remaining == opponent_hand_size:
                    break
                probability_no_better_reply *= 1 - probability_in_hand
            return risk, branches

        evaluations = []
        for card in candidates:
            risk, branches = opponent_replies(card)
            evaluations.append((card, risk, branches))
            if perf_counter() >= deadline:
                return fallback

        baseline = min(evaluations, key=lambda move: (-gains[move[0]], move[1], move[0]))
        shortlist = sorted(evaluations, key=lambda move: (move[1] - gains[move[0]], move[0]))[:3]
        if all(card != baseline[0] for card, _, _ in shortlist):
            shortlist[-1] = baseline

        ranking = []
        for card, risk, branches in shortlist:
            remaining_hand = hand - {card}
            followup = 0.0
            for probability, table in branches:
                next_gain = max(
                    capture_points(sweepstone.determine_capture(table, next_card))
                    for next_card in remaining_hand
                )
                followup += probability * next_gain
                if perf_counter() >= deadline:
                    return baseline[0]
            ranking.append((gains[card] - risk + 0.5 * followup, gains[card], -card))

        return -max(ranking)[2]
