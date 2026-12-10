from src.core.constraints import get_constraints


def test_constraints_are_filtered_and_sorted():
    constraints = [
        {"line_id": "L2", "order": 1, "text": "Autre ligne"},
        {"line_id": "L1", "order": 2, "text": "Secondaire"},
        {"line_id": "L1", "order": 1, "text": "Principale"},
    ]

    result = get_constraints("L1", constraints)

    assert [item["text"] for item in result] == ["Principale", "Secondaire"]
