# How do I lower the risk?

I would like to put some of my savings into Norwegian companies.
Part of me wants the solid names everyone knows, like Equinor and DNB, and part of me wants the companies that are building what comes next, like hydrogen, solar power, recycling and chips.
I am not trying to pick the winners, I want to own a bit of both and keep the risk as low as I can.

So I took ten years of daily prices from Oslo Børs and looked at what would actually have lowered it.
This is a side project I made for fun, and it is a look at what has happened, not advice about what to buy.

## Three ways to invest

I compare what would have happened to 100,000 kr put in at the end of 2016:

- **Established companies**, which is Equinor, DNB, Telenor, Norsk Hydro, Mowi, Yara and Orkla in equal parts.
- **Green and new technology**, which is Nel, Scatec, Tomra, Hexagon Composites and Nordic Semiconductor in equal parts.
- **Oslo Børs**, which is the whole market and what you get from an index fund.

![What 100,000 kr became](docs/example_report/value.png)

| | Established companies | Green and new technology | Oslo Børs |
|---|---:|---:|---:|
| Value after ten years | 340,543 kr | 388,961 kr | 319,338 kr |
| Deepest fall | 28 % | 60 % | 33 % |
| Longest wait for a new top | 1.0 years | 5.9 years | 1.3 years |

The green basket ended highest, but on the way it lost 60 % from its top, and it has now been below that top for almost six years.

## The pandemic

| | Established companies | Green and new technology | Oslo Børs |
|---|---:|---:|---:|
| Before the pandemic | +36 % | +266 % | +36 % |
| The crash, five weeks | −24 % | −34 % | −32 % |
| The rebound, to the end of 2021 | +81 % | +179 % | +89 % |
| From 2022 | +82 % | −42 % | +82 % |

The one real crisis in these ten years was five weeks in February and March 2020, and for the established companies and the market that is where the deepest fall comes from.
What came after mattered just as much for the green basket, which nearly tripled in the rebound and then lost 42 % from 2022 while the other two kept rising.
So these ten years test everything against one fast crash with a fast recovery, and I keep that in mind when I read the rest.

## What lowered the risk

### Owning several companies

![The deepest fall by number of companies](docs/example_report/companies.png)

One company on its own fell 61 % at the deepest on average, four together fell 39 % and eight fell 31 %.
After about eight there was little more to gain.

### Keeping the growth companies to a part of it

![The deepest fall and the longest wait by share in growth companies](docs/example_report/mix.png)

With up to 40 % in the green and technology companies and the rest in the established ones, the deepest fall stayed at about 30 %, which is hardly more than without them.
Past 60 % it rose quickly.
The wait for a new top got longer much sooner, from one year with none of them to five years with 60 %.

### Time, but not for everything

![How often a holding period ended with a loss](docs/example_report/holding.png)

I counted every trading day as a day I could have bought on.
For the established companies and the market, three years was nearly always enough, and no starting day in these ten years ended with a loss after five.
For the green basket about a third of the starting days were still at a loss after five years.

### Saving every month changed the answer

I would not put everything in on one day, I would save a bit every month.
With 1,000 kr a month, 121,000 kr paid in became 248,000 kr in the established companies and in the market, and 169,000 kr in the green basket.
So the green basket came first if everything was bought in 2016 and clearly last the way I would actually save, because most of the monthly money went in after it had already gone up.

## A worst case from a formula

Banks and funds put a number on a bad day with a formula, which says that the loss will be larger than this on only one day in a hundred.
I tested three versions of it over 2,243 days, and the bad days came about twice as often as promised, for all three investments.

## What I take from it

- Own at least a handful of companies, or the whole market.
- The growth companies can be part of it, but the smaller part.
- Money I might need within a few years does not belong in shares.
- A worst case that comes out of a formula should be read as too optimistic.

The full report is in [docs/example_report/report.md](docs/example_report/report.md), and the notebook [notebooks/walkthrough.ipynb](notebooks/walkthrough.ipynb) goes through it step by step.

## Run it

You need Python 3.10 or newer.

```
python -m venv .venv
.venv\Scripts\activate            # Windows; on macOS and Linux: source .venv/bin/activate
pip install -e ".[dev]"
python -m downside run
```

The report ends up in `reports/report.md`.
You can use `--amount` to start from another sum, and `--from` and `--to` to pick the period.
You run the tests with `pytest`, and they use made-up prices so they need no network.

## How it works

| Step | What happens |
|---|---|
| Fetch | Downloads ten years of daily prices for the index and the twelve companies. |
| Prices | Keeps the days when everything traded, and builds the two baskets. |
| History | Finds the deepest fall and the longest wait for a new top. |
| Choices | Works out what the number of companies, the mix, the holding time and monthly saving did to the risk. |
| Risk formula | Calculates the bad-day limit in three ways and counts the days that went past it. |
| Report | Writes the tables and five figures. |

The code is in `src/downside/` and the tests are in `tests/`.

## Limits

- I picked the companies today, knowing how the ten years went, so companies that went bankrupt are not in the baskets, and the real picture was probably worse.
- Ten years is one period with one crisis in it, and the recovery from the pandemic was unusually fast, so "five years was always enough" is true for these ten years only.
- A basket is put back to equal parts every day, with no trading costs, fees or tax.

## Data and licence

The prices come from Yahoo Finance's chart service, which is not an official data product, so the files are not part of the repository.

The code is under the MIT licence.
