# How diversified is a portfolio of Norwegian shares?

I want to put some of my savings into Norwegian companies, partly the large established ones like Equinor and DNB and partly green energy and new technology.
Six companies sounds diversified, but shares that rise and fall together are close to a single bet.

So I took the prices of 35 companies on Oslo Børs back to 2005 and looked at two things: how many independent bets they really are, and how far the past can be trusted on next year's risk.
This is a side project I made for fun, and it describes what has happened, not what anyone should buy.

## 35 companies, six independent bets

The number of independent bets is how many uncorrelated shares with the same volatility would diversify as well.
Two shares that always move together are one bet, and 35 that never do are 35.

| Equal weights | Companies | Independent bets |
|---|---:|---:|
| All of them | 35 | 6.0 |
| The established ones | 20 | 3.4 |
| Five picked at random | 5 | 2.7 |
| The five most alike | 5 | 1.5 |

The five most alike are Equinor, Subsea 7, TGS, Aker and DNO, so five companies around oil are barely more than one bet.

## Three common factors

![The share of the variance that each common factor holds](docs/example_report/factors.png)

The weekly returns can be split into common factors, which are the eigenvectors of the correlation matrix, ordered by how much of the variance they hold.
To tell real factors from noise I compare them with the same companies after each one has had its weeks shuffled, and with the upper limit that random-matrix theory gives for pure noise, the Marchenko-Pastur law.
The method comes from quantum physics, where it was first used to separate real structure from noise in the energy levels of heavy nuclei.

Three factors are above both:

- The first holds 23 % of the variance and has every company on the same side, so it is the market.
- The second is oil against the rest, with Equinor, DNO, TGS and Subsea 7 on one side and Orkla, Tomra, Mowi and Scatec on the other.
- The third is green technology against salmon, with Hexagon, Nel, Scatec and Nordic Semiconductor on one side and Mowi and Lerøy on the other.

## Diversification falls in a crisis

![The number of independent bets through the years](docs/example_report/time.png)

The 25 companies that were listed in 2005 are usually worth a little over four independent bets.
In the financial crisis that fell to 2.2 and in the pandemic to 3.0, since correlations rise when everything falls.
The oil price fall did the opposite, because it hit the oil companies and not the others.

## What the past can forecast

![Forecast volatility against realised volatility](docs/example_report/forecast.png)

For every year from 2008 to 2026 I gave 100 random portfolios of five companies a volatility forecast made from the two years before, and compared it with what the year turned out to be.

| Question | Out of sample |
|---|---|
| Which of two portfolios is more volatile next year | right in 75 % of the pairs, where guessing gives 50 % |
| The volatility next year | off by 39 % on average |
| The years with the largest miss | 2020 at 2.6 times the forecast and 2008 at 2.3 times |
| Minimum-variance weights | expected a volatility of 13 % and gave 15 %, where equal weights gave 22 % |

So history ranks portfolios well and sets the level badly, and it is furthest off going into a crisis.
The minimum-variance model still delivers most of what it expects, also after paying for its trading.

## A value at risk that holds

![How rare large daily losses are](docs/example_report/tails.png)

The value at risk is the loss that should be exceeded on one day in a hundred, and the textbook version assumes that daily returns follow a bell curve.
Two things break that assumption.
The large losses follow a power law with an exponent of 3.7, which is a far fatter tail than a bell curve has.
And volatility clusters: the size of a daily move has a correlation of 0.24 with the next day's and still 0.16 a month later, while the direction has none.

| Measure | Days it promised | Days it was exceeded |
|---|---:|---:|
| Bell curve | 51 | 113 |
| Past losses | 51 | 77 |
| Bell curve with recent volatility | 51 | 107 |
| Past losses, scaled by recent volatility | 49 | 58 |

Only the last one uses both the fat tail and the clustering, and it is the only one that passes the test on the 25 companies and on the index.
On single shares and on a small portfolio it is the closest of the four but can still be too low.

## Two limits I could do something about

A company that leaves the exchange is removed from the price source, so the ones that went bankrupt are not in the data.
The closest I got was five that were listed in 2005 and have lost more than nine tenths of their value since, which are Solstad Offshore, Prosafe, Havila Shipping, Kongsberg Automotive and Reach Subsea.
Since 2005 one krone in equal weights of the 20 established companies grew to 25, with the five included it grew to 14, and the index grew to 9.
Most of what the established companies seem to have earned is that I picked them knowing they did well, which is why this project is about risk and not about returns.

The other limit is that Oslo Børs is one small market.
Next to a fund that follows the MSCI World index, counted in kroner, it looks like this over the last ten years:

| | Volatility a year | Deepest fall |
|---|---:|---:|
| Oslo Børs | 16 % | 34 % |
| The world fund | 14 % | 24 % |
| Half in each | 12 % | 27 % |

The two had a correlation of 0.41 week by week, so half in each was less volatile than either.

## A review of a portfolio

The last part writes the same analysis out for a set of holdings.
These are the six companies I had in mind at the top:

```
python -m downside review EQNR=30000 DNB=30000 NEL=10000 SCATC=10000 TOM=10000 NOD=10000
```

```
The 6 holdings have behaved like 2.9 independent bets.
72% of the variance was shared with Oslo Børs.
The most correlated pair was Equinor and DNB, at 0.42.

The last two years give a forecast volatility of 17% a year, which is about 17,200 kr.
Out of sample, nine in ten such forecasts ended between 0.5 and 2.4 times the forecast, which makes the range 8% to 41%.
```

The whole review is in [docs/example_report/review.md](docs/example_report/review.md), with the value at risk, the fall in the pandemic and the benchmarks.

## What I take from it

- I count a portfolio in independent bets and not in companies, and six companies were fewer than three.
- A new holding diversifies when it sits on another factor than the ones I already have, which matters more than how many holdings there are.
- I use history to rank alternatives and not to set the level of risk, since a crisis year came out at more than twice the forecast.
- A risk measure has to allow for fat tails and for volatility that clusters, or it promises too little.
- The largest gain in diversification was outside Norway.

## Run it

You need Python 3.10 or newer.

```
python -m venv .venv
.venv\Scripts\activate            # Windows; on macOS and Linux: source .venv/bin/activate
pip install -e ".[dev]"
python -m downside run
python -m downside review EQNR DNB MOWI
```

The report ends up in `reports/report.md`, and there is an example in [docs/example_report/report.md](docs/example_report/report.md).
A review takes kroner for each company, or just the names for equal weights, and the companies it knows are listed in `src/downside/fetch.py`.
You run the tests with `pytest`, and they use made-up prices so they need no network.
The notebook [notebooks/walkthrough.ipynb](notebooks/walkthrough.ipynb) goes through it step by step.

## Limits

- Companies that went bankrupt or left the exchange are still missing, and the five that nearly went under only stand in for them.
- The number of independent bets is about volatility and correlation, and says nothing about whether a company is a good one.
- The value at risk is tested on one market over 22 years with three crises in it.
- Only the minimum-variance model pays for its trading, and there are no other fees or tax.
- Four prices in the source were plainly wrong and are left out.

## Data and licence

The prices come from Yahoo Finance's chart service, which is not an official data product, so the files are not part of the repository.

The code is under the MIT licence.
