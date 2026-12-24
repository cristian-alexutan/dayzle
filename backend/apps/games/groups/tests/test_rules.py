from apps.games.groups import rules


def test_score_is_25_per_group_less_5_per_mistake():
    assert rules.score(4, 0) == rules.MAX_SCORE == 100
    assert rules.score(4, 3) == 85
    assert rules.score(2, 4) == 30


def test_score_never_goes_below_zero():
    assert rules.score(0, 4) == 0


def test_one_away_needs_3_words_of_one_group():
    groups = [{"A", "B", "C", "D"}, {"E", "F", "G", "H"}]

    assert rules.one_away({"A", "B", "C", "E"}, groups)
    assert not rules.one_away({"A", "B", "E", "F"}, groups)


def test_board_order_is_shuffled_the_same_way_for_a_puzzle():
    words = [f"W{n}" for n in range(16)]

    assert rules.board_order(words, 7) == rules.board_order(list(reversed(words)), 7)
    assert sorted(rules.board_order(words, 7)) == sorted(words)
    assert rules.board_order(words, 7) != rules.board_order(words, 8)


def test_normalize_trims_and_capitalizes_romanian_letters():
    assert rules.normalize("  vama   veche ") == "VAMA VECHE"
    assert rules.normalize("țambal") == "ȚAMBAL"
