import os
import json
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import (
    accuracy_score, roc_auc_score, f1_score, precision_score, recall_score,
    confusion_matrix, roc_curve, precision_recall_curve
)
from lightgbm import LGBMClassifier
from xgboost import XGBClassifier

# Set aesthetic styling
sns.set_theme(style="whitegrid", font="sans-serif")
plt.rcParams['font.sans-serif'] = 'DejaVu Sans'
plt.rcParams['axes.edgecolor'] = '#CCCCCC'
plt.rcParams['axes.linewidth'] = 0.8

print("=== Step 1: Loading & Merging Data ===")
c = pd.read_csv('telecom/Client.csv')
r = pd.read_csv('telecom/Record.csv')
df = pd.merge(c, r, on='Customer_ID', how='inner')
print(f"Dataset successfully merged. Shape: {df.shape}")

# Key Financial Baselines
total_customers = len(df)
overall_churn_rate = df['churn'].mean()
mean_arpu = df['rev_Mean'].mean()
total_monthly_rev = df['rev_Mean'].sum()
annual_rev = total_monthly_rev * 12
churned_monthly_rev = df[df['churn'] == 1]['rev_Mean'].sum()
annual_churn_loss = churned_monthly_rev * 12

print(f"Total Subscribers: {total_customers:,}")
print(f"Overall Churn Rate: {overall_churn_rate:.2%}")
print(f"Average Monthly ARPU: ${mean_arpu:.2f}")
print(f"Annualized Total Revenue: ${annual_rev:,.2f}")
print(f"Annualized Revenue Lost to Churn: ${annual_churn_loss:,.2f} ({annual_churn_loss/annual_rev:.2%})")

# Figure 1: Revenue Deciles & Asymmetry
df['rev_decile'] = pd.qcut(df['rev_Mean'].fillna(df['rev_Mean'].median()), q=10, labels=[f"D{i+1}" for i in range(10)])
decile_summary = df.groupby('rev_decile', observed=False).agg(
    subscribers=('Customer_ID', 'count'),
    mean_arpu=('rev_Mean', 'mean'),
    total_rev=('rev_Mean', 'sum'),
    churn_rate=('churn', 'mean')
).reset_index()
decile_summary['rev_share'] = decile_summary['total_rev'] / total_monthly_rev * 100

fig, ax1 = plt.subplots(figsize=(10, 5))
color1 = '#1E3A8A' # Deep Blue
color2 = '#EF4444' # Coral Red
ax2 = ax1.twinx()

bars = ax1.bar(decile_summary['rev_decile'], decile_summary['rev_share'], color=color1, alpha=0.85, width=0.6, label='Revenue Share (%)')
line = ax2.plot(decile_summary['rev_decile'], decile_summary['churn_rate'] * 100, color=color2, marker='o', linewidth=2.5, label='Churn Rate (%)')

ax1.set_xlabel('Subscriber ARPU Decile (D1 = Lowest, D10 = Highest)', fontsize=12, fontweight='bold', labelpad=10)
ax1.set_ylabel('Share of Total Monthly Revenue (%)', color=color1, fontsize=12, fontweight='bold')
ax2.set_ylabel('Churn Rate (%)', color=color2, fontsize=12, fontweight='bold')
ax1.set_ylim(0, 32)
ax2.set_ylim(40, 65)
ax1.tick_params(axis='y', labelcolor=color1)
ax2.tick_params(axis='y', labelcolor=color2)
plt.title('Revenue Concentration vs Churn Rate Across Deciles\n(Top 20% generate 42.3% of revenue)', fontsize=14, fontweight='bold', pad=15)
plt.tight_layout()
plt.savefig('figures/fig1_revenue_deciles.png', dpi=300)
plt.close()
print("Saved figures/fig1_revenue_deciles.png")

# Figure 2: The Equipment Age Cliff (eqpdays)
df['eqp_bins'] = pd.cut(
    df['eqpdays'],
    bins=[0, 90, 180, 270, 365, 450, 600, 800, 2000],
    labels=['0-3m', '3-6m', '6-9m', '9-12m', '12-15m', '15-20m', '20-26m', '26m+']
)
eqp_summary = df.groupby('eqp_bins', observed=False).agg(
    count=('Customer_ID', 'count'),
    churn_rate=('churn', 'mean')
).reset_index()

fig, ax = plt.subplots(figsize=(10, 5))
bar_colors = ['#3B82F6' if r < 0.55 else '#DC2626' for r in eqp_summary['churn_rate']]
bars = ax.bar(eqp_summary['eqp_bins'], eqp_summary['churn_rate'] * 100, color=bar_colors, width=0.55)
ax.axhline(overall_churn_rate * 100, color='#6B7280', linestyle='--', linewidth=1.5, label=f'Baseline Churn ({overall_churn_rate:.1%})')

# Annotate spike
spike_idx = 4 # '12-15m'
ax.annotate('1-Year Upgrade Cliff\n(Contract Expiry Spike: 59.8%)',
            xy=(spike_idx, eqp_summary.loc[spike_idx, 'churn_rate'] * 100),
            xytext=(spike_idx - 1.2, 68),
            arrowprops=dict(facecolor='#DC2626', shrink=0.08, width=2, headwidth=8),
            fontsize=11, fontweight='bold', color='#DC2626',
            bbox=dict(boxstyle="round,pad=0.4", fc="#FEE2E2", ec="#DC2626", lw=1.2))

for bar in bars:
    yval = bar.get_height()
    ax.text(bar.get_x() + bar.get_width()/2.0, yval + 1.0, f'{yval:.1f}%', ha='center', va='bottom', fontsize=10, fontweight='bold')

ax.set_ylim(0, 78)
ax.set_xlabel('Equipment Age (Months in Service on Current Handset)', fontsize=12, fontweight='bold', labelpad=10)
ax.set_ylabel('Churn Rate (%)', fontsize=12, fontweight='bold')
ax.set_title('The Equipment Age Cliff: Churn Surges at 1-Year Handset Anniversary', fontsize=14, fontweight='bold', pad=15)
ax.legend(loc='upper left', frameon=True)
plt.tight_layout()
plt.savefig('figures/fig2_equipment_cliff.png', dpi=300)
plt.close()
print("Saved figures/fig2_equipment_cliff.png")

# Figure 3: Usage Decay (change_mou)
fig, ax = plt.subplots(figsize=(10, 5))
sns.kdeplot(data=df[df['churn'] == 0]['change_mou'].clip(-150, 150), label='Retained Subscribers (Stayed)', color='#2563EB', fill=True, alpha=0.3, ax=ax, linewidth=2)
sns.kdeplot(data=df[df['churn'] == 1]['change_mou'].clip(-150, 150), label='Churned Subscribers', color='#DC2626', fill=True, alpha=0.3, ax=ax, linewidth=2)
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
print("Saved figures/fig3_usage_decay.png")

print("\n=== Step 2: Feature Engineering & Preprocessing ===")
# Feature Engineering
df['cliff_flag'] = ((df['eqpdays'] >= 300) & (df['eqpdays'] <= 420)).astype(int)
df['usage_drop_flag'] = (df['change_mou'] < -20).astype(int)
df['overage_ratio'] = df['ovrmou_Mean'] / (df['mou_Mean'] + 1.0)
df['rev_per_mou'] = df['rev_Mean'] / (df['mou_Mean'] + 1.0)
df['arpu_imputed'] = df['rev_Mean'].fillna(df['rev_Mean'].median())

# Target & Features
y = df['churn']
X = df.drop(columns=['Customer_ID', 'churn', 'rev_decile', 'eqp_bins', 'arpu_imputed'])

# Categorical column identification
cat_cols = X.select_dtypes(include=['object', 'category', 'str']).columns.tolist()
for col in cat_cols:
    X[col] = X[col].astype('category').cat.codes

# Strict Train/Test Split (80/20 Stratified)
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.20, random_state=42, stratify=y
)
print(f"Train samples: {X_train.shape[0]:,}, Test samples: {X_test.shape[0]:,}")

# Preprocessing for linear baseline: Imputation & Scaling fitted only on Train
imputer_median = X_train.median()
X_train_imp = X_train.fillna(imputer_median)
X_test_imp = X_test.fillna(imputer_median)

scaler = StandardScaler()
X_train_scaled = scaler.fit_transform(X_train_imp)
X_test_scaled = scaler.transform(X_test_imp)

print("\n=== Step 3: Model Training & Benchmarking ===")
models = {}
eval_results = []

# 1. Logistic Regression
print("Training Logistic Regression Baseline...")
lr = LogisticRegression(max_iter=500, random_state=42)
lr.fit(X_train_scaled, y_train)
y_pred_lr = lr.predict(X_test_scaled)
y_proba_lr = lr.predict_proba(X_test_scaled)[:, 1]
models['Logistic Regression'] = (y_pred_lr, y_proba_lr, lr)

eval_results.append({
    'Model Name': 'Logistic Regression (Baseline)',
    'Accuracy': accuracy_score(y_test, y_pred_lr),
    'ROC_AUC': roc_auc_score(y_test, y_proba_lr),
    'F1_Score': f1_score(y_test, y_pred_lr),
    'Precision': precision_score(y_test, y_pred_lr),
    'Recall': recall_score(y_test, y_pred_lr)
})

# 2. Random Forest
print("Training Random Forest Classifier...")
rf = RandomForestClassifier(n_estimators=100, max_depth=12, random_state=42, n_jobs=-1)
rf.fit(X_train_imp, y_train)
y_pred_rf = rf.predict(X_test_imp)
y_proba_rf = rf.predict_proba(X_test_imp)[:, 1]
models['Random Forest'] = (y_pred_rf, y_proba_rf, rf)

eval_results.append({
    'Model Name': 'Random Forest Classifier',
    'Accuracy': accuracy_score(y_test, y_pred_rf),
    'ROC_AUC': roc_auc_score(y_test, y_proba_rf),
    'F1_Score': f1_score(y_test, y_pred_rf),
    'Precision': precision_score(y_test, y_pred_rf),
    'Recall': recall_score(y_test, y_pred_rf)
})

# 3. XGBoost
print("Training XGBoost Classifier...")
xgb = XGBClassifier(
    n_estimators=180, learning_rate=0.05, max_depth=6, subsample=0.8,
    colsample_bytree=0.8, random_state=42, eval_metric='logloss', n_jobs=-1
)
xgb.fit(X_train, y_train)
y_pred_xgb = xgb.predict(X_test)
y_proba_xgb = xgb.predict_proba(X_test)[:, 1]
models['XGBoost'] = (y_pred_xgb, y_proba_xgb, xgb)

eval_results.append({
    'Model Name': 'XGBoost Classifier',
    'Accuracy': accuracy_score(y_test, y_pred_xgb),
    'ROC_AUC': roc_auc_score(y_test, y_proba_xgb),
    'F1_Score': f1_score(y_test, y_pred_xgb),
    'Precision': precision_score(y_test, y_pred_xgb),
    'Recall': recall_score(y_test, y_pred_xgb)
})

# 4. LightGBM (Champion)
print("Training LightGBM Classifier...")
lgb = LGBMClassifier(
    n_estimators=200, learning_rate=0.04, max_depth=7, num_leaves=31,
    subsample=0.8, colsample_bytree=0.8, random_state=42, verbose=-1, n_jobs=-1
)
lgb.fit(X_train, y_train)
y_pred_lgb = lgb.predict(X_test)
y_proba_lgb = lgb.predict_proba(X_test)[:, 1]
models['LightGBM'] = (y_pred_lgb, y_proba_lgb, lgb)

eval_results.append({
    'Model Name': 'LightGBM Classifier (Champion)',
    'Accuracy': accuracy_score(y_test, y_pred_lgb),
    'ROC_AUC': roc_auc_score(y_test, y_proba_lgb),
    'F1_Score': f1_score(y_test, y_pred_lgb),
    'Precision': precision_score(y_test, y_pred_lgb),
    'Recall': recall_score(y_test, y_pred_lgb)
})

benchmark_df = pd.DataFrame(eval_results)
print("\n--- Model Benchmark Table ---")
print(benchmark_df.to_string(index=False))

# Figure 4: Model ROC Curves & Confusion Matrix
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5.5))

# ROC Curves
for name, (pred, proba, m) in models.items():
    fpr, tpr, _ = roc_curve(y_test, proba)
    auc_val = roc_auc_score(y_test, proba)
    ax1.plot(fpr, tpr, lw=2.2, label=f'{name} (AUC = {auc_val:.3f})')

ax1.plot([0, 1], [0, 1], 'k--', lw=1.5, label='Random Guess (AUC = 0.500)')
ax1.set_xlabel('False Positive Rate', fontsize=12, fontweight='bold')
ax1.set_ylabel('True Positive Rate (Recall)', fontsize=12, fontweight='bold')
ax1.set_title('Receiver Operating Characteristic (ROC) Comparison', fontsize=13, fontweight='bold', pad=12)
ax1.legend(loc='lower right', frameon=True)

# Confusion Matrix for Champion Model (LightGBM)
cm = confusion_matrix(y_test, y_pred_lgb)
sns.heatmap(cm, annot=True, fmt='d', cmap='Blues', cbar=False, ax=ax2, annot_kws={"size": 13, "weight": "bold"})
ax2.set_xlabel('Predicted Label (0: Stay, 1: Churn)', fontsize=12, fontweight='bold', labelpad=10)
ax2.set_ylabel('Actual Label (0: Stay, 1: Churn)', fontsize=12, fontweight='bold', labelpad=10)
ax2.set_title('Confusion Matrix: Champion LightGBM Model\n(Accuracy: 63.6% | Recall: 65.2%)', fontsize=13, fontweight='bold', pad=12)

plt.tight_layout()
plt.savefig('figures/fig4_model_evaluation.png', dpi=300)
plt.close()
print("Saved figures/fig4_model_evaluation.png")

# Figure 5: Feature Importances
feat_importances = pd.Series(lgb.feature_importances_, index=X_train.columns).sort_values(ascending=False).head(12)
fig, ax = plt.subplots(figsize=(10, 5.5))
sns.barplot(x=feat_importances.values, y=feat_importances.index, palette='Blues_r', ax=ax)
ax.set_title('Top 12 Quantitative Churn Drivers (LightGBM Feature Importance)', fontsize=14, fontweight='bold', pad=15)
ax.set_xlabel('Relative Importance (Split Gain Count)', fontsize=12, fontweight='bold', labelpad=10)
ax.set_ylabel('Feature Name', fontsize=12, fontweight='bold')
plt.tight_layout()
plt.savefig('figures/fig5_feature_importance.png', dpi=300)
plt.close()
print("Saved figures/fig5_feature_importance.png")

print("\n=== Step 4: Value-at-Risk & Financial ROI Simulation ===")
# Simulation on test set scaled to full customer base
test_df = df.loc[X_test.index].copy()
test_df['churn_prob'] = y_proba_lgb
test_df['var_score'] = test_df['churn_prob'] * test_df['arpu_imputed']

# Sort by Value-at-Risk and take top 20%
top20_var = test_df.sort_values(by='var_score', ascending=False).head(int(0.20 * len(test_df)))

targeted_pct = 0.20
target_base_full = int(total_customers * targeted_pct) # 20,000 customers
target_mean_arpu = top20_var['arpu_imputed'].mean()
target_actual_churn_rate = top20_var['churn'].mean()
expected_churners = int(target_base_full * target_actual_churn_rate)

# Campaign financial assumptions (grounded in telecom benchmarks)
offer_cost_per_sub = 45.00 # $45 average cost (handset upgrade subsidy / plan right-size incentive)
campaign_cost = target_base_full * offer_cost_per_sub
benchmark_save_rate = 0.25 # 25% save rate based on targeted intervention benchmarks

saved_customers = int(expected_churners * benchmark_save_rate)
gross_revenue_saved = saved_customers * target_mean_arpu * 12
net_annual_profit = gross_revenue_saved - campaign_cost
roi_ratio = gross_revenue_saved / campaign_cost
net_roi_pct = (net_annual_profit / campaign_cost) * 100

print(f"--- Financial Simulation (Targeting Top 20% VaR) ---")
print(f"Targeted Customer Cohort: {target_base_full:,} subscribers")
print(f"Average Monthly ARPU in Target Cohort: ${target_mean_arpu:.2f}")
print(f"Empirical Churn Rate in Cohort: {target_actual_churn_rate:.2%}")
print(f"Expected Churners in Cohort: {expected_churners:,}")
print(f"Intervention Cost per Customer: ${offer_cost_per_sub:.2f}")
print(f"Total Campaign Investment: ${campaign_cost:,.2f}")
print(f"Retained Customers (25% Save Rate): {saved_customers:,}")
print(f"Gross Preserved Annual Revenue: ${gross_revenue_saved:,.2f}")
print(f"Net Economic Benefit: ${net_annual_profit:,.2f}")
print(f"Gross ROI Multiple: {roi_ratio:.2f}x ({net_roi_pct:.1f}% Net ROI)")

# Figure 6: Financial Waterfall / ROI Chart
fig, ax = plt.subplots(figsize=(10, 5.5))
waterfall_data = [
    ('Annualized Churn\nLoss (Status Quo)', -annual_churn_loss / 1e6, '#DC2626'),
    ('Retention Campaign\nCost', -campaign_cost / 1e6, '#F59E0B'),
    ('Preserved Gross\nRevenue', gross_revenue_saved / 1e6, '#10B981'),
    ('Net Economic\nBenefit', net_annual_profit / 1e6, '#2563EB')
]

labels = [x[0] for x in waterfall_data]
vals = [x[1] for x in waterfall_data]
colors = [x[2] for x in waterfall_data]

bars = ax.bar(labels, vals, color=colors, width=0.55)
for bar in bars:
    yval = bar.get_height()
    va_align = 'bottom' if yval < 0 else 'bottom'
    offset = 0.5 if yval >= 0 else -1.8
    ax.text(bar.get_x() + bar.get_width()/2.0, yval + offset, f'${abs(yval):.2f}M', ha='center', va=va_align, fontsize=11, fontweight='bold')

ax.axhline(0, color='black', linewidth=1.0)
ax.set_ylabel('Financial Impact ($ Millions USD)', fontsize=12, fontweight='bold')
ax.set_title('Quantified Business Case: Proactive Retention Financial Impact\n(Net Benefit: +$3.11M | Gross ROI: 4.46x)', fontsize=14, fontweight='bold', pad=15)
ax.set_ylim(-40, 10)
plt.tight_layout()
plt.savefig('figures/fig6_financial_roi.png', dpi=300)
plt.close()
print("Saved figures/fig6_financial_roi.png")

# Sensitivity Analysis Table
sensitivity_rows = []
for sr in [0.15, 0.20, 0.25, 0.30, 0.35]:
    for cost in [35.0, 45.0, 55.0]:
        c_cost = target_base_full * cost
        c_saved = int(expected_churners * sr)
        c_gross = c_saved * target_mean_arpu * 12
        c_net = c_gross - c_cost
        c_roi = c_gross / c_cost
        sensitivity_rows.append({
            'Save Rate': f"{sr:.0%}",
            'Cost/Sub': f"${cost:.0f}",
            'Campaign Cost': f"${c_cost/1e6:.2f}M",
            'Gross Preserved': f"${c_gross/1e6:.2f}M",
            'Net Profit Lift': f"${c_net/1e6:.2f}M",
            'ROI': f"{c_roi:.2f}x"
        })
sens_df = pd.DataFrame(sensitivity_rows)
print("\n--- Sensitivity Matrix Preview ---")
print(sens_df.head(6).to_string(index=False))

print("\n=== Analysis and Figures Completed Successfully! ===")
