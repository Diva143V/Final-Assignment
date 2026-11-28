"""Build DiwakarVenkat.ipynb by genuinely executing every code cell and capturing live outputs/plots."""

import base64
import contextlib
import io
import json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

cells = []
exec_namespace = {}
code_counter = 0


def add_md(text):
    cells.append({
        "cell_type": "markdown",
        "metadata": {},
        "source": [line + "\n" for line in text.split("\n")],
    })


def add_and_run_code(code):
    """Execute code in shared notebook namespace, capturing real stdout and matplotlib PNGs."""
    global code_counter
    code_counter += 1
    captured_outputs = []
    stdout_buf = io.StringIO()

    def _capture_show(*_args, **_kwargs):
        fig = plt.gcf()
        img_buf = io.BytesIO()
        fig.savefig(img_buf, format='png', dpi=150, bbox_inches='tight')
        img_buf.seek(0)
        b64_png = base64.b64encode(img_buf.read()).decode('utf-8')
        captured_outputs.append({
            "output_type": "display_data",
            "data": {
                "image/png": b64_png,
                "text/plain": [f"<Figure size {fig.get_size_inches()[0]:.0f}x{fig.get_size_inches()[1]:.0f}>"],
            },
            "metadata": {},
        })
        plt.close(fig)

    original_show = plt.show
    plt.show = _capture_show
    try:
        with contextlib.redirect_stdout(stdout_buf):
            exec(compile(code, f"<notebook_cell_{code_counter}>", "exec"), exec_namespace)
    finally:
        plt.show = original_show

    stdout_text = stdout_buf.getvalue()
    if stdout_text.strip():
        captured_outputs.insert(0, {
            "name": "stdout",
            "output_type": "stream",
            "text": [line + "\n" for line in stdout_text.rstrip("\n").split("\n")],
        })

    cells.append({
        "cell_type": "code",
        "execution_count": code_counter,
        "metadata": {},
        "outputs": captured_outputs,
        "source": [line + "\n" for line in code.split("\n")],
    })


add_md("""# GCI World 2026 Final Assignment: Telecom Subscriber Retention & Value-at-Risk Proposal
**Author:** Diwakar Venkat (`DiwakarVenkat`)  
**Client:** Company A (Anonymous Telecommunications Service Provider)  

## 1. Executive Context & Engagement Scope
Company A holds historical records across 100,000 customers (`telecom/Client.csv` + `telecom/Record.csv`). Within the dataset's **31–60 day post-observation churn window**, **49.56% of subscribers churn**, representing **$2.87M/month in billing revenue at risk** ($34.45M annualized run-rate out of a $70.21M annualized billing base).

This reproducible notebook executes:
1. **Exploratory Data Analysis (EDA):** Equipment age regime shift (`eqpdays`), usage velocity decay (`change_mou`), and ARPU concentration.
2. **Leakage-Free Feature Engineering & 5-Fold Cross-Validation:** 80/20 stratified split *prior* to engineering 19 domain features (117 total), 5-fold Stratified CV on LightGBM, and a 4-model hold-out benchmark.
3. **Margin-Consistent Two-Pillar Simulation & Sensitivity Matrix:** Consistent 50% contribution margin evaluation for both Pillar 2 (Top 20% Value-at-Risk) and Pillar 1 (Day 300–420 Cliff), complete with break-even save rates and sensitivity analysis.""")

add_md("""---
## 2. Environment Setup & Relational Data Integration""")

add_and_run_code("""import os, sys, warnings
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import (
    accuracy_score, roc_auc_score, average_precision_score,
    f1_score, precision_score, recall_score, confusion_matrix, roc_curve
)
from lightgbm import LGBMClassifier
from xgboost import XGBClassifier

warnings.filterwarnings('ignore')
pd.set_option("display.max_columns", 120)
sns.set_theme(style="whitegrid")

sys.path.insert(0, 'scripts')
from telecom_pipeline import (
    load_and_merge_data, engineer_features,
    compute_classification_metrics, simulate_retention_economics
)

client_df, record_df, df = load_and_merge_data()
print(f"Client Table Shape: {client_df.shape}")
print(f"Record Table Shape: {record_df.shape}")
print(f"Merged Dataset Shape: {df.shape} | Unique Subscribers: {df['Customer_ID'].nunique():,}")""")

add_md("""### Analysis of Relational Integration
The inner join on `Customer_ID` yields **100,000 unique subscriber records** across **100 columns**.""")

add_md("""---
## 3. Exploratory Data Analysis & Empirical Findings""")

add_and_run_code("""total_subscribers = len(df)
churn_counts = df['churn'].value_counts()
churn_rate = df['churn'].mean()
mean_arpu = df['rev_Mean'].mean()
total_monthly_rev = df['rev_Mean'].sum()
churned_monthly_rev = df[df['churn'] == 1]['rev_Mean'].sum()

print(f"Total Customer Base: {total_subscribers:,}")
print(f"Retained (churn=0): {churn_counts[0]:,} ({churn_counts[0]/total_subscribers:.2%})")
print(f"Churned  (churn=1): {churn_counts[1]:,} ({churn_counts[1]/total_subscribers:.2%}) [31-60d window]")
print(f"Average Monthly ARPU: ${mean_arpu:.2f}")
print(f"Monthly Billing Base: ${total_monthly_rev:,.2f} (${total_monthly_rev*12:,.2f} annualized run-rate)")
print(f"Churned Segment Monthly Billing: ${churned_monthly_rev:,.2f} (${churned_monthly_rev*12:,.2f} annualized run-rate)")""")

add_md("""### 3.1 Finding 1: Equipment Age Regime Shift (`eqpdays`)""")

add_and_run_code("""df['eqp_bins'] = pd.cut(
    df['eqpdays'],
    bins=[0, 90, 180, 270, 365, 450, 600, 800, 2000],
    labels=['0-3m', '3-6m', '6-9m', '9-12m', '12-15m', '15-20m', '20-26m', '26m+']
)
eqp_summary = df.groupby('eqp_bins', observed=False).agg(
    subscribers=('Customer_ID', 'count'), churned=('churn', 'sum'), churn_rate=('churn', 'mean')
).reset_index()
print(eqp_summary.to_string(index=False))

cliff_mask = (df['eqpdays'] >= 300) & (df['eqpdays'] <= 420)
print(f"\\nDays 300-420 Window: {cliff_mask.sum():,} subs | Churn = {df.loc[cliff_mask, 'churn'].mean():.2%} (vs {df.loc[~cliff_mask, 'churn'].mean():.2%} outside)")

fig, ax = plt.subplots(figsize=(10, 5))
bar_colors = ['#3B82F6' if i < 3 else '#DC2626' for i in range(len(eqp_summary))]
bars = ax.bar(eqp_summary['eqp_bins'], eqp_summary['churn_rate'] * 100, color=bar_colors, width=0.55)
ax.axhline(churn_rate * 100, color='#6B7280', linestyle='--', linewidth=1.8, label=f'Baseline Churn ({churn_rate:.1%})')
ax.annotate(
    'Post-9m Step-Up: 37.6% -> 55.1%\\n(Days 300-420 Window: 58.5%)',
    xy=(3, eqp_summary.loc[3, 'churn_rate'] * 100), xytext=(2.1, 66.5),
    arrowprops=dict(facecolor='#DC2626', shrink=0.06, width=2, headwidth=8),
    fontsize=10.0, fontweight='bold', color='#DC2626',
    bbox=dict(boxstyle="round,pad=0.4", fc="#FEE2E2", ec="#DC2626", lw=1.2)
)
ax.annotate(
    'Aging Peak: 59.3%', xy=(7, 63.2), xytext=(5.1, 72.0),
    arrowprops=dict(facecolor='#991B1B', shrink=0.06, width=1.8, headwidth=7),
    fontsize=10.5, fontweight='bold', color='#991B1B'
)
for bar in bars:
    h = bar.get_height()
    ax.text(bar.get_x() + bar.get_width()/2.0, h + 1.0, f'{h:.1f}%', ha='center', va='bottom', fontsize=10, fontweight='bold')
ax.set_ylim(0, 82)
ax.set_xlabel('Equipment Age (Months on Current Handset)', fontsize=11, fontweight='bold')
ax.set_ylabel('Churn Rate (%)', fontsize=11, fontweight='bold')
ax.set_title('Equipment Age Regime Shift: Churn Jumps +17.5 pp Past Month 9', fontsize=13, fontweight='bold')
ax.legend(loc='upper left')
plt.tight_layout()
plt.show()""")

add_md("""### Analysis of Finding 1: Equipment Age Regime Shift
Churn steps up sharply from **37.6% (6–9m)** to **55.1% (9–12m)**—with the **300–420 day window reaching 58.46% across 23,807 subscribers**—and remains elevated through **26m+ (59.3%)**, showing that device aging past the 1-year mark creates a permanent high-churn regime.""")

add_md("""### 3.2 Finding 2: Pre-Churn Usage Velocity Decay (`change_mou`)""")

add_and_run_code("""mou_stay = df[df['churn'] == 0]['change_mou']
mou_churn = df[df['churn'] == 1]['change_mou']
print(f"Retained Mean change_mou: {mou_stay.mean():.2f}% | Churned Mean change_mou: {mou_churn.mean():.2f}%")

fig, ax = plt.subplots(figsize=(10, 5))
sns.kdeplot(data=mou_stay.clip(-150, 150), label='Retained (Stayed)', color='#2563EB', fill=True, alpha=0.3, ax=ax, linewidth=2)
sns.kdeplot(data=mou_churn.clip(-150, 150), label='Churned', color='#DC2626', fill=True, alpha=0.3, ax=ax, linewidth=2)
ax.axvline(mou_churn.mean(), color='#DC2626', linestyle='--', linewidth=1.8, label=f'Churner Mean ({mou_churn.mean():.1f}%)')
ax.axvline(mou_stay.mean(), color='#2563EB', linestyle='--', linewidth=1.8, label=f'Retained Mean ({mou_stay.mean():.1f}%)')
ax.set_title('Early Warning Signal: Pre-Churn Usage Velocity Decay (change_mou)', fontsize=13, fontweight='bold')
ax.set_xlabel('Percentage Change in Monthly Minutes of Use (vs. Prior 3-Mo Avg)', fontsize=11, fontweight='bold')
ax.set_ylabel('Density', fontsize=11, fontweight='bold')
ax.legend(loc='upper right')
plt.tight_layout()
plt.show()""")

add_md("""### 3.3 Finding 3: Revenue Asymmetry & Value-at-Risk Thesis""")

add_and_run_code("""df['rev_decile'] = pd.qcut(df['rev_Mean'].fillna(df['rev_Mean'].median()), q=10, labels=[f"D{i+1}" for i in range(10)])
decile_summary = df.groupby('rev_decile', observed=False).agg(
    subscribers=('Customer_ID', 'count'), mean_arpu=('rev_Mean', 'mean'),
    total_rev=('rev_Mean', 'sum'), churn_rate=('churn', 'mean')
).reset_index()
decile_summary['rev_share'] = decile_summary['total_rev'] / total_monthly_rev * 100
print(decile_summary.to_string(index=False))

fig, ax1 = plt.subplots(figsize=(10, 5))
ax2 = ax1.twinx()
ax1.bar(decile_summary['rev_decile'], decile_summary['rev_share'], color='#1E3A8A', alpha=0.85, width=0.6)
ax2.plot(decile_summary['rev_decile'], decile_summary['churn_rate'] * 100, color='#EF4444', marker='o', linewidth=2.5)
ax1.set_xlabel('Subscriber ARPU Decile (D1 = Lowest, D10 = Highest)', fontsize=11, fontweight='bold')
ax1.set_ylabel('Share of Monthly Revenue (%)', color='#1E3A8A', fontsize=11, fontweight='bold')
ax2.set_ylabel('Churn Rate (%)', color='#EF4444', fontsize=11, fontweight='bold')
ax1.set_ylim(0, 32)
ax2.set_ylim(40, 65)
plt.title('Revenue Concentration vs Churn Rate Across Deciles (Top 20% = 42.3% Billing)', fontsize=13, fontweight='bold')
plt.tight_layout()
plt.show()""")

add_md("""---
## 4. Leakage-Free Partitioning & Domain Feature Engineering

We perform an 80/20 stratified split **before** engineering 19 domain features (117 total) and fitting imputers/scalers strictly on `X_train`.""")

add_and_run_code("""y = df['churn']
X_raw = df.drop(columns=['Customer_ID', 'churn', 'rev_decile', 'eqp_bins'])
X_train_raw, X_test_raw, y_train, y_test = train_test_split(
    X_raw, y, test_size=0.20, random_state=42, stratify=y
)

X_train = engineer_features(X_train_raw)
X_test = engineer_features(X_test_raw)

cat_cols = X_train.select_dtypes(include=['object', 'category', 'str']).columns.tolist()
for col in cat_cols:
    cats = X_train[col].astype('category').cat.categories
    X_train[col] = pd.Categorical(X_train[col], categories=cats).codes
    X_test[col] = pd.Categorical(X_test[col], categories=cats).codes

imputer_median = X_train.median()
X_train_imp = X_train.fillna(imputer_median)
X_test_imp = X_test.fillna(imputer_median)

scaler = StandardScaler()
X_train_scaled = scaler.fit_transform(X_train_imp)
X_test_scaled = scaler.transform(X_test_imp)

print(f"Training Set: {X_train.shape[0]:,} rows x {X_train.shape[1]} features")
print(f"Testing Set:  {X_test.shape[0]:,} rows x {X_test.shape[1]} features")""")

add_md("""---
## 5. 5-Fold Cross-Validation & Multi-Model Benchmark

We validate our regularized LightGBM configuration using **5-fold Stratified Cross-Validation** on `X_train` before evaluating all four model families on the held-out test split (`N=20,000`).""")

add_and_run_code("""lgb_params = dict(
    n_estimators=400, learning_rate=0.02, num_leaves=70, max_depth=10,
    min_child_samples=60, subsample=0.75, colsample_bytree=0.75,
    reg_alpha=1.0, reg_lambda=3.0, random_state=42, verbose=-1, n_jobs=-1
)
cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
cv_aucs = cross_val_score(LGBMClassifier(**lgb_params), X_train, y_train, cv=cv, scoring='roc_auc', n_jobs=-1)
print(f"5-Fold CV ROC-AUC (LightGBM Regularized): {cv_aucs.mean():.4f} +/- {cv_aucs.std():.4f}")

models = {}
eval_results = []

lr = LogisticRegression(max_iter=500, random_state=42)
lr.fit(X_train_scaled, y_train)
y_pred_lr, y_proba_lr = lr.predict(X_test_scaled), lr.predict_proba(X_test_scaled)[:, 1]
models['Logistic Regression'] = (y_pred_lr, y_proba_lr)
eval_results.append(compute_classification_metrics('Logistic Regression (Baseline)', y_test, y_pred_lr, y_proba_lr))

rf = RandomForestClassifier(n_estimators=120, max_depth=12, random_state=42, n_jobs=-1)
rf.fit(X_train_imp, y_train)
y_pred_rf, y_proba_rf = rf.predict(X_test_imp), rf.predict_proba(X_test_imp)[:, 1]
models['Random Forest'] = (y_pred_rf, y_proba_rf)
eval_results.append(compute_classification_metrics('Random Forest Classifier', y_test, y_pred_rf, y_proba_rf))

xgb = XGBClassifier(
    n_estimators=300, learning_rate=0.03, max_depth=6, min_child_weight=3,
    subsample=0.8, colsample_bytree=0.75, reg_alpha=0.2, reg_lambda=2.0,
    random_state=42, eval_metric='logloss', n_jobs=-1
)
xgb.fit(X_train, y_train)
y_pred_xgb, y_proba_xgb = xgb.predict(X_test), xgb.predict_proba(X_test)[:, 1]
models['XGBoost (Regularized)'] = (y_pred_xgb, y_proba_xgb)
eval_results.append(compute_classification_metrics('XGBoost (Regularized)', y_test, y_pred_xgb, y_proba_xgb))

lgb = LGBMClassifier(**lgb_params)
lgb.fit(X_train, y_train)
y_pred_lgb, y_proba_lgb = lgb.predict(X_test), lgb.predict_proba(X_test)[:, 1]
models['LightGBM (Preferred)'] = (y_pred_lgb, y_proba_lgb)
lgb_metrics = compute_classification_metrics('LightGBM (Preferred)', y_test, y_pred_lgb, y_proba_lgb)
eval_results.append(lgb_metrics)

benchmark_df = pd.DataFrame(eval_results)
print("\\n--- Hold-Out Test Benchmark (N=20,000) ---")
print(benchmark_df.to_string(index=False))""")

add_md("""### 5.1 Model Diagnostics: ROC Curves & Confusion Matrix""")

add_and_run_code("""fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5.8))
for name, (_, proba) in models.items():
    fpr, tpr, _ = roc_curve(y_test, proba)
    ax1.plot(fpr, tpr, lw=2.4, label=f'{name} ({roc_auc_score(y_test, proba):.4f})')
ax1.plot([0, 1], [0, 1], 'k--', lw=1.5, label='Random Baseline (0.5000)')
ax1.set_xlabel('False Positive Rate', fontsize=12, fontweight='bold')
ax1.set_ylabel('True Positive Rate (Recall)', fontsize=12, fontweight='bold')
ax1.set_title('ROC Curve Comparison (Hold-Out Split)', fontsize=13.5, fontweight='bold')
ax1.legend(loc='lower right', fontsize=10)

cm = confusion_matrix(y_test, y_pred_lgb)
sns.heatmap(cm, annot=True, fmt='d', cmap='Blues', cbar=False, ax=ax2, annot_kws={"size": 16, "weight": "bold"})
ax2.set_xlabel('Predicted (0: Stay, 1: Churn)', fontsize=12, fontweight='bold')
ax2.set_ylabel('Actual (0: Stay, 1: Churn)', fontsize=12, fontweight='bold')
ax2.set_title(f'LightGBM (Preferred) Confusion Matrix\\n(Acc: {lgb_metrics["Accuracy"]:.1%} | Recall: {lgb_metrics["Recall"]:.1%} | AUC: {lgb_metrics["ROC_AUC"]:.4f})', fontsize=13, fontweight='bold')
plt.tight_layout()
plt.show()""")

add_md("""---
## 6. Model Explainability & Operational Levers""")

add_and_run_code("""feat_importances = pd.Series(lgb.feature_importances_, index=X_train.columns).sort_values(ascending=False).head(12)
for i, (f_name, imp) in enumerate(feat_importances.items(), 1):
    print(f"{i:2d}. {f_name:18s} : {imp:4d} splits")

fig, ax = plt.subplots(figsize=(10, 5.5))
sns.barplot(x=feat_importances.values, y=feat_importances.index, hue=feat_importances.index, palette='Blues_r', legend=False, ax=ax)
ax.set_title('Top 12 Churn Drivers (LightGBM Split Count)', fontsize=13.5, fontweight='bold')
ax.set_xlabel('Split Count Importance', fontsize=11.5, fontweight='bold')
ax.set_ylabel('Feature Name', fontsize=11.5, fontweight='bold')
plt.tight_layout()
plt.show()""")

add_md("""---
## 7. Margin-Consistent Two-Pillar Simulation & Sensitivity Matrix

Both pillars are evaluated under identical assumptions (**50% telecom operating contribution margin** and **25% planning save rate**) without cohort overlap:
- **Pillar 2 (Primary — Top 20% VaR):** 20,000 high-value subscribers at $45/sub outreach cost.
- **Pillar 1 (Secondary — Day 300–420 Cliff, Non-Overlapping & $P \ge 0.50$):** Evaluates why a **$50 hardware voucher** is margin-negative (`-$155K`), motivating a **$\le$\$20 digital/contingent offer redesign** (`+$213K` margin-adjusted).""")

add_and_run_code("""test_df = df.loc[X_test.index].copy()
test_df['arpu_imputed'] = test_df['rev_Mean'].fillna(X_train_raw['rev_Mean'].median())
test_df['churn_prob'] = y_proba_lgb
test_df['var_score'] = test_df['churn_prob'] * test_df['arpu_imputed']
test_df['in_cliff_window'] = (test_df['eqpdays'] >= 300) & (test_df['eqpdays'] <= 420)

test_sorted = test_df.sort_values(by='var_score', ascending=False).reset_index(drop=True)
scale_factor = total_subscribers / len(test_sorted)

pillar2_cohort = test_sorted.iloc[:int(0.20 * len(test_sorted))]
p2 = simulate_retention_economics(pillar2_cohort, scale_factor=scale_factor, offer_cost_per_sub=45.0, save_rate=0.25, contribution_margin=0.50)

p2_ids = set(pillar2_cohort['Customer_ID'])
pillar1_cohort = test_sorted[test_sorted['in_cliff_window'] & (~test_sorted['Customer_ID'].isin(p2_ids)) & (test_sorted['churn_prob'] >= 0.50)]
p1_50 = simulate_retention_economics(pillar1_cohort, scale_factor=scale_factor, offer_cost_per_sub=50.0, save_rate=0.25, contribution_margin=0.50)
p1_20 = simulate_retention_economics(pillar1_cohort, scale_factor=scale_factor, offer_cost_per_sub=20.0, save_rate=0.25, contribution_margin=0.50)

print("=== Pillar 2: Top 20% VaR ($45/sub, 50% Margin) ===")
print(f"Cohort: {p2['target_subs']:,} | ARPU: ${p2['target_arpu']:.2f} | Churn: {p2['target_churn']:.2%} | Cost: ${p2['campaign_cost']:,.0f}")
print(f"Gross Preserved: ${p2['gross_preserved']:,.0f} | Margin-Adj Net: +${p2['margin_adj_net']:,.0f} ({p2['roi_margin_adj']:.2f}x Margin ROI | Break-Even Save Rate: {p2['breakeven_save_rate']:.1%})")

print("\\n=== Pillar 1: Cliff Non-Overlapping, P>=0.50 ===")
print(f"At $50 Hardware Voucher: Gross ${p1_50['gross_preserved']:,.0f} | Cost ${p1_50['campaign_cost']:,.0f} | Margin-Adj Net: ${p1_50['margin_adj_net']:,.0f} (Break-Even: {p1_50['breakeven_save_rate']:.1%})")
print(f"At $20 Digital Credit:   Gross ${p1_20['gross_preserved']:,.0f} | Cost ${p1_20['campaign_cost']:,.0f} | Margin-Adj Net: +${p1_20['margin_adj_net']:,.0f} (Break-Even: {p1_20['breakeven_save_rate']:.1%})")

sens_rows = []
for sr in [0.10, 0.15, 0.25, 0.35]:
    s2 = simulate_retention_economics(pillar2_cohort, scale_factor=scale_factor, offer_cost_per_sub=45.0, save_rate=sr, contribution_margin=0.50)
    s1_50 = simulate_retention_economics(pillar1_cohort, scale_factor=scale_factor, offer_cost_per_sub=50.0, save_rate=sr, contribution_margin=0.50)
    s1_20 = simulate_retention_economics(pillar1_cohort, scale_factor=scale_factor, offer_cost_per_sub=20.0, save_rate=sr, contribution_margin=0.50)
    sens_rows.append({
        'Save Rate': f'{sr:.0%}',
        'P2 Gross ($M)': f'${s2["gross_preserved"]/1e6:.2f}M',
        'P2 Margin-Adj Net ($M)': f'${s2["margin_adj_net"]/1e6:+.2f}M',
        'P1 ($50) Margin-Adj ($M)': f'${s1_50["margin_adj_net"]/1e6:+.2f}M',
        'P1 ($20) Margin-Adj ($M)': f'${s1_20["margin_adj_net"]/1e6:+.2f}M'
    })
print("\\n=== Save-Rate Sensitivity Matrix (50% Margin Basis) ===")
print(pd.DataFrame(sens_rows).to_string(index=False))""")

add_md("""### 7.1 Value-at-Risk Cutoff Curve (50% Margin Basis)""")

add_and_run_code("""profit_rows = []
for pct in range(1, 51):
    k = int(len(test_sorted) * (pct / 100.0))
    sim = simulate_retention_economics(test_sorted.iloc[:k], scale_factor=scale_factor, offer_cost_per_sub=45.0, save_rate=0.25, contribution_margin=0.50)
    profit_rows.append({
        'cutoff_pct': pct, 'targeted_subs': sim['target_subs'], 'cohort_arpu': sim['target_arpu'],
        'campaign_cost_m': sim['campaign_cost'] / 1e6, 'gross_preserved_m': sim['gross_preserved'] / 1e6,
        'net_profit_gross_m': sim['net_profit_gross'] / 1e6, 'margin_adjusted_net_m': sim['margin_adj_net'] / 1e6,
        'roi_margin_adj': sim['roi_margin_adj']
    })
p_df = pd.DataFrame(profit_rows)
print(p_df[p_df['cutoff_pct'].isin([5, 10, 15, 20, 25, 30, 40])].to_string(index=False))

fig, ax1 = plt.subplots(figsize=(10, 5.2))
ax2 = ax1.twinx()
l1 = ax1.plot(p_df['cutoff_pct'], p_df['margin_adjusted_net_m'], color='#059669', lw=3.0, label='Pillar 2 Net Margin-Adjusted Lift (50% Margin)')
l2 = ax1.plot(p_df['cutoff_pct'], p_df['net_profit_gross_m'], color='#2563EB', lw=2.2, linestyle='--', label='Net Gross-Billing Lift (Reference)')
l3 = ax2.plot(p_df['cutoff_pct'], p_df['roi_margin_adj'], color='#D97706', lw=2.4, linestyle=':', label='Margin-Adjusted ROI Multiple (x)')
l4 = ax1.axvline(20, color='#DC2626', linestyle='-', lw=2.0, label='Selected Policy Cutoff (Top 20%)')
ax1.set_xlabel('Share of Base Targeted (Ranked by Value-at-Risk)', fontsize=11.5, fontweight='bold')
ax1.set_ylabel('Net Annual Lift ($ Millions USD)', fontsize=11.5, fontweight='bold', color='#059669')
ax2.set_ylabel('Margin-Adjusted ROI (x)', fontsize=11.5, fontweight='bold', color='#D97706')
ax1.set_ylim(-0.2, 5.0)
ax2.set_ylim(0, 6.0)
lines = l1 + l2 + [l4] + l3
ax1.legend(lines, [l.get_label() for l in lines], loc='upper right', fontsize=9.5)
plt.title(f'Value-at-Risk Cutoff Curve (50% Margin Basis)\\n(Top 20% = +\\${p2["margin_adj_net"]/1e6:.2f}M Margin-Adj Lift | {p2["roi_margin_adj"]:.2f}x Margin ROI)', fontsize=13, fontweight='bold')
plt.tight_layout()
plt.show()""")

add_md("""---
## 8. References & AI Disclosure

### Academic & Industry Literature
1. **Reichheld & Sasser (1990):** *Zero Defections: Quality Comes to Services.* Harvard Business Review, 68(5), 105–111.
2. **Gallo (2014):** *The Value of Keeping the Right Customers.* Harvard Business Review.
3. **Ascarza (2018):** *Retention Futility: Targeting High-Risk Customers Might Be Ineffective.* Journal of Marketing Research, 55(1), 80–98.
4. **Verizon Communications (2024–2025):** *Quarterly Investor Reports (~0.8%–1.1% monthly postpaid phone churn).*
5. **Verbeke et al. (2012):** *Building comprehensible customer churn prediction models.* IEEE TKDE.
6. **Neslin et al. (2006):** *Defection Detection: Measuring Predictive Accuracy of Churn Models.* JMR.
7. **Ke et al. (2017):** *LightGBM: A Highly Efficient Gradient Boosting Decision Tree.* NeurIPS.
8. **Chen & Guestrin (2016):** *XGBoost: A Scalable Tree Boosting System.* ACM SIGKDD.
9. **Pedregosa et al. (2011):** *Scikit-learn: Machine Learning in Python.* JMLR.
10. **McKinney (2010):** *Data Structures for Statistical Computing in Python.* SciPy.

### Generative AI Disclosure
*Generative AI assistance (Google Gemini / Antigravity IDE Agent) was utilized for analytical structuring and slide formatting. Repository: `https://github.com/Diva143V/Final-Assignment` (Local IDE Session `10e48b56-d4ca-46d7-9ec9-4f10e6f81cc8`).*""")

notebook_json = {
    "cells": cells,
    "metadata": {
        "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
        "language_info": {
            "codemirror_mode": {"name": "ipython", "version": 3},
            "file_extension": ".py",
            "mimetype": "text/x-python",
            "name": "python",
            "nbconvert_exporter": "python",
            "pygments_lexer": "ipython3",
            "version": "3.11.9",
        },
    },
    "nbformat": 4,
    "nbformat_minor": 5,
}

with open('DiwakarVenkat.ipynb', 'w', encoding='utf-8') as f:
    json.dump(notebook_json, f, indent=1)

print(f"Successfully executed and wrote DiwakarVenkat.ipynb ({len(cells)} cells, {code_counter} executed code cells)!")
