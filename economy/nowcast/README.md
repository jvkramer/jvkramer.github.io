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

It helps only in 2020, which is four quarters. Worth testing again with more Danish
monthly indicators from StatBank.

- `model.py`: the model. `nowcast()` uses only figures already published on the given day.
- `backtest.py`: the test, for six versions of the model. Takes about five minutes.
- `raw.py`, `raw2.py`: the data, from Eurostat on 31 December 2026.
- `results.csv`: forecasts of the version closest to the memo. Stage A is one month
  into the quarter, B the end of the quarter, C just before the first official figure.

Needs: `pip install statsmodels pandas scipy`. Run: `python3 -W ignore backtest.py`.

Limits: it uses today's revised figures, not the ones available at the time, and
7 monthly indicators where the memo has about 30. Publication delays follow the memo
where it gives them.
