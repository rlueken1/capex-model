# T6_fuelconst (synthetic, G5-3)
T6_forced with a constant gas price (3.5 $/MMBtu, no spike); every other table identical to T6_forced. Built to test gate-5.md T6f: the gas
series has zero variance, so it is dropped from the clustering features (`ts.feature_dropped`) and the `max_fuel_price` rule is skipped
(`ts.forced_skipped`); the other three forced blocks (40, 77, 95) remain. `formulation_version: F-0.4` (see T6_forced). `assumed`.
