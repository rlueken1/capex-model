# cases/rts_gmlc_x_my_prm

rts_gmlc_x_my with the planning reserve margin ra.prm on (PJM-style ELCC and IRM) (gate-7.md section 4 C7-1, G7-7a). Written by `scripts/make_rts_gmlc_x_my.py`; do not edit by hand.
Base inputs are read from `../rts_gmlc_x` and `../rts_gmlc` (hash-pinned). Setting: ts.shoulder on, N = 16, k = 4.
Every new value is `assumed` (the peak is `derived`), confidence low; see `assumptions.csv` M rows and each row's `basis`.

**F7-0-2: no age retirement.** RTS-GMLC has no commissioning years; existing capacity is flat across model years.

Results are reported to 2035 (the last model year is distorted by the horizon end).

Test system, internal use only (DECISIONS 34). Full-size solves run on Actions (G7-8).

**PRM inputs: mixed-vintage ELCC/IRM (assumed; one delivery year per row required by Gate 16, DECISIONS 145(12)).** Label only; values unchanged.
- 2025: IRM 17.8 % (PJM DY 2025/26) with the pool UCAP factor 0.7699 and class ELCC of DY 2026/27 (oil CT: 2027/28 value). The
  product 1.178 x 0.7699 = 0.9069 is no published FPR (2026/27: IRM 19.1 %, FPR 0.9170).
- 2030 on: class ELCC of DY 2028/29 with the pool factor 0.772 of DY 2027/28 (FPR 1.20 x 0.772 = 0.9264, 2027/28 published
  0.9260). The FPR matching those ratings is the 2028/29 value 0.9401 (factor 0.7834): the requirement in the case is low by
  about 1.5 %, 176 MW UCAP in 2030 (12,841.9 MW x (0.9401 - 0.9264)).
- Gas CT uses the single-fuel class rating (60 % 2025, 67 % later), not the dual-fuel one (78 % / 79 %).
