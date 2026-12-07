# Tuning-range check on c1 (sensitivity, c1 only)

Written by `src/13_tuning_range_check_c1.py` (30 Nov 2026). **Only the train run c1 is read; c2 is not used.** No stored result, setting or c2 score is changed; the configurations evaluated on c2 stay those of `06c_tuned_models.py`.

Why: in the widened nested search the random forest (B) and XGBoost (B + S) chose settings at the edge of their ranges in all 5 outer folds. This check repeats the same nested cross-validation (06c's `nested_cv`: outer 5, inner 3 folds, stratified and grouped by user, seed 42, same model builders and class weights) with ranges that go further at those edges. The original ranges are rerun on the same folds (it reproduces the stored mean AUPRC). The wider spaces are larger, so 24 random settings are drawn instead of 12. c1 prevalence: 0.067 (1,169 of 17,483 users) = chance level of AUPRC.

## Result

| model (features) | search | settings tried | AUPRC, mean +- SD (5 outer folds) | ROC-AUC, mean +- SD | folds with a setting at an edge | minutes | Delta AUPRC vs original, mean over folds (min to max) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Random forest (B) | original ranges (stored, 06c) | 12 | 0.1595 +- 0.0060 | 0.6964 (SD: see rerun) | 5 of 5 | - |  |
| Random forest (B) | original ranges (rerun) | 12 | 0.1595 +- 0.0060 | 0.6964 +- 0.0114 | 5 of 5 | 8 |  |
| Random forest (B) | wider ranges | 24 | 0.1614 +- 0.0082 | 0.6989 +- 0.0172 | 5 of 5 | 15 | +0.0019 (-0.0052 to +0.0084) |
| XGBoost (B + S) | original ranges (stored, 06c) | 12 | 0.1583 +- 0.0107 | 0.6979 (SD: see rerun) | 5 of 5 | - |  |
| XGBoost (B + S) | original ranges (rerun) | 12 | 0.1583 +- 0.0107 | 0.6979 +- 0.0127 | 5 of 5 | 6 |  |
| XGBoost (B + S) | wider ranges | 24 | 0.1588 +- 0.0085 | 0.6999 +- 0.0141 | 5 of 5 | 14 | +0.0005 (-0.0073 to +0.0063) |

Delta AUPRC is per outer fold (same folds), wider minus original rerun.

## Search ranges

- **Random forest (B)**, wider ranges:
  - `max_depth`: [2, 3, 4, 5, 6, 8]
  - `min_samples_leaf`: [300, 200, 100, 50, 20, 5]
  - `max_features`: [0.05, 'sqrt', 0.3, 0.5, 0.7, 1.0]
  - original: `max_depth` [3, 5, 8, 12, 20, None]; `min_samples_leaf` [100, 50, 20, 10, 5, 1]; `max_features` ['sqrt', 0.3, 0.5]
- **XGBoost (B + S)**, wider ranges:
  - `max_depth`: [1, 2, 3, 4]
  - `learning_rate`: [0.001, 0.002, 0.005, 0.01, 0.03]
  - `n_estimators`: [200, 500, 1000, 2000, 3000, 5000]
  - `min_child_weight`: [200, 100, 50, 20, 5]
  - `reg_lambda`: [100.0, 30.0, 10.0, 1.0]
  - `colsample_bytree`: [0.3, 0.5, 0.7, 0.9]
  - original: `max_depth` [1, 2, 3, 4, 6]; `learning_rate` [0.005, 0.01, 0.03, 0.1]; `n_estimators` [200, 500, 1000, 2000]; `min_child_weight` [50, 20, 5, 1]; `reg_lambda` [100.0, 30.0, 10.0, 1.0]; `colsample_bytree` [0.5, 0.7, 0.9]

## Per outer fold

| model (features) | search | outer fold | AUPRC | ROC-AUC | chosen setting | at an edge |
| --- | --- | --- | --- | --- | --- | --- |
| Random forest (B) | original ranges (rerun) | 1 | 0.1548 | 0.7092 | {'min_samples_leaf': 100, 'max_features': 0.5, 'max_depth': 5} | min_samples_leaf=100, max_features=0.5 |
| Random forest (B) | original ranges (rerun) | 2 | 0.1560 | 0.6868 | {'min_samples_leaf': 100, 'max_features': 0.5, 'max_depth': 5} | min_samples_leaf=100, max_features=0.5 |
| Random forest (B) | original ranges (rerun) | 3 | 0.1565 | 0.6898 | {'min_samples_leaf': 100, 'max_features': 0.5, 'max_depth': 5} | min_samples_leaf=100, max_features=0.5 |
| Random forest (B) | original ranges (rerun) | 4 | 0.1693 | 0.7084 | {'min_samples_leaf': 5, 'max_features': 0.3, 'max_depth': 3} | max_depth=3 |
| Random forest (B) | original ranges (rerun) | 5 | 0.1610 | 0.6879 | {'min_samples_leaf': 100, 'max_features': 0.5, 'max_depth': 5} | min_samples_leaf=100, max_features=0.5 |
| Random forest (B) | wider ranges | 1 | 0.1496 | 0.7103 | {'min_samples_leaf': 100, 'max_features': 0.05, 'max_depth': 8} | max_features=0.05, max_depth=8 |
| Random forest (B) | wider ranges | 2 | 0.1572 | 0.6788 | {'min_samples_leaf': 50, 'max_features': 0.05, 'max_depth': 5} | max_features=0.05 |
| Random forest (B) | wider ranges | 3 | 0.1625 | 0.6931 | {'min_samples_leaf': 100, 'max_features': 0.05, 'max_depth': 8} | max_features=0.05, max_depth=8 |
| Random forest (B) | wider ranges | 4 | 0.1684 | 0.7221 | {'min_samples_leaf': 100, 'max_features': 0.05, 'max_depth': 8} | max_features=0.05, max_depth=8 |
| Random forest (B) | wider ranges | 5 | 0.1694 | 0.6903 | {'min_samples_leaf': 50, 'max_features': 0.05, 'max_depth': 5} | max_features=0.05 |
| XGBoost (B + S) | original ranges (rerun) | 1 | 0.1478 | 0.7068 | {'reg_lambda': 10.0, 'n_estimators': 2000, 'min_child_weight': 50, 'max_depth': 1, 'learning_rate': 0.005, 'colsample_bytree': 0.7} | n_estimators=2000, min_child_weight=50, max_depth=1, learning_rate=0.005 |
| XGBoost (B + S) | original ranges (rerun) | 2 | 0.1472 | 0.6830 | {'reg_lambda': 10.0, 'n_estimators': 2000, 'min_child_weight': 50, 'max_depth': 1, 'learning_rate': 0.005, 'colsample_bytree': 0.7} | n_estimators=2000, min_child_weight=50, max_depth=1, learning_rate=0.005 |
| XGBoost (B + S) | original ranges (rerun) | 3 | 0.1721 | 0.6924 | {'reg_lambda': 10.0, 'n_estimators': 2000, 'min_child_weight': 50, 'max_depth': 1, 'learning_rate': 0.005, 'colsample_bytree': 0.7} | n_estimators=2000, min_child_weight=50, max_depth=1, learning_rate=0.005 |
| XGBoost (B + S) | original ranges (rerun) | 4 | 0.1634 | 0.7148 | {'reg_lambda': 10.0, 'n_estimators': 200, 'min_child_weight': 20, 'max_depth': 3, 'learning_rate': 0.01, 'colsample_bytree': 0.5} | n_estimators=200, colsample_bytree=0.5 |
| XGBoost (B + S) | original ranges (rerun) | 5 | 0.1611 | 0.6927 | {'reg_lambda': 10.0, 'n_estimators': 200, 'min_child_weight': 20, 'max_depth': 3, 'learning_rate': 0.01, 'colsample_bytree': 0.5} | n_estimators=200, colsample_bytree=0.5 |
| XGBoost (B + S) | wider ranges | 1 | 0.1486 | 0.7107 | {'reg_lambda': 30.0, 'n_estimators': 500, 'min_child_weight': 200, 'max_depth': 3, 'learning_rate': 0.01, 'colsample_bytree': 0.3} | min_child_weight=200, colsample_bytree=0.3 |
| XGBoost (B + S) | wider ranges | 2 | 0.1508 | 0.6848 | {'reg_lambda': 100.0, 'n_estimators': 1000, 'min_child_weight': 5, 'max_depth': 2, 'learning_rate': 0.005, 'colsample_bytree': 0.3} | reg_lambda=100.0, min_child_weight=5, colsample_bytree=0.3 |
| XGBoost (B + S) | wider ranges | 3 | 0.1648 | 0.6931 | {'reg_lambda': 100.0, 'n_estimators': 1000, 'min_child_weight': 5, 'max_depth': 2, 'learning_rate': 0.005, 'colsample_bytree': 0.3} | reg_lambda=100.0, min_child_weight=5, colsample_bytree=0.3 |
| XGBoost (B + S) | wider ranges | 4 | 0.1626 | 0.7186 | {'reg_lambda': 30.0, 'n_estimators': 500, 'min_child_weight': 200, 'max_depth': 3, 'learning_rate': 0.01, 'colsample_bytree': 0.3} | min_child_weight=200, colsample_bytree=0.3 |
| XGBoost (B + S) | wider ranges | 5 | 0.1674 | 0.6921 | {'reg_lambda': 30.0, 'n_estimators': 500, 'min_child_weight': 200, 'max_depth': 3, 'learning_rate': 0.01, 'colsample_bytree': 0.3} | min_child_weight=200, colsample_bytree=0.3 |
