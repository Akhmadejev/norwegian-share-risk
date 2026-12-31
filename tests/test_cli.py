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
    assert "All amounts start from 50,000 kr." in text
    assert "| | Established companies | Green and new technology | Oslo Børs |" in text.replace(
        "|  |", "| |"
    )
    assert "| Days the loss was larger | Promised | Bell curve | Past losses |" in text
    assert "| Oslo Børs since 2021 | 1 year |" in text
    # 35 months of 500 kr, which is the amount spread over a hundred months.
    assert "| Paid in | 17,500 kr | 17,500 kr | 17,500 kr |" in text
    assert "| The model |" in text and "| Equal parts |" in text
    # The made-up prices start in 2021, so the crises before that are left out.
    assert "The financial crisis" not in text
    figures = ("value.png", "companies.png", "mix.png", "long.png", "holding.png", "breaches.png")
    for figure in figures:
        assert (tmp_path / "reports" / figure).stat().st_size > 0
    assert "Report written to" in capsys.readouterr().out
