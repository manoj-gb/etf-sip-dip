"""Walk-forward folds leave an embargo gap so a label cannot see the test window."""

from datetime import date, timedelta

from app.domain.ml.walk_forward import walk_forward_folds


def _dates(n: int) -> list[date]:
    start = date(2024, 1, 1)
    return [start + timedelta(days=i) for i in range(n)]


def test_each_fold_keeps_an_embargo_gap_and_the_train_window_grows() -> None:
    dates = _dates(40)
    folds = walk_forward_folds(dates, test_days=5, embargo_days=3, min_train_days=8)
    assert len(folds) >= 2
    previous = 0
    for fold in folds:
        assert len(fold.test_dates) == 5
        assert fold.train_dates[0] == dates[0]
        assert len(fold.train_dates) >= 8
        assert len(fold.train_dates) > previous
        previous = len(fold.train_dates)
        last_train = dates.index(fold.train_dates[-1])
        first_test = dates.index(fold.test_dates[0])
        assert first_test - last_train - 1 == 3
        assert set(fold.train_dates).isdisjoint(fold.test_dates)


def test_test_windows_do_not_overlap() -> None:
    folds = walk_forward_folds(_dates(40), test_days=5, embargo_days=3, min_train_days=8)
    seen: set[date] = set()
    for fold in folds:
        assert seen.isdisjoint(fold.test_dates)
        seen.update(fold.test_dates)


def test_a_short_history_produces_no_folds() -> None:
    assert walk_forward_folds(_dates(10), test_days=5, embargo_days=3, min_train_days=8) == []
