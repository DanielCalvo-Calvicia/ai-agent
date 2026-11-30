"""T-11.4: every production folder follows the skill `readable-explicit-code`, every attribute of an object is declared in its constructor (all production folders),
and each rule finds what it must."""
import pytest

from tests.readable_code.readable_rules import violations_in_paths, violations_in_source


def _rules_found(source):
    return {rule for _, rule, _ in violations_in_source(source)}


@pytest.mark.parametrize(
    "folder",
    ["engine", "session_runtime", "client_connection", "composition_root", "scripts", "tests"],
)
def test_every_production_folder_follows_the_readable_code_rules(folder):
    found = violations_in_paths([folder])
    assert found == {}


@pytest.mark.parametrize(
    "source, rule",
    [
        (
            "class Counter:\n    total: int\n\n    def __init__(self):\n        self.total = 0\n\n    def add(self):\n        self.last_added = 1\n",
            "self attribute",
        ),
        ("class Counter:\n    def __init__(self):\n        self.total = 0\n", "self attribute"),
        (
            "class Box:\n    label = ''\n\n    def __init__(self):\n        self.label = 'x'\n",
            "self attribute",
        ),
        (
            "class Counter:\n    total: int\n\n    def __init__(self):\n        pass\n\n    def add(self):\n        self.total = 1\n",
            "self attribute",
        ),
        ("sorted_users = sorted(users, key=lambda user: user.age)\n", "lambda"),
        ("level = 'high' if score > 80 else 'mid' if score > 50 else 'low'\n", "ternary"),
        (
            "label = 'a very long first choice text' if is_selected_by_the_user else 'a very long second choice text'\n",
            "ternary",
        ),
        ("pairs = [(row, column) for row in rows for column in columns]\n", "comprehension"),
        ("doubled = [amount * 2 for amount in amounts if amount > 0]\n", "comprehension"),
        ("if is_ready: start()\n", "one line"),
        ("first = 1; second = 2\n", "semicolon"),
        ("text = payload.strip().lower().title()\n", "method chain"),
        ("if (match := pattern.search(text)):\n    pass\n", "walrus"),
        ("for i in range(3):\n    pass\n", "name"),
        ("def read(data):\n    return data\n", "name"),
        ("try:\n    pass\nexcept ValueError as exc:\n    pass\n", "name"),
    ],
)
def test_a_rule_finds_what_it_must(source, rule):
    assert rule in _rules_found(source)


@pytest.mark.parametrize(
    "source",
    [
        "def total_amount(order_amounts):\n    return sum(order_amounts)\n",
        "label = 'yes' if is_ready else 'no'\n",
        "names = [user.name for user in users if user.is_active]\n",
        "doubled = [amount * 2 for amount in amounts]\n",
        "class Email:\n    value: str\n",
        "class Counter:\n    # Defined in `__init__` from nothing. Used in `add`: counts the additions.\n    total: int\n\n    def __init__(self):\n        self.total = 0\n\n    def add(self):\n        self.total += 1\n",
        "class Box:\n    # Defined in the class with a default. Used in `rename`: holds the name shown to the user.\n    label: str = ''\n\n    def rename(self):\n        self.label = 'x'\n",
        "from dataclasses import dataclass\n\n\n@dataclass\nclass Point:\n    horizontal: int\n\n    def move(self):\n        self.horizontal = 1\n",
        "text = payload.strip().lower()\n",
    ],
)
def test_code_that_follows_the_rules_is_left_alone(source):
    assert _rules_found(source) == set()
