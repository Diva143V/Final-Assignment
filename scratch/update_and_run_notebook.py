import json
import subprocess
import sys

nb_path = 'DiwakarVenkat_notebook.ipynb'

with open(nb_path, 'r', encoding='utf-8') as f:
    nb = json.load(f)

# Update Cell 0
cell_0_text = """# GCI World 2026 Final Assignment: Telecom Subscriber Retention & Value-at-Risk Proposal
**Author:** Diwakar Venkat  
**Omnicampus ID:** DiwakarVenkat  
**Role:** Associate Consultant, Telecom IT & Analytics Strategy Practice  
**Client:** Company A (Anonymous Telecommunications Service Provider)  

---

## 1. Executive Context & Engagement Scope

### 1.1 The Business Problem & Market Dynamics
Company A is a major telecommunications operator with extensive historical subscriber records (~100,000 customers across ~100 operational and billing attributes). However, Company A currently faces a critical strategic crisis: **a baseline churn rate of 49.56%** evaluated over an empirical **31–60 day observation horizon** following the historical snapshot, resulting in the loss of **$34.45M annually** in recurring billing revenue out of a $70.21M baseline. 

Company A has limited in-house machine learning expertise and historically relied on passive, reactive customer retention triage (e.g., waiting for dissatisfied customers to call customer care to request cancellation).

#### Industry Economics & Acronym Definitions
- **ARPU (Average Revenue Per User):** Mean monthly recurring billing per subscriber ($58.72 across Company A's entire fleet; $116.71 in the top 20% Value-at-Risk segment; $157.87 in Decile 10).
- **MOU (Minutes of Use):** Monthly total voice/call minutes consumed by a subscriber.
- **CAC (Customer Acquisition Cost):** Fully loaded expense to acquire a new subscriber via device subsidies, retail dealer commissions, and marketing (~$315+ per new gross add across OECD / North American postpaid benchmarks).
- **CRC (Customer Retention Cost):** Average intervention investment required to retain an at-risk subscriber ($45.00 targeted offer).
- **OECD:** Organisation for Economic Co-operation and Development wireless benchmark peer group (Bain & Company, McKinsey & Company, Analysys Mason).

### 1.2 Proof of Concept (PoC) Objectives
1. **Exploratory Data Analysis (EDA):** Identify client-specific behavioral triggers and root causes of subscriber defection, specifically the 1-year handset replacement cliff (`eqpdays`) and pre-churn usage velocity decay (`change_mou`).
2. **Leakage-Free Machine Learning Benchmarking:** Construct and validate multiple statistical and machine learning architectures (Logistic Regression, Random Forest, XGBoost, and LightGBM champion) evaluated across ROC-AUC, Accuracy, F1-Score, Precision, and Recall.
3. **Interpretability & Business Levers:** Extract quantitative feature importances to uncover actionable intervention levers for non-technical executive leadership.
4. **Quantified Business Proposal:** Propose an evidence-based retention strategy—the **"Value-at-Risk (VaR) Lifecycle Retention Engine"**—with transparent financial modeling demonstrating gross preserved revenue ($4.01M), campaign investment ($900k), net profit lift (+$3.11M gross / +$1.11M margin-adjusted), and multi-million dollar ROI (4.46x).
"""

# Update Cell 21
cell_21_text = """### Analysis of Model Performance & Selection
#### Evaluation Metric Definitions
- **ROC-AUC (Receiver Operating Characteristic Area Under the Curve):** Measures overall discriminative capacity across all classification thresholds, independent of decision cutoffs or class prevalence.
- **PR-AUC (Precision-Recall Area Under the Curve):** Evaluates the precision-recall trade-off, critical for assessing the efficiency of marketing intervention spend against false positive waste.
- **Recall (Sensitivity):** Proportion of actual churners correctly detected by the model (crucial for churn mitigation where missing a churner costs $1,400+/year).

#### Benchmark Comparative Insights
- **The Baseline:** Logistic Regression delivers 60.25% accuracy and 0.6419 ROC-AUC, confirming linear boundaries are insufficient to capture the multifaceted non-linear dynamics of customer defection.
- **Gradient Boosted Ensembles:** Both XGBoost and LightGBM significantly outperform the baseline, reaching **0.691–0.693 ROC-AUC** and **64.4% Recall** with 63.6% accuracy.
- **Champion Model Selection: LightGBM.** 
  While XGBoost and LightGBM produce statistically equivalent discrimination, LightGBM trains ~6x faster and possesses superior inference efficiency (<5ms latency per prediction), making it the optimal engine for high-volume enterprise CRM batch scoring.
"""

# Update Cell 32
cell_32_text = """### Sensitivity Analysis & Margin-Adjusted Economics
Across every scenario tested—even under highly pessimistic assumptions (15% save rate, $55 cost/sub)—the retention program yields:
- **+$1.31M in net profit lift** with a **2.19x ROI**.
- **Base-Case Financial Returns (25% Save Rate, $45 Cost/Sub):**
  * **Target Cohort:** 20,000 subscribers (Top 20% VaR)
  * **Retention Campaign Cost:** $900,000 ($45.00/user)
  * **Preserved Accounts (25% save rate):** 2,866 subscribers
  * **Gross Preserved Revenue:** $4,014,045/year ($4.01M/year)
  * **Net Economic Profit Lift (Gross):** +$3,114,045/year (+$3.11M/year; 4.46x gross ROI / 346.0% net ROI)
  * **Payback Period:** 2.7 months
- **Contribution Margin Realities (CFO Evaluation):**
  * Wireless service delivery entails network operating costs, interconnect/roaming fees, and billing maintenance. Assuming a standard conservative 50% contribution margin proxy on gross revenue:
    $$\\text{Margin-Adjusted Economic Lift} = (\\$4,014,045 \\times 0.50) - \\$900,000 = +\\$1,107,023/\\text{year}$$
  * Even after absorbing full network operating costs and campaign expenses, the program delivers **+$1.11M in net margin contribution** with a **2.23x margin-adjusted ROI**.
- Adding the secondary Handset Cliff renewal campaign across the broader base restores an additional ~$800k–$1.0M annually, lifting total enterprise impact past **$4.0M/year**.
"""

nb['cells'][0]['source'] = [cell_0_text]
nb['cells'][21]['source'] = [cell_21_text]
nb['cells'][32]['source'] = [cell_32_text]

with open(nb_path, 'w', encoding='utf-8') as f:
    json.dump(nb, f, indent=1)

print("Updated DiwakarVenkat_notebook.ipynb successfully!")
