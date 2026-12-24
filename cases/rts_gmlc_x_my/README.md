# cases/rts_gmlc_x_my

multi-year 2025/30/35 + tail 2040, load +1.5 %/yr, ATB-Moderate-shaped candidate costs, flat fuel (gate-7.md section 4 C7-1, G7-7a). Written by `scripts/make_rts_gmlc_x_my.py`; do not edit by hand.
Base inputs are read from `../rts_gmlc_x` and `../rts_gmlc` (hash-pinned). Setting: ts.shoulder on, N = 16, k = 4.
Every new value is `assumed` (the peak is `derived`), confidence low; see `assumptions.csv` M rows and each row's `basis`.

**F7-0-2: no age retirement.** RTS-GMLC has no commissioning years; existing capacity is flat across model years.

Results are reported to 2035 (the last model year is distorted by the horizon end).

Test system, internal use only (DECISIONS 34). Full-size solves run on Actions (G7-8).
