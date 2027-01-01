# How many different things do I own?

I would like to put some of my savings into Norwegian companies.
Part of me wants the solid names everyone knows, like Equinor and DNB, and part of me wants the companies that are building what comes next, like hydrogen, solar power, recycling and chips.
If I buy six of them it feels like I have spread the risk, but shares that go up and down together are not really different things.

So I took the prices of thirty companies on Oslo Børs back to 2005 and asked how many different things they are, and what the past can tell me about the year ahead.
This is a side project I made for fun, and it is a look at what has happened, not advice about what to buy.

## Thirty companies, under five things

Shares that never move together even each other out, and the number I use says how many such shares a set of companies is worth.
Two that always move together are worth one, and thirty that never do are worth thirty.

| In equal parts | Companies | Moves like |
|---|---:|---:|
| All thirty | 30 | 4.7 |
| The twenty established ones | 20 | 3.4 |
| Five picked at random | 5 | 2.6 |
| The five most alike | 5 | 1.5 |

The five most alike are Equinor, Subsea 7, TGS, Aker and DNO, so five companies around oil are barely more than one.
Ten at random are worth about 3.5 and twenty about 4.3, so each new company adds less than the one before.

## What they share

![The movements the companies share](docs/example_report/movements.png)

Every week can be split into movements that the companies share, from the strongest to the weakest.
It is the same way of looking that I use on brain activity in my research, where the question is also which patterns are real and which are noise.
The diamonds are the same companies with their weeks shuffled, so that nothing is shared any more, and the dashed line is the most that pure noise gives according to random-matrix theory, which physicists first used on the energy levels of heavy nuclei.

Three movements stand out from the noise:

- The first holds 26 % of everything that happens, and in it every company moves the same way, so that one is simply the market.
- The second is oil against the rest, with Equinor, DNO, TGS and Subsea 7 on one side and Orkla, Tomra, Mowi and Lerøy on the other.
- The third is green technology against salmon, with Nel, Hexagon, Scatec and Nordic Semiconductor on one side and Mowi and Lerøy on the other.

## It shrinks when I need it

![The number of independent shares through the years](docs/example_report/time.png)

The twenty established companies are usually worth a little over three, and after the financial crisis and the pandemic they were down at two to two and a half.
In a crisis everything falls together, so the spread is at its smallest just when I would want it.
The oil price fall did the opposite, since it hit the oil companies and not the others.

## What the past can tell me

![Forecast swings against what happened](docs/example_report/forecast.png)

Once a year since 2007 I gave a hundred random portfolios of five companies a forecast of how much they would swing in the year ahead, made from the two years before, and then let the year play out.

| Question | What the test said |
|---|---|
| Which of two portfolios swings more next year | right in 76 % of the pairs, where guessing gives 50 % |
| How much a portfolio swings next year | off by 32 % on average |
| The years it missed most | 2008 and 2020, which both came out at 2.2 times the forecast |
| The worst day in a hundred, from three textbook formulas | came 1.5 to 2.3 times as often as promised |
| Weights chosen by a model to give the smallest swings | promised 13 % a year and gave 15 %, where equal parts gave 21 % |

So the past is good at telling me which of two choices is the riskier one, and bad at telling me how risky next year will be, and it is most wrong right before a crisis.

## A review of what I own

The last part takes what I own, or what I am thinking of buying, and writes the same things out for that.
These are the six companies I had in mind at the top:

```
python -m downside review EQNR=30000 DNB=30000 NEL=10000 SCATC=10000 TOM=10000 NOD=10000
```

```
The 6 companies have moved like 2.9 shares that never move together.
72% of the ups and downs followed Oslo Børs as a whole.
The two that moved most alike were Equinor and DNB.

From the last two years the forecast is swings of 17% a year, which is about 17,200 kr up or down.
In the test of such forecasts nine in ten landed between 0.5 and 2.3 times the forecast, so I read it as somewhere between 9% and 39%.
```

The whole review is in [docs/example_report/review.md](docs/example_report/review.md), with what the six did in the pandemic and how they compare with Oslo Børs.

## What I take from it

- I count what I own in independent shares and not in companies, and six companies were less than three.
- A new company spreads the risk when it belongs to another movement than the ones I already own, which matters more than how many I have.
- I use the past to compare two choices, and I do not trust it for how bad a year can get, where I would rather be ready for about twice the forecast.
- All thirty together are still under five, which makes me curious about what shares outside Norway would add, and that is the next thing I want to look at.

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
A review takes kroner for each company, or just the names for equal parts, and the thirty companies it knows are listed in `src/downside/fetch.py`.
You run the tests with `pytest`, and they use made-up prices so they need no network.
The notebook [notebooks/walkthrough.ipynb](notebooks/walkthrough.ipynb) goes through it step by step.

## Limits

- I picked the companies today, so the ones that went bankrupt or left the exchange are missing, and the falls would have been deeper with them.
- The number of independent shares is about swings only, and says nothing about whether a company is a good one.
- This is one small market over 22 years with three crises in it.
- Only the model pays for its trading, and there are no other fees or tax.
- Four prices in the source were plainly wrong and are left out.

## Data and licence

The prices come from Yahoo Finance's chart service, which is not an official data product, so the files are not part of the repository.

The code is under the MIT licence.
