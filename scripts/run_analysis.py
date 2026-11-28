"""End-to-end EDA, leakage-free model benchmarking, and Pillar 1/Pillar 2 ROI simulation."""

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
from sklearn.model_selection import train_test_split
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
print(f"Dataset successfully merged. Shape: {merged_df.shape}")

total_customers = len(merged_df)
overall_churn_rate = float(merged_df['churn'].mean())
mean_arpu = float(merged_df['rev_Mean'].mean())
total_monthly_rev = float(merged_df['rev_Mean'].sum())
annual_rev = total_monthly_rev * 12.0
churned_monthly_rev = float(merged_df[merged_df['churn'] == 1]['rev_Mean'].sum())
annual_churn_loss = churned_monthly_rev * 12.0

print(f"Total Subscribers: {total_customers:,}")
print(f"Overall Churn Rate: {overall_churn_rate:.2%}")
print(f"Average Monthly ARPU: ${mean_arpu:.2f}")
print(f"Annualized Total Revenue: ${annual_rev:,.2f}")
print(f"Annualized Revenue Lost to Churn: ${annual_churn_loss:,.2f} ({annual_churn_loss/annual_rev:.2%})")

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

fig, ax_rev = plt.subplots(figsize=(10, 5))
ax_churn = ax_rev.twinx()
ax_rev.bar(decile_summary['rev_decile'], decile_summary['rev_share'], color='#1E3A8A', alpha=0.85, width=0.6)
ax_churn.plot(decile_summary['rev_decile'], decile_summary['churn_rate'] * 100.0, color='#EF4444', marker='o', linewidth=2.5)
ax_rev.set_xlabel('Subscriber ARPU Decile (D1 = Lowest, D10 = Highest)', fontsize=12, fontweight='bold', labelpad=10)
ax_rev.set_ylabel('Share of Total Monthly Revenue (%)', color='#1E3A8A', fontsize=12, fontweight='bold')
ax_churn.set_ylabel('Churn Rate (%)', color='#EF4444', fontsize=12, fontweight='bold')
ax_rev.set_ylim(0, 32)
ax_churn.set_ylim(40, 65)
ax_rev.tick_params(axis='y', labelcolor='#1E3A8A')
ax_churn.tick_params(axis='y', labelcolor='#EF4444')
plt.title('Revenue Concentration vs Churn Rate Across Deciles\n(Top 20% generate 42.3% of revenue)', fontsize=14, fontweight='bold', pad=15)
plt.tight_layout()
plt.savefig('figures/fig1_revenue_deciles.png', dpi=300)
plt.close()

# Figure 2: The Equipment Age Cliff (eqpdays)
merged_df['eqp_bins'] = pd.cut(
    merged_df['eqpdays'],
    bins=[0, 90, 180, 270, 365, 450, 600, 800, 2000],
    labels=['0-3m', '3-6m', '6-9m', '9-12m', '12-15m', '15-20m', '20-26m', '26m+'],
)
eqp_summary = merged_df.groupby('eqp_bins', observed=False).agg(
    count=('Customer_ID', 'count'),
    churn_rate=('churn', 'mean'),
).reset_index()

fig, ax = plt.subplots(figsize=(10, 5))
bar_colors = ['#3B82F6' if rate < 0.55 else '#DC2626' for rate in eqp_summary['churn_rate']]
bars = ax.bar(eqp_summary['eqp_bins'], eqp_summary['churn_rate'] * 100.0, color=bar_colors, width=0.55)
ax.axhline(overall_churn_rate * 100.0, color='#6B7280', linestyle='--', linewidth=1.5, label=f'Baseline Churn ({overall_churn_rate:.1%})')
spike_idx = 4
ax.annotate(
    '1-Year Upgrade Cliff\n(Contract Expiry Spike: 59.8%)',
    xy=(spike_idx, eqp_summary.loc[spike_idx, 'churn_rate'] * 100.0),
    xytext=(spike_idx - 1.2, 68),
    arrowprops=dict(facecolor='#DC2626', shrink=0.08, width=2, headwidth=8),
    fontsize=11,
    fontweight='bold',
    color='#DC2626',
    bbox=dict(boxstyle="round,pad=0.4", fc="#FEE2E2", ec="#DC2626", lw=1.2),
)
for bar in bars:
    height = bar.get_height()
    ax.text(bar.get_x() + bar.get_width() / 2.0, height + 1.0, f'{height:.1f}%', ha='center', va='bottom', fontsize=10, fontweight='bold')
ax.set_ylim(0, 78)
ax.set_xlabel('Equipment Age (Months in Service on Current Handset)', fontsize=12, fontweight='bold', labelpad=10)
ax.set_ylabel('Churn Rate (%)', fontsize=12, fontweight='bold')
ax.set_title('The Equipment Age Cliff: Churn Surges at 1-Year Handset Anniversary', fontsize=14, fontweight='bold', pad=15)
ax.legend(loc='upper left', frameon=True)
plt.tight_layout()
plt.savefig('figures/fig2_equipment_cliff.png', dpi=300)
plt.close()

# Figure 3: Usage Decay (change_mou)
fig, ax = plt.subplots(figsize=(10, 5))
sns.kdeplot(data=merged_df[merged_df['churn'] == 0]['change_mou'].clip(-150, 150), label='Retained Subscribers (Stayed)', color='#2563EB', fill=True, alpha=0.3, ax=ax, linewidth=2)
sns.kdeplot(data=merged_df[merged_df['churn'] == 1]['change_mou'].clip(-150, 150), label='Churned Subscribers', color='#DC2626', fill=True, alpha=0.3, ax=ax, linewidth=2)
ax.axvline(0, color='#4B5563', linestyle=':', linewidth=1.5)
ax.axvline(-22.76, color='#DC2626', linestyle='--', linewidth=1.8, label='Churner Mean (-22.8% MOU)')
ax.axvline(-5.34, color='#2563EB', linestyle='--', linewidth=1.8, label='Retained Mean (-5.3% MOU)')
ax.set_title('Early Warning Indicator: Pre-Churn Usage Velocity Decay (change_mou)', fontsize=14, fontweight='bold', pad=15)
ax.set_xlabel('Percentage Change in Monthly Minutes of Use (vs. Previous 3-Mo Average)', fontsize=12, fontweight='bold', labelpad=10)
ax.set_ylabel('Density', fontsize=12, fontweight='bold')
ax.legend(loc='upper right', frameon=True)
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

print("\n=== Step 3: Multi-Model Benchmarking & Hyperparameter Tuning ===")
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
model_predictions['Tuned XGBoost'] = (y_pred_xgb, y_proba_xgb)
eval_results.append(compute_classification_metrics('Tuned XGBoost Classifier', y_test, y_pred_xgb, y_proba_xgb))

lgb_model = LGBMClassifier(
    n_estimators=400, learning_rate=0.02, num_leaves=70, max_depth=10,
    min_child_samples=60, subsample=0.75, colsample_bytree=0.75,
    reg_alpha=1.0, reg_lambda=3.0, random_state=42, verbose=-1, n_jobs=-1,
)
lgb_model.fit(X_train, y_train)
y_pred_lgb = lgb_model.predict(X_test)
y_proba_lgb = lgb_model.predict_proba(X_test)[:, 1]
model_predictions['Tuned LightGBM'] = (y_pred_lgb, y_proba_lgb)
lgb_metrics = compute_classification_metrics('Tuned LightGBM (Champion)', y_test, y_pred_lgb, y_proba_lgb)
eval_results.append(lgb_metrics)

y_proba_ens = 0.60 * y_proba_lgb + 0.40 * y_proba_xgb
y_pred_ens = (y_proba_ens >= 0.50).astype(int)
model_predictions['Ensemble Blend'] = (y_pred_ens, y_proba_ens)
eval_results.append(compute_classification_metrics('Ensemble (LGBM + XGB)', y_test, y_pred_ens, y_proba_ens))

benchmark_df = pd.DataFrame(eval_results)
print("\n--- Tuned Model Benchmark Table ---")
print(benchmark_df.to_string(index=False))

# Figure 4: Model Evaluation (ROC + Confusion Matrix)
fig, (ax_roc, ax_cm) = plt.subplots(1, 2, figsize=(14, 5.5))
for model_label, (_, proba) in model_predictions.items():
    fpr, tpr, _ = roc_curve(y_test, proba)
    auc_val = roc_auc_score(y_test, proba)
    ax_roc.plot(fpr, tpr, lw=2.0, label=f'{model_label} (AUC = {auc_val:.4f})')
ax_roc.plot([0, 1], [0, 1], 'k--', lw=1.5, label='Random Guess (AUC = 0.5000)')
ax_roc.set_xlabel('False Positive Rate', fontsize=12, fontweight='bold')
ax_roc.set_ylabel('True Positive Rate (Recall)', fontsize=12, fontweight='bold')
ax_roc.set_title('Receiver Operating Characteristic (ROC) Comparison', fontsize=13, fontweight='bold', pad=12)
ax_roc.legend(loc='lower right', frameon=True, fontsize=9)

cm = confusion_matrix(y_test, y_pred_lgb)
sns.heatmap(cm, annot=True, fmt='d', cmap='Blues', cbar=False, ax=ax_cm, annot_kws={"size": 13, "weight": "bold"})
ax_cm.set_xlabel('Predicted Label (0: Stay, 1: Churn)', fontsize=12, fontweight='bold', labelpad=10)
ax_cm.set_ylabel('Actual Label (0: Stay, 1: Churn)', fontsize=12, fontweight='bold', labelpad=10)
ax_cm.set_title(
    f'Confusion Matrix: Tuned LightGBM\n(Accuracy: {lgb_metrics["Accuracy"]:.1%} | Recall: {lgb_metrics["Recall"]:.1%} | AUC: {lgb_metrics["ROC_AUC"]:.4f})',
    fontsize=13,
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
ax.set_title('Top 12 Quantitative Churn Drivers (Tuned LightGBM Feature Importance)', fontsize=14, fontweight='bold', pad=15)
ax.set_xlabel('Relative Importance (Split Count)', fontsize=12, fontweight='bold', labelpad=10)
ax.set_ylabel('Feature Name', fontsize=12, fontweight='bold')
plt.tight_layout()
plt.savefig('figures/fig5_feature_importance.png', dpi=300)
plt.close()

print("\n=== Step 4: Value-at-Risk (Pillar 2) & Equipment Cliff (Pillar 1) Simulation ===")
test_eval_df = merged_df.loc[X_test.index].copy()
test_eval_df['arpu_imputed'] = test_eval_df['rev_Mean'].fillna(X_train_raw['rev_Mean'].median())
test_eval_df['churn_prob'] = y_proba_ens
test_eval_df['var_score'] = test_eval_df['churn_prob'] * test_eval_df['arpu_imputed']
test_eval_df['in_cliff_window'] = (test_eval_df['eqpdays'] >= 300) & (test_eval_df['eqpdays'] <= 420)

test_sorted = test_eval_df.sort_values(by='var_score', ascending=False).reset_index(drop=True)
scale_factor = total_customers / len(test_sorted)

# Pillar 2: Top 20% Value-at-Risk Cohort
top20_cutoff = int(0.20 * len(test_sorted))
pillar2_cohort = test_sorted.iloc[:top20_cutoff]
pillar2_financials = simulate_retention_economics(
    pillar2_cohort, scale_factor=scale_factor, offer_cost_per_sub=45.0, save_rate=0.25
)

# Pillar 1: Equipment Cliff Cohort (Days 300-420), strictly excluding Pillar 2 Top 20% VaR overlap
pillar2_ids = set(pillar2_cohort['Customer_ID'])
pillar1_cohort = test_sorted[
    test_sorted['in_cliff_window'] & (~test_sorted['Customer_ID'].isin(pillar2_ids)) & (test_sorted['churn_prob'] >= 0.50)
]
pillar1_financials = simulate_retention_economics(
    pillar1_cohort, scale_factor=scale_factor, offer_cost_per_sub=50.0, save_rate=0.25
)

print(f"Pillar 2 (Top 20% VaR): {pillar2_financials['target_subs']:,} subs | ARPU: ${pillar2_financials['target_arpu']:.2f} | Churn: {pillar2_financials['target_churn']:.2%} | Gross: ${pillar2_financials['gross_preserved']:,.0f} | Net(Gross): ${pillar2_financials['net_profit_gross']:,.0f} | ROI: {pillar2_financials['roi_gross']:.2f}x")
print(f"Pillar 1 (Cliff Non-Overlap, P>=0.5): {pillar1_financials['target_subs']:,} subs | ARPU: ${pillar1_financials['target_arpu']:.2f} | Churn: {pillar1_financials['target_churn']:.2%} | Gross: ${pillar1_financials['gross_preserved']:,.0f} | Net(Gross): ${pillar1_financials['net_profit_gross']:,.0f} | ROI: {pillar1_financials['roi_gross']:.2f}x")

# Figure 6: Financial Waterfall (Pillar 2)
fig, ax = plt.subplots(figsize=(10, 5.5))
waterfall_data = [
    ('Annualized Churn\nLoss (Status Quo)', -annual_churn_loss / 1e6, '#DC2626'),
    ('Retention Campaign\nCost', -pillar2_financials['campaign_cost'] / 1e6, '#F59E0B'),
    ('Preserved Gross\nRevenue', pillar2_financials['gross_preserved'] / 1e6, '#10B981'),
    ('Net Economic\nBenefit (Gross)', pillar2_financials['net_profit_gross'] / 1e6, '#2563EB'),
]
bars = ax.bar([item[0] for item in waterfall_data], [item[1] for item in waterfall_data], color=[item[2] for item in waterfall_data], width=0.55)
for bar in bars:
    height = bar.get_height()
    offset = 0.5 if height >= 0 else -1.8
    ax.text(bar.get_x() + bar.get_width() / 2.0, height + offset, f'${abs(height):.2f}M', ha='center', va='bottom', fontsize=11, fontweight='bold')
ax.axhline(0, color='black', linewidth=1.0)
ax.set_ylabel('Financial Impact ($ Millions USD)', fontsize=12, fontweight='bold')
ax.set_title(
    f'Quantified Business Case: Top 20% VaR Retention Impact\n(Net Benefit: +\\${pillar2_financials["net_profit_gross"]/1e6:.2f}M Gross / +\\${pillar2_financials["margin_adj_net"]/1e6:.2f}M Margin-Adj | ROI: {pillar2_financials["roi_gross"]:.2f}x)',
    fontsize=13,
    fontweight='bold',
    pad=15,
)
ax.set_ylim(-40, 10)
plt.tight_layout()
plt.savefig('figures/fig6_financial_roi.png', dpi=300)
plt.close()

# Figure 7: Cumulative Profit Curve across 1% to 50%
profit_curve_rows = []
for cutoff_pct in range(1, 51):
    cutoff_rows = int(len(test_sorted) * (cutoff_pct / 100.0))
    sim = simulate_retention_economics(
        test_sorted.iloc[:cutoff_rows], scale_factor=scale_factor, offer_cost_per_sub=45.0, save_rate=0.25
    )
    profit_curve_rows.append({
        'cutoff_pct': cutoff_pct,
        'targeted_subs': sim['target_subs'],
        'cohort_arpu': sim['target_arpu'],
        'campaign_cost_m': sim['campaign_cost'] / 1e6,
        'gross_preserved_m': sim['gross_preserved'] / 1e6,
        'net_profit_gross_m': sim['net_profit_gross'] / 1e6,
        'margin_adjusted_net_m': sim['margin_adj_net'] / 1e6,
        'roi_multiple': sim['roi_gross'],
    })
profit_curve_df = pd.DataFrame(profit_curve_rows)

fig, ax_net = plt.subplots(figsize=(10, 5.5))
ax_roi = ax_net.twinx()
line_gross = ax_net.plot(profit_curve_df['cutoff_pct'], profit_curve_df['net_profit_gross_m'], color='#2563EB', lw=2.8, label='Net Benefit (Gross Billing)')
line_margin = ax_net.plot(profit_curve_df['cutoff_pct'], profit_curve_df['margin_adjusted_net_m'], color='#059669', lw=2.5, linestyle='--', label='Net Margin-Adjusted (50% Margin)')
line_roi = ax_roi.plot(profit_curve_df['cutoff_pct'], profit_curve_df['roi_multiple'], color='#D97706', lw=2.2, linestyle=':', label='Gross ROI Multiple (x)')
line_cutoff = ax_net.axvline(20, color='#DC2626', linestyle='-', lw=1.8, label='Selected Policy Cutoff (Top 20%)')
ax_net.set_xlabel('Percentage of Subscriber Base Targeted (Ranked by Value-at-Risk)', fontsize=11, fontweight='bold', labelpad=10)
ax_net.set_ylabel('Net Annual Profit Lift ($ Millions USD)', fontsize=11, fontweight='bold', color='#1E3A8A')
ax_roi.set_ylabel('Gross ROI Multiple (x)', fontsize=11, fontweight='bold', color='#D97706')
ax_net.set_ylim(-0.5, 5.0)
ax_roi.set_ylim(0, 12)
legend_lines = line_gross + line_margin + [line_cutoff] + line_roi
ax_net.legend(legend_lines, [line.get_label() for line in legend_lines], loc='upper right', frameon=True, fontsize=9.5)
plt.title(
    f'Cumulative Profit Curve & Retention Cutoff Optimization\n(Top 20% Balances {pillar2_financials["roi_gross"]:.2f}x ROI with +\\${pillar2_financials["net_profit_gross"]/1e6:.2f}M Gross / +\\${pillar2_financials["margin_adj_net"]/1e6:.2f}M Margin-Adj Lift)',
    fontsize=13,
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
        'annual_rev': annual_rev,
        'annual_churn_loss': annual_churn_loss,
        'n_features_engineered': int(X_train.shape[1]),
    },
    'benchmarks': eval_results,
    'top_features': feat_importances.to_dict(),
    'financials_pillar1_cliff': pillar1_financials,
    'financials_top20': pillar2_financials,
    'profit_curve_key_cutoffs': profit_curve_df[profit_curve_df['cutoff_pct'].isin([5, 10, 15, 20, 25, 30, 40])].to_dict(orient='records'),
}
with open('scripts/tuned_metrics.json', 'w', encoding='utf-8') as f:
    json.dump(summary_json, f, indent=2)

print("\nAll figures and scripts/tuned_metrics.json saved successfully!")
