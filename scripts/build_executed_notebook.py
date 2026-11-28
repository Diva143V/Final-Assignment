"""Build DiwakarVenkat.ipynb by genuinely executing every code cell and capturing live outputs/plots."""

import base64
import contextlib
import io
import json
import os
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


# ==============================================================================
# SECTION 1: TITLE & EXECUTIVE CONTEXT
# ==============================================================================
add_md("""# GCI World 2026 Final Assignment: Telecom Subscriber Retention & Value-at-Risk Proposal
**Author:** Diwakar Venkat (`DiwakarVenkat`)  
**Client:** Company A (Anonymous Telecommunications Service Provider)  

## 1. Executive Context & Engagement Scope
Company A holds historical records across 100,000 customers (`telecom/Client.csv` + `telecom/Record.csv`) and faces a **49.56% churn rate** (evaluated over a 31–60 day post-observation window), placing **$34.45M in annualized billing revenue** at risk out of a $70.21M baseline.

This reproducible notebook executes:
1. **Exploratory Data Analysis (EDA):** Equipment upgrade cliff (`eqpdays`), usage velocity decay (`change_mou`), and ARPU decile concentration.
2. **Leakage-Free Feature Engineering & Tuned ML Benchmarking:** 80/20 stratified split *prior* to engineering 19 domain features (117 total) and benchmarking Logistic Regression, Random Forest, Tuned XGBoost, Tuned LightGBM, and an Ensemble Blend.
3. **Two-Pillar Commercial Simulation & Profit Curve Optimization:** De-duplicated simulation of Pillar 2 (Top 20% Value-at-Risk) and Pillar 1 (Day 300–420 Equipment Cliff), plus margin-adjusted ROI.""")

# ==============================================================================
# SECTION 2: SETUP & DATA LOADING
# ==============================================================================
add_md("""---
## 2. Environment Setup & Relational Data Integration""")

add_and_run_code("""import os, sys, warnings
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.model_selection import train_test_split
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

# ==============================================================================
# SECTION 3: EXPLORATORY DATA ANALYSIS (EDA)
# ==============================================================================
add_md("""---
## 3. Exploratory Data Analysis & Empirical Findings""")

add_and_run_code("""total_subscribers = len(df)
churn_counts = df['churn'].value_counts()
churn_rate = df['churn'].mean()
mean_arpu = df['rev_Mean'].mean()
total_monthly_rev = df['rev_Mean'].sum()
annual_rev = total_monthly_rev * 12
annual_churn_loss = df[df['churn'] == 1]['rev_Mean'].sum() * 12

print(f"Total Customer Base: {total_subscribers:,}")
print(f"Retained (churn=0): {churn_counts[0]:,} ({churn_counts[0]/total_subscribers:.2%})")
print(f"Churned  (churn=1): {churn_counts[1]:,} ({churn_counts[1]/total_subscribers:.2%})")
print(f"Average Monthly ARPU: ${mean_arpu:.2f}")
print(f"Annualized Billing Revenue: ${annual_rev:,.2f}")
print(f"Annual Revenue Lost to Churn: ${annual_churn_loss:,.2f} ({annual_churn_loss/annual_rev:.2%})")""")

add_md("""### 3.1 Finding 1: The 1-Year Equipment Upgrade Cliff (`eqpdays`)""")

add_and_run_code("""df['eqp_bins'] = pd.cut(
    df['eqpdays'],
    bins=[0, 90, 180, 270, 365, 450, 600, 800, 2000],
    labels=['0-3m', '3-6m', '6-9m', '9-12m', '12-15m', '15-20m', '20-26m', '26m+']
)
eqp_summary = df.groupby('eqp_bins', observed=False).agg(
    subscribers=('Customer_ID', 'count'), churned=('churn', 'sum'), churn_rate=('churn', 'mean')
).reset_index()
print(eqp_summary.to_string(index=False))

fig, ax = plt.subplots(figsize=(10, 5))
bar_colors = ['#3B82F6' if r < 0.55 else '#DC2626' for r in eqp_summary['churn_rate']]
bars = ax.bar(eqp_summary['eqp_bins'], eqp_summary['churn_rate'] * 100, color=bar_colors, width=0.55)
ax.axhline(churn_rate * 100, color='#6B7280', linestyle='--', linewidth=1.5, label=f'Baseline Churn ({churn_rate:.1%})')
for bar in bars:
    h = bar.get_height()
    ax.text(bar.get_x() + bar.get_width()/2.0, h + 1.0, f'{h:.1f}%', ha='center', va='bottom', fontsize=10, fontweight='bold')
ax.set_ylim(0, 75)
ax.set_xlabel('Equipment Age (Months on Current Handset)', fontsize=11, fontweight='bold')
ax.set_ylabel('Churn Rate (%)', fontsize=11, fontweight='bold')
ax.set_title('The Equipment Age Cliff: Churn Surges at 1-Year Handset Anniversary', fontsize=13, fontweight='bold')
ax.legend(loc='upper left')
plt.tight_layout()
plt.show()""")

add_md("""### 3.2 Finding 2: Pre-Churn Usage Velocity Decay (`change_mou`)""")

add_and_run_code("""mou_stay = df[df['churn'] == 0]['change_mou']
mou_churn = df[df['churn'] == 1]['change_mou']
print(f"Retained Mean change_mou: {mou_stay.mean():.2f}% | Churned Mean change_mou: {mou_churn.mean():.2f}%")

fig, ax = plt.subplots(figsize=(10, 5))
sns.kdeplot(data=mou_stay.clip(-150, 150), label='Retained (Stayed)', color='#2563EB', fill=True, alpha=0.3, ax=ax, linewidth=2)
sns.kdeplot(data=mou_churn.clip(-150, 150), label='Churned', color='#DC2626', fill=True, alpha=0.3, ax=ax, linewidth=2)
ax.axvline(mou_churn.mean(), color='#DC2626', linestyle='--', linewidth=1.8, label=f'Churner Mean ({mou_churn.mean():.1f}%)')
ax.axvline(mou_stay.mean(), color='#2563EB', linestyle='--', linewidth=1.8, label=f'Retained Mean ({mou_stay.mean():.1f}%)')
ax.set_title('Early Warning Indicator: Pre-Churn Usage Velocity Decay (change_mou)', fontsize=13, fontweight='bold')
ax.set_xlabel('Percentage Change in Monthly Minutes of Use (vs. 3-Mo Avg)', fontsize=11, fontweight='bold')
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
plt.title('Revenue Concentration vs Churn Rate Across Deciles (Top 20% = 42.3% Revenue)', fontsize=13, fontweight='bold')
plt.tight_layout()
plt.show()""")

# ==============================================================================
# SECTION 4: LEAKAGE-FREE SPLIT & DOMAIN FEATURE ENGINEERING
# ==============================================================================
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

# ==============================================================================
# SECTION 5: MODEL TRAINING & TUNED BENCHMARKING
# ==============================================================================
add_md("""---
## 5. Multi-Model Benchmarking & Hyperparameter Tuning""")

add_and_run_code("""models = {}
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
models['Tuned XGBoost'] = (y_pred_xgb, y_proba_xgb)
eval_results.append(compute_classification_metrics('Tuned XGBoost Classifier', y_test, y_pred_xgb, y_proba_xgb))

lgb = LGBMClassifier(
    n_estimators=400, learning_rate=0.02, num_leaves=70, max_depth=10,
    min_child_samples=60, subsample=0.75, colsample_bytree=0.75,
    reg_alpha=1.0, reg_lambda=3.0, random_state=42, verbose=-1, n_jobs=-1
)
lgb.fit(X_train, y_train)
y_pred_lgb, y_proba_lgb = lgb.predict(X_test), lgb.predict_proba(X_test)[:, 1]
models['Tuned LightGBM'] = (y_pred_lgb, y_proba_lgb)
lgb_metrics = compute_classification_metrics('Tuned LightGBM (Champion)', y_test, y_pred_lgb, y_proba_lgb)
eval_results.append(lgb_metrics)

y_proba_ens = 0.60 * y_proba_lgb + 0.40 * y_proba_xgb
y_pred_ens = (y_proba_ens >= 0.50).astype(int)
models['Ensemble Blend'] = (y_pred_ens, y_proba_ens)
eval_results.append(compute_classification_metrics('Ensemble (LGBM + XGB)', y_test, y_pred_ens, y_proba_ens))

benchmark_df = pd.DataFrame(eval_results)
print(benchmark_df.to_string(index=False))""")

add_md("""### 5.1 Model Diagnostics: ROC Curves & Confusion Matrix""")

add_and_run_code("""fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5.5))
for name, (_, proba) in models.items():
    fpr, tpr, _ = roc_curve(y_test, proba)
    ax1.plot(fpr, tpr, lw=2.0, label=f'{name} (AUC = {roc_auc_score(y_test, proba):.4f})')
ax1.plot([0, 1], [0, 1], 'k--', lw=1.5, label='Random Guess (0.5000)')
ax1.set_xlabel('False Positive Rate', fontsize=11, fontweight='bold')
ax1.set_ylabel('True Positive Rate (Recall)', fontsize=11, fontweight='bold')
ax1.set_title('Receiver Operating Characteristic (ROC) Comparison', fontsize=13, fontweight='bold')
ax1.legend(loc='lower right', fontsize=9)

cm = confusion_matrix(y_test, y_pred_lgb)
sns.heatmap(cm, annot=True, fmt='d', cmap='Blues', cbar=False, ax=ax2, annot_kws={"size": 13, "weight": "bold"})
ax2.set_xlabel('Predicted Label (0: Stay, 1: Churn)', fontsize=11, fontweight='bold')
ax2.set_ylabel('Actual Label (0: Stay, 1: Churn)', fontsize=11, fontweight='bold')
ax2.set_title(f'Confusion Matrix: Tuned LightGBM\\n(Acc: {lgb_metrics["Accuracy"]:.1%} | Recall: {lgb_metrics["Recall"]:.1%} | AUC: {lgb_metrics["ROC_AUC"]:.4f})', fontsize=12, fontweight='bold')
plt.tight_layout()
plt.show()""")

# ==============================================================================
# SECTION 6: MODEL INTERPRETABILITY & FEATURE IMPORTANCE
# ==============================================================================
add_md("""---
## 6. Model Explainability & Operational Levers""")

add_and_run_code("""feat_importances = pd.Series(lgb.feature_importances_, index=X_train.columns).sort_values(ascending=False).head(12)
for i, (f_name, imp) in enumerate(feat_importances.items(), 1):
    print(f"{i:2d}. {f_name:18s} : {imp:4d} splits")

fig, ax = plt.subplots(figsize=(10, 5.5))
sns.barplot(x=feat_importances.values, y=feat_importances.index, hue=feat_importances.index, palette='Blues_r', legend=False, ax=ax)
ax.set_title('Top 12 Quantitative Churn Drivers (Tuned LightGBM Feature Importance)', fontsize=13, fontweight='bold')
ax.set_xlabel('Relative Importance (Split Count)', fontsize=11, fontweight='bold')
ax.set_ylabel('Feature Name', fontsize=11, fontweight='bold')
plt.tight_layout()
plt.show()""")

# ==============================================================================
# SECTION 7: VALUE-AT-RISK (PILLAR 2) & CLIFF (PILLAR 1) SIMULATION
# ==============================================================================
add_md("""---
## 7. Two-Pillar Business Simulation, De-Duplication & Profit Curve Optimization

We compute **Value-at-Risk ($VaR_i = P_{\text{ensemble}, i} \times \text{ARPU}_i$)** post-scoring and simulate **both** strategic pillars cleanly without double-counting:
- **Pillar 2 (Top 20% VaR):** 20,000 highest-value at-risk subscribers ($45/sub outreach & plan right-sizing).
- **Pillar 1 (Day 300–420 Cliff, Non-Overlapping & Risk-Gated $P \ge 0.50$):** Remaining equipment-cliff subscribers ($50/sub upgrade voucher).""")

add_and_run_code("""test_df = df.loc[X_test.index].copy()
test_df['arpu_imputed'] = test_df['rev_Mean'].fillna(X_train_raw['rev_Mean'].median())
test_df['churn_prob'] = y_proba_ens
test_df['var_score'] = test_df['churn_prob'] * test_df['arpu_imputed']
test_df['in_cliff_window'] = (test_df['eqpdays'] >= 300) & (test_df['eqpdays'] <= 420)

test_sorted = test_df.sort_values(by='var_score', ascending=False).reset_index(drop=True)
scale_factor = total_subscribers / len(test_sorted)

pillar2_cohort = test_sorted.iloc[:int(0.20 * len(test_sorted))]
p2 = simulate_retention_economics(pillar2_cohort, scale_factor=scale_factor, offer_cost_per_sub=45.0, save_rate=0.25)

p2_ids = set(pillar2_cohort['Customer_ID'])
pillar1_cohort = test_sorted[test_sorted['in_cliff_window'] & (~test_sorted['Customer_ID'].isin(p2_ids)) & (test_sorted['churn_prob'] >= 0.50)]
p1 = simulate_retention_economics(pillar1_cohort, scale_factor=scale_factor, offer_cost_per_sub=50.0, save_rate=0.25)

print("=== Pillar 2: Top 20% Value-at-Risk Program ===")
print(f"Cohort: {p2['target_subs']:,} subs | ARPU: ${p2['target_arpu']:.2f} | Churn: {p2['target_churn']:.2%} | Cost: ${p2['campaign_cost']:,.0f}")
print(f"Saved: {p2['saved_accounts']:,} | Gross Preserved: ${p2['gross_preserved']:,.0f} | Net(Gross): +${p2['net_profit_gross']:,.0f} | Margin-Adj Net: +${p2['margin_adj_net']:,.0f} | ROI: {p2['roi_gross']:.2f}x")
print("\\n=== Pillar 1: Day 300-420 Equipment Cliff (Non-Overlapping, P>=0.50) ===")
print(f"Cohort: {p1['target_subs']:,} subs | ARPU: ${p1['target_arpu']:.2f} | Churn: {p1['target_churn']:.2%} | Cost: ${p1['campaign_cost']:,.0f}")
print(f"Saved: {p1['saved_accounts']:,} | Gross Preserved: ${p1['gross_preserved']:,.0f} | Net(Gross): +${p1['net_profit_gross']:,.0f} | ROI: {p1['roi_gross']:.2f}x")""")

add_md("""### 7.1 Cumulative Profit Curve & Targeting Cutoff Optimization""")

add_and_run_code("""profit_rows = []
for pct in range(1, 51):
    k = int(len(test_sorted) * (pct / 100.0))
    sim = simulate_retention_economics(test_sorted.iloc[:k], scale_factor=scale_factor, offer_cost_per_sub=45.0, save_rate=0.25)
    profit_rows.append({
        'cutoff_pct': pct, 'targeted_subs': sim['target_subs'], 'cohort_arpu': sim['target_arpu'],
        'campaign_cost_m': sim['campaign_cost'] / 1e6, 'gross_preserved_m': sim['gross_preserved'] / 1e6,
        'net_profit_gross_m': sim['net_profit_gross'] / 1e6, 'margin_adjusted_net_m': sim['margin_adj_net'] / 1e6,
        'roi_multiple': sim['roi_gross']
    })
p_df = pd.DataFrame(profit_rows)
print(p_df[p_df['cutoff_pct'].isin([5, 10, 15, 20, 25, 30, 40])].to_string(index=False))

fig, ax1 = plt.subplots(figsize=(10, 5.5))
ax2 = ax1.twinx()
l1 = ax1.plot(p_df['cutoff_pct'], p_df['net_profit_gross_m'], color='#2563EB', lw=2.8, label='Net Benefit (Gross Billing)')
l2 = ax1.plot(p_df['cutoff_pct'], p_df['margin_adjusted_net_m'], color='#059669', lw=2.5, linestyle='--', label='Net Margin-Adjusted (50% Margin)')
l3 = ax2.plot(p_df['cutoff_pct'], p_df['roi_multiple'], color='#D97706', lw=2.2, linestyle=':', label='Gross ROI Multiple (x)')
l4 = ax1.axvline(20, color='#DC2626', linestyle='-', lw=1.8, label='Selected Policy Cutoff (Top 20%)')
ax1.set_xlabel('Percentage of Base Targeted (Ranked by Value-at-Risk)', fontsize=11, fontweight='bold')
ax1.set_ylabel('Net Annual Profit Lift ($ Millions USD)', fontsize=11, fontweight='bold', color='#1E3A8A')
ax2.set_ylabel('Gross ROI Multiple (x)', fontsize=11, fontweight='bold', color='#D97706')
ax1.set_ylim(-0.5, 5.0)
ax2.set_ylim(0, 12)
lines = l1 + l2 + [l4] + l3
ax1.legend(lines, [l.get_label() for l in lines], loc='upper right', fontsize=9.5)
plt.title(f'Cumulative Profit Curve & Cutoff Optimization\\n(Top 20% = {p2["roi_gross"]:.2f}x ROI | +\\${p2["net_profit_gross"]/1e6:.2f}M Gross | +\\${p2["margin_adj_net"]/1e6:.2f}M Margin-Adj)', fontsize=13, fontweight='bold')
plt.tight_layout()
plt.show()""")

# ==============================================================================
# SECTION 8: REFERENCES & AI DISCLOSURE
# ==============================================================================
add_md("""---
## 8. References & AI Disclosure

### Academic & Industry Literature
1. **Bain & Company (2023):** *Preserving Mobile Subscriber Lifetime Value in Saturated Markets.*
2. **McKinsey & Company (2022):** *The Growth Engine: Data-Driven Telecom Retention Strategies.*
3. **Analysys Mason (2023):** *Global Wireless Churn Metrics & Handset Replacement Cycles.*
4. **Verbeke, W. et al. (2012):** *Building comprehensible customer churn prediction models.* IEEE TKDE.
5. **Neslin, S. A. et al. (2006):** *Defection Detection: Measuring Predictive Accuracy of Churn Models.* JMR.
6. **Ke, G. et al. (2017):** *LightGBM: A Highly Efficient Gradient Boosting Decision Tree.* NeurIPS.
7. **Chen, T., & Guestrin, C. (2016):** *XGBoost: A Scalable Tree Boosting System.* ACM SIGKDD.
8. **Pedregosa, F. et al. (2011):** *Scikit-learn: Machine Learning in Python.* JMLR.
9. **McKinney, W. (2010):** *Data Structures for Statistical Computing in Python.* SciPy.

### Generative AI Disclosure
*Generative AI assistance (Google Gemini / Antigravity AI Agent) was utilized for analytical structuring and slide formatting. Repository: `https://github.com/Diva143V/Final-Assignment` (Local IDE Session `10e48b56-d4ca-46d7-9ec9-4f10e6f81cc8`).*""")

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
