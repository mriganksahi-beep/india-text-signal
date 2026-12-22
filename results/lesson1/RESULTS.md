# Lesson 1 results (NSE data)

Commit `de014ea`, reader version 2, run 2026-12-22 10:06. No return was used.

## Verdict

| rule   | measure                                          |   value |   needed | result   |
|:-------|:-------------------------------------------------|--------:|---------:|:---------|
| L1a    | sessions with a usable file                      |   0.939 |    0.980 | FAIL     |
| L1a    | the same in the worst year (2022)                |   0.181 |    0.950 | FAIL     |
| L1b    | filings tied to a stock                          |   0.991 |    0.950 | PASS     |
| L1c    | top 100 covered in 5 sessions, worst year (2022) |   0.145 |    0.600 | FAIL     |
| L1d    | hand-checked filings read correctly, of 200      | nan     |    0.950 | pending  |

**REJECTED: the project stops here and GDELT is assessed before any return is examined.**

## By year

|   year |   sessions |   usable |   written late |    filings |   matched |   no category |   missed headers |   top 100: filed today |   top 100: in 5 sessions |   top 100: with content today |   top 100: median words |
|-------:|-----------:|---------:|---------------:|-----------:|----------:|--------------:|-----------------:|-----------------------:|-------------------------:|------------------------------:|------------------------:|
|   2011 |    247.000 |    1.000 |          0.000 |  24787.000 |     0.980 |         0.011 |           17.000 |                  0.112 |                    0.412 |                         0.085 |                  37.000 |
|   2012 |    251.000 |    0.996 |          0.000 |  30183.000 |     0.979 |         0.009 |            0.000 |                  0.124 |                    0.438 |                         0.098 |                  36.000 |
|   2013 |    250.000 |    1.000 |          0.000 |  33376.000 |     0.979 |         0.007 |            2.000 |                  0.133 |                    0.458 |                         0.103 |                  35.000 |
|   2014 |    244.000 |    1.000 |          0.000 |  38043.000 |     0.978 |         0.006 |            0.000 |                  0.167 |                    0.527 |                         0.130 |                  35.000 |
|   2015 |    248.000 |    0.996 |          0.000 |  41851.000 |     0.979 |         0.085 |            6.000 |                  0.166 |                    0.556 |                         0.114 |                  36.500 |
|   2016 |    247.000 |    1.000 |          0.000 |  50266.000 |     0.981 |         0.078 |            2.000 |                  0.216 |                    0.626 |                         0.129 |                  29.000 |
|   2017 |    248.000 |    1.000 |          0.000 |  57464.000 |     0.982 |         0.061 |           34.000 |                  0.245 |                    0.657 |                         0.120 |                  22.000 |
|   2018 |    246.000 |    0.992 |          1.000 |  66671.000 |     0.989 |         0.043 |          140.000 |                  0.272 |                    0.693 |                         0.145 |                  22.000 |
|   2019 |    245.000 |    1.000 |          0.000 |  82311.000 |     0.990 |         0.032 |          157.000 |                  0.307 |                    0.739 |                         0.160 |                  21.000 |
|   2020 |    252.000 |    1.000 |          0.000 |  86732.000 |     0.987 |         0.006 |          197.000 |                  0.298 |                    0.726 |                         0.132 |                  19.500 |
|   2021 |    248.000 |    1.000 |          0.000 | 105260.000 |     0.991 |         0.000 |          116.000 |                  0.349 |                    0.795 |                         0.115 |                  15.000 |
|   2022 |    248.000 |    0.181 |          0.000 |  19432.000 |     0.978 |         0.000 |            0.000 |                  0.059 |                    0.146 |                         0.020 |                  15.000 |
|   2023 |    246.000 |    0.927 |          0.000 | 124352.000 |     0.997 |         0.013 |            0.000 |                  0.324 |                    0.751 |                         0.089 |                  14.750 |
|   2024 |    249.000 |    0.948 |          0.000 | 161205.000 |     0.998 |         0.001 |            3.000 |                  0.338 |                    0.778 |                         0.087 |                  14.500 |
|   2025 |    249.000 |    0.992 |          0.000 | 121113.000 |     0.997 |         0.003 |            0.000 |                  0.240 |                    0.689 |                         0.069 |                  16.500 |
|   2026 |    225.000 |    1.000 |          1.000 | 229882.000 |     0.999 |         0.003 |          267.000 |                  0.361 |                    0.836 |                         0.120 |                  16.000 |

## Records

| kind      |         records |
|:----------|----------------:|
| matched   |     1.26211e+06 |
| sme       | 93911           |
| unmatched | 10822           |
| other     |  6302           |
| fund      |     9           |

## Sessions without a usable file

| session    | reason         |   n_records |   universe_stocks |
|:-----------|:---------------|------------:|------------------:|
| 2012-11-13 | too few stocks |          47 |                 3 |
| 2015-11-11 | too few stocks |          37 |                 4 |
| 2018-01-02 | wrong date     |           0 |                 0 |
| 2018-07-10 | too few stocks |        2673 |                 0 |
| 2022-02-22 | too few stocks |        1155 |                 0 |
| 2022-02-23 | too few stocks |        1074 |                 0 |
| 2022-02-24 | too few stocks |        1037 |                 0 |
| 2022-02-25 | too few stocks |        1065 |                 0 |
| 2022-02-28 | too few stocks |        1178 |                 0 |
| 2022-03-02 | too few stocks |        1149 |                 0 |
| 2022-03-03 | too few stocks |        1033 |                 0 |
| 2022-03-04 | too few stocks |         961 |                 0 |
| 2022-03-07 | too few stocks |        1166 |                 0 |
| 2022-03-08 | too few stocks |        1280 |                 0 |
| 2022-03-09 | too few stocks |        1058 |                 0 |
| 2022-03-10 | too few stocks |        1037 |                 0 |
| 2022-03-11 | too few stocks |        1018 |                 0 |
| 2022-03-14 | too few stocks |        1193 |                 0 |
| 2022-03-15 | too few stocks |        1173 |                 0 |
| 2022-03-16 | too few stocks |        1016 |                 0 |
| 2022-03-17 | too few stocks |        1061 |                 0 |
| 2022-03-21 | too few stocks |        1492 |                 0 |
| 2022-03-22 | too few stocks |        1228 |                 0 |
| 2022-03-23 | too few stocks |        1050 |                 0 |
| 2022-03-24 | too few stocks |        1098 |                 0 |
| 2022-03-25 | too few stocks |        1040 |                 0 |
| 2022-03-28 | too few stocks |        1274 |                 0 |
| 2022-03-29 | too few stocks |        1337 |                 0 |
| 2022-03-30 | too few stocks |        1060 |                 0 |
| 2022-03-31 | too few stocks |        1114 |                 0 |
| 2022-04-01 | too few stocks |        1057 |                 0 |
| 2022-04-04 | too few stocks |         786 |                 0 |
| 2022-04-05 | too few stocks |        1163 |                 0 |
| 2022-04-06 | too few stocks |        1004 |                 0 |
| 2022-04-07 | too few stocks |        1016 |                 0 |
| 2022-04-08 | too few stocks |         953 |                 0 |
| 2022-04-11 | too few stocks |        1058 |                 0 |
| 2022-04-12 | too few stocks |        1050 |                 0 |
| 2022-04-13 | too few stocks |         859 |                 0 |
| 2022-04-18 | too few stocks |        1131 |                 0 |
| 2022-04-19 | too few stocks |         875 |                 0 |
| 2022-04-20 | too few stocks |         795 |                 0 |
| 2022-04-21 | too few stocks |         799 |                 0 |
| 2022-04-22 | too few stocks |         764 |                 0 |
| 2022-04-25 | too few stocks |         934 |                 0 |
| 2022-04-26 | too few stocks |         850 |                 0 |
| 2022-04-27 | too few stocks |         871 |                 0 |
| 2022-04-28 | too few stocks |         752 |                 0 |
| 2022-04-29 | too few stocks |         728 |                 0 |
| 2022-05-02 | too few stocks |         854 |                 0 |
| 2022-05-04 | too few stocks |         935 |                 0 |
| 2022-05-05 | too few stocks |         688 |                 0 |
| 2022-05-06 | too few stocks |         666 |                 0 |
| 2022-05-09 | too few stocks |         627 |                 0 |
| 2022-05-10 | too few stocks |         767 |                 0 |
| 2022-05-11 | too few stocks |         610 |                 0 |
| 2022-05-12 | too few stocks |         604 |                 0 |
| 2022-05-13 | too few stocks |         568 |                 0 |
| 2022-05-16 | too few stocks |         792 |                 0 |
| 2022-05-17 | too few stocks |         564 |                 0 |
| 2022-05-18 | too few stocks |         532 |                 0 |
| 2022-05-19 | too few stocks |         596 |                 0 |
| 2022-05-20 | too few stocks |         586 |                 0 |
| 2022-05-23 | too few stocks |         771 |                 0 |
| 2022-05-24 | too few stocks |         657 |                 0 |
| 2022-05-25 | too few stocks |         621 |                 0 |
| 2022-05-26 | too few stocks |         597 |                 0 |
| 2022-05-27 | too few stocks |         550 |                 0 |
| 2022-05-30 | too few stocks |         630 |                 0 |
| 2022-05-31 | too few stocks |         627 |                 0 |
| 2022-06-01 | too few stocks |         491 |                 0 |
| 2022-06-02 | too few stocks |         612 |                 0 |
| 2022-06-03 | too few stocks |         498 |                 0 |
| 2022-06-06 | too few stocks |         606 |                 0 |
| 2022-06-07 | too few stocks |         587 |                 0 |
| 2022-06-08 | too few stocks |         448 |                 0 |
| 2022-06-09 | too few stocks |         459 |                 0 |
| 2022-06-10 | too few stocks |         413 |                 0 |
| 2022-06-13 | too few stocks |         687 |                 0 |
| 2022-06-14 | too few stocks |         430 |                 0 |
| 2022-06-15 | too few stocks |         439 |                 0 |
| 2022-06-16 | too few stocks |         401 |                 0 |
| 2022-06-17 | too few stocks |         443 |                 0 |
| 2022-06-20 | too few stocks |         715 |                 0 |
| 2022-06-21 | too few stocks |         547 |                 0 |
| 2022-06-22 | too few stocks |         471 |                 0 |
| 2022-06-23 | too few stocks |         451 |                 0 |
| 2022-06-24 | too few stocks |         452 |                 0 |
| 2022-06-27 | too few stocks |         683 |                 0 |
| 2022-06-28 | too few stocks |         434 |                 0 |
| 2022-06-29 | too few stocks |         438 |                 0 |
| 2022-06-30 | too few stocks |         446 |                 0 |
| 2022-07-01 | too few stocks |         409 |                 0 |
| 2022-07-04 | too few stocks |         699 |                 0 |
| 2022-07-05 | too few stocks |         447 |                 0 |
| 2022-07-06 | too few stocks |         446 |                 0 |
| 2022-07-07 | too few stocks |         461 |                 0 |
| 2022-07-08 | too few stocks |         507 |                 0 |
| 2022-07-11 | too few stocks |         543 |                 0 |
| 2022-07-12 | too few stocks |         577 |                 0 |
| 2022-07-13 | too few stocks |         359 |                 0 |
| 2022-07-14 | too few stocks |         480 |                 0 |
| 2022-07-15 | too few stocks |         455 |                 0 |
| 2022-07-18 | too few stocks |         629 |                 0 |
| 2022-07-19 | too few stocks |         381 |                 0 |
| 2022-07-20 | too few stocks |         458 |                 0 |
| 2022-07-21 | too few stocks |         421 |                 0 |
| 2022-07-22 | too few stocks |         437 |                 0 |
| 2022-07-25 | too few stocks |         629 |                 0 |
| 2022-07-26 | too few stocks |         424 |                 0 |
| 2022-07-27 | too few stocks |         388 |                 0 |
| 2022-07-28 | too few stocks |         432 |                 0 |
| 2022-07-29 | too few stocks |         477 |                 0 |
| 2022-08-01 | too few stocks |         629 |                 0 |
| 2022-08-02 | too few stocks |         405 |                 0 |
| 2022-08-03 | too few stocks |         415 |                 0 |
| 2022-08-04 | too few stocks |         429 |                 0 |
| 2022-08-05 | too few stocks |         406 |                 0 |
| 2022-08-08 | too few stocks |         501 |                 0 |
| 2022-08-10 | too few stocks |         680 |                 0 |
| 2022-08-11 | too few stocks |         390 |                 0 |
| 2022-08-12 | too few stocks |         482 |                 0 |
| 2022-08-16 | too few stocks |         694 |                 0 |
| 2022-08-17 | too few stocks |         406 |                 0 |
| 2022-08-18 | too few stocks |         483 |                 0 |
| 2022-08-19 | too few stocks |         409 |                 0 |
| 2022-08-22 | too few stocks |         652 |                 0 |
| 2022-08-23 | too few stocks |         416 |                 0 |
| 2022-08-24 | too few stocks |         429 |                 0 |
| 2022-08-25 | too few stocks |         427 |                 0 |
| 2022-08-26 | too few stocks |         369 |                 0 |
| 2022-08-29 | too few stocks |         517 |                 0 |
| 2022-08-30 | too few stocks |         506 |                 0 |
| 2022-09-01 | too few stocks |         569 |                 0 |
| 2022-09-02 | too few stocks |         426 |                 0 |
| 2022-09-05 | too few stocks |         599 |                 0 |
| 2022-09-06 | too few stocks |         441 |                 0 |
| 2022-09-07 | too few stocks |         418 |                 0 |
| 2022-09-08 | too few stocks |         512 |                 0 |
| 2022-09-09 | too few stocks |         425 |                 0 |
| 2022-09-12 | too few stocks |         554 |                 0 |
| 2022-09-13 | too few stocks |         642 |                 0 |
| 2022-09-14 | too few stocks |         437 |                 0 |
| 2022-09-15 | too few stocks |         510 |                 0 |
| 2022-09-16 | too few stocks |         436 |                 0 |
| 2022-09-19 | too few stocks |         656 |                 0 |
| 2022-09-20 | too few stocks |         437 |                 0 |
| 2022-09-21 | too few stocks |         420 |                 0 |
| 2022-09-22 | too few stocks |         434 |                 0 |
| 2022-09-23 | too few stocks |         423 |                 0 |
| 2022-09-26 | too few stocks |         223 |                 0 |
| 2022-09-27 | too few stocks |         578 |                 0 |
| 2022-09-28 | too few stocks |         408 |                 0 |
| 2022-09-29 | too few stocks |         421 |                 0 |
| 2022-09-30 | too few stocks |         422 |                 0 |
| 2022-10-03 | too few stocks |         295 |                 0 |
| 2022-10-04 | too few stocks |         463 |                 0 |
| 2022-10-06 | too few stocks |         537 |                 0 |
| 2022-10-07 | too few stocks |         417 |                 0 |
| 2022-10-10 | too few stocks |         281 |                 0 |
| 2022-10-11 | too few stocks |         445 |                 0 |
| 2022-10-12 | too few stocks |         404 |                 0 |
| 2022-10-13 | too few stocks |         423 |                 0 |
| 2022-10-14 | too few stocks |         460 |                 0 |
| 2022-10-17 | too few stocks |         324 |                 0 |
| 2022-10-18 | too few stocks |         427 |                 0 |
| 2022-10-19 | too few stocks |         414 |                 0 |
| 2022-10-20 | too few stocks |         423 |                 0 |
| 2022-10-21 | too few stocks |         426 |                 0 |
| 2022-10-24 | too few stocks |           5 |                 0 |
| 2022-10-25 | too few stocks |         351 |                 0 |
| 2022-10-27 | too few stocks |         503 |                 0 |
| 2022-10-28 | too few stocks |         478 |                 0 |
| 2022-10-31 | too few stocks |         171 |                 0 |
| 2022-11-01 | too few stocks |         545 |                 0 |
| 2022-11-02 | too few stocks |         474 |                 0 |
| 2022-11-03 | too few stocks |         427 |                 0 |
| 2022-11-04 | too few stocks |         398 |                 0 |
| 2022-11-07 | too few stocks |         317 |                 0 |
| 2022-11-09 | too few stocks |         633 |                 0 |
| 2022-11-10 | too few stocks |         528 |                 0 |
| 2022-11-11 | too few stocks |         408 |                 0 |
| 2022-11-14 | too few stocks |         299 |                 0 |
| 2022-11-15 | too few stocks |         448 |                 0 |
| 2022-11-16 | too few stocks |         420 |                 0 |
| 2022-11-17 | too few stocks |         423 |                 0 |
| 2022-11-18 | too few stocks |         416 |                 0 |
| 2022-11-21 | too few stocks |         235 |                 0 |
| 2022-11-22 | too few stocks |         435 |                 0 |
| 2022-11-23 | too few stocks |         399 |                 0 |
| 2022-11-24 | too few stocks |         510 |                 0 |
| 2022-11-25 | too few stocks |         400 |                 0 |
| 2022-11-28 | too few stocks |         285 |                 0 |
| 2022-11-29 | too few stocks |         415 |                 0 |
| 2022-11-30 | too few stocks |         459 |                 0 |
| 2022-12-01 | too few stocks |         466 |                 0 |
| 2022-12-02 | too few stocks |         429 |                 0 |
| 2022-12-05 | too few stocks |         188 |                 0 |
| 2022-12-06 | too few stocks |         561 |                 0 |
| 2022-12-07 | too few stocks |         416 |                 0 |
| 2022-12-08 | too few stocks |         471 |                 0 |
| 2022-12-09 | too few stocks |         445 |                 0 |
| 2022-12-12 | too few stocks |         179 |                 0 |
| 2022-12-13 | too few stocks |         590 |                 0 |
| 2022-12-14 | too few stocks |         428 |                 0 |
| 2022-12-15 | too few stocks |         459 |                 0 |
| 2022-12-16 | too few stocks |         398 |                 0 |
| 2023-09-20 | too few stocks |         545 |                 0 |
| 2023-09-21 | too few stocks |         398 |                 0 |
| 2023-09-22 | too few stocks |         414 |                 0 |
| 2023-09-25 | too few stocks |         324 |                 0 |
| 2023-09-26 | too few stocks |         440 |                 0 |
| 2023-09-27 | too few stocks |         382 |                 0 |
| 2023-09-28 | too few stocks |         249 |                 0 |
| 2023-09-29 | too few stocks |         531 |                 0 |
| 2023-10-03 | too few stocks |         187 |                 0 |
| 2023-10-04 | too few stocks |         530 |                 0 |
| 2023-10-05 | too few stocks |         407 |                 0 |
| 2023-10-06 | too few stocks |         450 |                 0 |
| 2023-10-09 | too few stocks |         178 |                 0 |
| 2023-10-10 | too few stocks |         431 |                 0 |
| 2023-10-11 | too few stocks |         409 |                 1 |
| 2023-10-12 | too few stocks |         432 |                 0 |
| 2023-10-16 | too few stocks |         163 |                 0 |
| 2023-10-17 | too few stocks |         479 |                 0 |
| 2024-01-09 | too few stocks |         397 |                 0 |
| 2024-01-10 | too few stocks |         397 |                 0 |
| 2024-01-11 | too few stocks |         393 |                 0 |
| 2024-01-12 | too few stocks |         393 |                 0 |
| 2024-01-15 | too few stocks |         218 |                 0 |
| 2024-01-16 | too few stocks |         405 |                 0 |
| 2024-01-17 | too few stocks |         389 |                 0 |
| 2024-01-18 | too few stocks |         399 |                 0 |
| 2024-01-19 | too few stocks |         262 |                 0 |
| 2024-01-20 | too few stocks |           0 |                 0 |
| 2024-01-23 | too few stocks |         168 |                 0 |
| 2024-01-24 | too few stocks |         397 |                 0 |
| 2024-01-25 | too few stocks |         379 |                 0 |
| 2025-06-10 | too few stocks |         534 |                 0 |
| 2025-09-19 | too few stocks |         457 |                 0 |
