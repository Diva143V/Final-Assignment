# Stage 6: Comprehension Test & Ambiguity Audit Report

**Target Document:** `implementation_plan.md` (Lines 1–140)  
**Evaluator Persona:** Naive Reader / External Stakeholder (Zero assumed institutional knowledge)

---

## 1. High-Level Architecture Paraphrase

### What this proposes
The document outlines an IT consulting proposal for "Company A," an anonymous telecommunications provider experiencing a ~49.6% subscriber churn rate that accounts for an annual revenue loss of $34.45M out of $70.21M in total billing. To resolve this, the plan proposes developing a predictive retention system based on machine learning, analyzing ~100,000 subscriber records across two database tables (`Client.csv` and `Record.csv`). The proposal translates these analytical findings into a two-pillar commercial strategy: a proactive equipment upgrade program targeting subscribers approaching their 1-year contract mark, and a "Value-at-Risk" retention program prioritizing high-revenue subscribers exhibiting declining call usage. The final deliverables comprise a 15-slide executive presentation, an end-to-end Python analysis notebook, and an academic/industry reference document formatted for an evaluation platform called Omnicampus.

### How the existing system works, per this document
According to the document, Company A currently collects detailed transactional, billing, and operational usage records for its subscriber base, but possesses no internal machine learning capabilities or predictive modeling workflows. Operational management is reactive: subscribers churn en masse when their mobile equipment reaches 300–420 days of age (where churn peaks at 58.5%), and the company fails to intervene during the 30–60 day window when subscriber call minutes drop sharply (-22.8%). Marketing and retention spend is either absent or untargeted, treating all subscribers uniformly despite the top 20% of subscribers generating over 42% of total revenue.

---

## 2. Execution & Implementation Paraphrase

### Detailed Execution Steps & Data Flow
1. **Data Ingestion & Integration:** The project merges two relational tabular files (`Client.csv` and `Record.csv`) using `Customer_ID` as the primary key to form an integrated dataset of approximately 100,000 rows and 100 features.
2. **Exploratory Data Analysis (EDA):** The data is analyzed to uncover structural churn drivers, specifically focusing on equipment tenure (`eqpdays`), usage velocity trends (`change_mou`), overage fees (`ovrmou_Mean`), monthly recurring charges (`totmrc_Mean`), and revenue distribution deciles.
3. **Data Preprocessing & Feature Engineering:**
   - Features with more than 70% missing values are removed; remaining missing entries are filled using median and mode imputation.
   - Categorical columns are encoded without information leakage.
   - Domain-specific behavioral ratios are calculated (usage drop ratios, overage shares, contract cliff flags).
   - The data is split into training (80%) and testing (20%) sets using stratified sampling prior to fitting data transformers.
4. **Machine Learning Benchmarking:** Four classification models are trained and evaluated on the held-out test set:
   - Logistic Regression (interpretable baseline)
   - Random Forest Classifier
   - XGBoost Classifier
   - LightGBM Classifier (selected champion)
   - Models are assessed on Accuracy, ROC-AUC, PR-AUC, F1-Score, Precision, and Recall.
5. **Model Explainability & Strategic Translation:** Global feature importances (split gain and weight) are extracted to identify primary churn triggers. Predictions are combined with customer billing data to compute an expected revenue loss metric ($P(\text{churn}) \times \text{revenue}$).
6. **Commercial Simulation & Deliverable Production:**
   - Financial models project net preserved revenue by applying an assumed customer save rate (15%–35%) and campaign incentive cost ($25–$75) to the top 20% value-at-risk cohort.
   - Deliverables are compiled into a 15-slide PDF deck (`Company_A_PoC_Proposal_Slides.pdf`), an executable Jupyter Notebook (`final_assignment_analysis.ipynb`), and a citation list (`REFERENCES.md`).
7. **Verification Steps:** Automated validation checks that the notebook executes headlessly without error, that the PDF deck does not exceed 15 slides, and that all seven competition requirements are fulfilled.

---

## 3. Comprehension Findings & Ambiguity Audit

### Finding 1: Circular Logic / Target Leakage in Feature Engineering
- **Severity:** 🔴 Blocker
- **Affected Scope:** Section 4: Feature Engineering & Preprocessing (Line 64)
- **Discrepancy Description & Rationale:** Line 64 lists `var_score` defined as $(P(\text{churn}) \times \text{rev})$ as an "Engineered domain feature" created alongside `usage_drop_ratio` and `overage_share` in Section 4, *prior* to training and benchmarking the machine learning models in Section 5. A naive reader or technical auditor cannot understand how $P(\text{churn})$ (the predicted probability of churn from a model) can be fed as an input feature into the very models tasked with predicting churn. In reality, Value-at-Risk is an output-layer business metric computed *post-scoring* in Section 7, not an input feature. Presenting it under Section 4 creates severe confusion regarding data leakage.

### Finding 2: Unexplained and Conflicting Financial ROI Math
- **Severity:** 🔴 Blocker
- **Affected Scope:** Component 2: Presentation Deck (Lines 90, 101, 103) & Formula (Line 78)
- **Discrepancy Description & Rationale:** 
  1. Slide 2 (Line 90) claims a "$4.2M net annual benefit (ROI 3.8x)". Slide 13 (Line 101) lists the breakdown: "$6.1M gross revenue saved, $1.9M retention program cost, $4.2M net profit lift, 3.8x ROI". However, $\$6.1\text{M} / \$1.9\text{M} = 3.21\text{x}$ (Gross ROI) and Net ROI would be $\$4.2\text{M} / \$1.9\text{M} = 2.21\text{x}$ (or 221%). The figure **3.8x** is mathematically irreconcilable with the stated financial values.
  2. The financial equation in Line 78 subtracts campaign cost directly from gross preserved billing revenue to calculate "Net Preserved Revenue", assuming 100% operating profit margins on telecom services. A corporate CFO reading this proposal will flag that delivering wireless services incurs marginal network and operational costs.

### Finding 3: Cryptic Database Field Names in Executive Narrative
- **Severity:** 🔶 Major
- **Affected Scope:** Section 3 (Lines 57–59) & Slide 5, 6, 10 (Lines 93, 94, 98)
- **Discrepancy Description & Rationale:** The document repeatedly relies on raw SQL/database variable names (`change_mou`, `change_rev`, `ovrmou_Mean`, `totmrc_Mean`, `eqpdays`) without defining them inline:
  - An outside reader does not know that `mou` stands for "Minutes of Use" or over what period `change_mou` is calculated (month-over-month, 3-month rolling average, etc.).
  - `ovrmou_Mean` (mean overage minutes) and `totmrc_Mean` (mean total monthly recurring charges) are unreadable to a non-technical executive.
  - `eqpdays` is not explicitly defined as the number of days since the subscriber's current handset was activated.

### Finding 4: Undefined Telecom & Business Acronyms
- **Severity:** 🔶 Major
- **Affected Scope:** Section 1 (Line 53), Section 3 (Line 60), Slide 3 (Line 91)
- **Discrepancy Description & Rationale:** The plan references critical telecom economic metrics without definitions:
  - **ARPU:** Used extensively (Lines 53, 60, 70, 78, 95) without defining "Average Revenue Per User".
  - **CAC vs. CRC:** Line 53 and Line 91 cite "CAC ($315+ per new subscriber vs $45 retention cost)" without defining Customer Acquisition Cost (CAC) or Customer Retention Cost (CRC).
  - **OECD:** Line 43 cites "Global OECD mobile telecommunications market" without explaining that OECD refers to the Organization for Economic Co-operation and Development benchmark group.

### Finding 5: Undefined Evaluation Metrics & "Value-Weighted F1" Phantom Metric
- **Severity:** 🔶 Major
- **Affected Scope:** Section 5 (Lines 71) & Slide 8 (Line 96)
- **Discrepancy Description & Rationale:**
  - The plan lists `ROC-AUC` and `PR-AUC` without clarifying what these metrics measure (discriminative capacity across probability thresholds) or why they matter to business leaders compared to raw accuracy.
  - Slide 8 (Line 96) specifies the use of "ROC-AUC & Value-Weighted F1 over raw accuracy". While ROC-AUC is standard, "Value-Weighted F1" is never defined, mathematically formulated, or referenced anywhere else in the document or standard scikit-learn libraries.

### Finding 6: Unstated Churn Rate Time Horizon
- **Severity:** 🔶 Major
- **Affected Scope:** Executive Goal Description (Line 6)
- **Discrepancy Description & Rationale:** Line 6 states that Company A suffers from a "~49.6% churn rate". In the telecommunications industry, churn is almost universally tracked as a monthly metric (typically 1.5%–2.5%). If Company A's monthly churn were 49.6%, its entire customer base would disappear within months. If 49.6% represents the historical binary label distribution in the static 100k-record sample, the document must state this explicitly.

### Finding 7: Inconsistent Artifact Naming
- **Severity:** 🔷 Nit
- **Affected Scope:** Lines 36, 52, 87, 105, 125, 127 vs. Actual Deliverables
- **Discrepancy Description & Rationale:** Lines 36, 52, and 105 state that the deliverables to be created are `Company_A_PoC_Proposal_Slides.pdf` and `final_assignment_analysis.ipynb`. However, the actual generated and validated project workspace files are named `DiwakarVenkat_slides.pdf` and `DiwakarVenkat_notebook.ipynb` per Omnicampus account rules. The implementation plan should reflect the actual filenames to prevent reader confusion.

### Finding 8: Undefined Project Context ("GCI World 2026" & "Omnicampus")
- **Severity:** 🔷 Nit
- **Affected Scope:** Lines 4, 14, 33, 36, 110
- **Discrepancy Description & Rationale:** The document repeatedly refers to "GCI World 2026" and "Omnicampus" without context. A reader outside this specific course/competition does not know whether Omnicampus is a client corporate intranet, an academic evaluation portal, or a SaaS platform. A single clarifying sentence explaining that this project is an assignment for the GCI World competition submitted via the Omnicampus portal is required.
