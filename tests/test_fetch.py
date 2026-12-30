from datetime import date

from downside.fetch import default_period, fetch_prices, url_for


def test_default_period_ends_yesterday_and_covers_ten_years():
    first, last = default_period(today=date(2026, 12, 30))
    assert last == date(2026, 12, 29)
    assert first == date(2016, 12, 29)


def test_url_covers_the_whole_last_day():
    url = url_for("NEL.OL", date(2026, 12, 28), date(2026, 12, 29))
    # Midnight UTC on 28 December and on 30 December 2026.
    assert url.endswith("/NEL.OL?period1=1798416000&period2=1798588800&interval=1d")


def test_fetch_downloads_once(tmp_path):
    calls = []

    def fake_download(url, target):
        calls.append(url)
        target.write_text("{}", encoding="utf-8")

    period = (date(2026, 1, 1), date(2026, 12, 29))
    first = fetch_prices("NEL.OL", tmp_path, *period, download=fake_download)
    second = fetch_prices("NEL.OL", tmp_path, *period, download=fake_download)
    fetch_prices("NEL.OL", tmp_path, *period, refresh=True, download=fake_download)

    assert first == second == tmp_path / "NEL.OL.json"
    assert len(calls) == 2
