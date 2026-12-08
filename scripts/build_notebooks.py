"""Build and execute the analysis notebooks from source cells, so notebooks stay reproducible and diff-able.

Run: python scripts/build_notebooks.py            (all)
     python scripts/build_notebooks.py 05         (only notebooks whose name starts with 05)
"""
import sys
from pathlib import Path

import nbformat as nbf
from nbconvert.preprocessors import ExecutePreprocessor

ROOT = Path(__file__).resolve().parents[1]
NB = ROOT / "notebooks"

SETUP = """\
import sys, warnings
sys.path.insert(0, '../src')
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd, matplotlib.pyplot as plt
DATA, OUT = '../data/', '../outputs/'
plt.rcParams.update({'figure.figsize': (10, 4), 'axes.spines.top': False, 'axes.spines.right': False, 'axes.grid': True,
                     'grid.alpha': .3})
pd.set_option('display.width', 160, 'display.max_columns', 30, 'display.float_format', '{:,.3f}'.format)
"""

NOTEBOOKS = {}

NOTEBOOKS["01_data_overview_eda"] = [
    ("md", """# 01 · Data overview and exploratory analysis
Before any model: what do we sell, how much, through which pattern of demand, and how seasonal is it?
The dataset covers four domains run out of one operation: **confectionery** (lead), **FMCG** food & personal care,
**cosmetics**, and **IT / data-centre hardware & software**. All data is synthetic (see `data/README.md`)."""),
    ("code", SETUP),
    ("code", """sku = pd.read_csv(DATA + 'sku_master.csv')
sales = pd.read_csv(DATA + 'daily_sales.csv', parse_dates=['date']).merge(sku[['sku_id', 'domain', 'category']], on='sku_id')
print(f"{len(sales):,} daily SKU rows, {sales.date.min():%d %b %Y} to {sales.date.max():%d %b %Y}, {sku.sku_id.nunique()} SKUs")
sku.groupby('domain').agg(skus=('sku_id', 'count'), median_mrp=('mrp_inr', 'median'), shelf_life_days=('shelf_life_days', 'median'),
                          gst_rate=('gst_rate', 'median'))"""),
    ("code", """yr = sales.assign(year=sales.date.dt.year).groupby(['year', 'domain']).agg(units=('units_sold', 'sum'), revenue_cr=('revenue_inr', 'sum'),
                                                                     lost_units=('lost_sales_units', 'sum'))
yr['revenue_cr'] /= 1e7
yr['lost_sales_pct'] = yr.lost_units / (yr.units + yr.lost_units)
yr"""),
    ("md", "## Seasonality\nConsumer domains peak in the Diwali window (Oct–Nov) and again at year end. IT spend clusters at fiscal year-end (March)."),
    ("code", """wk = sales.groupby(['domain', pd.Grouper(key='date', freq='W-MON')]).units_sold.sum().unstack(0)
fig, axes = plt.subplots(2, 2, figsize=(13, 6), sharex=True)
for ax, d in zip(axes.flat, ['confectionery', 'fmcg', 'cosmetics', 'it_hardware']):
    ax.plot(wk.index, wk[d], lw=1.2); ax.set_title(d)
fig.suptitle('Weekly units by domain'); fig.tight_layout()"""),
    ("code", """sales['dow'] = sales.date.dt.day_name().str[:3]
dow = sales[sales.domain.isin(['confectionery', 'fmcg', 'cosmetics'])].groupby(['domain', 'dow']).units_sold.mean().unstack(0)
dow = dow.loc[['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']]
(dow / dow.mean()).plot(kind='bar', title='Day-of-week index (1.0 = average day)'); plt.axhline(1, c='k', lw=.8);"""),
    ("md", "## Demand patterns (Syntetos–Boylan)\nEach SKU's weekly series is placed by **ADI** (how often it sells) and **CV²** (how variable the order size is). The quadrant decides the forecasting method in notebook 03."),
    ("code", """from scops import forecasting as F
weekly = F.to_weekly(sales, 'units_sold')
cls = pd.DataFrame({s: F.classify_demand(weekly[s].values) for s in weekly}).T.join(sku.set_index('sku_id').domain)
cls[['adi', 'cv2']] = cls[['adi', 'cv2']].astype(float)
fig, ax = plt.subplots(figsize=(8, 5))
for d, g in cls.groupby('domain'):
    ax.scatter(g.adi.clip(upper=8), g.cv2.clip(upper=4), label=d, alpha=.7)
ax.axvline(F.ADI_CUT, ls='--', c='grey'); ax.axhline(F.CV2_CUT, ls='--', c='grey')
for x, y, t in [(1.05, .1, 'smooth'), (1.05, 3.5, 'erratic'), (5, .1, 'intermittent'), (5, 3.5, 'lumpy')]:
    ax.text(x, y, t, fontsize=11, weight='bold', alpha=.6)
ax.set(xlabel='ADI (weeks between sales)', ylabel='CV² of non-zero demand', title='Demand pattern map'); ax.legend();
pd.crosstab(cls.domain, cls.pattern)"""),
    ("md", """## What this tells the operation
- Confectionery and FMCG are mostly **smooth and seasonal**: exponential smoothing with seasonality should beat a moving average.
- Cosmetics mix smooth hero SKUs with **intermittent** long-tail shades: Croston-type methods and lower service targets on the tail.
- IT hardware is **lumpy** (project-driven): forecast with Croston/TSB but plan mainly from the project pipeline and keep buffers at component level."""),
]

NOTEBOOKS["02_pareto_abc_xyz_slotting"] = [
    ("md", """# 02 · Pareto, ABC-XYZ segmentation and DC slotting
Which few SKUs drive the value, which are predictable, and where should each one sit in the warehouse?"""),
    ("code", SETUP),
    ("code", """from scops import inventory as I, network as N, forecasting as F
sku = pd.read_csv(DATA + 'sku_master.csv')
sales = pd.read_csv(DATA + 'daily_sales.csv', parse_dates=['date'])
consumer = sku[sku.domain.isin(['confectionery', 'fmcg', 'cosmetics'])].sku_id
s25 = sales[(sales.date.dt.year == 2025) & sales.sku_id.isin(consumer)]
value = s25.groupby('sku_id').revenue_inr.sum()
weekly = F.to_weekly(s25, 'units_sold')
seg = I.abc_xyz(value, weekly).join(sku.set_index('sku_id')[['domain', 'category']])
print(seg.abc.value_counts().to_dict())
pd.crosstab(seg.abc, seg.xyz, margins=True)"""),
    ("code", """fig, ax = plt.subplots(figsize=(9, 4))
ax.plot(np.arange(1, len(seg) + 1) / len(seg) * 100, seg.cum_share * 100)
ax.axhline(80, ls='--', c='grey'); top = (seg.cum_share <= .8).mean() * 100
ax.axvline(top, ls='--', c='grey')
ax.set(xlabel='% of SKUs (ranked by revenue)', ylabel='% of revenue', title=f'Pareto: {top:.0f}% of SKUs make 80% of revenue');"""),
    ("md", """## Segment playbook
| Segment | Meaning | Policy |
|---|---|---|
| AX | high value, steady | tight forecast, high service (98%), weekly replenishment, forward pick slots |
| AY/AZ | high value, volatile | collaborate with sales on promos, safety stock on demand variance |
| BX/BY | middle | standard min-max, fortnightly review |
| CZ | tail, erratic | make-to-order or bundle, low service target, candidates for delisting |"""),
    ("code", """seg.groupby('segment').agg(skus=('value', 'size'), revenue_share=('value', lambda v: v.sum() / seg.value.sum())).sort_values('revenue_share', ascending=False)"""),
    ("md", "## Velocity slotting\nPick frequency, not units, drives walking time. Rank by **picks per litre of case cube** and put the top 20% in the forward zone next to dispatch."),
    ("code", """ol = pd.read_csv(DATA + 'order_lines.csv', parse_dates=['order_date'])
slot = N.velocity_slotting(ol, sku)
slot.groupby('zone').agg(skus=('picks', 'size'), pick_share=('picks', lambda p: p.sum() / slot.picks.sum()), cube_l=('case_cube_l', 'sum'))"""),
    ("code", """# Walking-distance proxy: average metres to each zone from the dispatch dock
dist = {'A-fast': 12, 'B-medium': 30, 'C-slow': 55}
current = pd.read_csv(DATA + 'inventory_batches.csv').groupby('sku_id').location_zone.first()  # where stock sits today
picks = slot.picks
now_m = sum(picks.get(s, 0) * dist.get(z, 40) for s, z in current.items() if s in picks)
new_m = sum(picks[s] * dist[slot.zone[s]] for s in current.index if s in picks)
print(f"Picker travel proxy: {now_m/1e3:,.0f} km now -> {new_m/1e3:,.0f} km after re-slotting ({1 - new_m/now_m:.0%} less)")"""),
    ("md", "## Channel mix and festive cross-dock candidates\nSKUs that are both A-class and high pick in the festive window are candidates to cross-dock straight from inbound to outbound lanes."),
    ("code", """ch = ol.merge(sku[['sku_id', 'domain']], on='sku_id').pivot_table(index='domain', columns='channel', values='cases', aggfunc='sum')
display((ch.T / ch.sum(1)).T.round(3))
fest = ol[ol.order_date.dt.month.isin([10, 11])].groupby('sku_id').cases.sum().rank(pct=True)
xdock = seg[(seg.abc == 'A')].join(fest.rename('festive_rank')).query('festive_rank > .8')
xdock[['category', 'segment', 'festive_rank']].head(10)"""),
    ("code", "seg.join(slot[['zone', 'picks']]).to_csv(OUT + 'sku_segmentation_and_slotting.csv')"),
]

NOTEBOOKS["03_classical_forecasting"] = [
    ("md", """# 03 · Matching the forecasting method to the demand pattern
One method for every SKU is the most common forecasting mistake. Here each SKU gets candidates that suit its pattern,
a rolling-origin back-test (6 origins × 4-week horizon) picks the winner, and everything is compared with the
**4-week moving average** most teams start from. The target is **demand** = sales + recorded lost sales."""),
    ("code", SETUP),
    ("code", """from scops import forecasting as F
sku = pd.read_csv(DATA + 'sku_master.csv')
sales = pd.read_csv(DATA + 'daily_sales.csv', parse_dates=['date'])
weekly = F.to_weekly(sales, 'demand')
print(weekly.shape, 'weeks x SKUs')"""),
    ("code", """rows = []
for s in weekly.columns:
    r = F.select_method(weekly[s].values, h=4, n_origins=6)
    rows.append({'sku_id': s, **{k: v for k, v in r.items() if k != 'scores'}, **{f'wape_{k}': v for k, v in r['scores'].items()}})
sel = pd.DataFrame(rows).merge(sku[['sku_id', 'domain', 'category']], on='sku_id')
sel['value_add'] = sel.baseline_wape - sel.best_wape
sel.groupby('pattern').agg(skus=('sku_id', 'size'), best_wape=('best_wape', 'median'), baseline_wape=('baseline_wape', 'median'))"""),
    ("code", """pd.crosstab(sel.pattern, sel.best_method)"""),
    ("md", "## Accuracy against the 4-week average, volume-weighted\nWAPE on its own is per SKU; leadership cares about the volume-weighted number for the consumer business."),
    ("code", """vol = weekly.iloc[-24:].sum()
sel['vol'] = sel.sku_id.map(vol)
c = sel[sel.domain.isin(['confectionery', 'fmcg', 'cosmetics'])]
acc_new = 1 - (c.best_wape * c.vol).sum() / c.vol.sum()
acc_old = 1 - (c.baseline_wape * c.vol).sum() / c.vol.sum()
print(f"Consumer business forecast accuracy (1 - WAPE, volume-weighted): 4-week average {acc_old:.1%} -> method-matched {acc_new:.1%}")
c.groupby('domain').apply(lambda g: pd.Series({'baseline_acc': 1 - (g.baseline_wape * g.vol).sum() / g.vol.sum(),
                                              'matched_acc': 1 - (g.best_wape * g.vol).sum() / g.vol.sum()}), include_groups=False)"""),
    ("code", """fig, ax = plt.subplots(figsize=(7, 6))
for p, g in sel.groupby('pattern'):
    ax.scatter(g.baseline_wape.clip(upper=2), g.best_wape.clip(upper=2), label=p, alpha=.7)
ax.plot([0, 2], [0, 2], 'k--', lw=.8); ax.set(xlabel='WAPE: 4-week average', ylabel='WAPE: selected method',
                                             title='Below the line = the selected method beats the baseline'); ax.legend();"""),
    ("md", "## Bias and tracking signal\nAccuracy hides direction. Over-forecasting builds stock (and expiry write-offs on short-life items); under-forecasting loses sales. Tracking signal outside ±4 triggers a review."),
    ("code", """example = sel.sort_values('vol', ascending=False).iloc[0]
y = weekly[example.sku_id].values
bt = F.rolling_backtest(y, example.best_method, h=1, n_origins=26)
errs = bt.forecast - bt.actual
ts = [F.tracking_signal(errs[:i + 1]) for i in range(len(errs))]
fig, ax = plt.subplots(1, 2, figsize=(13, 4))
ax[0].plot(bt.actual.values, label='actual'); ax[0].plot(bt.forecast.values, label=example.best_method); ax[0].legend()
ax[0].set_title(f'{example.sku_id} ({example.category}) one-week-ahead, last 26 weeks')
ax[1].plot(ts); ax[1].axhline(4, c='r', ls='--'); ax[1].axhline(-4, c='r', ls='--'); ax[1].set_title('Tracking signal')
print('bias', round(F.bias(bt.actual, bt.forecast), 3))"""),
    ("code", """sel.drop(columns='vol').to_csv(OUT + 'forecast_method_selection.csv', index=False)
print('saved', len(sel), 'rows')"""),
]

NOTEBOOKS["04_ml_forecasting_tuning_quantiles"] = [
    ("md", """# 04 · Global gradient-boosting forecaster, tuning and quantiles
One model across all consumer SKUs (confectionery, FMCG, cosmetics), trained on lag, rolling and calendar features, with a **scale-free target** (units ÷ trailing
13-week level) so a lollipop and a lipstick can share a model.
- **Horizon:** 4 weeks ahead (features only use data known 4 weeks before the target week), matching a typical replenishment lead time.
- **Tuning:** randomised search with expanding-window `TimeSeriesSplit`, so no fold sees the future.
- **Quantiles:** P10/P50/P90 models give an empirical demand range for safety stock.

IT hardware is left out on purpose: its demand is project-driven and lumpy, so it is planned from the project pipeline
(notebook 09) with Croston/TSB as a sanity check, not from a sales-history model."""),
    ("code", SETUP),
    ("code", """from scops import ml_forecast as M, forecasting as F
sku = pd.read_csv(DATA + 'sku_master.csv')
sales = pd.read_csv(DATA + 'daily_sales.csv', parse_dates=['date'])
sales['demand'] = sales.units_sold + sales.lost_sales_units
sales = sales[sales.sku_id.isin(sku[sku.domain.isin(['confectionery', 'fmcg', 'cosmetics'])].sku_id)]
wl = (sales.groupby(['sku_id', pd.Grouper(key='date', freq='W-MON', label='left', closed='left')])
      .agg(units=('demand', 'sum'), promo_days=('promo_flag', 'sum')).reset_index().rename(columns={'date': 'week'}))
feat = M.build_features(wl, sku, horizon=4)
test_start = feat.week.max() - pd.Timedelta(weeks=11)
train, test = feat[feat.week < test_start], feat[feat.week >= test_start]
print(f'train {len(train):,} rows, test {len(test):,} rows (last 12 weeks)')"""),
    ("code", """%%time
search = M.tune_gbm(train, n_iter=12)
print('best params', search.best_params_)
pd.DataFrame(search.cv_results_)[['params', 'mean_test_score', 'std_test_score']].sort_values('mean_test_score', ascending=False).head(5)"""),
    ("code", """test = test.copy()
test['gbm'] = M.predict_units(search.best_estimator_, test)
test['ma4'] = test.level * test.roll_mean_4  # 4-week moving average known at forecast time (rescaled back to units)
dom = test.sku_id.map(sku.set_index('sku_id').domain)
for name, part in [('all consumer', test)] + list(test.groupby(dom)):
    print(f"{name:13s} accuracy  4wk-avg {F.accuracy(part.units, part.ma4):.1%}   GBM {F.accuracy(part.units, part.gbm):.1%}   bias GBM {F.bias(part.units, part.gbm):+.1%}")"""),
    ("md", "### Fair comparison with the classical winner\nSame 12 weeks, the classical method chosen per SKU in notebook 03, re-fitted every 4 weeks (3 origins × 4 weeks)."),
    ("code", """sel = pd.read_csv(OUT + 'forecast_method_selection.csv').set_index('sku_id')
weekly = F.to_weekly(sales, 'demand')
cl = []
for s in weekly.columns:
    bt = F.rolling_backtest(weekly[s].values, sel.best_method[s], h=4, n_origins=3)
    cl.append({'sku_id': s, 'actual': bt.actual.sum(), 'abs_err': bt.abs_err.sum()})
cl = pd.DataFrame(cl).merge(sku[['sku_id', 'domain']], on='sku_id')
cc = cl[cl.domain.isin(['confectionery', 'fmcg', 'cosmetics'])]
gb = test
print(f"consumer accuracy, last 12 weeks: classical-matched {1 - cc.abs_err.sum() / cc.actual.sum():.1%}  |  GBM {F.accuracy(gb.units, gb.gbm):.1%}")"""),
    ("code", """from sklearn.inspection import permutation_importance
sample = test.sample(min(3000, len(test)), random_state=0)
pi = permutation_importance(search.best_estimator_, sample[M.FEATURES], sample.target, n_repeats=5, random_state=0, scoring='neg_mean_absolute_error')
pd.Series(pi.importances_mean, M.FEATURES).sort_values().plot(kind='barh', figsize=(7, 5), title='Permutation importance (MAE increase)');"""),
    ("md", "## Quantile forecasts → safety stock\nIf the P10–P90 band covers ~80% of actuals, the intervals are calibrated and P90 − P50 can replace z·σ in the safety-stock formula."),
    ("code", """qm = M.fit_quantiles(train, search.best_params_)
for q, m in qm.items():
    test[f'p{int(q * 100)}'] = M.predict_units(m, test)
cov = M.interval_coverage(test.units, test.p10, test.p90)
print(f'P10-P90 coverage on the test window: {cov:.1%} (target 80%)')
s = test[test.sku_id == test.groupby('sku_id').units.sum().idxmax()]
plt.fill_between(s.week, s.p10, s.p90, alpha=.25, label='P10-P90'); plt.plot(s.week, s.units, 'k.-', label='actual'); plt.plot(s.week, s.p50, label='P50')
plt.title(f'{s.sku_id.iloc[0]}: 4-week-ahead quantile forecast'); plt.legend();"""),
    ("md", "If coverage comes in under 80%, the bands are too narrow for this period (the test window includes the year-end peak). The usual fix is conformal calibration: measure coverage on a recent hold-out and widen the band by the factor that restores 80%, before the bands drive safety stock."),
    ("code", """test[['sku_id', 'week', 'units', 'ma4', 'gbm', 'p10', 'p50', 'p90']].to_csv(OUT + 'gbm_quantile_forecasts.csv', index=False)"""),
]

NOTEBOOKS["05_transformer_forecasting"] = [
    ("md", """# 05 · Transformer forecaster, tuning and model optimisation
A small Transformer encoder (`src/scops/transformer.py`) trained on every consumer SKU at once:
- input: 26 weeks of scaled demand, promo days, week-of-year (sin/cos), plus a category embedding
- output: the next 8 weeks at P10 / P50 / P90 (pinball loss), in one shot
- training: AdamW, cosine LR, gradient clipping, early stopping on a time-ordered validation tail

Then: a small hyper-parameter sweep, a comparison with Holt-Winters on the same 8 held-out weeks, and post-training
**int8 dynamic quantisation** to see the size / speed / accuracy trade-off."""),
    ("code", SETUP),
    ("code", """import torch, time
from scops import transformer as T, forecasting as F
torch.set_num_threads(4)
sku = pd.read_csv(DATA + 'sku_master.csv')
sales = pd.read_csv(DATA + 'daily_sales.csv', parse_dates=['date'])
sales['demand'] = sales.units_sold + sales.lost_sales_units
cons = sku[sku.domain.isin(['confectionery', 'fmcg', 'cosmetics'])].reset_index(drop=True)
grp = pd.Grouper(key='date', freq='W-MON', label='left', closed='left')
w = sales[sales.sku_id.isin(cons.sku_id)].groupby([grp, 'sku_id']).agg(u=('demand', 'sum'), p=('promo_flag', 'sum')).unstack('sku_id')
w = w.iloc[1:-1]  # drop partial first/last weeks
units, promo = w['u'][cons.sku_id].T.values.astype(float), w['p'][cons.sku_id].T.values.astype(float)
woy = w.index.isocalendar().week.values.astype(float)
cats = cons.category.astype('category').cat.codes.values
CTX, H = 26, 8
T_all = units.shape[1]
print(units.shape, 'SKUs x weeks; hold out the last', H)"""),
    ("code", """X, Y, C, S = T.make_windows(units[:, :T_all - H], promo[:, :T_all - H], woy[:T_all - H], cats, CTX, H, stride=1)
# test: one window per SKU whose forecast covers exactly the last H weeks
Xt, Yt, Ct, St = T.make_windows(units[:, T_all - H - CTX:], promo[:, T_all - H - CTX:], woy[T_all - H - CTX:], cats, CTX, H, stride=1)
print('train windows', len(X), ' test windows', len(Xt))"""),
    ("md", "## Small hyper-parameter sweep\nModel width and learning rate, judged on validation pinball loss (never on the test weeks)."),
    ("code", """%%time
results = []
for d_model, lr in [(16, 3e-3), (32, 2e-3), (48, 1e-3)]:
    torch.manual_seed(0)
    m = T.DemandTransformer(n_cats=int(cats.max()) + 1, d_model=d_model, context=CTX, horizon=H)
    hist = T.train(m, X, Y, C, epochs=12, lr=lr, verbose=False)
    results.append({'d_model': d_model, 'lr': lr, 'params': T.n_params(m), 'best_val_loss': min(h['val_loss'] for h in hist), 'model': m, 'hist': hist})
sweep = pd.DataFrame(results)
sweep[['d_model', 'lr', 'params', 'best_val_loss']]"""),
    ("code", """best = sweep.loc[sweep.best_val_loss.idxmin()]
model = best['model']
pd.DataFrame(best['hist']).plot(x='epoch', y=['train_loss', 'val_loss'], title=f"Learning curve (d_model={best['d_model']})");"""),
    ("md", "## Test: last 8 weeks vs Holt-Winters and the 4-week average"),
    ("code", """pred = T.predict(model, Xt, Ct, St)  # (n_sku, H, 3)
actual = units[:, -H:]
hw = np.array([np.maximum(F.holt_winters(units[i, :-H], H), 0) for i in range(len(units))])
ma = np.repeat(units[:, -H - 4:-H].mean(1, keepdims=True), H, axis=1)
scores = pd.Series({'4-week average': F.accuracy(actual, ma), 'Holt-Winters': F.accuracy(actual, hw),
                    'Transformer P50': F.accuracy(actual, pred[..., 1]),
                    'Ensemble (HW + Transformer)': F.accuracy(actual, (hw + pred[..., 1]) / 2)})
cov = ((actual >= pred[..., 0]) & (actual <= pred[..., 2])).mean()
print(f'8-week-ahead accuracy (1 - WAPE), {len(units)} consumer SKUs'); print(scores.map('{:.1%}'.format))
print(f'P10-P90 coverage: {cov:.1%} (target 80%)')"""),
    ("code", """i = actual.sum(1).argmax()
x = np.arange(T_all - 30, T_all)
plt.plot(x, units[i, -30:], 'k.-', label='actual')
xf = np.arange(T_all - H, T_all)
plt.fill_between(xf, pred[i, :, 0], pred[i, :, 2], alpha=.25, label='Transformer P10-P90')
plt.plot(xf, pred[i, :, 1], label='Transformer P50'); plt.plot(xf, hw[i], '--', label='Holt-Winters')
plt.title(f'{cons.sku_id[i]} ({cons.category[i]})'); plt.legend();"""),
    ("md", "## Optimisation for deployment: int8 dynamic quantisation\nA forecaster that re-runs nightly for thousands of SKUs on a CPU box benefits from a smaller, faster model."),
    ("code", """import io
def size_kb(m):
    buf = io.BytesIO(); torch.save(m.state_dict(), buf); return buf.tell() / 1024
def latency_ms(m, reps=20):
    with torch.no_grad():
        m(Xt, Ct); t0 = time.perf_counter()
        for _ in range(reps): m(Xt, Ct)
    return (time.perf_counter() - t0) / reps * 1000
qmodel = T.dynamic_quantize(model)
qpred = T.predict(qmodel, Xt, Ct, St)
pd.DataFrame({'fp32': [size_kb(model), latency_ms(model), F.accuracy(actual, pred[..., 1])],
              'int8 dynamic': [size_kb(qmodel), latency_ms(qmodel), F.accuracy(actual, qpred[..., 1])]},
             index=['size_kb', 'latency_ms_per_batch', 'accuracy'])"""),
    ("md", """## Reading the result
- On ~2.5 years of weekly history a small Transformer is competitive with a well-specified Holt-Winters, and the
  ensemble is usually the safest choice. Transformers earn their keep with more series, more covariates
  (price, distribution, weather, marketing) and longer history, not on 130 SKUs.
- The quantile head gives a demand range directly, which is what inventory planning needs. Here the P10–P90 band
  covers fewer than 80% of actuals (the hold-out is the year-end peak), so calibrate it on a recent hold-out before it
  drives safety stock.
- Quantisation shrinks the linear layers with negligible accuracy loss; worth it only at scale."""),
    ("code", """out = pd.DataFrame({'sku_id': np.repeat(cons.sku_id.values, H), 'week_ahead': np.tile(np.arange(1, H + 1), len(cons)),
                    'actual': actual.ravel(), 'p10': pred[..., 0].ravel(), 'p50': pred[..., 1].ravel(), 'p90': pred[..., 2].ravel(),
                    'holt_winters': hw.ravel()})
out.to_csv(OUT + 'transformer_forecasts.csv', index=False)"""),
]

NOTEBOOKS["06_inventory_policy_expiry"] = [
    ("md", """# 06 · Inventory policy: safety stock, reorder points, EOQ and expiry
Turns forecasts and lead times into numbers the warehouse can act on: **when to reorder, how much, and which batches
are at risk of expiring** before they sell."""),
    ("code", SETUP),
    ("code", """from scops import inventory as I, forecasting as F
sku = pd.read_csv(DATA + 'sku_master.csv').set_index('sku_id')
sales = pd.read_csv(DATA + 'daily_sales.csv', parse_dates=['date'])
pos = pd.read_csv(DATA + 'purchase_orders.csv', parse_dates=['po_date', 'promised_date', 'received_date'])
seg = pd.read_csv(OUT + 'sku_segmentation_and_slotting.csv', index_col=0)
recent = sales[sales.date > sales.date.max() - pd.Timedelta(days=182)].sort_values('date').copy()
recent['demand'] = recent.units_sold + recent.lost_sales_units
# Safety stock should cover forecast error, not total demand swings (seasonality is in the forecast already).
# Proxy: error of a trailing 28-day average forecast, per SKU.
recent['fcst'] = recent.groupby('sku_id').demand.transform(lambda x: x.shift(1).rolling(28).mean())
recent['err'] = recent.demand - recent.fcst
d = recent.groupby('sku_id').agg(mean=('demand', 'mean'), std=('err', 'std'))
lt = pos[pos.po_date >= '2025-01-01'].groupby('sku_id').lead_time_days.agg(['mean', 'std'])"""),
    ("code", """ORDER_COST, HOLD = 1500, 0.24   # INR per PO (admin + inbound handling); annual carrying rate
rows = []
for s in seg.index:
    m = sku.loc[s]; sl = I.service_level_for(seg.segment[s])
    ss = I.safety_stock(sl, d['mean'][s], d['std'][s], lt['mean'][s], lt['std'][s])
    q = I.round_to_case(I.eoq(d['mean'][s] * 365, ORDER_COST, m.unit_cost_inr, HOLD), int(m.case_pack))
    # shelf-life cap: never order more than ~1/3 of shelf life worth of demand
    q_cap = I.round_to_case(d['mean'][s] * m.shelf_life_days / 3, int(m.case_pack))
    rows.append({'sku_id': s, 'segment': seg.segment[s], 'service_level': sl, 'daily_demand': d['mean'][s], 'lt_days': lt['mean'][s],
                 'safety_stock': ss, 'reorder_point': I.reorder_point(d['mean'][s], lt['mean'][s], ss),
                 'eoq_cases_rounded': q, 'order_qty': min(q, q_cap), 'shelf_life_capped': q > q_cap,
                 'ss_value_inr': ss * m.unit_cost_inr})
pol = pd.DataFrame(rows).set_index('sku_id')
print(f"Safety-stock investment: INR {pol.ss_value_inr.sum() / 1e5:,.1f} lakh across {len(pol)} SKUs; "
      f"{pol.shelf_life_capped.sum()} SKUs have EOQ capped by shelf life")
pol.groupby(pol.segment.str[0]).agg(skus=('segment', 'size'), service=('service_level', 'mean'), ss_value_lakh=('ss_value_inr', lambda v: v.sum() / 1e5))"""),
    ("md", "## Does the policy hold up? Simulate it on the last 6 months of actual demand\nCompare the computed (s, Q) policy with a 'reorder when below 2 weeks of average sales' rule of thumb."),
    ("code", """sim = []
for s in pol.sort_values('ss_value_inr', ascending=False).index[:25]:
    dem = recent[recent.sku_id == s].sort_values('date')
    dem = (dem.units_sold + dem.lost_sales_units).values
    L = int(round(pol.lt_days[s]))
    p = I.simulate_sq(dem, pol.reorder_point[s], pol.order_qty[s], L)
    r = I.simulate_sq(dem, 14 * pol.daily_demand[s], pol.order_qty[s], L)
    sim.append({'sku_id': s, 'policy_fill': p['fill_rate'], 'thumb_fill': r['fill_rate'], 'policy_inv': p['avg_on_hand'], 'thumb_inv': r['avg_on_hand']})
sim = pd.DataFrame(sim)
print(f"fill rate: rule-of-thumb {sim.thumb_fill.mean():.1%} -> policy {sim.policy_fill.mean():.1%};  "
      f"avg stock {sim.thumb_inv.sum():,.0f} -> {sim.policy_inv.sum():,.0f} units")
sim.head()"""),
    ("md", "## Service level vs inventory: the trade-off curve leadership should choose from"),
    ("code", """s0 = pol.index[0]; dem = recent[recent.sku_id == s0]; dem = (dem.units_sold + dem.lost_sales_units).values
curve = []
for sl in [.85, .9, .95, .97, .98, .99, .995]:
    ss = I.safety_stock(sl, d['mean'][s0], d['std'][s0], lt['mean'][s0], lt['std'][s0])
    r = I.simulate_sq(dem, I.reorder_point(d['mean'][s0], lt['mean'][s0], ss), pol.order_qty[s0], int(round(lt['mean'][s0])))
    curve.append((sl, r['fill_rate'], r['avg_on_hand']))
curve = pd.DataFrame(curve, columns=['target_csl', 'fill_rate', 'avg_on_hand'])
plt.plot(curve.avg_on_hand, curve.fill_rate, 'o-');
for _, c in curve.iterrows(): plt.annotate(f"{c.target_csl:.1%}", (c.avg_on_hand, c.fill_rate))
plt.xlabel('average units on hand'); plt.ylabel('simulated fill rate'); plt.title(f'{s0}: service vs stock');"""),
    ("md", """## Monte Carlo reorder points: checking the formula
The formula assumes lead-time demand is normally distributed. That breaks for intermittent cosmetics shades, festive gift
boxes and suppliers with occasional long delays. The Monte Carlo version makes no such assumption: for each SKU it
draws a lead time from the real 2025 PO history, adds that many resampled forecast errors to expected demand, repeats
10,000 times, and takes the service-level percentile (`scops.inventory.mc_reorder_point`)."""),
    ("code", """mc_rows = []
errs = recent.dropna(subset=['err']).groupby('sku_id').err.apply(np.array)
lts = pos[pos.po_date >= '2025-01-01'].groupby('sku_id').lead_time_days.apply(np.array)
for s in pol.index:
    mc = I.mc_reorder_point(d['mean'][s], errs[s], lts[s], pol.service_level[s])
    mc_rows.append({'sku_id': s, 'rop_formula': pol.reorder_point[s], 'rop_mc': mc['rop'],
                    'ss_formula': pol.safety_stock[s], 'ss_mc': mc['safety_stock']})
mc = pd.DataFrame(mc_rows).set_index('sku_id')
mc['rop_gap_pct'] = mc.rop_mc / mc.rop_formula - 1
patt = pd.read_csv(OUT + 'forecast_method_selection.csv').set_index('sku_id')[['pattern', 'domain']]
mc = mc.join(patt)
mc.groupby(['domain', 'pattern']).agg(skus=('rop_mc', 'size'), median_gap=('rop_gap_pct', 'median'),
                                      max_gap=('rop_gap_pct', 'max')).style.format({'median_gap': '{:+.1%}', 'max_gap': '{:+.1%}'})"""),
    ("code", """fig, ax = plt.subplots(figsize=(8, 5))
for p, g in mc.groupby('pattern'):
    ax.scatter(g.rop_formula, g.rop_mc, label=p, alpha=.7)
lim = [mc[['rop_formula', 'rop_mc']].min().min(), mc[['rop_formula', 'rop_mc']].max().max()]
ax.plot(lim, lim, 'k--', lw=.8); ax.set(xscale='log', yscale='log', xlabel='ROP: normal formula', ylabel='ROP: Monte Carlo',
                                       title='Above the line = the formula under-protects'); ax.legend();"""),
    ("md", "### Which one holds service? Replay both on the actual last 6 months\nThe 20 SKUs where the two methods disagree most, using the same order quantity, so only the reorder point differs."),
    ("code", """cmp = []
for s in mc.rop_gap_pct.abs().sort_values(ascending=False).index[:20]:
    dem = recent[recent.sku_id == s].demand.values
    L = int(round(pol.lt_days[s]))
    f = I.simulate_sq(dem, mc.rop_formula[s], pol.order_qty[s], L)
    m = I.simulate_sq(dem, mc.rop_mc[s], pol.order_qty[s], L)
    cmp.append({'sku_id': s, 'pattern': mc.pattern[s], 'gap': mc.rop_gap_pct[s], 'fill_formula': f['fill_rate'], 'fill_mc': m['fill_rate'],
                'stock_formula': f['avg_on_hand'], 'stock_mc': m['avg_on_hand'], 'target': pol.service_level[s]})
cmp = pd.DataFrame(cmp)
print(f"fill rate  formula {cmp.fill_formula.mean():.1%}  vs  Monte Carlo {cmp.fill_mc.mean():.1%}   "
      f"(avg stock {cmp.stock_formula.sum():,.0f} vs {cmp.stock_mc.sum():,.0f} units)")
cmp['smooth'] = np.where(cmp.pattern == 'smooth', 'smooth', 'intermittent / lumpy / erratic')
cmp['formula_misses_target'] = cmp.fill_formula < cmp.target
cmp.groupby('smooth').agg(skus=('sku_id', 'size'), target=('target', 'mean'), fill_formula=('fill_formula', 'mean'), fill_mc=('fill_mc', 'mean'),
                          formula_misses=('formula_misses_target', 'sum'), extra_stock_mc=('stock_mc', 'sum'))   .assign(extra_stock_mc=lambda x: x.extra_stock_mc / cmp.groupby('smooth').stock_formula.sum() - 1).round(3)"""),
    ("md", """**What it shows:** forecast errors here are right-skewed (promo and festive spikes) and deliveries are sometimes late,
so Monte Carlo puts the ROP above the formula almost everywhere. It only *matters* where the formula fails its
service target, which is the intermittent and lumpy SKUs (only 3 in this top-20 sample, so widen the sample before
relying on it). On smooth SKUs the formula already meets the target fill
rate, and Monte Carlo just adds stock.

**Policy:** keep the formula for smooth SKUs; use the Monte Carlo ROP for intermittent, lumpy and erratic SKUs and for
import lead times. The replay is in-sample (the same 6 months the inputs came from), so re-check it on the next
quarter's actuals before switching."""),
    ("md", "## Expiry risk (FEFO projection)\nConsume batches earliest-expiry-first at the current sales rate; anything left at expiry minus the customer's minimum remaining shelf life is at risk. Modern trade and quick-commerce often reject stock below ~60–70% remaining life."),
    ("code", """b = pd.read_csv(DATA + 'inventory_batches.csv', parse_dates=['mfg_date', 'expiry_date'])
rate = d['mean']
risk = I.expiry_risk(b, rate, '2025-12-31', min_rsl_days=30).merge(sku[['category', 'unit_cost_inr', 'shelf_life_days']].reset_index(), on='sku_id')
risk['at_risk_inr'] = risk.at_risk_units * risk.unit_cost_inr
print(f"At-risk stock: {risk.at_risk_units.sum():,} units, INR {risk.at_risk_inr.sum() / 1e5:,.1f} lakh")
risk.groupby('category').at_risk_inr.sum().sort_values(ascending=False).head(8).div(1e5).plot(kind='barh', title='At-risk value by category (INR lakh)');"""),
    ("code", """act = risk[risk.at_risk_units > 0].sort_values('at_risk_inr', ascending=False)
act['action'] = np.where(act.days_to_expiry < 0, 'expired: quarantine and write off', np.where(act.days_to_expiry < 45, 'liquidate / staff sale / donate', np.where(act.days_to_expiry < 120, 'promo or push to GT & quick-commerce', 'transfer to faster DC')))
act[['batch_id', 'sku_id', 'category', 'days_to_expiry', 'at_risk_units', 'at_risk_inr', 'action']].head(10)"""),
    ("code", "pol.join(seg[['category']]).to_csv(OUT + 'inventory_policy.csv'); act.to_csv(OUT + 'expiry_actions.csv', index=False)"),
]

NOTEBOOKS["07_supplier_scorecard"] = [
    ("md", """# 07 · Supplier and delivery-partner scorecard
Score each supplier on on-time, in-full, lead-time level and **variability**, and quality. Then test a routing rule
out of sample: score on 2023–24 purchase orders, check whether the top-scored suppliers really performed better in 2025."""),
    ("code", SETUP),
    ("code", """from scops import scoring as S
pos = pd.read_csv(DATA + 'purchase_orders.csv', parse_dates=['po_date', 'promised_date', 'received_date'])
sup = pd.read_csv(DATA + 'suppliers.csv')
card = S.supplier_scorecard(pos, sup)
card[['domain', 'origin', 'pos', 'otif_rate', 'lt_mean', 'lt_cv', 'reject_rate', 'score', 'tier']].head(12)"""),
    ("code", """fig, ax = plt.subplots(1, 2, figsize=(13, 4))
for t, g in card.groupby('tier', observed=True):
    ax[0].scatter(g.lt_cv, g.on_time_rate, s=g.pos / 5, label=t, alpha=.7)
ax[0].set(xlabel='lead-time CV', ylabel='on-time rate', title='Reliability map (bubble = PO count)'); ax[0].legend()
pos.merge(sup[['supplier_id', 'origin']], on='supplier_id').boxplot(column='lead_time_days', by='origin', ax=ax[1]); ax[1].set_title('Lead time by origin'); fig.suptitle('');"""),
    ("md", "## Out-of-sample check\nIf the score means anything, suppliers scored A on past data should deliver on time more often in the next year."),
    ("code", """past, future = pos[pos.po_date < '2025-01-01'], pos[pos.po_date >= '2025-01-01']
card_past = S.supplier_scorecard(past, sup)
fut = future.groupby('supplier_id').agg(on_time_2025=('on_time', 'mean'), lt_sd_2025=('lead_time_days', 'std'))
check = card_past[['tier', 'score']].join(fut)
display(check.groupby('tier', observed=True)[['on_time_2025', 'lt_sd_2025']].mean())
print('rank correlation score vs 2025 on-time:', round(check.score.corr(check.on_time_2025, method='spearman'), 2))"""),
    ("md", "## Routing rule: urgent small orders to the most reliable supplier\nBulk replenishment stays with the regular, cheaper supplier. Urgent top-ups (≤ 50 cases, e.g. a promo or peak spike) go to the supplier with the best on-time rate and most stable lead time in that domain."),
    ("code", """rows = []
for dom, g in card_past.join(sup.set_index('supplier_id')[['domain']], rsuffix='_s').groupby('domain'):
    best = S.route_order(20, True, g, regular_supplier=g.index[-1])
    f = future[future.supplier_id.isin(g.index)]
    rows.append({'domain': dom, 'routed_to': best, 'on_time_routed': f[f.supplier_id == best].on_time.mean(),
                 'on_time_any': f.on_time.mean(), 'lt_sd_routed': f[f.supplier_id == best].lead_time_days.std(),
                 'lt_sd_any': f.lead_time_days.std()})
pd.DataFrame(rows)"""),
    ("code", "card.to_csv(OUT + 'supplier_scorecard.csv')"),
]

NOTEBOOKS["08_dc_network_design"] = [
    ("md", """# 08 · Distribution network design (capacitated facility location)
How many distribution centres, where, and which cities does each serve? A mixed-integer programme trades DC fixed
cost (rent, staff, systems) against outbound freight. Solved with PuLP + HiGHS."""),
    ("code", SETUP),
    ("code", """from scops import network as N
sites = pd.read_csv(DATA + 'dc_candidate_sites.csv'); dem = pd.read_csv(DATA + 'demand_nodes.csv')
cog = N.centre_of_gravity(dem)
print('Demand centre of gravity: lat %.2f, lon %.2f  (a starting point only; it ignores roads, rents and labour)' % cog)
sites"""),
    ("code", """runs = []
print(f"total demand {dem.annual_cases.sum():,} cases vs largest site {sites.capacity_cases_yr.max():,}")
for k in range(1, 6):
    try:
        r = N.facility_location(sites, dem, n_sites=k)
    except RuntimeError:
        print(f'{k} DC(s): infeasible, not enough capacity'); continue
    runs.append({'dcs': k, 'open': ', '.join(r['open']), 'fixed_cr': r['fixed_cost'] / 1e7, 'freight_cr': r['freight_cost'] / 1e7,
                 'total_cr': r['total_cost'] / 1e7, 'avg_km_per_case': r['avg_km_per_case']})
runs = pd.DataFrame(runs); runs"""),
    ("code", """ax = runs.plot(x='dcs', y=['fixed_cr', 'freight_cr', 'total_cr'], marker='o', title='Cost vs number of DCs (INR crore / year)')
ax.set_xlabel('number of DCs (best sites for each count)');"""),
    ("md", "## Sensitivity: freight rates rise 40% (diesel, peak season)\nHigher freight pushes toward more, closer DCs. Run this before signing a lease."),
    ("code", """best = N.facility_location(sites, dem)
hi = N.facility_location(sites, dem, cost_per_case_km=0.03 * 1.4)
print('base     :', best['open'], f"INR {best['total_cost'] / 1e7:.2f} cr")
print('freight+40%:', hi['open'], f"INR {hi['total_cost'] / 1e7:.2f} cr")"""),
    ("code", """a = best['assignments']
fig, ax = plt.subplots(figsize=(7, 8))
coords = dem.set_index('city')[['lat', 'lon']]; sc = sites.set_index('city')
for _, r in a.iterrows():
    ax.plot([sc.lon[r.dc], coords.lon[r.city]], [sc.lat[r.dc], coords.lat[r.city]], c='grey', lw=.8 + 2 * r.share)
ax.scatter(dem.lon, dem.lat, s=dem.annual_cases / 800, alpha=.5, label='demand (cases)')
ax.scatter(sc.loc[best['open']].lon, sc.loc[best['open']].lat, marker='s', s=180, c='crimson', label='open DC')
ax.scatter(cog[1], cog[0], marker='*', s=250, c='gold', edgecolor='k', label='centre of gravity')
for c, r in coords.iterrows(): ax.annotate(c, (r.lon, r.lat), fontsize=7)
ax.set(title='Optimal network, base case', xlabel='lon', ylabel='lat'); ax.legend(loc='lower left');"""),
    ("md", "## Sizing the DC\nRough sizing for the busiest site from peak-week throughput: pallets on hand at target days of cover, rack positions and floor area."),
    ("code", """busiest = a.groupby('dc').cases.sum().idxmax(); yearly = a.groupby('dc').cases.sum().max()
peak_week = yearly / 52 * 1.9            # festive peak multiple seen in notebook 01
cover_days, cases_per_pallet, util = 21, 60, 0.85
pallets = np.ceil(peak_week / 7 * cover_days / cases_per_pallet / util)
area = pallets / 4 * 1.2 * 1.0 * 2.2 + 0.35 * pallets / 4 * 1.2  # 4-high selective racking + aisles, plus ~35% for dock/staging/office
print(f'{busiest}: {yearly:,.0f} cases/yr, peak {peak_week:,.0f} cases/week -> ~{pallets:,.0f} pallet positions, ~{area * 10.76:,.0f} sq ft')"""),
    ("code", "runs.to_csv(OUT + 'network_scenarios.csv', index=False); a.to_csv(OUT + 'network_assignments.csv', index=False)"),
]

NOTEBOOKS["09_it_asset_rightsizing"] = [
    ("md", """# 09 · IT / data-centre asset right-sizing and rotation
Six months of daily telemetry for 140 lab and data-centre assets. Find servers, storage and switches that are idle or
'zombie' (powered, supported, unused), estimate what they cost to keep running, and compare buying new kit
against rotating reclaimed kit to new projects. Flags are **candidates**: every one is confirmed with the asset owner."""),
    ("code", SETUP),
    ("code", """from scops import scoring as S
tel = pd.read_csv(DATA + 'it_asset_telemetry.csv', parse_dates=['date'])
rs = S.asset_rightsizing(tel)
print(rs.flag.value_counts().to_dict())
rs.groupby('flag').agg(assets=('asset_id', 'size'), cpu_p95=('cpu_p95', 'median'), logins=('logins_per_day', 'median'),
                       run_cost_lakh=('avoidable_run_cost_inr', lambda v: v.sum() / 1e5))"""),
    ("code", """fig, ax = plt.subplots(figsize=(9, 5))
for f, g in rs.groupby('flag'):
    ax.scatter(g.cpu_p95, g.logins_per_day, label=f, alpha=.7)
ax.axvline(25, ls='--', c='grey'); ax.set(xlabel='CPU p95 %', ylabel='logins / day', xscale='linear', title='Utilisation map'); ax.legend();"""),
    ("code", """# The same daily pattern as an ETL check would see it: weekday vs weekend CPU per flag
tel.merge(rs[['asset_id', 'flag']]).assign(weekend=lambda x: x.date.dt.dayofweek >= 5).groupby(['flag', 'weekend']).cpu_util_pct.mean().unstack()"""),
    ("md", "## Buy vs rotate\nNew project requests are first matched to reclaimed kit of the same type (assuming owners release ~70% of flagged assets after review). Only the shortfall is purchased. Unit prices are illustrative."),
    ("code", """unit_price = {'rack_server': 900000, 'storage_node': 3200000, 'switch': 750000, 'gpu_server': 4500000}  # illustrative INR
requests = pd.Series({'rack_server': 60, 'storage_node': 14, 'switch': 16, 'gpu_server': 10}, name='requested')  # next FY project asks
APPROVAL = 0.7   # share of flagged assets owners actually release after review
reclaim = np.floor(rs[rs.flag != 'keep'].asset_type.value_counts() * APPROVAL).rename('reclaimable')
plan = pd.concat([requests, reclaim], axis=1).fillna(0)
plan['rotate'] = plan[['requested', 'reclaimable']].min(axis=1); plan['buy'] = plan.requested - plan.rotate
plan['capex_full_buy_cr'] = plan.requested * plan.index.map(unit_price) / 1e7
plan['capex_rotation_cr'] = plan.buy * plan.index.map(unit_price) / 1e7
display(plan)
print(f"CapEx: full purchase INR {plan.capex_full_buy_cr.sum():.2f} cr -> rotation plan INR {plan.capex_rotation_cr.sum():.2f} cr "
      f"({1 - plan.capex_rotation_cr.sum() / plan.capex_full_buy_cr.sum():.0%} lower)")"""),
    ("code", """by_pl = rs.groupby('product_line').agg(assets=('asset_id', 'size'), flagged=('flag', lambda f: (f != 'keep').sum()),
                                      avoidable_lakh=('avoidable_run_cost_inr', lambda v: v.sum() / 1e5))
by_pl['flag_rate'] = by_pl.flagged / by_pl.assets; by_pl"""),
    ("code", "rs.to_csv(OUT + 'it_asset_flags.csv', index=False); plan.to_csv(OUT + 'it_rotation_plan.csv')"),
]

NOTEBOOKS["10_experiments_and_stats"] = [
    ("md", """# 10 · Experiments and statistics for ops decisions
A/B test on a catalogue page, bootstrap intervals for skewed order values, sample-size planning, and why a naive
promo-lift read overstates the effect."""),
    ("code", SETUP),
    ("code", """from scops import experiments as E
ab = pd.read_csv(DATA + 'ab_test_sessions.csv')
g = ab.groupby('variant').agg(sessions=('session_id', 'size'), catalogue_view=('saw_catalogue', 'mean'), conversion=('converted', 'mean'),
                              aov=('order_value_inr', lambda v: v[v > 0].mean()))
g"""),
    ("code", """c, t = ab[ab.variant == 'control'], ab[ab.variant == 'treatment']
for metric in ['saw_catalogue', 'converted']:
    r = E.two_proportion_ztest(c[metric].sum(), len(c), t[metric].sum(), len(t))
    print(f"{metric:14s} {r['p_control']:.2%} -> {r['p_treatment']:.2%}  rel lift {r['rel_lift']:+.1%}  p={r['p_value']:.2g}  "
          f"95% CI abs [{r['ci95'][0]:+.2%}, {r['ci95'][1]:+.2%}]")
aov = E.bootstrap_ci(c.order_value_inr[c.converted == 1].values, t.order_value_inr[t.converted == 1].values)
print(f"AOV difference INR {aov['diff']:+.0f}, 95% bootstrap CI [{aov['ci95'][0]:+.0f}, {aov['ci95'][1]:+.0f}]  -> no evidence AOV changed")"""),
    ("code", """# segment check: is the lift consistent across devices? (guard against Simpson's paradox)
ab.groupby(['device', 'variant']).converted.mean().unstack().assign(rel_lift=lambda x: x.treatment / x.control - 1)"""),
    ("md", "## How long should the next test run?"),
    ("code", """mde = [0.05, 0.10, 0.15, 0.20, 0.30]
n = [E.sample_size_proportions(c.converted.mean(), m) for m in mde]
pd.DataFrame({'relative_MDE': mde, 'sessions_per_arm': n, 'days_at_2000_sessions_per_day': np.ceil(np.array(n) * 2 / 2000)})"""),
    ("md", "## Promo lift: naive vs baseline-adjusted\nPromos are scheduled into high-demand periods, so comparing promo days with all other days mixes the promo effect with seasonality."),
    ("code", """sales = pd.read_csv(DATA + 'daily_sales.csv', parse_dates=['date'])
sku = pd.read_csv(DATA + 'sku_master.csv')
x = sales.merge(sku[['sku_id', 'domain']])
x = x[x.domain == 'confectionery'].copy()
x['demand'] = x.units_sold + x.lost_sales_units
naive = E.promo_uplift(x.demand, x.promo_flag)
# baseline: same SKU, same ISO week of year, same weekday, non-promo days
x['woy'] = x.date.dt.isocalendar().week.values; x['dow'] = x.date.dt.dayofweek
base = x[x.promo_flag == 0].groupby(['sku_id', 'woy', 'dow']).demand.mean().rename('baseline')
p = x[x.promo_flag == 1].join(base, on=['sku_id', 'woy', 'dow']).dropna()
adj = (p.demand / p.baseline).median() - 1
print(f"naive lift (promo vs all other days): {naive['lift']:+.0%}   baseline-matched lift: {adj:+.0%}")"""),
    ("code", """from scipy import stats
# Is the matched lift significant? Wilcoxon signed-rank on promo vs matched-baseline pairs
w = stats.wilcoxon(p.demand, p.baseline)
print(f'pairs={len(p):,}  Wilcoxon p={w.pvalue:.2g}')
(p.demand / p.baseline).clip(upper=4).hist(bins=50); plt.title('Promo day demand / matched baseline');"""),
]


def build(selected=None):
    ep = ExecutePreprocessor(timeout=1800, kernel_name="python3")
    (ROOT / "outputs").mkdir(exist_ok=True)
    for name, cells in NOTEBOOKS.items():
        if selected and not name.startswith(selected):
            continue
        nb = nbf.v4.new_notebook()
        nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
        nb.cells = [nbf.v4.new_markdown_cell(s) if t == "md" else nbf.v4.new_code_cell(s) for t, s in cells]
        print("executing", name, flush=True)
        ep.preprocess(nb, {"metadata": {"path": str(NB)}})
        nbf.write(nb, NB / f"{name}.ipynb")


if __name__ == "__main__":
    build(sys.argv[1] if len(sys.argv) > 1 else None)
