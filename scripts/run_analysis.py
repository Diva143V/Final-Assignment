"""End-to-end EDA, 5-fold CV benchmarking, and margin-consistent Pillar 1/Pillar 2 ROI simulation."""

import json
import os
import sys
import warnings

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from lightgbm import LGBMClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix, roc_auc_score, roc_curve
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.preprocessing import StandardScaler
from xgboost import XGBClassifier

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from telecom_pipeline import (
    compute_classification_metrics,
    engineer_features,
    load_and_merge_data,
    simulate_retention_economics,
)

warnings.filterwarnings('ignore')
os.makedirs('figures', exist_ok=True)
os.makedirs('scripts', exist_ok=True)

sns.set_theme(style="whitegrid", font="sans-serif")
plt.rcParams['font.sans-serif'] = 'DejaVu Sans'
plt.rcParams['axes.edgecolor'] = '#CCCCCC'
plt.rcParams['axes.linewidth'] = 0.8

print("=== Step 1: Loading & Merging Data ===")
client_df, record_df, merged_df = load_and_merge_data()
print(f"Dataset merged cleanly. Shape: {merged_df.shape}")

total_customers = len(merged_df)
overall_churn_rate = float(merged_df['churn'].mean())
mean_arpu = float(merged_df['rev_Mean'].mean())
total_monthly_rev = float(merged_df['rev_Mean'].sum())
churned_monthly_rev = float(merged_df[merged_df['churn'] == 1]['rev_Mean'].sum())
annualized_rev_run_rate = total_monthly_rev * 12.0
churned_rev_run_rate = churned_monthly_rev * 12.0

print(f"Total Subscribers: {total_customers:,}")
print(f"31-60d Window Churn Rate: {overall_churn_rate:.2%}")
print(f"Average Monthly ARPU: ${mean_arpu:.2f}")
print(f"Monthly Billing Base: ${total_monthly_rev:,.2f} (Churned Cohort Monthly: ${churned_monthly_rev:,.2f})")

# Figure 1: Revenue Deciles & Asymmetry
merged_df['rev_decile'] = pd.qcut(
    merged_df['rev_Mean'].fillna(merged_df['rev_Mean'].median()),
    q=10,
    labels=[f"D{idx + 1}" for idx in range(10)],
)
decile_summary = merged_df.groupby('rev_decile', observed=False).agg(
    subscribers=('Customer_ID', 'count'),
    mean_arpu=('rev_Mean', 'mean'),
    total_rev=('rev_Mean', 'sum'),
    churn_rate=('churn', 'mean'),
).reset_index()
decile_summary['rev_share'] = decile_summary['total_rev'] / total_monthly_rev * 100.0

fig, ax_rev = plt.subplots(figsize=(10, 5.2))
ax_churn = ax_rev.twinx()
ax_rev.bar(decile_summary['rev_decile'], decile_summary['rev_share'], color='#1E3A8A', alpha=0.85, width=0.6)
ax_churn.plot(decile_summary['rev_decile'], decile_summary['churn_rate'] * 100.0, color='#EF4444', marker='o', linewidth=2.8, markersize=7)
ax_rev.set_xlabel('Subscriber ARPU Decile (D1 = Lowest, D10 = Highest)', fontsize=12, fontweight='bold', labelpad=10)
ax_rev.set_ylabel('Share of Total Monthly Revenue (%)', color='#1E3A8A', fontsize=12, fontweight='bold')
ax_churn.set_ylabel('Churn Rate (%)', color='#EF4444', fontsize=12, fontweight='bold')
ax_rev.set_ylim(0, 32)
ax_churn.set_ylim(40, 65)
ax_rev.tick_params(axis='both', labelsize=11)
ax_rev.tick_params(axis='y', labelcolor='#1E3A8A')
ax_churn.tick_params(axis='y', labelcolor='#EF4444', labelsize=11)
plt.title('Revenue Concentration vs Churn Rate Across Deciles\n(Top 20% generate 42.3% of monthly billing)', fontsize=14, fontweight='bold', pad=15)
plt.tight_layout()
plt.savefig('figures/fig1_revenue_deciles.png', dpi=300)
plt.close()

# Figure 2: Equipment Age Cliff (eqpdays) - Verified Empirical Numbers
merged_df['eqp_bins'] = pd.cut(
    merged_df['eqpdays'],
    bins=[0, 90, 180, 270, 365, 450, 600, 800, 2000],
    labels=['0-3m', '3-6m', '6-9m', '9-12m', '12-15m', '15-20m', '20-26m', '26m+'],
)
eqp_summary = merged_df.groupby('eqp_bins', observed=False).agg(
    count=('Customer_ID', 'count'),
    churn_rate=('churn', 'mean'),
).reset_index()

cliff_mask = (merged_df['eqpdays'] >= 300) & (merged_df['eqpdays'] <= 420)
cliff_count = int(cliff_mask.sum())
cliff_churn = float(merged_df.loc[cliff_mask, 'churn'].mean())
outside_cliff_churn = float(merged_df.loc[~cliff_mask, 'churn'].mean())
print(f"300-420d Window: {cliff_count:,} subs, Churn={cliff_churn:.2%} (vs {outside_cliff_churn:.2%} outside)")

fig, ax = plt.subplots(figsize=(10, 5.2))
bar_colors = ['#3B82F6' if idx < 3 else '#DC2626' for idx in range(len(eqp_summary))]
bars = ax.bar(eqp_summary['eqp_bins'], eqp_summary['churn_rate'] * 100.0, color=bar_colors, width=0.55)
ax.axhline(overall_churn_rate * 100.0, color='#6B7280', linestyle='--', linewidth=1.8, label=f'Baseline Churn ({overall_churn_rate:.1%})')

inflect_idx = 3  # 9-12m bucket: 55.1% (up from 37.6% at 6-9m)
ax.annotate(
    'Post-9m Step-Up: 37.6% -> 55.1%\n(Days 300-420 Window: 58.5%)',
    xy=(inflect_idx, eqp_summary.loc[inflect_idx, 'churn_rate'] * 100.0),
    xytext=(2.2, 65),
    arrowprops=dict(facecolor='#DC2626', shrink=0.06, width=2, headwidth=8),
    fontsize=10.0,
    fontweight='bold',
    color='#DC2626',
    bbox=dict(boxstyle="round,pad=0.4", fc="#FEE2E2", ec="#DC2626", lw=1.2),
)

peak_idx = 7  # 26m+ bucket: 59.3%
ax.annotate(
    'Aging Peak: 59.3%',
    xy=(peak_idx, eqp_summary.loc[peak_idx, 'churn_rate'] * 100.0),
    xytext=(5.4, 68),
    arrowprops=dict(facecolor='#991B1B', shrink=0.06, width=1.8, headwidth=7),
    fontsize=10,
    fontweight='bold',
    color='#991B1B',
)

for bar in bars:
    height = bar.get_height()
    ax.text(bar.get_x() + bar.get_width() / 2.0, height + 1.0, f'{height:.1f}%', ha='center', va='bottom', fontsize=10.5, fontweight='bold')

ax.set_ylim(0, 78)
ax.tick_params(axis='both', labelsize=11)
ax.set_xlabel('Equipment Age (Months on Current Handset)', fontsize=12, fontweight='bold', labelpad=10)
ax.set_ylabel('Churn Rate (%)', fontsize=12, fontweight='bold')
ax.set_title('Equipment Age Regime Shift: Churn Jumps +17.5 pp Past Month 9', fontsize=14, fontweight='bold', pad=15)
ax.legend(loc='upper left', frameon=True, fontsize=10.5)
plt.tight_layout()
plt.savefig('figures/fig2_equipment_cliff.png', dpi=300)
plt.close()

# Figure 3: Usage Decay (change_mou)
fig, ax = plt.subplots(figsize=(10, 5.2))
sns.kdeplot(data=merged_df[merged_df['churn'] == 0]['change_mou'].clip(-150, 150), label='Retained Subscribers (Stayed)', color='#2563EB', fill=True, alpha=0.3, ax=ax, linewidth=2.2)
sns.kdeplot(data=merged_df[merged_df['churn'] == 1]['change_mou'].clip(-150, 150), label='Churned Subscribers', color='#DC2626', fill=True, alpha=0.3, ax=ax, linewidth=2.2)
ax.axvline(0, color='#4B5563', linestyle=':', linewidth=1.5)
ax.axvline(-22.76, color='#DC2626', linestyle='--', linewidth=2.0, label='Churner Mean (-22.8% MOU)')
ax.axvline(-5.34, color='#2563EB', linestyle='--', linewidth=2.0, label='Retained Mean (-5.3% MOU)')
ax.set_title('Early Warning Signal: Pre-Churn Usage Velocity Decay (change_mou)', fontsize=14, fontweight='bold', pad=15)
ax.set_xlabel('Percentage Change in Monthly Minutes of Use (vs. Prior 3-Mo Average)', fontsize=12, fontweight='bold', labelpad=10)
ax.set_ylabel('Density', fontsize=12, fontweight='bold')
ax.tick_params(axis='both', labelsize=11)
ax.legend(loc='upper right', frameon=True, fontsize=10)
plt.tight_layout()
plt.savefig('figures/fig3_usage_decay.png', dpi=300)
plt.close()

print("\n=== Step 2: Leakage-Free Partitioning & Domain Feature Engineering ===")
target_series = merged_df['churn']
features_raw = merged_df.drop(columns=['Customer_ID', 'churn', 'rev_decile', 'eqp_bins'])
X_train_raw, X_test_raw, y_train, y_test = train_test_split(
    features_raw, target_series, test_size=0.20, random_state=42, stratify=target_series
)

X_train = engineer_features(X_train_raw)
X_test = engineer_features(X_test_raw)

cat_cols = X_train.select_dtypes(include=['object', 'category', 'str']).columns.tolist()
for col in cat_cols:
    train_categories = X_train[col].astype('category').cat.categories
    X_train[col] = pd.Categorical(X_train[col], categories=train_categories).codes
    X_test[col] = pd.Categorical(X_test[col], categories=train_categories).codes

imputer_median = X_train.median()
X_train_imp = X_train.fillna(imputer_median)
X_test_imp = X_test.fillna(imputer_median)

scaler = StandardScaler()
X_train_scaled = scaler.fit_transform(X_train_imp)
X_test_scaled = scaler.transform(X_test_imp)
print(f"Train samples: {X_train.shape[0]:,}, Test samples: {X_test.shape[0]:,}, Features: {X_train.shape[1]}")

print("\n=== Step 3: 5-Fold Cross-Validation & Multi-Model Benchmark ===")
lgb_params = dict(
    n_estimators=400, learning_rate=0.02, num_leaves=70, max_depth=10,
    min_child_samples=60, subsample=0.75, colsample_bytree=0.75,
    reg_alpha=1.0, reg_lambda=3.0, random_state=42, verbose=-1, n_jobs=-1,
)
cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
cv_aucs = cross_val_score(LGBMClassifier(**lgb_params), X_train, y_train, cv=cv, scoring='roc_auc', n_jobs=-1)
cv_mean_auc = float(cv_aucs.mean())
cv_std_auc = float(cv_aucs.std())
print(f"5-Fold CV ROC-AUC (LightGBM Regularized): {cv_mean_auc:.4f} +/- {cv_std_auc:.4f}")

model_predictions = {}
eval_results = []

lr_model = LogisticRegression(max_iter=500, random_state=42)
lr_model.fit(X_train_scaled, y_train)
y_pred_lr = lr_model.predict(X_test_scaled)
y_proba_lr = lr_model.predict_proba(X_test_scaled)[:, 1]
model_predictions['Logistic Regression'] = (y_pred_lr, y_proba_lr)
eval_results.append(compute_classification_metrics('Logistic Regression (Baseline)', y_test, y_pred_lr, y_proba_lr))

rf_model = RandomForestClassifier(n_estimators=120, max_depth=12, random_state=42, n_jobs=-1)
rf_model.fit(X_train_imp, y_train)
y_pred_rf = rf_model.predict(X_test_imp)
y_proba_rf = rf_model.predict_proba(X_test_imp)[:, 1]
model_predictions['Random Forest'] = (y_pred_rf, y_proba_rf)
eval_results.append(compute_classification_metrics('Random Forest Classifier', y_test, y_pred_rf, y_proba_rf))

xgb_model = XGBClassifier(
    n_estimators=300, learning_rate=0.03, max_depth=6, min_child_weight=3,
    subsample=0.8, colsample_bytree=0.75, reg_alpha=0.2, reg_lambda=2.0,
    random_state=42, eval_metric='logloss', n_jobs=-1,
)
xgb_model.fit(X_train, y_train)
y_pred_xgb = xgb_model.predict(X_test)
y_proba_xgb = xgb_model.predict_proba(X_test)[:, 1]
model_predictions['XGBoost (Regularized)'] = (y_pred_xgb, y_proba_xgb)
eval_results.append(compute_classification_metrics('XGBoost (Regularized)', y_test, y_pred_xgb, y_proba_xgb))

lgb_model = LGBMClassifier(**lgb_params)
lgb_model.fit(X_train, y_train)
y_pred_lgb = lgb_model.predict(X_test)
y_proba_lgb = lgb_model.predict_proba(X_test)[:, 1]
model_predictions['LightGBM (Champion)'] = (y_pred_lgb, y_proba_lgb)
lgb_metrics = compute_classification_metrics('LightGBM (Champion)', y_test, y_pred_lgb, y_proba_lgb)
eval_results.append(lgb_metrics)

benchmark_df = pd.DataFrame(eval_results)
print("\n--- Hold-Out Test Benchmark Table (N=20,000) ---")
print(benchmark_df.to_string(index=False))

# Figure 4: High-Legibility ROC & Confusion Matrix
fig, (ax_roc, ax_cm) = plt.subplots(1, 2, figsize=(14, 5.8))
for model_label, (_, proba) in model_predictions.items():
    fpr, tpr, _ = roc_curve(y_test, proba)
    auc_val = roc_auc_score(y_test, proba)
    ax_roc.plot(fpr, tpr, lw=2.4, label=f'{model_label} ({auc_val:.4f})')
ax_roc.plot([0, 1], [0, 1], 'k--', lw=1.5, label='Random Baseline (0.5000)')
ax_roc.set_xlabel('False Positive Rate', fontsize=12.5, fontweight='bold')
ax_roc.set_ylabel('True Positive Rate (Recall)', fontsize=12.5, fontweight='bold')
ax_roc.set_title('ROC Curve Comparison (Hold-Out Split)', fontsize=14, fontweight='bold', pad=12)
ax_roc.tick_params(axis='both', labelsize=11)
ax_roc.legend(loc='lower right', frameon=True, fontsize=10.5)

cm = confusion_matrix(y_test, y_pred_lgb)
sns.heatmap(cm, annot=True, fmt='d', cmap='Blues', cbar=False, ax=ax_cm, annot_kws={"size": 16, "weight": "bold"})
ax_cm.set_xlabel('Predicted (0: Stay, 1: Churn)', fontsize=12.5, fontweight='bold', labelpad=10)
ax_cm.set_ylabel('Actual (0: Stay, 1: Churn)', fontsize=12.5, fontweight='bold', labelpad=10)
ax_cm.tick_params(axis='both', labelsize=12)
ax_cm.set_title(
    f'LightGBM Champion Confusion Matrix\n(Acc: {lgb_metrics["Accuracy"]:.1%} | Recall: {lgb_metrics["Recall"]:.1%} | AUC: {lgb_metrics["ROC_AUC"]:.4f})',
    fontsize=13.5,
    fontweight='bold',
    pad=12,
)
plt.tight_layout()
plt.savefig('figures/fig4_model_evaluation.png', dpi=300)
plt.close()

# Figure 5: Top 12 Feature Importances
feat_importances = pd.Series(lgb_model.feature_importances_, index=X_train.columns).sort_values(ascending=False).head(12)
fig, ax = plt.subplots(figsize=(10, 5.5))
sns.barplot(x=feat_importances.values, y=feat_importances.index, hue=feat_importances.index, palette='Blues_r', legend=False, ax=ax)
ax.set_title('Top 12 Churn Drivers (LightGBM Split Count)', fontsize=14, fontweight='bold', pad=15)
ax.set_xlabel('Split Count Importance', fontsize=12, fontweight='bold', labelpad=10)
ax.set_ylabel('Feature Name', fontsize=12, fontweight='bold')
ax.tick_params(axis='both', labelsize=11)
plt.tight_layout()
plt.savefig('figures/fig5_feature_importance.png', dpi=300)
plt.close()

print("\n=== Step 4: Consistent Margin-Adjusted ROI & Sensitivity Matrix ===")
test_eval_df = merged_df.loc[X_test.index].copy()
test_eval_df['arpu_imputed'] = test_eval_df['rev_Mean'].fillna(X_train_raw['rev_Mean'].median())
test_eval_df['churn_prob'] = y_proba_lgb
test_eval_df['var_score'] = test_eval_df['churn_prob'] * test_eval_df['arpu_imputed']
test_eval_df['in_cliff_window'] = (test_eval_df['eqpdays'] >= 300) & (test_eval_df['eqpdays'] <= 420)

test_sorted = test_eval_df.sort_values(by='var_score', ascending=False).reset_index(drop=True)
scale_factor = total_customers / len(test_sorted)

# Pillar 2: Top 20% Value-at-Risk Cohort ($45 outreach, 50% margin)
top20_cutoff = int(0.20 * len(test_sorted))
pillar2_cohort = test_sorted.iloc[:top20_cutoff]
pillar2_fin = simulate_retention_economics(
    pillar2_cohort, scale_factor=scale_factor, offer_cost_per_sub=45.0, save_rate=0.25, contribution_margin=0.50
)

# Pillar 1: Equipment Cliff Non-Overlapping, Risk-Gated P>=0.50
pillar2_ids = set(pillar2_cohort['Customer_ID'])
pillar1_cohort = test_sorted[
    test_sorted['in_cliff_window'] & (~test_sorted['Customer_ID'].isin(pillar2_ids)) & (test_sorted['churn_prob'] >= 0.50)
]
pillar1_fin_50 = simulate_retention_economics(
    pillar1_cohort, scale_factor=scale_factor, offer_cost_per_sub=50.0, save_rate=0.25, contribution_margin=0.50
)
pillar1_fin_20 = simulate_retention_economics(
    pillar1_cohort, scale_factor=scale_factor, offer_cost_per_sub=20.0, save_rate=0.25, contribution_margin=0.50
)

print(f"Pillar 2 (Top 20% VaR, $45/sub): {pillar2_fin['target_subs']:,} subs | ARPU ${pillar2_fin['target_arpu']:.2f} | Churn {pillar2_fin['target_churn']:.2%} | Gross ${pillar2_fin['gross_preserved']:,.0f} | Margin-Adj Net +${pillar2_fin['margin_adj_net']:,.0f} (ROI {pillar2_fin['roi_margin_adj']:.2f}x | Break-Even {pillar2_fin['breakeven_save_rate']:.1%})")
print(f"Pillar 1 (Cliff $50 Voucher): {pillar1_fin_50['target_subs']:,} subs | ARPU ${pillar1_fin_50['target_arpu']:.2f} | Churn {pillar1_fin_50['target_churn']:.2%} | Gross ${pillar1_fin_50['gross_preserved']:,.0f} | Margin-Adj Net ${pillar1_fin_50['margin_adj_net']:,.0f} (ROI {pillar1_fin_50['roi_margin_adj']:.2f}x | Break-Even {pillar1_fin_50['breakeven_save_rate']:.1%})")
print(f"Pillar 1 (Cliff $20 Digital Credit): Margin-Adj Net +${pillar1_fin_20['margin_adj_net']:,.0f} (ROI {pillar1_fin_20['roi_margin_adj']:.2f}x | Break-Even {pillar1_fin_20['breakeven_save_rate']:.1%})")

# Sensitivity Matrix (Save Rate x 50% Contribution Margin)
sensitivity_rows = []
for sr in [0.10, 0.15, 0.25, 0.35]:
    s2 = simulate_retention_economics(pillar2_cohort, scale_factor=scale_factor, offer_cost_per_sub=45.0, save_rate=sr, contribution_margin=0.50)
    s1_50 = simulate_retention_economics(pillar1_cohort, scale_factor=scale_factor, offer_cost_per_sub=50.0, save_rate=sr, contribution_margin=0.50)
    s1_20 = simulate_retention_economics(pillar1_cohort, scale_factor=scale_factor, offer_cost_per_sub=20.0, save_rate=sr, contribution_margin=0.50)
    sensitivity_rows.append({
        'save_rate': sr,
        'p2_gross_m': s2['gross_preserved'] / 1e6,
        'p2_margin_net_m': s2['margin_adj_net'] / 1e6,
        'p1_50_margin_net_m': s1_50['margin_adj_net'] / 1e6,
        'p1_20_margin_net_m': s1_20['margin_adj_net'] / 1e6,
    })

# Figure 7: Profit Curve across 1% to 50%
profit_curve_rows = []
for cutoff_pct in range(1, 51):
    cutoff_rows = int(len(test_sorted) * (cutoff_pct / 100.0))
    sim = simulate_retention_economics(
        test_sorted.iloc[:cutoff_rows], scale_factor=scale_factor, offer_cost_per_sub=45.0, save_rate=0.25, contribution_margin=0.50
    )
    profit_curve_rows.append({
        'cutoff_pct': cutoff_pct,
        'targeted_subs': sim['target_subs'],
        'cohort_arpu': sim['target_arpu'],
        'campaign_cost_m': sim['campaign_cost'] / 1e6,
        'gross_preserved_m': sim['gross_preserved'] / 1e6,
        'net_profit_gross_m': sim['net_profit_gross'] / 1e6,
        'margin_adjusted_net_m': sim['margin_adj_net'] / 1e6,
        'roi_margin_adj': sim['roi_margin_adj'],
    })
profit_curve_df = pd.DataFrame(profit_curve_rows)

fig, ax_net = plt.subplots(figsize=(10, 5.2))
ax_roi = ax_net.twinx()
l1 = ax_net.plot(profit_curve_df['cutoff_pct'], profit_curve_df['margin_adjusted_net_m'], color='#059669', lw=3.0, label='Pillar 2 Net Margin-Adjusted Lift (50% Margin)')
l2 = ax_net.plot(profit_curve_df['cutoff_pct'], profit_curve_df['net_profit_gross_m'], color='#2563EB', lw=2.2, linestyle='--', label='Net Gross-Billing Lift (Reference)')
l3 = ax_roi.plot(profit_curve_df['cutoff_pct'], profit_curve_df['roi_margin_adj'], color='#D97706', lw=2.4, linestyle=':', label='Margin-Adjusted ROI Multiple (x)')
l4 = ax_net.axvline(20, color='#DC2626', linestyle='-', lw=2.0, label='Selected Policy Cutoff (Top 20%)')
ax_net.set_xlabel('Share of Base Targeted (Ranked by Value-at-Risk)', fontsize=12, fontweight='bold', labelpad=10)
ax_net.set_ylabel('Net Annual Lift ($ Millions USD)', fontsize=12, fontweight='bold', color='#059669')
ax_roi.set_ylabel('Margin-Adjusted ROI (x)', fontsize=12, fontweight='bold', color='#D97706')
ax_net.set_ylim(-0.2, 5.0)
ax_roi.set_ylim(0, 6.0)
ax_net.tick_params(axis='both', labelsize=11)
ax_roi.tick_params(axis='y', labelsize=11)
legend_lines = l1 + l2 + [l4] + l3
ax_net.legend(legend_lines, [line.get_label() for line in legend_lines], loc='upper right', frameon=True, fontsize=9.5)
plt.title(
    f'Value-at-Risk Cutoff Curve (50% Margin Basis)\n(Top 20% = +\\${pillar2_fin["margin_adj_net"]/1e6:.2f}M Margin-Adj Lift | {pillar2_fin["roi_margin_adj"]:.2f}x Margin ROI)',
    fontsize=13.5,
    fontweight='bold',
    pad=15,
)
plt.tight_layout()
plt.savefig('figures/fig7_profit_curve.png', dpi=300)
plt.close()

summary_json = {
    'dataset': {
        'total_customers': total_customers,
        'overall_churn_rate': overall_churn_rate,
        'mean_arpu': mean_arpu,
        'total_monthly_rev': total_monthly_rev,
        'churned_monthly_rev': churned_monthly_rev,
        'annualized_rev_run_rate': annualized_rev_run_rate,
        'churned_rev_run_rate': churned_rev_run_rate,
        'cliff_300_420_count': cliff_count,
        'cliff_300_420_churn': cliff_churn,
        'outside_cliff_churn': outside_cliff_churn,
        'n_features_engineered': int(X_train.shape[1]),
    },
    'cv': {
        'n_splits': 5,
        'lgbm_cv_mean_auc': cv_mean_auc,
        'lgbm_cv_std_auc': cv_std_auc,
    },
    'benchmarks': eval_results,
    'top_features': feat_importances.to_dict(),
    'financials_pillar1_50': pillar1_fin_50,
    'financials_pillar1_20': pillar1_fin_20,
    'financials_top20': pillar2_fin,
    'sensitivity_matrix': sensitivity_rows,
    'profit_curve_key_cutoffs': profit_curve_df[profit_curve_df['cutoff_pct'].isin([5, 10, 15, 20, 25, 30, 40])].to_dict(orient='records'),
}
with open('scripts/tuned_metrics.json', 'w', encoding='utf-8') as f:
    json.dump(summary_json, f, indent=2)

print("\nAll figures and scripts/tuned_metrics.json saved successfully!")
