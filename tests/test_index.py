"""The committed index and harvests are consistent."""

from opsindex.check import check


def test_index_is_consistent(capsys):
    assert check() == 0, capsys.readouterr().out
