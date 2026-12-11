import sweepstone


class Player(sweepstone.Player):
    NAME = "Leave the least"
    AUTHOR = "Felice-1"
    POLITO_ID = "s352344"

    def game_start(self, status: sweepstone.Status) -> None:
        pass

    def play(self, status: sweepstone.Status) -> sweepstone.Move:
        def capture_points(capture: set[int]) -> int:
            return sum(status.deck[card] for card in capture)

        captures = {
            card: sweepstone.determine_capture(status.table, card)
            for card in status.hand
        }
        gains = {card: capture_points(capture) for card, capture in captures.items()}
        best_gain = max(gains.values())
        tied = [card for card, gain in gains.items() if gain == best_gain]

        # On an odd turn, the opponent has already played one more card.
        opponent_hand_size = len(status.hand) - len(status.history) % 2
        if len(tied) == 1 or opponent_hand_size == 0:
            return min(tied)

        unseen = status.deck.keys() - status.hand - set(status.history)

        def expected_reply(card: int) -> float:
            capture = captures[card]
            table = status.table - capture if capture else status.table | {card}
            reply_scores = sorted(
                (
                    capture_points(sweepstone.determine_capture(table, reply))
                    for reply in unseen
                ),
                reverse=True,
            )

            # Assume every opponent hand drawn from the unseen cards is equally likely.
            probability_no_better_reply = 1.0
            expected_points = 0.0
            for index, points in enumerate(reply_scores):
                if points <= 0:
                    break
                remaining = len(reply_scores) - index
                probability_in_hand = opponent_hand_size / remaining
                expected_points += (
                    probability_no_better_reply * probability_in_hand * points
                )
                if remaining == opponent_hand_size:
                    break
                probability_no_better_reply *= 1 - probability_in_hand
            return expected_points

        return min(tied, key=lambda card: (expected_reply(card), card))
