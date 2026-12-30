# How much could I lose?

I would like to put some of my savings into Norwegian companies.
Part of me wants the solid names everyone knows, like Equinor and DNB, and part of me wants the companies that are building what comes next, like hydrogen, solar power, recycling and chips.
Everyone has an opinion on which of them will go up, but what I could not find was a plain answer to the opposite question, which is how much I could lose and how much that depends on what I buy.

So I took ten years of daily prices from Oslo Børs and worked it out.
This is a side project I made for fun, but I built it the way I would build something at work, so the code is tested, the steps are kept apart, and every number in the report comes out of one command.

It is a look at what has happened, and it is not advice about what to buy.

## Three ways to invest in Norway

I compare what would have happened to 100,000 kr put in at the end of 2016, in three different ways:

- **Established companies**, which is Equinor, DNB, Telenor, Norsk Hydro, Mowi, Yara and Orkla in equal parts.
- **Green and new technology**, which is Nel, Scatec, Tomra, Hexagon Composites and Nordic Semiconductor in equal parts.
- **Oslo Børs**, which is the whole market and what you get from an index fund.

![What 100,000 kr became](docs/example_report/value.png)

## What I found

### They ended in the same place by very different roads

| | Established companies | Green and new technology | Oslo Børs |
|---|---:|---:|---:|
| Value after ten years | 340,543 kr | 388,961 kr | 319,338 kr |
| Highest value on the way | 374,162 kr | 807,149 kr | 319,338 kr |
| Deepest fall | 28 % | 60 % | 33 % |
| Back at the old top | November 2020 | Not yet | December 2020 |

The market and the established companies fell by about a third when the pandemic hit in March 2020, and they were back within the year.
The green and technology basket was worth 807,000 kr in January 2021, and then it lost 60 % and has not been back since.

### One company is a lot riskier than several

Every company fell further on its own than the basket it belongs to.
Nel lost 95 % from its top and Hexagon Composites 89 %, and even among the established names Norsk Hydro lost 66 % and Equinor 54 %.

| | Average deepest fall, one company | Deepest fall, held together |
|---|---:|---:|
| Established companies | 45 % | 28 % |
| Green and new technology | 84 % | 60 % |

So spreading the money did not remove the risk, but it cut the deepest fall by about a third.

### The standard risk formula is too optimistic

Banks and funds put a number on a bad day using a formula, which looks at the last year and says that on 99 days out of 100 the loss will be smaller than this.

The nice thing is that a promise like that can be checked.
For each of 2,243 days I calculated the number using only the days before it, and then counted how often the loss turned out larger.
If the formula is right that should happen about 22 times, and I tested three versions of it.

| Days the loss was larger | Promised | Bell curve | Past losses | Recent days weighted |
|---|---:|---:|---:|---:|
| Established companies | 22 | 46 | 36 | 49 |
| Green and new technology | 22 | 43 | 36 | 48 |
| Oslo Børs | 22 | 56 | 34 | 54 |

Every version fails a statistical test for all three investments, and the bad days came about twice as often as promised.

![The days the formula did not see coming](docs/example_report/breaches.png)

The figure shows why, where the black line is the limit from the formula and the red dots are the days that went through it.
They come in clusters when the market is already nervous, and the formula is always one step behind.

### A bad year

Ten years only hold ten calendar years, which is too few to say what a bad year looks like, so I built 10,000 possible years out of the days that did happen.

| | A bad year, 1 in 20 | A typical year | A good year, 1 in 20 |
|---|---:|---:|---:|
| Established companies | 12 % down | 13 % up | 40 % up |
| Green and new technology | 33 % down | 15 % up | 91 % up |
| Oslo Børs | 16 % down | 13 % up | 41 % up |

![One year, from bad to good](docs/example_report/year.png)

A typical year is nearly the same for all three, so the difference is in the bad years and in how good the good years have to be to make up for them.

## What I take from it

- The risk in the growth companies is not really a bad day, it is a fall of more than half that lasts for years.
- Owning several companies takes away the worst of it.
- A worst case that comes out of a formula should be read as too optimistic.

The full report is in [docs/example_report/report.md](docs/example_report/report.md) with all twelve companies one by one, and the notebook [notebooks/walkthrough.ipynb](notebooks/walkthrough.ipynb) goes through the analysis step by step.

## How it works

| Step | What happens |
|---|---|
| Fetch | Downloads ten years of daily prices for the index and the twelve companies. |
| Prices | Keeps the days when everything traded, and builds the two baskets. |
| History | Finds the worst day, the worst month and the deepest fall. |
| Risk measures | Calculates the bad-day limit in three ways, each day from the days before it. |
| Backtest | Counts the days the loss went past the limit, and tests if that count could just be bad luck. |
| Simulation | Builds 10,000 possible years from four-week stretches of real days. |
| Report | Writes the tables and three figures. |

## Run it

You need Python 3.10 or newer.

```
python -m venv .venv
.venv\Scripts\activate            # Windows; on macOS and Linux: source .venv/bin/activate
pip install -e ".[dev]"
python -m downside run
```

The report ends up in `reports/report.md` and the prices are kept in `data/`, and neither of those folders is part of the repository.
You can use `--amount` to start from another sum, and `--from` and `--to` to pick the period.

You run the tests with `pytest`, and they use made-up prices so they need no network.
To run the notebook, install with `pip install -e ".[dev,notebook]"` and open it in JupyterLab.

## For developers

| Path | Contents |
|---|---|
| `src/downside/fetch.py` | Download of the price files, and the list of companies |
| `src/downside/prices.py` | Reading the files and building the baskets |
| `src/downside/history.py` | Worst day, worst month and deepest fall |
| `src/downside/var.py` | The three ways to calculate the bad-day limit |
| `src/downside/backtest.py` | Counting the breaches and testing the count |
| `src/downside/simulate.py` | The simulated years |
| `src/downside/report.py` | The report and its figures |
| `tests/` | Tests on made-up prices with known answers |

Some choices I made along the way:

- Each risk measure for a day only uses the days before it, and there is a test that checks that a crash on the last day does not change the limit for that same day.
- The bad-day limit is what the industry calls value at risk, at 99 %, and the test of the breach count is Kupiec's proportion of failures test.
- The simulation draws four-week stretches of real days and not single days, so calm and nervous periods stay together the way they do in the market.
- The simulation uses a fixed seed, so the report gives the same numbers every time.
- The risk code only depends on a series of daily returns and knows nothing about Norway or shares, so it can be pointed at anything that has a daily price.

## Limits

- I picked the companies today, knowing how the ten years went, so companies that went bankrupt or came to the exchange during the boom are not in the baskets, and the real picture for someone buying in 2021 was probably worse.
- Ten years is one period, and while it holds the pandemic and the green boom and bust, it does not hold a crisis like 2008.
- A basket is put back to equal parts every day, with no trading costs, fees or tax.
- The simulated years are built from the past ten years, so they cannot contain anything worse than what those years held.

## Data and licence

The prices come from Yahoo Finance's chart service, which is not an official data product, so the files are not part of the repository.

The code is under the MIT licence.
