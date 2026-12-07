"""A small multilayer perceptron in PyTorch with the scikit-learn interface (fit /
predict_proba), so it can be tuned and cross-validated like the other models.

Architecture: input -> [Linear -> ReLU -> Dropout] x n_layers -> Linear -> 1 logit.
Training: Adam, binary cross-entropy with pos_weight = N- / N+ of the training data
(the pre-declared class-weight rule), mini-batches, early stopping on a
validation part taken from the TRAINING data only (stratified, fixed seed), keeping
the weights of the best epoch. Training runs at least min_epochs epochs before it may stop. Inputs must be numeric without missing values: use it
after an imputer and a scaler in a pipeline.
"""

import numpy as np
import torch
from sklearn.base import BaseEstimator, ClassifierMixin
from sklearn.metrics import average_precision_score
from sklearn.model_selection import train_test_split
from torch import nn


class TorchMLP(BaseEstimator, ClassifierMixin):
    def __init__(self, hidden_units=64, n_layers=1, dropout=0.2, weight_decay=1e-4, learning_rate=1e-3,
                 batch_size=256, max_epochs=60, min_epochs=10, patience=8, validation_share=0.15, random_state=42):
        self.hidden_units = hidden_units
        self.n_layers = n_layers
        self.dropout = dropout
        self.weight_decay = weight_decay
        self.learning_rate = learning_rate
        self.batch_size = batch_size
        self.max_epochs = max_epochs
        self.min_epochs = min_epochs
        self.patience = patience
        self.validation_share = validation_share
        self.random_state = random_state

    def _network(self, n_inputs):
        layers, width = [], n_inputs
        for _ in range(self.n_layers):
            layers += [nn.Linear(width, self.hidden_units), nn.ReLU(), nn.Dropout(self.dropout)]
            width = self.hidden_units
        layers.append(nn.Linear(width, 1))
        return nn.Sequential(*layers)

    def fit(self, X, y):
        X, y = np.asarray(X, dtype=np.float32), np.asarray(y, dtype=np.float32)
        torch.manual_seed(self.random_state)
        # Early stopping uses a part of the TRAINING data; the validation fold of the
        # cross-validation is never seen here.
        X_train, X_stop, y_train, y_stop = train_test_split(
            X, y, test_size=self.validation_share, stratify=y, random_state=self.random_state)
        self.classes_ = np.array([0, 1])
        self.network_ = self._network(X.shape[1])
        pos_weight = torch.tensor([(y_train == 0).sum() / max((y_train == 1).sum(), 1)], dtype=torch.float32)
        loss_function = nn.BCEWithLogitsLoss(pos_weight=pos_weight)
        optimiser = torch.optim.Adam(self.network_.parameters(), lr=self.learning_rate,
                                     weight_decay=self.weight_decay)
        X_tensor, y_tensor = torch.from_numpy(X_train), torch.from_numpy(y_train)
        generator = torch.Generator().manual_seed(self.random_state)
        best_score, best_state, epochs_without_gain = -1.0, None, 0
        for epoch in range(self.max_epochs):
            self.network_.train()
            order = torch.randperm(len(X_tensor), generator=generator)
            for start in range(0, len(order), self.batch_size):
                batch = order[start:start + self.batch_size]
                optimiser.zero_grad()
                loss = loss_function(self.network_(X_tensor[batch]).squeeze(1), y_tensor[batch])
                loss.backward()
                optimiser.step()
            score = average_precision_score(y_stop, self._scores(X_stop))     # AUPRC on the stopping part
            if score > best_score:
                best_score, epochs_without_gain = score, 0
                best_state = {name: value.clone() for name, value in self.network_.state_dict().items()}
            else:
                epochs_without_gain += 1
                if epochs_without_gain >= self.patience and epoch + 1 >= self.min_epochs:
                    break
        self.network_.load_state_dict(best_state)
        self.epochs_trained_ = epoch + 1
        return self

    def _scores(self, X):
        self.network_.eval()
        with torch.no_grad():
            logits = self.network_(torch.from_numpy(np.asarray(X, dtype=np.float32))).squeeze(1)
        return torch.sigmoid(logits).numpy()

    def predict_proba(self, X):
        positive = self._scores(X)
        return np.column_stack([1 - positive, positive])
