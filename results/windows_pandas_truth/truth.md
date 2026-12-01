# Ground truth by exhaustive measurement

source: `results/windows_pandas` (11 complete windows). Clear: 6, weak: 2, no change: 3. Among clear windows the reported culprit is the measured one in 6 of 6.

| case | verdict | measured k | reported k | agree | effect | t | local t | stability | other change |
|---|---|---|---|---|---|---|---|---|---|
| pandas-asv-108__n20_k18 | weak | 1 | 18 | NO | 0.9467 | -3.7 | -3.7 | 0.932 |  |
| pandas-asv-139__n20_k15 | none | 14 | 15 | NO | 1.0224 | 1.5 | 3.0 | 0.399 |  |
| pandas-asv-141__n20_k03 | clear | 3 | 3 | yes | 1.3249 | 42.7 | 16.2 | 1.0 |  |
| pandas-asv-23__n20_k02 | none | 11 | 2 | NO | 1.0161 | 1.7 | 0.8 | 0.178 |  |
| pandas-asv-46__n20_k16 | clear | 16 | 16 | yes | 1.2457 | 17.1 | 9.2 | 1.0 |  |
| pandas-asv-55__n20_k05 | clear | 5 | 5 | yes | 1.4285 | 92.2 | 81.6 | 1.0 |  |
| pandas-asv-65__n20_k20 | none | 1 | 20 | NO | 1.0204 | 3.6 | 1.6 | 0.397 |  |
| pandas-asv-70__n20_k11 | clear | 11 | 11 | yes | 1.137 | 25.3 | 27.4 | 1.0 |  |
| pandas-asv-73__n20_k04 | weak | 6 | 4 | NO | 1.2404 | 13.6 | 3.7 | 0.961 |  |
| pandas-asv-84__n20_k02 | clear | 2 | 2 | yes | 1.1909 | 20.1 | 8.5 | 1.0 |  |
| pandas-asv-86__n20_k01 | clear | 1 | 1 | yes | 1.1381 | 38.6 | 14.2 | 1.0 |  |

## Where the measured and the reported culprit differ (check the diffs by hand)

- **pandas-asv-108__n20_k18** — measured `daef3ffa36` CI: CI/CD hardening (#64396) ( 13 files changed, 103 insertions(+), 68 deletions(-)) · reported `3cf101c451` PERF: Improve take_2d Cython helpers (#64436) ( 2 files changed, 32 insertions(+), 6 deletions(-))
- **pandas-asv-73__n20_k04** — measured `4e92c631cd` BUG: zero result in `Series.kurt` for low variance arrays (#62405) ( 3 files changed, 76 insertions(+), 17 deletions(-)) · reported `07125ea885` DOC: add select_dtypes case to 3.0 string migration guide (#62403) ( 1 file changed, 12 insertions(+))
