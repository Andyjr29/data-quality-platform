from dashboard.readme_report import END, START, replace_block, table


def test_replace_block_is_idempotent():
    text = f"avant\n{START}\nancien\n{END}\naprès"
    once = replace_block(text, "nouveau")
    assert "ancien" not in once and once.startswith("avant") and once.endswith("après")
    assert replace_block(once, "nouveau") == once


def test_table():
    assert table(["a"], [[1]]).splitlines() == ["| a |", "| --- |", "| 1 |"]
