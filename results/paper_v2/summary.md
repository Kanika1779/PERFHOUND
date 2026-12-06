# Paper v2 numbers (scripts/paper_numbers.py)

cases {'swe': 14, 'p20': 6, 'p100': 5}, machine noise {'swe': 0.0593, 'p20': 0.0216, 'p100': 0.0159}
SWE verdicts {'clear': 14, 'weak': 4, 'none': 5}

## SWE-fficiency (14)

| sigma | method | correct % | wrong+conf % [CI] | runs [CI] | reuse % |
|---|---|---|---|---|---|
| 0.0 | git bisect | 97.7 | 2.3 [0.0, 5.9] | 14.2 [14.0, 14.4] | 0 |
| 0.0 | careful git bisect | 100.0 | 0.0 [0.0, 0.0] | 30.7 [30.0, 31.8] | 0 |
| 0.0 | adaptive git bisect | 100.0 | 0.0 [0.0, 0.0] | 23.1 [22.3, 24.1] | 0 |
| 0.0 | Perfhound, no prior | 100.0 | 0.0 [0.0, 0.0] | 36.6 [35.0, 39.2] | 7 |
| 0.0 | Perfhound | 100.0 | 0.0 [0.0, 0.0] | 16.4 [16.0, 17.0] | 0 |
| 0.05 | git bisect | 96.7 | 3.3 [0.6, 6.9] | 14.2 [14.0, 14.4] | 0 |
| 0.05 | careful git bisect | 100.0 | 0.0 [0.0, 0.0] | 30.7 [30.0, 31.8] | 0 |
| 0.05 | adaptive git bisect | 99.9 | 0.1 [0.0, 0.4] | 23.7 [22.6, 24.9] | 1 |
| 0.05 | Perfhound, no prior | 100.0 | 0.0 [0.0, 0.0] | 36.5 [35.2, 38.5] | 7 |
| 0.05 | Perfhound | 100.0 | 0.0 [0.0, 0.0] | 16.7 [16.1, 17.5] | 0 |
| 0.1 | git bisect | 93.4 | 6.4 [1.1, 13.9] | 14.5 [14.0, 15.2] | 0 |
| 0.1 | careful git bisect | 97.9 | 2.0 [0.0, 5.9] | 31.0 [30.0, 32.1] | 0 |
| 0.1 | adaptive git bisect | 99.1 | 0.7 [0.0, 2.1] | 25.1 [22.9, 28.1] | 3 |
| 0.1 | Perfhound, no prior | 99.9 | 0.0 [0.0, 0.0] | 39.1 [35.3, 45.2] | 11 |
| 0.1 | Perfhound | 99.7 | 0.1 [0.0, 0.4] | 18.6 [16.2, 22.8] | 6 |
| 0.15 | git bisect | 87.9 | 11.0 [2.1, 22.6] | 15.1 [14.1, 17.0] | 0 |
| 0.15 | careful git bisect | 95.3 | 3.6 [0.3, 9.0] | 31.5 [30.2, 33.2] | 0 |
| 0.15 | adaptive git bisect | 96.1 | 2.7 [0.1, 7.0] | 26.6 [23.4, 30.9] | 4 |
| 0.15 | Perfhound, no prior | 98.9 | 0.0 [0.0, 0.0] | 45.7 [35.7, 63.0] | 21 |
| 0.15 | Perfhound | 98.9 | 0.0 [0.0, 0.0] | 23.8 [16.4, 37.0] | 22 |
| 0.2 | git bisect | 83.9 | 13.3 [4.0, 23.4] | 15.9 [14.2, 18.7] | 0 |
| 0.2 | careful git bisect | 91.4 | 5.7 [1.1, 10.9] | 32.0 [30.5, 34.1] | 0 |
| 0.2 | adaptive git bisect | 94.6 | 2.6 [0.3, 6.0] | 28.0 [24.1, 32.7] | 5 |
| 0.2 | Perfhound, no prior | 97.0 | 0.0 [0.0, 0.0] | 52.5 [36.6, 78.5] | 30 |
| 0.2 | Perfhound | 97.0 | 0.1 [0.0, 0.4] | 28.0 [17.0, 46.6] | 28 |

## pandas, 20 commits (6)

| sigma | method | correct % | wrong+conf % [CI] | runs [CI] | reuse % |
|---|---|---|---|---|---|
| 0.0 | git bisect | 99.3 | 0.7 [0.0, 1.3] | 14.5 [14.2, 14.8] | 0 |
| 0.0 | careful git bisect | 99.7 | 0.3 [0.0, 1.0] | 31.8 [30.2, 33.5] | 0 |
| 0.0 | adaptive git bisect | 99.7 | 0.3 [0.0, 1.0] | 24.1 [22.7, 25.5] | 0 |
| 0.0 | Perfhound, no prior | 100.0 | 0.0 [0.0, 0.0] | 35.7 [33.6, 38.3] | 4 |
| 0.0 | Perfhound | 100.0 | 0.0 [0.0, 0.0] | 23.4 [17.5, 31.7] | 0 |
| 0.05 | git bisect | 74.0 | 26.0 [10.3, 41.7] | 15.4 [14.6, 16.2] | 0 |
| 0.05 | careful git bisect | 94.3 | 5.7 [1.3, 10.7] | 32.8 [30.8, 34.7] | 0 |
| 0.05 | adaptive git bisect | 98.7 | 1.3 [0.3, 2.7] | 31.2 [26.5, 35.6] | 6 |
| 0.05 | Perfhound, no prior | 100.0 | 0.0 [0.0, 0.0] | 46.1 [39.5, 52.4] | 19 |
| 0.05 | Perfhound | 100.0 | 0.0 [0.0, 0.0] | 30.7 [24.0, 37.9] | 9 |
| 0.1 | git bisect | 42.0 | 52.7 [38.7, 65.3] | 20.9 [17.2, 24.4] | 0 |
| 0.1 | careful git bisect | 69.0 | 25.7 [12.7, 36.7] | 37.0 [33.0, 40.8] | 0 |
| 0.1 | adaptive git bisect | 83.0 | 11.7 [4.0, 19.7] | 42.6 [34.7, 49.7] | 13 |
| 0.1 | Perfhound, no prior | 94.7 | 0.0 [0.0, 0.0] | 102.5 [67.2, 134.7] | 53 |
| 0.1 | Perfhound | 94.0 | 0.7 [0.0, 2.0] | 78.7 [48.4, 111.9] | 48 |
| 0.15 | git bisect | 25.7 | 45.0 [35.7, 52.3] | 27.1 [21.5, 32.1] | 0 |
| 0.15 | careful git bisect | 41.7 | 29.0 [20.0, 39.0] | 39.0 [35.9, 41.7] | 0 |
| 0.15 | adaptive git bisect | 54.0 | 16.7 [8.3, 25.3] | 45.4 [40.8, 48.7] | 13 |
| 0.15 | Perfhound, no prior | 66.0 | 0.3 [0.0, 1.0] | 163.8 [103.7, 233.9] | 68 |
| 0.15 | Perfhound | 68.7 | 0.3 [0.0, 1.0] | 125.2 [80.7, 174.5] | 62 |
| 0.2 | git bisect | 12.3 | 43.7 [30.3, 57.0] | 30.6 [26.4, 34.4] | 0 |
| 0.2 | careful git bisect | 26.0 | 30.0 [21.7, 37.0] | 40.0 [38.8, 41.0] | 0 |
| 0.2 | adaptive git bisect | 36.0 | 20.0 [13.3, 27.0] | 46.6 [45.3, 47.9] | 12 |
| 0.2 | Perfhound, no prior | 49.7 | 0.0 [0.0, 0.0] | 192.5 [140.3, 248.8] | 72 |
| 0.2 | Perfhound | 52.7 | 0.0 [0.0, 0.0] | 150.0 [118.4, 199.0] | 64 |

## pandas, 100 commits (5)

| sigma | method | correct % | wrong+conf % [CI] | runs [CI] | reuse % |
|---|---|---|---|---|---|
| 0.0 | git bisect | 99.6 | 0.4 [0.0, 1.2] | 16.8 [16.4, 17.0] | 0 |
| 0.0 | careful git bisect | 100.0 | 0.0 [0.0, 0.0] | 44.0 [42.0, 45.0] | 0 |
| 0.0 | adaptive git bisect | 100.0 | 0.0 [0.0, 0.0] | 32.4 [30.7, 35.1] | 0 |
| 0.0 | Perfhound, no prior | 100.0 | 0.0 [0.0, 0.0] | 43.3 [42.1, 44.1] | 5 |
| 0.0 | Perfhound | 100.0 | 0.0 [0.0, 0.0] | 27.4 [17.0, 40.9] | 0 |
| 0.05 | git bisect | 62.4 | 37.6 [9.2, 66.0] | 17.2 [16.8, 17.7] | 0 |
| 0.05 | careful git bisect | 84.0 | 16.0 [0.8, 40.8] | 44.2 [42.7, 45.4] | 0 |
| 0.05 | adaptive git bisect | 91.6 | 8.4 [0.0, 24.4] | 41.7 [35.1, 48.3] | 9 |
| 0.05 | Perfhound, no prior | 100.0 | 0.0 [0.0, 0.0] | 64.1 [44.4, 89.7] | 24 |
| 0.05 | Perfhound | 99.2 | 0.4 [0.0, 1.2] | 43.7 [27.0, 60.4] | 17 |
| 0.1 | git bisect | 34.4 | 63.6 [39.6, 85.2] | 21.1 [17.9, 24.7] | 0 |
| 0.1 | careful git bisect | 63.6 | 34.4 [10.8, 58.0] | 47.6 [45.6, 49.5] | 0 |
| 0.1 | adaptive git bisect | 76.0 | 22.0 [2.4, 46.0] | 55.9 [45.4, 66.2] | 16 |
| 0.1 | Perfhound, no prior | 91.6 | 0.0 [0.0, 0.0] | 146.7 [59.3, 239.5] | 56 |
| 0.1 | Perfhound | 94.0 | 2.0 [0.4, 4.0] | 117.8 [46.3, 206.5] | 55 |
| 0.15 | git bisect | 17.6 | 62.4 [48.4, 76.4] | 26.8 [21.8, 31.7] | 0 |
| 0.15 | careful git bisect | 40.4 | 39.6 [25.2, 55.6] | 48.4 [47.1, 49.6] | 0 |
| 0.15 | adaptive git bisect | 56.0 | 24.0 [7.6, 42.4] | 60.1 [54.6, 65.6] | 17 |
| 0.15 | Perfhound, no prior | 72.8 | 0.4 [0.0, 1.2] | 194.9 [102.8, 297.4] | 65 |
| 0.15 | Perfhound | 74.0 | 1.2 [0.0, 2.8] | 148.0 [75.0, 240.3] | 61 |
| 0.2 | git bisect | 8.4 | 54.8 [35.6, 70.8] | 30.7 [26.4, 34.9] | 0 |
| 0.2 | careful git bisect | 20.8 | 42.4 [28.0, 54.0] | 47.4 [44.7, 49.5] | 0 |
| 0.2 | adaptive git bisect | 38.4 | 24.8 [19.2, 30.4] | 59.6 [52.8, 64.2] | 17 |
| 0.2 | Perfhound, no prior | 55.2 | 0.0 [0.0, 0.0] | 200.5 [133.7, 281.3] | 66 |
| 0.2 | Perfhound | 58.4 | 0.0 [0.0, 0.0] | 173.6 [118.3, 237.7] | 64 |

## paired

- swe|0.0|runs|Perfhound-git bisect: 2.2 [1.9, 2.7]
- swe|0.0|wrong|git bisect-Perfhound: 2.3 [0.0, 5.9]
- swe|0.0|runs|Perfhound-careful git bisect: -14.3 [-15.3, -13.5]
- swe|0.0|wrong|careful git bisect-Perfhound: 0.0 [0.0, 0.0]
- swe|0.0|runs|Perfhound-adaptive git bisect: -6.7 [-7.3, -6.2]
- swe|0.0|wrong|adaptive git bisect-Perfhound: 0.0 [0.0, 0.0]
- swe|0.0|runs|noprior-Perfhound: 20.2 [19.0, 22.3]
- swe|0.05|runs|Perfhound-git bisect: 2.5 [2.0, 3.3]
- swe|0.05|wrong|git bisect-Perfhound: 3.3 [0.6, 6.9]
- swe|0.05|runs|Perfhound-careful git bisect: -14.0 [-15.1, -12.9]
- swe|0.05|wrong|careful git bisect-Perfhound: 0.0 [0.0, 0.0]
- swe|0.05|runs|Perfhound-adaptive git bisect: -7.0 [-7.6, -6.3]
- swe|0.05|wrong|adaptive git bisect-Perfhound: 0.1 [0.0, 0.4]
- swe|0.05|runs|noprior-Perfhound: 19.8 [19.1, 21.1]
- swe|0.1|runs|Perfhound-git bisect: 4.2 [2.0, 7.7]
- swe|0.1|wrong|git bisect-Perfhound: 6.3 [1.1, 13.4]
- swe|0.1|runs|Perfhound-careful git bisect: -12.4 [-14.9, -8.6]
- swe|0.1|wrong|careful git bisect-Perfhound: 1.9 [0.0, 5.4]
- swe|0.1|runs|Perfhound-adaptive git bisect: -6.4 [-7.8, -4.7]
- swe|0.1|wrong|adaptive git bisect-Perfhound: 0.6 [0.0, 1.7]
- swe|0.1|runs|noprior-Perfhound: 20.4 [19.2, 22.3]
- swe|0.15|runs|Perfhound-git bisect: 8.6 [2.2, 20.0]
- swe|0.15|wrong|git bisect-Perfhound: 11.0 [2.1, 22.6]
- swe|0.15|runs|Perfhound-careful git bisect: -7.7 [-14.6, 4.2]
- swe|0.15|wrong|careful git bisect-Perfhound: 3.6 [0.3, 9.0]
- swe|0.15|runs|Perfhound-adaptive git bisect: -2.8 [-8.1, 6.6]
- swe|0.15|wrong|adaptive git bisect-Perfhound: 2.7 [0.1, 7.0]
- swe|0.15|runs|noprior-Perfhound: 21.9 [19.3, 26.1]
- swe|0.2|runs|Perfhound-git bisect: 12.1 [2.8, 28.0]
- swe|0.2|wrong|git bisect-Perfhound: 13.1 [3.9, 23.3]
- swe|0.2|runs|Perfhound-careful git bisect: -4.1 [-14.0, 12.8]
- swe|0.2|wrong|careful git bisect-Perfhound: 5.6 [1.1, 10.6]
- swe|0.2|runs|Perfhound-adaptive git bisect: -0.1 [-8.0, 14.3]
- swe|0.2|wrong|adaptive git bisect-Perfhound: 2.4 [0.3, 5.9]
- swe|0.2|runs|noprior-Perfhound: 24.5 [19.5, 32.0]
- p20|0.0|runs|Perfhound-git bisect: 8.9 [3.0, 17.4]
- p20|0.0|wrong|git bisect-Perfhound: 0.7 [0.0, 1.3]
- p20|0.0|runs|Perfhound-careful git bisect: -8.5 [-15.0, 0.7]
- p20|0.0|wrong|careful git bisect-Perfhound: 0.3 [0.0, 1.0]
- p20|0.0|runs|Perfhound-adaptive git bisect: -0.7 [-7.2, 8.6]
- p20|0.0|wrong|adaptive git bisect-Perfhound: 0.3 [0.0, 1.0]
- p20|0.0|runs|noprior-Perfhound: 12.3 [3.6, 19.0]
- p20|0.05|runs|Perfhound-git bisect: 15.3 [8.5, 22.6]
- p20|0.05|wrong|git bisect-Perfhound: 26.0 [10.3, 41.7]
- p20|0.05|runs|Perfhound-careful git bisect: -2.0 [-8.9, 5.5]
- p20|0.05|wrong|careful git bisect-Perfhound: 5.7 [1.3, 10.7]
- p20|0.05|runs|Perfhound-adaptive git bisect: -0.4 [-7.7, 8.8]
- p20|0.05|wrong|adaptive git bisect-Perfhound: 1.3 [0.3, 2.7]
- p20|0.05|runs|noprior-Perfhound: 15.4 [4.8, 23.2]
- p20|0.1|runs|Perfhound-git bisect: 57.7 [30.2, 88.3]
- p20|0.1|wrong|git bisect-Perfhound: 52.0 [38.7, 65.3]
- p20|0.1|runs|Perfhound-careful git bisect: 41.7 [13.7, 73.0]
- p20|0.1|wrong|careful git bisect-Perfhound: 25.0 [11.7, 36.7]
- p20|0.1|runs|Perfhound-adaptive git bisect: 36.1 [9.8, 65.7]
- p20|0.1|wrong|adaptive git bisect-Perfhound: 11.0 [2.7, 19.3]
- p20|0.1|runs|noprior-Perfhound: 23.8 [6.2, 40.9]
- p20|0.15|runs|Perfhound-git bisect: 98.1 [58.7, 143.3]
- p20|0.15|wrong|git bisect-Perfhound: 44.7 [35.7, 51.7]
- p20|0.15|runs|Perfhound-careful git bisect: 86.2 [44.2, 134.8]
- p20|0.15|wrong|careful git bisect-Perfhound: 28.7 [19.7, 38.7]
- p20|0.15|runs|Perfhound-adaptive git bisect: 79.8 [38.0, 127.9]
- p20|0.15|wrong|adaptive git bisect-Perfhound: 16.3 [7.7, 25.3]
- p20|0.15|runs|noprior-Perfhound: 38.7 [6.4, 70.3]
- p20|0.2|runs|Perfhound-git bisect: 119.4 [90.1, 167.1]
- p20|0.2|wrong|git bisect-Perfhound: 43.7 [30.3, 57.0]
- p20|0.2|runs|Perfhound-careful git bisect: 110.0 [79.1, 158.7]
- p20|0.2|wrong|careful git bisect-Perfhound: 30.0 [21.7, 37.0]
- p20|0.2|runs|Perfhound-adaptive git bisect: 103.3 [71.3, 152.8]
- p20|0.2|wrong|adaptive git bisect-Perfhound: 20.0 [13.3, 27.0]
- p20|0.2|runs|noprior-Perfhound: 42.5 [10.2, 77.8]
- p100|0.0|runs|Perfhound-git bisect: 10.6 [0.0, 24.1]
- p100|0.0|wrong|git bisect-Perfhound: 0.4 [0.0, 1.2]
- p100|0.0|runs|Perfhound-careful git bisect: -16.6 [-28.0, -3.0]
- p100|0.0|wrong|careful git bisect-Perfhound: 0.0 [0.0, 0.0]
- p100|0.0|runs|Perfhound-adaptive git bisect: -5.0 [-17.2, 9.7]
- p100|0.0|wrong|adaptive git bisect-Perfhound: 0.0 [0.0, 0.0]
- p100|0.0|runs|noprior-Perfhound: 15.9 [1.4, 26.8]
- p100|0.05|runs|Perfhound-git bisect: 26.5 [9.8, 43.3]
- p100|0.05|wrong|git bisect-Perfhound: 37.2 [9.2, 65.6]
- p100|0.05|runs|Perfhound-careful git bisect: -0.5 [-18.0, 17.1]
- p100|0.05|wrong|careful git bisect-Perfhound: 15.6 [0.8, 40.4]
- p100|0.05|runs|Perfhound-adaptive git bisect: 2.0 [-15.4, 19.6]
- p100|0.05|wrong|adaptive git bisect-Perfhound: 8.0 [0.0, 24.0]
- p100|0.05|runs|noprior-Perfhound: 20.4 [-1.4, 42.9]
- p100|0.1|runs|Perfhound-git bisect: 96.7 [26.9, 181.2]
- p100|0.1|wrong|git bisect-Perfhound: 61.6 [39.2, 81.2]
- p100|0.1|runs|Perfhound-careful git bisect: 70.2 [-1.0, 157.0]
- p100|0.1|wrong|careful git bisect-Perfhound: 32.4 [10.4, 54.4]
- p100|0.1|runs|Perfhound-adaptive git bisect: 61.9 [-3.7, 140.9]
- p100|0.1|wrong|adaptive git bisect-Perfhound: 20.0 [2.0, 42.0]
- p100|0.1|runs|noprior-Perfhound: 28.9 [-13.7, 79.2]
- p100|0.15|runs|Perfhound-git bisect: 121.2 [53.1, 207.1]
- p100|0.15|wrong|git bisect-Perfhound: 61.2 [46.0, 76.4]
- p100|0.15|runs|Perfhound-careful git bisect: 99.6 [26.6, 192.6]
- p100|0.15|wrong|careful git bisect-Perfhound: 38.4 [23.2, 55.6]
- p100|0.15|runs|Perfhound-adaptive git bisect: 87.9 [16.3, 177.7]
- p100|0.15|wrong|adaptive git bisect-Perfhound: 22.8 [6.0, 42.0]
- p100|0.15|runs|noprior-Perfhound: 47.0 [13.1, 75.9]
- p100|0.2|runs|Perfhound-git bisect: 143.0 [90.4, 203.7]
- p100|0.2|wrong|git bisect-Perfhound: 54.8 [35.6, 70.8]
- p100|0.2|runs|Perfhound-careful git bisect: 126.2 [68.9, 192.7]
- p100|0.2|wrong|careful git bisect-Perfhound: 42.4 [28.0, 54.0]
- p100|0.2|runs|Perfhound-adaptive git bisect: 114.0 [58.4, 179.2]
- p100|0.2|wrong|adaptive git bisect-Perfhound: 24.8 [19.2, 30.4]
- p100|0.2|runs|noprior-Perfhound: 26.8 [-14.4, 61.3]

## p100 per case (sigma 0)

{'case': 'pandas-asv-141', 'rank': 2, 'perfhound': 20.0, 'git': 17.0}
{'case': 'pandas-asv-46', 'rank': 1, 'perfhound': 16.52, 'git': 17.0}
{'case': 'pandas-asv-55', 'rank': 23, 'perfhound': 52.0, 'git': 17.0}
{'case': 'pandas-asv-70', 'rank': 1, 'perfhound': 16.0, 'git': 17.0}
{'case': 'pandas-asv-86', 'rank': 33, 'perfhound': 32.4, 'git': 16.0}

## ablation

- swe|0.0|full: runs 16.4 (d +0.0 [+0.0, +0.0]), wrong 0.0 (d +0.0 [+0.0, +0.0])
- swe|0.0|-llm: runs 16.7 (d +0.3 [+0.0, +1.0]), wrong 0.0 (d +0.0 [+0.0, +0.0])
- swe|0.0|-prior: runs 36.6 (d +20.2 [+19.0, +22.3]), wrong 0.0 (d +0.0 [+0.0, +0.0])
- swe|0.0|-queue: runs 22.4 (d +6.0 [+5.1, +7.1]), wrong 0.0 (d +0.0 [+0.0, +0.0])
- swe|0.0|-cost_switch: runs 16.4 (d -0.0 [-0.0, +0.0]), wrong 0.0 (d +0.0 [+0.0, +0.0])
- swe|0.0|-reuse: runs 16.4 (d +0.1 [+0.0, +0.2]), wrong 0.0 (d +0.0 [+0.0, +0.0])
- swe|0.0|-sprt: runs 16.4 (d +0.0 [+0.0, +0.0]), wrong 0.0 (d +0.0 [+0.0, +0.0])
- swe|0.0|-auto_error: runs 16.4 (d +0.0 [+0.0, +0.0]), wrong 0.0 (d +0.0 [+0.0, +0.0])
- swe|0.0|-anchor: runs 16.4 (d -0.0 [-0.0, +0.0]), wrong 0.0 (d +0.0 [+0.0, +0.0])
- swe|0.0|-confirm: runs 16.4 (d -0.0 [-0.0, +0.0]), wrong 0.0 (d +0.0 [+0.0, +0.0])
- swe|0.0|-soft: runs 16.4 (d -0.0 [-0.1, +0.0]), wrong 0.0 (d +0.0 [+0.0, +0.0])
- swe|0.0|-stats: runs 16.3 (d -0.0 [-0.1, +0.0]), wrong 0.0 (d +0.0 [+0.0, +0.0])
- p20|0.0|full: runs 23.4 (d +0.0 [+0.0, +0.0]), wrong 0.0 (d +0.0 [+0.0, +0.0])
- p20|0.0|-llm: runs 20.2 (d -3.2 [-10.2, +1.3]), wrong 0.0 (d +0.0 [+0.0, +0.0])
- p20|0.0|-prior: runs 35.7 (d +12.3 [+3.6, +19.0]), wrong 0.0 (d +0.0 [+0.0, +0.0])
- p20|0.0|-queue: runs 28.0 (d +4.6 [+0.5, +7.6]), wrong 0.0 (d +0.0 [+0.0, +0.0])
- p20|0.0|-cost_switch: runs 22.7 (d -0.6 [-2.5, +0.6]), wrong 0.0 (d +0.0 [+0.0, +0.0])
- p20|0.0|-reuse: runs 25.1 (d +1.7 [+0.0, +3.8]), wrong 0.0 (d +0.0 [+0.0, +0.0])
- p20|0.0|-sprt: runs 24.9 (d +1.5 [+0.0, +4.5]), wrong 0.0 (d +0.0 [+0.0, +0.0])
- p20|0.0|-auto_error: runs 23.4 (d +0.0 [+0.0, +0.0]), wrong 0.0 (d +0.0 [+0.0, +0.0])
- p20|0.0|-anchor: runs 22.9 (d -0.5 [-1.5, +0.0]), wrong 0.0 (d +0.0 [+0.0, +0.0])
- p20|0.0|-confirm: runs 22.7 (d -0.7 [-2.0, +0.0]), wrong 0.0 (d +0.0 [+0.0, +0.0])
- p20|0.0|-soft: runs 22.9 (d -0.5 [-1.5, +0.0]), wrong 0.0 (d +0.0 [+0.0, +0.0])
- p20|0.0|-stats: runs 21.5 (d -1.8 [-5.5, +0.0]), wrong 0.0 (d +0.0 [+0.0, +0.0])
- p100|0.0|full: runs 27.4 (d +0.0 [+0.0, +0.0]), wrong 0.0 (d +0.0 [+0.0, +0.0])
- p100|0.0|-llm: runs 31.4 (d +4.0 [-1.8, +13.9]), wrong 0.0 (d +0.0 [+0.0, +0.0])
- p100|0.0|-prior: runs 43.3 (d +15.9 [+1.4, +26.8]), wrong 0.0 (d +0.0 [+0.0, +0.0])
- p100|0.0|-queue: runs 36.5 (d +9.1 [+2.0, +14.6]), wrong 0.0 (d +0.0 [+0.0, +0.0])
- p100|0.0|-cost_switch: runs 31.4 (d +4.0 [+0.0, +10.9]), wrong 0.0 (d +0.0 [+0.0, +0.0])
- p100|0.0|-reuse: runs 34.0 (d +6.6 [+0.0, +16.2]), wrong 0.0 (d +0.0 [+0.0, +0.0])
- p100|0.0|-sprt: runs 31.0 (d +3.6 [+0.0, +10.8]), wrong 0.0 (d +0.0 [+0.0, +0.0])
- p100|0.0|-auto_error: runs 27.4 (d +0.0 [+0.0, +0.0]), wrong 0.0 (d +0.0 [+0.0, +0.0])
- p100|0.0|-anchor: runs 27.9 (d +0.5 [-4.8, +6.3]), wrong 0.0 (d +0.0 [+0.0, +0.0])
- p100|0.0|-confirm: runs 26.6 (d -0.8 [-2.4, +0.0]), wrong 0.0 (d +0.0 [+0.0, +0.0])
- p100|0.0|-soft: runs 26.8 (d -0.6 [-1.8, +0.0]), wrong 0.0 (d +0.0 [+0.0, +0.0])
- p100|0.0|-stats: runs 23.1 (d -4.3 [-12.3, +0.0]), wrong 2.0 (d +2.0 [+0.0, +6.0])
- p20|0.1|full: runs 78.7 (d +0.0 [+0.0, +0.0]), wrong 0.7 (d +0.0 [+0.0, +0.0])
- p20|0.1|-llm: runs 75.7 (d -3.0 [-11.5, +3.6]), wrong 0.3 (d -0.3 [-1.0, +0.0])
- p20|0.1|-prior: runs 102.5 (d +23.8 [+6.2, +40.9]), wrong 0.0 (d -0.7 [-2.0, +0.0])
- p20|0.1|-queue: runs 75.3 (d -3.3 [-13.3, +5.2]), wrong 0.0 (d -0.7 [-2.0, +0.0])
- p20|0.1|-cost_switch: runs 80.4 (d +1.7 [-3.7, +7.3]), wrong 0.7 (d +0.0 [+0.0, +0.0])
- p20|0.1|-reuse: runs 84.4 (d +5.8 [+1.5, +10.6]), wrong 0.7 (d +0.0 [+0.0, +0.0])
- p20|0.1|-sprt: runs 75.8 (d -2.9 [-13.4, +4.6]), wrong 0.7 (d +0.0 [+0.0, +0.0])
- p20|0.1|-auto_error: runs 67.2 (d -11.4 [-22.3, -1.6]), wrong 1.0 (d +0.3 [+0.0, +1.0])
- p20|0.1|-anchor: runs 65.5 (d -13.2 [-24.3, -3.5]), wrong 0.7 (d +0.0 [+0.0, +0.0])
- p20|0.1|-confirm: runs 56.9 (d -21.8 [-38.9, -7.0]), wrong 1.0 (d +0.3 [+0.0, +1.0])
- p20|0.1|-soft: runs 60.5 (d -18.2 [-33.7, -4.0]), wrong 1.0 (d +0.3 [+0.0, +1.0])
- p20|0.1|-stats: runs 41.0 (d -37.7 [-67.1, -12.1]), wrong 15.3 (d +14.7 [+8.3, +23.7])
- p100|0.05|full: runs 43.7 (d +0.0 [+0.0, +0.0]), wrong 0.4 (d +0.0 [+0.0, +0.0])
- p100|0.05|-llm: runs 43.8 (d +0.0 [-3.1, +3.7]), wrong 0.4 (d +0.0 [+0.0, +0.0])
- p100|0.05|-prior: runs 64.1 (d +20.4 [-1.4, +42.9]), wrong 0.0 (d -0.4 [-1.2, +0.0])
- p100|0.05|-queue: runs 54.5 (d +10.8 [-0.0, +23.3]), wrong 0.0 (d -0.4 [-1.2, +0.0])
- p100|0.05|-cost_switch: runs 45.8 (d +2.1 [-1.8, +6.8]), wrong 0.0 (d -0.4 [-1.2, +0.0])
- p100|0.05|-reuse: runs 47.8 (d +4.1 [-1.1, +9.6]), wrong 0.0 (d -0.4 [-1.2, +0.0])
- p100|0.05|-sprt: runs 49.3 (d +5.5 [-0.9, +13.1]), wrong 0.4 (d +0.0 [+0.0, +0.0])
- p100|0.05|-auto_error: runs 41.1 (d -2.6 [-6.4, -0.0]), wrong 0.4 (d +0.0 [+0.0, +0.0])
- p100|0.05|-anchor: runs 40.5 (d -3.2 [-9.7, +4.9]), wrong 0.8 (d +0.4 [+0.0, +1.2])
- p100|0.05|-confirm: runs 39.1 (d -4.7 [-8.4, -1.0]), wrong 0.4 (d +0.0 [+0.0, +0.0])
- p100|0.05|-soft: runs 36.6 (d -7.2 [-14.5, -0.9]), wrong 0.8 (d +0.4 [+0.0, +1.2])
- p100|0.05|-stats: runs 26.6 (d -17.1 [-27.7, -6.2]), wrong 16.8 (d +16.4 [+1.2, +32.8])

## SWE no-change windows (5)

- git bisect: confident 8.8 [0.4, 22.0], no-change 91.2, runs 38.5, reuse 0
- careful git bisect: confident 8.8 [0.4, 22.0], no-change 91.2, runs 40.1, reuse 0
- adaptive git bisect: confident 8.8 [0.4, 22.0], no-change 91.2, runs 40.8, reuse 2
- Perfhound, no prior: confident 2.4 [0.4, 4.4], no-change 91.2, runs 92.2, reuse 52
- Perfhound: confident 6.4 [0.0, 16.8], no-change 91.2, runs 60.6, reuse 31
