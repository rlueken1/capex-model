# T6_calendar (synthetic, G5-3)
Built to test gate-5.md T6i (calendar mapping, `onpeak_mismatch_share`, monthly on/off-peak means). 2020 (J = 122), load follows the real
calendar (2020-01-01 is a Wednesday): weekday days (Mon-Fri, no holidays) 1000 MW on-peak (HE08-HE23, t = 8..23) with an evening bump to
~1150 and 650 MW off-peak; weekend days 650-710 MW. Season, wind (0.30) and fuel are flat and solar has a fixed daily shape, so 3-day blocks
differ only by their weekend-day count (0, 1 or 2) and its position; there is no trend (G5-8b), so blocks with the same start weekday are
identical and the medoid tie rule (formulation 7.1.4(3), earliest block) fixes the representatives. With `n_periods = 2` the clusters are the
blocks starting Mon-Fri (rep: Wed 2020-01-01) and the blocks starting Sat/Sun (rep: Sat 2020-01-04 = Sat,Sun,Mon). The 17 Sun-start blocks
(Sun,Mon,Tue) have their real Monday on-peak hours represented by the rep's Sunday: 17 x 16 = 272 of the 262 x 16 = 4192 real on-peak hours
mismatch, share 17/262 (hand count, T6i). Earlier version (G5-3) had a +0.02 %/day trend that made a Sun-start medoid and share 0 (vacuous).
`formulation_version: F-0.4`; a test copy sets F-0.5 and `ts.*`. All values `assumed`.
