# GDP nowcast test

A two-factor dynamic factor model for Danish quarterly GDP growth, following
Grenestam and Schmith (Danmarks Nationalbank, Economic Memo 3/2021), tested on
59 past quarters (Q1 2012 to Q3 2026).

**Result: not good enough for the page.** Typical miss (root mean squared error) at
quarter end, in percentage points, against simply assuming average growth:

| | Model | Average growth |
|---|---|---|
| 2012 to 2019 | 0.57 | 0.49 |
| 2020 | 2.41 | 4.25 |
| 2021 to 2026 | 2.06 | 1.88 |

It helps only in 2020, which is four quarters.

**More Danish indicators do not fix it.** On 31 December 2026 six StatBank series were added:
unemployment, employees, business sentiment, consumer confidence, new cars and
bankruptcies. Typical miss at quarter end, with parameters estimated on that day:

| | Average growth | Model | With six more series |
|---|---|---|---|
| 2012 to 2019 | 0.49 | 0.59 | 0.63 |
| 2023 to 2026 | 1.19 | 1.10 | 1.42 |

**Lorries across the Storebælt** are a known indicator: Dansk Erhverv used them to
estimate GDP growth in 2017 and 2018. Not tested here, because the monthly counts are published by
Sund & Bælt and could not be reached. The yearly figures suggest that they follow the
economy outside pharma, which hardly needs lorries, and even that only loosely:

| | Lorries | GDP | GDP without pharma |
|---|---|---|---|
| 2023 | fell | +1.1% | −1.0% |
| 2024 | +1.8% | +3.9% | +1.6% |
| 2025 | +0.2% | +3.5% | +2.5% |

So they are more promising for growth without pharma than for GDP. Worth a test if the
monthly counts back to about 2005 can be had.

- `model.py`: the model. `nowcast()` uses only figures already published on the given day.
- `backtest.py`: the test, for six versions of the model. Takes about five minutes.
- `raw.py`, `raw2.py`: the data, from Eurostat on 31 December 2026.
- `results.csv`: forecasts of the version closest to the memo. Stage A is one month
  into the quarter, B the end of the quarter, C just before the first official figure.

Needs: `pip install statsmodels pandas scipy`. Run: `python3 -W ignore backtest.py`.

Limits: it uses today's revised figures, not the ones available at the time, and
7 monthly indicators where the memo has about 30. Publication delays follow the memo
where it gives them.
