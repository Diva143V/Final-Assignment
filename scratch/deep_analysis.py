import pandas as pd
import numpy as np

print("Loading dataset...")
c = pd.read_csv('telecom/Client.csv')
r = pd.read_csv('telecom/Record.csv')
df = pd.merge(c, r, on='Customer_ID', how='inner')

print(f"Total customers: {len(df)}")
print(f"Total monthly revenue: ${df['rev_Mean'].sum():,.2f}")
print(f"Average monthly revenue (ARPU): ${df['rev_Mean'].mean():.2f}")
print(f"Overall churn rate: {df['churn'].mean():.2%}")

# Annualized revenue and churn revenue loss
total_rev = df['rev_Mean'].sum()
annual_rev = total_rev * 12
churned_rev = df[df['churn'] == 1]['rev_Mean'].sum()
annual_churn_loss = churned_rev * 12
print(f"Annualized total revenue: ${annual_rev:,.2f}")
print(f"Annualized revenue lost to churn: ${annual_churn_loss:,.2f} ({annual_churn_loss/annual_rev:.2%})")

# Value at Risk segmentation
df['rev_decile'] = pd.qcut(df['rev_Mean'].fillna(df['rev_Mean'].median()), q=10, labels=False)
rev_by_decile = df.groupby('rev_decile').agg(
    count=('Customer_ID', 'count'),
    mean_rev=('rev_Mean', 'mean'),
    total_rev=('rev_Mean', 'sum'),
    churn_rate=('churn', 'mean')
)
rev_by_decile['pct_total_rev'] = rev_by_decile['total_rev'] / total_rev
print("\n--- Revenue Deciles and Churn ---")
print(rev_by_decile.to_string())

# High value segment (Top 20% ARPU)
top20 = df[df['rev_decile'] >= 8]
print(f"\nTop 20% revenue customers count: {len(top20)}")
print(f"Top 20% revenue share: {top20['rev_Mean'].sum() / total_rev:.2%}")
print(f"Top 20% churn rate: {top20['churn'].mean():.2%}")
print(f"Top 20% average ARPU: ${top20['rev_Mean'].mean():.2f}")

# Look at bill shock (overages)
df['has_overage'] = df['ovrmou_Mean'] > 0
print("\n--- Churn by Overage Occurrence ---")
print(df.groupby('has_overage').agg(
    count=('Customer_ID', 'count'),
    mean_rev=('rev_Mean', 'mean'),
    churn_rate=('churn', 'mean'),
    ovr_mean=('ovrrev_Mean', 'mean')
))

# Look at contract / handset milestone (eqpdays)
df['contract_expiring'] = (df['eqpdays'] >= 300) & (df['eqpdays'] <= 420)
print("\n--- Churn around 1-Year Equipment Anniversary (300-420 days) ---")
print(df.groupby('contract_expiring').agg(
    count=('Customer_ID', 'count'),
    churn_rate=('churn', 'mean'),
    mean_eqpdays=('eqpdays', 'mean')
))
