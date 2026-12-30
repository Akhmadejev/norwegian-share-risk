from downside import cli


def test_pipeline_writes_the_report_and_its_figures(raw_dir, tmp_path, capsys):
    # The files are already in place, so nothing is downloaded.
    code = cli.main(
        [
            "run",
            "--data-dir",
            str(raw_dir.parent),
            "--report-dir",
            str(tmp_path / "reports"),
            "--amount",
            "50000",
        ]
    )
    assert code == 0
    text = (tmp_path / "reports" / "report.md").read_text(encoding="utf-8")
    assert "750 trading days" in text
    assert "All amounts start from 50,000 kr." in text
    assert "| | Established companies | Green and new technology | Oslo Børs |" in text
    assert "| Green and new technology | Bell curve | 499 |" in text
    assert "| Oslo Børs | Recent days weighted | 499 |" in text
    assert "| Equinor (oil and gas) | Established companies |" in text
    assert "| Nel (hydrogen) | Green and new technology |" in text
    for figure in ("value.png", "breaches.png", "year.png"):
        assert (tmp_path / "reports" / figure).stat().st_size > 0
    assert "Report written to" in capsys.readouterr().out
