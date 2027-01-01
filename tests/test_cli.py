from downside import cli


def test_pipeline_writes_the_report_and_its_figures(raw_dir, tmp_path, capsys):
    # The files are already in place, so nothing is downloaded.
    out = tmp_path / "reports"
    code = cli.main(["run", "--data-dir", str(raw_dir.parent), "--report-dir", str(out)])
    assert code == 0
    text = (out / "report.md").read_text(encoding="utf-8")
    assert "| Equal weights | Companies | Independent bets |" in text
    assert "| Factor | Share of the variance | One side | The other side |" in text
    assert "| Which of two portfolios is more volatile next year |" in text
    assert "| Minimum-variance weights |" in text
    assert "| Past losses, scaled by recent volatility |" in text
    assert "| The world fund in kroner |" in text
    for figure in ("factors.png", "time.png", "forecast.png", "tails.png"):
        assert (out / figure).stat().st_size > 0
    assert "Report written to" in capsys.readouterr().out


def test_review_is_printed_and_saved(raw_dir, tmp_path, capsys):
    out = tmp_path / "reports"
    items = ["eqnr=30000", "DNB.OL=10000"]
    code = cli.main(["review", *items, "--data-dir", str(raw_dir.parent), "--report-dir", str(out)])
    assert code == 0
    printed = capsys.readouterr().out
    assert "40,000 kr in Equinor and DNB" in printed
    assert (out / "review.md").read_text(encoding="utf-8") in printed


def test_review_says_what_is_wrong(raw_dir, tmp_path, capsys):
    arguments = ["--data-dir", str(raw_dir.parent), "--report-dir", str(tmp_path)]
    assert cli.main(["review", "TESLA", *arguments]) == 1
    assert "TESLA is not one of the companies" in capsys.readouterr().out
    assert cli.main(["review", "EQNR=100", "DNB", *arguments]) == 1
    assert "give kroner for every company or for none of them" in capsys.readouterr().out
    assert (
        cli.main(["review", "EQNR", "--data-dir", str(tmp_path), "--report-dir", str(tmp_path)])
        == 1
    )
    assert "python -m downside run" in capsys.readouterr().out
