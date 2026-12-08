# Decisions log

Newest first. One line for the decision, one for why. Public-safe only.

- **2026-12-08 · Notebook 11 parcel network with OR-Tools routing.** Covers express-logistics work (OTD, late risk, hub peaks, last mile, linehaul). OR-Tools chosen over a hand-written heuristic: industry standard, pip-installable on every OS; kept as the optional `routing` extra.
- **2026-12-08 · Hub capacity planned P50 firm + P90 on-call.** P90-only booked 2.4x the shifts needed; P50-only left about 40% of short days uncovered.

- **2026-12-08 · Monte Carlo reorder point added next to the formula.** Formula assumes normal lead-time demand; MC samples real lead times and forecast errors. Use MC for intermittent/lumpy/erratic SKUs and imports; keep the formula for smooth SKUs (notebook 06: formula already meets target there and MC only adds stock).
- **2026-12-08 · Skills shipped as a Claude Code plugin + plain Agent Skills.** One `skills/` folder serves both; the plugin grants no permissions of its own.
- **2026-12-08 · Secret scan is a test and a pre-commit hook.** The repo is public; a scan that only runs when someone remembers is not a control.
- **2026-12-04 · Repo public under MIT.** Portfolio project; MIT is the simplest licence for reuse.
- **2026-12-04 · Synthetic data with generic SKU names.** Real brand names next to invented sales numbers could be mistaken for leaked internal data.
- **2026-12-04 · Safety stock from forecast error, not demand variance.** Seasonality is in the forecast; using raw demand variance double-counts it (overstocked ~7x in an early version).
- **2026-12-04 · Forecast target = sales + lost sales.** Otherwise stockouts teach the model that demand fell.
- **2026-12-04 · ML forecaster excludes IT hardware.** Project-driven lumpy demand; plan from the pipeline, use Croston/TSB as a check.
- **2026-12-04 · PuLP 4 + HiGHS.** PuLP 4 no longer bundles CBC; HiGHS installs from pip on every OS.
