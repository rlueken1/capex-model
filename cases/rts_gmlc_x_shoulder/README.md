# cases/rts_gmlc_x_shoulder

`rts_gmlc_x` with the Gate 6 peak-shoulder feature on, so the Model results tab shows it (G6-4r, DECISIONS 98).
Inputs are identical: every table is read from `../rts_gmlc_x` (hash-pinned); `assumptions.csv` and `provenance_cells.csv`
are copies of that case's files (X1–X9, P15 stress design). Test system, internal use only (DECISIONS 34).

Only change: `switches` set the frozen remedy point **(N, k) = (16, 4)**, H = 100 — `ts.mode=clustered`, `ts.n_periods=16`,
`ts.shoulder.k=4`, `ts.shoulder.hours=100` (formulation F-0.7 §7.1.3a). Four of the 16 periods are forced peak-shoulder
blocks (w = 1, no rescale). Build variables continuous (DECISIONS 77). Compare with `rts_gmlc_x` on the tab (X(12), feature off).
