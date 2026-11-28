"""Shared data loading, feature engineering, and financial simulation helpers."""

import pandas as pd
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)


def load_and_merge_data(client_path='telecom/Client.csv', record_path='telecom/Record.csv'):
    """Load Client and Record CSVs and inner-join on Customer_ID."""
    client_df = pd.read_csv(client_path)
    record_df = pd.read_csv(record_path)
    merged_df = pd.merge(client_df, record_df, on='Customer_ID', how='inner')
    return client_df, record_df, merged_df


def engineer_features(raw_df):
    """Create domain-specific telecom churn features without target leakage."""
    featured = raw_df.copy()
    featured['cliff_300_420'] = ((featured['eqpdays'] >= 300) & (featured['eqpdays'] <= 420)).astype(int)
    featured['cliff_peak_330_390'] = ((featured['eqpdays'] >= 330) & (featured['eqpdays'] <= 390)).astype(int)
    featured['eqp_years'] = featured['eqpdays'] / 365.25
    featured['handset_turnover'] = featured['phones'] / (featured['months'] / 12.0 + 1.0)
    featured['usage_drop_20'] = (featured['change_mou'] < -20).astype(int)
    featured['usage_drop_40'] = (featured['change_mou'] < -40).astype(int)
    featured['rev_drop_20'] = (featured['change_rev'] < -20).astype(int)
    featured['overage_mou_ratio'] = featured['ovrmou_Mean'] / (featured['mou_Mean'] + 1.0)
    featured['overage_rev_ratio'] = featured['ovrrev_Mean'] / (featured['rev_Mean'] + 1.0)
    featured['has_overage'] = (featured['ovrmou_Mean'] > 0).astype(int)
    featured['bill_shock'] = ((featured['ovrrev_Mean'] > 10) & (featured['change_rev'] > 15)).astype(int)
    featured['call_failure_rate'] = featured['drop_blk_Mean'] / (featured['attempt_Mean'] + 1.0)
    featured['vce_drop_ratio'] = featured['drop_vce_Mean'] / (featured['plcd_vce_Mean'] + 1.0)
    featured['care_call_ratio'] = featured['custcare_Mean'] / (
        featured['totcalls'] / (featured['months'] + 1.0) + 1.0
    )
    featured['care_per_mou'] = featured['cc_mou_Mean'] / (featured['mou_Mean'] + 1.0)
    featured['is_multiline'] = (featured['actvsubs'] > 1).astype(int)
    featured['multiline_ratio'] = featured['actvsubs'] / (featured['uniqsubs'] + 1.0)
    featured['rev_per_mou'] = featured['rev_Mean'] / (featured['mou_Mean'] + 1.0)
    featured['base_charge_ratio'] = featured['totmrc_Mean'] / (featured['rev_Mean'] + 1.0)
    return featured


def compute_classification_metrics(model_name, y_true, y_pred, y_proba):
    """Compute standard binary classification metrics for benchmarking."""
    return {
        'Model Name': model_name,
        'Accuracy': float(accuracy_score(y_true, y_pred)),
        'ROC_AUC': float(roc_auc_score(y_true, y_proba)),
        'PR_AUC': float(average_precision_score(y_true, y_proba)),
        'F1_Score': float(f1_score(y_true, y_pred)),
        'Precision': float(precision_score(y_true, y_pred)),
        'Recall': float(recall_score(y_true, y_pred)),
    }


def simulate_retention_economics(
    cohort_df,
    scale_factor,
    offer_cost_per_sub=45.0,
    save_rate=0.25,
    contribution_margin=0.50,
):
    """Simulate annual retention economics and break-even save rate for a cohort."""
    targeted_subs = int(round(len(cohort_df) * scale_factor))
    mean_arpu = float(cohort_df['arpu_imputed'].mean())
    empirical_churn_rate = float(cohort_df['churn'].mean())
    expected_churners = int(round(targeted_subs * empirical_churn_rate))
    campaign_cost = targeted_subs * offer_cost_per_sub
    saved_accounts = int(round(expected_churners * save_rate))
    gross_preserved = saved_accounts * mean_arpu * 12.0
    net_profit_gross = gross_preserved - campaign_cost
    margin_adjusted_net = (gross_preserved * contribution_margin) - campaign_cost
    roi_gross = gross_preserved / campaign_cost if campaign_cost > 0 else 0.0
    roi_margin_adj = (gross_preserved * contribution_margin) / campaign_cost if campaign_cost > 0 else 0.0
    # Break-even save rate on margin-adjusted basis:
    # (expected_churners * sr * mean_arpu * 12 * contribution_margin) = campaign_cost
    denom = expected_churners * mean_arpu * 12.0 * contribution_margin
    breakeven_save_rate = campaign_cost / denom if denom > 0 else 1.0
    return {
        'target_subs': targeted_subs,
        'target_arpu': mean_arpu,
        'target_churn': empirical_churn_rate,
        'expected_churners': expected_churners,
        'offer_cost_per_sub': offer_cost_per_sub,
        'save_rate': save_rate,
        'contribution_margin': contribution_margin,
        'campaign_cost': campaign_cost,
        'saved_accounts': saved_accounts,
        'gross_preserved': gross_preserved,
        'net_profit_gross': net_profit_gross,
        'margin_adj_net': margin_adjusted_net,
        'roi_gross': roi_gross,
        'roi_margin_adj': roi_margin_adj,
        'breakeven_save_rate': breakeven_save_rate,
        'net_roi_pct': (net_profit_gross / campaign_cost) * 100.0 if campaign_cost > 0 else 0.0,
        'payback_months': campaign_cost / ((gross_preserved * contribution_margin) / 12.0) if gross_preserved > 0 else 0.0,
    }
