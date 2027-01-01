# How diversified is a portfolio of Norwegian shares?

Weekly returns of 35 companies on Oslo Børs from December 2016 to December 2026, and of the 25 that were listed in 2005 back to then.
This describes what has happened and is not investment advice.

## Fewer independent bets than companies

The number of independent bets is how many uncorrelated shares with the same volatility would diversify as well.

| Equal weights | Companies | Independent bets |
|---|---:|---:|
| All of them | 35 | 6.0 |
| The established | 20 | 3.4 |
| The established and the 5 that nearly went under | 25 | 5.2 |
| Green and new technology | 10 | 3.7 |
| 5 picked at random | 5 | 2.7 (2.2 to 3.2) |
| The 5 most alike | 5 | 1.5 |

The 5 most alike are Equinor, Subsea 7, TGS, Aker and DNO.
Ten picked at random are worth about 3.9 and twenty about 5.2.

The 5 that nearly went under are Solstad Offshore, Prosafe, Havila Shipping, Kongsberg Automotive and Reach Subsea, which have all lost more than nine tenths of their value.
Since 2005 one krone in equal weights of the established companies grew to 25, and with the 5 included it grew to 14, where the index grew to 9.

## The common factors

![The share of the variance that each common factor holds](factors.png)

3 factors are stronger than anything the shuffled companies gave.
The shuffled companies reach 4.8% at the most, and the Marchenko-Pastur law from random-matrix theory puts the upper limit for pure noise at 4.5%.

| Factor | Share of the variance | One side | The other side |
|---|---:|---|---|
| 1 | 23% | every company, most of all SpareBank 1 Sør-Norge, SpareBank 1 SMN, DNB and Aker |  |
| 2 | 6% | Orkla, Tomra, Mowi and Scatec | Equinor, DNO, TGS and Subsea 7 |
| 3 | 5% | Hexagon Composites, Nel, Scatec and Nordic Semiconductor | Mowi, Lerøy Seafood, SpareBank 1 SMN and Telenor |

## Diversification through the years

![The number of independent bets through the years](time.png)

The 25 companies listed since 2005 were usually worth 4.3 independent bets, and 2.2 at the lowest, in the two years up to January 2009.

## What the past can forecast

![Forecast volatility against realised volatility](forecast.png)

For every year from 2008 to 2026, 100 random portfolios of 5 companies got a forecast of their volatility, made from the two years before.

| Question | Out of sample |
|---|---|
| Which of two portfolios is more volatile next year | right in 75% of the pairs, where guessing gives 50% |
| The volatility next year | off by 39% on average, and nine in ten ended between 0.5 and 2.4 times the forecast |
| The years with the largest miss | 2020, 2.6 times the forecast and 2008, 2.3 times the forecast |
| Minimum-variance weights | expected a volatility of 13% and gave 15%, where equal weights gave 22% |

The weights are chosen again every month from the year before, and the model pays 0.2% of everything it buys or sells.

## Why the textbook value at risk fails

The value at risk is the loss that should be exceeded on one day in a hundred.
It is tested day by day since 2005 on the 25 companies in equal weights.

![How rare large daily losses are](tails.png)

The large losses follow a power law with an exponent of 3.7, so a loss twice as large is about 13 times as rare, where the bell curve makes it far rarer than that.
The size of a move is also remembered, with a correlation of 0.24 from one day to the next and 0.16 a month later, while the direction is not (0.02).

| Measure | Days tested | Promised | Exceeded | |
|---|---:|---:|---:|---|
| Bell curve | 5,145 | 51 | 113 | fails |
| Past losses | 5,145 | 51 | 77 | fails |
| Bell curve with recent volatility | 5,145 | 51 | 107 | fails |
| Power-law tail with recent volatility | 4,894 | 49 | 53 | holds |

Only the last one uses both the fat tail and the memory, and a measure fails when a count that far from the promise would happen by chance less than one time in twenty.
The last measure also holds on Oslo Børs, with 53 days where it promised 50, on the world fund in kroner, with 35 where it promised 39, and on 33 of the 35 companies one by one.

## Outside Norway

Oslo Børs next to a fund that follows the MSCI World index, from December 2016.

| | Volatility a year | Deepest fall |
|---|---:|---:|
| Oslo Børs | 16% | 34% |
| The world fund in kroner | 14% | 24% |
| Half in each | 12% | 27% |

Week by week the two had a correlation of 0.41.

4 prices in the source were plainly wrong and are left out.
