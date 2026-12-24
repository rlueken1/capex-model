# Performance ledger

Written by `python -m capex ledger` (`capex/ledger.py`). One row per case x run; solve time is the median of `n` solves of the same LP; previous gate = the Gate 3 reference (reports/gate-3-evidence.md section 8) where one exists.

| case | run | rows | cols | nnz | solve s (median) | n | peak RSS MB | method | crossover | HiGHS | runner | git commit | previous gate s | ratio |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| rts_gmlc_px | R4-Z | 56,160 | 57,753 | 159,615 | 1.063 | 3 | 212 | simplex | on | 1.16.0 | Linux x86_64 2 cpu | 8722664a4e0331a86257e2b6d8d8d869ead71f8b |  |  |
| rts_gmlc_px_cp | R4-C | 55,440 | 55,593 | 156,015 | 1.208 | 3 | 211 | simplex | on | 1.16.0 | Linux x86_64 2 cpu | 8722664a4e0331a86257e2b6d8d8d869ead71f8b |  |  |
| rts_gmlc_nodal_px | R4-N | 124,920 | 151,353 | 399,015 | 27.97 | 3 | 406 | simplex | on | 1.16.0 | Linux x86_64 2 cpu | 8722664a4e0331a86257e2b6d8d8d869ead71f8b |  |  |
| rts_gmlc_nodal_px | R4-NP | 98,640 | 125,073 | 9,487,935 | 9.823 | 3 | 1313 | simplex | on | 1.16.0 | Linux x86_64 2 cpu | 8722664a4e0331a86257e2b6d8d8d869ead71f8b |  |  |
| rts_gmlc_nodal_px | R4-NX | 124,920 | 150,993 | 398,295 | 27.11 | 3 | 423 | simplex | on | 1.16.0 | Linux x86_64 2 cpu | 8722664a4e0331a86257e2b6d8d8d869ead71f8b |  |  |
| rts_gmlc_nodal | R4-NS | 126,360 | 152,796 | 403,862 | 30.1 | 3 | 456 | simplex | on | 1.16.0 | Linux x86_64 2 cpu | 8722664a4e0331a86257e2b6d8d8d869ead71f8b |  |  |
| pjm5bus | pjm5-dcpf | 1,224 | 1,517 | 3,672 | 0.01152 | 7 | 118 | simplex | on | 1.16.0 | Linux x86_64 2 cpu | 36e791a186c6d5abed41d46a5b305e4624840f5e | 0.0115 | 1.00 |
| rts_gmlc_px | R4-F | 1,370,304 | 1,405,593 | 3,857,838 | 251.7 | 1 | 2313 | simplex | on | 1.16.0 | Linux x86_64 2 cpu | 8722664a4e0331a86257e2b6d8d8d869ead71f8b |  |  |
| rts_gmlc | R4-F | 1,405,440 | 1,440,732 | 3,975,461 | 225.8 | 1 | 2709 | simplex | on | 1.16.0 | Linux x86_64 2 cpu | 8722664a4e0331a86257e2b6d8d8d869ead71f8b |  |  |
| T1 | T1 | 216 | 218 | 504 | 0.0005947 | 7 | 115 | simplex | on | 1.16.0 | Linux x86_64 2 cpu | 36e791a186c6d5abed41d46a5b305e4624840f5e |  |  |
| T2a | T2a | 432 | 436 | 1,296 | 0.002798 | 7 | 116 | simplex | on | 1.16.0 | Linux x86_64 2 cpu | 36e791a186c6d5abed41d46a5b305e4624840f5e |  |  |
| T2b | T2b | 434 | 436 | 1,300 | 0.002026 | 7 | 116 | simplex | on | 1.16.0 | Linux x86_64 2 cpu | 36e791a186c6d5abed41d46a5b305e4624840f5e |  |  |
| T2c | T2c | 434 | 436 | 1,300 | 0.00193 | 7 | 116 | simplex | on | 1.16.0 | Linux x86_64 2 cpu | 36e791a186c6d5abed41d46a5b305e4624840f5e |  |  |
| T3a | T3a | 216 | 218 | 504 | 0.0003727 | 7 | 116 | simplex | on | 1.16.0 | Linux x86_64 2 cpu | 36e791a186c6d5abed41d46a5b305e4624840f5e |  |  |
| T3b | T3b | 216 | 218 | 504 | 0.0003868 | 7 | 116 | simplex | on | 1.16.0 | Linux x86_64 2 cpu | 36e791a186c6d5abed41d46a5b305e4624840f5e |  |  |
| T4 | T4 | 288 | 362 | 720 | 0.0007485 | 7 | 116 | simplex | on | 1.16.0 | Linux x86_64 2 cpu | 36e791a186c6d5abed41d46a5b305e4624840f5e |  |  |
| pjm5bus | pjm5-transport | 720 | 1,157 | 2,304 | 0.003691 | 7 | 117 | simplex | on | 1.16.0 | Linux x86_64 2 cpu | 36e791a186c6d5abed41d46a5b305e4624840f5e | 0.0032 | 1.15 |
| pjm5bus | pjm5-ptdf | 864 | 1,157 | 4,896 | 0.003981 | 7 | 119 | simplex | on | 1.16.0 | Linux x86_64 2 cpu | 36e791a186c6d5abed41d46a5b305e4624840f5e | 0.0044 | 0.90 |
| rts_gmlc_x | G7-single16 | 198,102 | 198,764 | 571,411 | 10.85 | 1 | 516 | simplex | on | 1.16.0 | github-hosted ubuntu-24.04 | bd01542b898ac54052752ab7e9be7e50ee236668 |  |  |
| rts_gmlc_x_my | G7-C71-my | 792,500 | 795,148 | 1,805,644 | 264.6 | 1 | 1400 | simplex | on | 1.16.0 | github-hosted ubuntu-24.04 | bd01542b898ac54052752ab7e9be7e50ee236668 |  |  |
| rts_gmlc_x_my_prm | G7-C71-prm | 792,504 | 795,148 | 1,805,712 | 96.97 | 1 | 1392 | simplex | on | 1.16.0 | github-hosted ubuntu-24.04 | bd01542b898ac54052752ab7e9be7e50ee236668 |  |  |
| pjm_scale_synth_y2 | G7-C72-y2_ipm (run 51566029986, job log read G7-12) | 415,002 | 475,104 | 1,246,854 | 714.3 | 1 | 767 | ipm (presolve on) | on | 1.16.0 | github-hosted ubuntu-24.04 | 4abd2ddf0d4c63a51dd6bceeabd96bcfe989342d |  |  |
| pjm_scale_synth_y4 | G7-C72-y4_ipm (run 51566029986, job log read G7-12; > 30 min budget) | 830,004 | 950,208 | 2,494,068 | 3,040 | 1 | 1281 | ipm (presolve on) | on | 1.16.0 | github-hosted ubuntu-24.04 | 4abd2ddf0d4c63a51dd6bceeabd96bcfe989342d |  |  |
