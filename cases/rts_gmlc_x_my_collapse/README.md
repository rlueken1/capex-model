# cases/rts_gmlc_x_my_collapse

year-collapse check (growth 0, rho 0, L = n = 1): must equal 4 x rts_gmlc_x at (16, 4) (gate-7.md section 4 C7-1, G7-7a). Written by `scripts/make_rts_gmlc_x_my.py`; do not edit by hand.
Base inputs are read from `../rts_gmlc_x` and `../rts_gmlc` (hash-pinned). Setting: ts.shoulder on, N = 16, k = 4.
Every new value is `assumed` (the peak is `derived`), confidence low; see `assumptions.csv` M rows and each row's `basis`.

**F7-0-2: no age retirement.** RTS-GMLC has no commissioning years; existing capacity is flat across model years.

Test system, internal use only (DECISIONS 34). Full-size solves run on Actions (G7-8).
