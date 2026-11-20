import pandas as pd
import numpy as np

print("Loading data...")
c = pd.read_csv('telecom/Client.csv')
r = pd.read_csv('telecom/Record.csv')

print(f"Client shape: {c.shape}, Record shape: {r.shape}")
df = pd.merge(c, r, on='Customer_ID', how='inner')
print(f"Merged shape: {df.shape}")
print(f"Overall churn rate: {df['churn'].mean():.4%}")

key_cols = ['rev_Mean', 'mou_Mean', 'totmrc_Mean', 'eqpdays', 'custcare_Mean', 'drop_vce_Mean', 'ovrmou_Mean', 'months', 'change_mou', 'change_rev']
stats = []
for col in key_cols:
    if col in df.columns:
        s = df[col]
        stay = df[df['churn'] == 0][col].mean()
        churn = df[df['churn'] == 1][col].mean()
        stats.append({
            'feature': col,
            'mean': s.mean(),
            'median': s.median(),
            'missing': s.isna().sum(),
            'churn=0_mean': stay,
            'churn=1_mean': churn,
            'diff': churn - stay
        })

stats_df = pd.DataFrame(stats)
print("\n--- Key Columns Comparison (Stay vs Churn) ---")
print(stats_df.to_string())

# Check equipment age groups
print("\n--- Churn by Equipment Days Quartiles ---")
df['eqp_bin'] = pd.qcut(df['eqpdays'].dropna(), q=5)
print(df.groupby('eqp_bin', observed=False)['churn'].agg(['count', 'mean']))

# Check revenue and usage change
print("\n--- Churn by change_mou Quartiles ---")
df['change_mou_bin'] = pd.qcut(df['change_mou'].dropna(), q=5)
print(df.groupby('change_mou_bin', observed=False)['churn'].agg(['count', 'mean']))

# Check customer care calls
print("\n--- Churn by Customer Care Calls ---")
df['cc_has'] = df['custcare_Mean'] > 0
print(df.groupby('cc_has', observed=False)['churn'].agg(['count', 'mean']))

# Check credit class and spending limit
if 'asl_flag' in df.columns:
    print("\n--- Churn by Account Spending Limit (asl_flag) ---")
    print(df.groupby('asl_flag', observed=False)['churn'].agg(['count', 'mean']))

# Check refurb_new
if 'refurb_new' in df.columns:
    print("\n--- Churn by Refurb/New ---")
    print(df.groupby('refurb_new', observed=False)['churn'].agg(['count', 'mean']))
