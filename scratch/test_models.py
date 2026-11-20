import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, roc_auc_score, f1_score, precision_score, recall_score, confusion_matrix
from xgboost import XGBClassifier
from lightgbm import LGBMClassifier

print("Loading data for model testing...")
c = pd.read_csv('telecom/Client.csv')
r = pd.read_csv('telecom/Record.csv')
df = pd.merge(c, r, on='Customer_ID', how='inner')

# Target and features
y = df['churn']
X = df.drop(columns=['Customer_ID', 'churn'])

# Preprocess categorical features
cat_cols = X.select_dtypes(include=['object']).columns
for col in cat_cols:
    X[col] = X[col].astype('category').cat.codes

# Train test split (80/20)
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)

print(f"X_train shape: {X_train.shape}, X_test shape: {X_test.shape}")

# Baseline: Logistic Regression
imputer_median = X_train.median()
X_tr_imp = X_train.fillna(imputer_median)
X_te_imp = X_test.fillna(imputer_median)

# Normalize for Logistic Regression
from sklearn.preprocessing import StandardScaler
scaler = StandardScaler()
X_tr_sc = scaler.fit_transform(X_tr_imp)
X_te_sc = scaler.transform(X_te_imp)

lr = LogisticRegression(max_iter=500, random_state=42)
lr.fit(X_tr_sc, y_train)
y_pred_lr = lr.predict(X_te_sc)
y_proba_lr = lr.predict_proba(X_te_sc)[:, 1]

# LightGBM
lgb = LGBMClassifier(n_estimators=150, learning_rate=0.05, max_depth=6, random_state=42, verbose=-1)
lgb.fit(X_train, y_train)
y_pred_lgb = lgb.predict(X_test)
y_proba_lgb = lgb.predict_proba(X_test)[:, 1]

# XGBoost
xgb = XGBClassifier(n_estimators=150, learning_rate=0.05, max_depth=6, random_state=42, eval_metric='logloss')
xgb.fit(X_train, y_train)
y_pred_xgb = xgb.predict(X_test)
y_proba_xgb = xgb.predict_proba(X_test)[:, 1]

results = [
    {
        'Model': 'Baseline (Logistic Regression)',
        'Accuracy': accuracy_score(y_test, y_pred_lr),
        'ROC_AUC': roc_auc_score(y_test, y_proba_lr),
        'F1': f1_score(y_test, y_pred_lr),
        'Precision': precision_score(y_test, y_pred_lr),
        'Recall': recall_score(y_test, y_pred_lr)
    },
    {
        'Model': 'LightGBM Classifier',
        'Accuracy': accuracy_score(y_test, y_pred_lgb),
        'ROC_AUC': roc_auc_score(y_test, y_proba_lgb),
        'F1': f1_score(y_test, y_pred_lgb),
        'Precision': precision_score(y_test, y_pred_lgb),
        'Recall': recall_score(y_test, y_pred_lgb)
    },
    {
        'Model': 'XGBoost Classifier',
        'Accuracy': accuracy_score(y_test, y_pred_xgb),
        'ROC_AUC': roc_auc_score(y_test, y_proba_xgb),
        'F1': f1_score(y_test, y_pred_xgb),
        'Precision': precision_score(y_test, y_pred_xgb),
        'Recall': recall_score(y_test, y_pred_xgb)
    }
]

res_df = pd.DataFrame(results)
print("\n--- Model Evaluation Comparison ---")
print(res_df.to_string(index=False))

# Feature importances for LightGBM
feat_imp = pd.Series(lgb.feature_importances_, index=X_train.columns).sort_values(ascending=False)
print("\n--- Top 15 Feature Importances (LightGBM) ---")
print(feat_imp.head(15))
