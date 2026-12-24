from src.policy import ACTION_LABELS, keys_to_output


def test_each_supported_action_has_one_stable_class() -> None:
    expected = {
        ("W",): 0,
        ("S",): 1,
        ("A",): 2,
        ("D",): 3,
        ("W", "A"): 4,
        ("W", "D"): 5,
        ("S", "A"): 6,
        ("S", "D"): 7,
    }

    for keys, index in expected.items():
        encoded = keys_to_output(keys)
        assert len(encoded) == len(ACTION_LABELS)
        assert sum(encoded) == 1
        assert encoded[index] == 1


def test_unknown_or_empty_input_maps_to_no_key() -> None:
    assert keys_to_output([]) == [0, 0, 0, 0, 0, 0, 0, 0, 1]
    assert keys_to_output(["T"]) == [0, 0, 0, 0, 0, 0, 0, 0, 1]
    assert keys_to_output(["W", "S"]) == [0, 0, 0, 0, 0, 0, 0, 0, 1]


def test_empty_tokens_are_not_driving_keys() -> None:
    # Regression: a substring check against "WASD" treated "" as a driving key.
    assert keys_to_output([""]) == [0, 0, 0, 0, 0, 0, 0, 0, 1]
    assert keys_to_output(["W", ""]) == [1, 0, 0, 0, 0, 0, 0, 0, 0]


def test_multi_character_tokens_are_not_driving_keys() -> None:
    # Regression: a substring check against "WASD" treated "WA" as a driving key.
    assert keys_to_output(["WA"]) == [0, 0, 0, 0, 0, 0, 0, 0, 1]
    assert keys_to_output(["W", "WA"]) == [1, 0, 0, 0, 0, 0, 0, 0, 0]


def test_lowercase_keys_match_their_uppercase_action() -> None:
    assert keys_to_output(["w", "d"]) == [0, 0, 0, 0, 0, 1, 0, 0, 0]


def test_non_driving_keys_beside_a_driving_key_are_ignored() -> None:
    assert keys_to_output(["W", "T"]) == [1, 0, 0, 0, 0, 0, 0, 0, 0]
