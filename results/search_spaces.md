# Hyperparameter search spaces (appendix)

Written by `src/06c_tuned_models.py`. Nested cross-validation inside c1: outer 5 and inner 3 folds, stratified and grouped by user. LR: full grid; the other models: 12 random settings from the space (seed 42). Fixed settings: RF 300 trees, class_weight balanced_subsample; XGBoost subsample 0.8, tree_method hist, scale_pos_weight = N-/N+; MLP Adam (learning rate 0.001), batch 256, at most 60 epochs, at least 10, early stopping on 15% of the training data (patience 8), pos_weight = N-/N+; LR class_weight balanced. Imputation (median plus missing flag) and scaling inside the pipelines.

## Logistic regression

- `C`: [0.0001, 0.0003, 0.001, 0.003, 0.01, 0.03, 0.1, 0.3, 1.0]
- settings tried: 9

## Random forest

- `max_depth`: [3, 5, 8, 12, 20, None]
- `min_samples_leaf`: [100, 50, 20, 10, 5, 1]
- `max_features`: ['sqrt', 0.3, 0.5]
- settings tried: 12

## XGBoost

- `max_depth`: [1, 2, 3, 4, 6]
- `learning_rate`: [0.005, 0.01, 0.03, 0.1]
- `n_estimators`: [200, 500, 1000, 2000]
- `min_child_weight`: [50, 20, 5, 1]
- `reg_lambda`: [100.0, 30.0, 10.0, 1.0]
- `colsample_bytree`: [0.5, 0.7, 0.9]
- settings tried: 12

## MLP

- `hidden_units`: [16, 32, 64, 128, 256]
- `n_layers`: [1, 2, 3]
- `dropout`: [0.5, 0.3, 0.1, 0.0]
- `weight_decay`: [0.01, 0.001, 0.0001, 1e-05]
- settings tried: 12
