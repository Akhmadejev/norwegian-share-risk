# How do I lower the risk?

I would like to put some of my savings into Norwegian companies.
Part of me wants the solid names everyone knows, like Equinor and DNB, and part of me wants the companies that are building what comes next, like hydrogen, solar power, recycling and chips.
I am not trying to pick the winners, I want to own a bit of both and keep the risk as low as I can.

So I took daily prices from Oslo Børs back to 2005 and looked at what would actually have lowered it.
This is a side project I made for fun, and it is a look at what has happened, not advice about what to buy.

## Three ways to invest

I compare what would have happened to 100,000 kr put in at the end of 2016:

- **Established companies**, which is twenty large companies that have been on Oslo Børs since before 2005, like Equinor, DNB, Telenor and Orkla, in equal parts.
- **Green and new technology**, which is ten companies like Nel, Scatec, Tomra and Nordic Semiconductor in equal parts, with the ones that went badly included.
- **Oslo Børs**, which is the 25 most traded shares and close to what you get from an index fund.

![What 100,000 kr became](docs/example_report/value.png)

| | Established companies | Green and new technology | Oslo Børs |
|---|---:|---:|---:|
| Value after ten years | 385,928 kr | 301,630 kr | 339,445 kr |
| Deepest fall | 43 % | 65 % | 34 % |
| Longest wait for a new top | 1.3 years | 5.9 years | 2.3 years |

The green basket was far ahead in 2021 and still ended last, and it has now been below its top for almost six years.

In the five weeks of the pandemic crash all three fell between 30 and 41 %.
The difference came after, when the green basket more than tripled in the rebound and then lost 45 % from 2022 while the other two kept rising.

## What lowered the risk

### Owning several companies

![The deepest fall by number of companies](docs/example_report/companies.png)

One company on its own fell 64 % at the deepest on average, five together fell 51 % and ten fell 44 %.
After about ten there was little more to gain.

### Keeping the growth companies to a part of it

![The deepest fall and the longest wait by share in growth companies](docs/example_report/mix.png)

The deepest fall stayed at about 42 % all the way up to 60 % in growth companies, since that fall is the pandemic and it hit everything.
What changed was the wait for a new top, which was about one year with a fifth in growth companies and more than four years with half.

### Picking the calm companies

There is a textbook model for this, which finds the weights that would have given the smallest swings over the last year.
I let it choose again every month among all thirty companies, only ever from the days before.

| | Swings in a year | Deepest fall |
|---|---:|---:|
| The model | 13 % | 27 % |
| Equal parts | 19 % | 42 % |

It mostly held Orkla, Telenor and AF Gruppen, so what the model really does is find the dull companies.
It also held up through 2008, where it fell 51 % against 63 % for equal parts of the twenty established companies.
The price is that it trades a lot, about twice the value of the whole basket every year, so I charge it 0.2 % of everything it buys or sells.
That takes away about half of what it earned over equal parts, and leaves the falls where they were.

### Saving every month made the gap bigger

I would not put everything in on one day, I would save a bit every month.
With 1,000 kr a month, 121,000 kr paid in became 300,000 kr in the established companies, 259,000 kr in the market and 159,000 kr in the green basket, because most of the monthly money went into the green basket after it had already gone up.

## Twenty-two years instead of ten

![The market since 2005](docs/example_report/long.png)

| | Fall from the top | Back at the old top after |
|---|---:|---:|
| The financial crisis, 2008 | 65 % | 5.2 years |
| The oil price fall, 2015 | 24 % | 1.6 years |
| The pandemic, 2020 | 32 % | 1.0 years |

The last ten years make shares look safer than they are, since the one crisis in them was over within a year.

![How often a holding period ended with a loss](docs/example_report/holding.png)

I counted every trading day since 2005 as a day I could have bought the market on.
One in seven of those days ended with a loss after three years and a few still did after five, and no day ended with a loss after ten.

## A worst case from a formula

Banks and funds put a number on a bad day with a formula, which says that the loss will be larger than this on only one day in a hundred.
I tested three versions of it over ten years, and the bad days came between one and a half and two and a half times as often as promised, for all three investments.

## What I will do with it

I went in thinking the question was which companies to buy, and the numbers say that mattered less than how I own them.
So the plan I am left with is a boring one:

- Many companies and not a handful, at least ten, or simply the whole market.
- Mostly the calm ones, with the companies I find exciting as the smaller part.
- A bit every month, and not more just because something has gone up a lot.
- Only money I can leave alone for ten years.
- And any worst case that comes out of a formula I will read as too optimistic.

The full report is in [docs/example_report/report.md](docs/example_report/report.md), and the notebook [notebooks/walkthrough.ipynb](notebooks/walkthrough.ipynb) goes through it step by step.

## Run it

You need Python 3.10 or newer.

```
python -m venv .venv
.venv\Scripts\activate            # Windows; on macOS and Linux: source .venv/bin/activate
pip install -e ".[dev]"
python -m downside run
```

The report ends up in `reports/report.md`, and `--amount` starts from another sum.
You run the tests with `pytest`, and they use made-up prices so they need no network.

The code is in `src/downside/`, with one file for each step: the download, the prices, the history, the choices, the weights, the risk formula and the report.

## Limits

- I picked the companies today, knowing how it went. The established basket beat the market by a wide margin, and part of that is hindsight, so I trust its falls more than its gains.
- Only the model pays for its trading. The baskets are put back to equal parts every day for free, and there are no fees or tax.
- This is one small market over 22 years with three crises in it.
- Four prices in the source were plainly wrong and are left out.

## Data and licence

The prices come from Yahoo Finance's chart service, which is not an official data product, so the files are not part of the repository.

The code is under the MIT licence.
