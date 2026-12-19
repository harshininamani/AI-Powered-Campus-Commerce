"""Pure-Python Random Forest Regressor & One-Hot Encoder (DLL-free fallback for Windows Application Control)."""

import math
import random


class PureOneHotEncoder:
    """Encodes categorical columns into binary indicator features and preserves numeric columns."""

    def __init__(self, cat_cols, num_cols):
        self.cat_cols = list(cat_cols)
        self.num_cols = list(num_cols)
        self.categories_ = {}

    def fit(self, df):
        for col in self.cat_cols:
            vals = sorted({str(v) for v in df[col].tolist()})
            self.categories_[col] = vals
        return self

    def transform(self, df):
        rows = []
        for _, record in df.iterrows():
            vec = []
            for col in self.cat_cols:
                val = str(record[col])
                for cat in self.categories_[col]:
                    vec.append(1.0 if val == cat else 0.0)
            for col in self.num_cols:
                vec.append(float(record[col]))
            rows.append(vec)
        return rows

    def fit_transform(self, df):
        return self.fit(df).transform(df)


class _TreeNode:
    def __init__(self, feature=None, threshold=None, left=None, right=None, value=None):
        self.feature = feature
        self.threshold = threshold
        self.left = left
        self.right = right
        self.value = value


class _DecisionTreeRegressor:
    def __init__(self, max_depth=10, min_samples_leaf=3, max_features_ratio=0.7, rng=None):
        self.max_depth = max_depth
        self.min_samples_leaf = min_samples_leaf
        self.max_features_ratio = max_features_ratio
        self.rng = rng or random.Random(42)
        self.root = None

    def fit(self, X, y):
        indices = list(range(len(X)))
        self.n_features = len(X[0]) if X else 0
        self.root = self._build(X, y, indices, depth=0)
        return self

    def _mean(self, y, indices):
        return sum(y[i] for i in indices) / len(indices)

    def _build(self, X, y, indices, depth):
        if depth >= self.max_depth or len(indices) <= self.min_samples_leaf * 2:
            return _TreeNode(value=self._mean(y, indices))

        # Check target variance
        vals = [y[i] for i in indices]
        if max(vals) - min(vals) < 1e-6:
            return _TreeNode(value=vals[0])

        k = max(1, int(math.ceil(self.n_features * self.max_features_ratio)))
        feat_candidates = self.rng.sample(range(self.n_features), k)

        best_feat = None
        best_thresh = None
        best_sse = float("inf")
        best_split = None

        total_sum = sum(y[i] for i in indices)
        total_sq = sum(y[i] * y[i] for i in indices)
        n_total = len(indices)

        for feat in feat_candidates:
            pairs = sorted(((X[i][feat], y[i], i) for i in indices), key=lambda t: t[0])
            left_sum = 0.0
            left_sq = 0.0
            for pos in range(self.min_samples_leaf, n_total - self.min_samples_leaf + 1):
                # Accumulate newly moved items
                pass
            # Linear scan across sorted values
            left_sum = sum(pairs[j][1] for j in range(self.min_samples_leaf - 1))
            left_sq = sum(pairs[j][1] ** 2 for j in range(self.min_samples_leaf - 1))

            for pos in range(self.min_samples_leaf - 1, n_total - self.min_samples_leaf):
                val_f, val_y, _ = pairs[pos]
                left_sum += val_y
                left_sq += val_y * val_y
                next_f = pairs[pos + 1][0]
                if val_f == next_f:
                    continue

                n_left = pos + 1
                n_right = n_total - n_left
                right_sum = total_sum - left_sum
                right_sq = total_sq - left_sq

                sse_left = left_sq - (left_sum * left_sum) / n_left
                sse_right = right_sq - (right_sum * right_sum) / n_right
                sse = sse_left + sse_right

                if sse < best_sse:
                    best_sse = sse
                    best_feat = feat
                    best_thresh = (val_f + next_f) / 2.0
                    best_split = (
                        [pairs[j][2] for j in range(n_left)],
                        [pairs[j][2] for j in range(n_left, n_total)],
                    )

        if best_feat is None:
            return _TreeNode(value=self._mean(y, indices))

        left_idx, right_idx = best_split
        left_node = self._build(X, y, left_idx, depth + 1)
        right_node = self._build(X, y, right_idx, depth + 1)
        return _TreeNode(feature=best_feat, threshold=best_thresh, left=left_node, right=right_node)

    def _predict_one(self, row, node):
        if node.value is not None:
            return node.value
        if row[node.feature] <= node.threshold:
            return self._predict_one(row, node.left)
        return self._predict_one(row, node.right)

    def predict(self, X):
        return [self._predict_one(row, self.root) for row in X]


class PureRandomForestPipeline:
    """Drop-in replacement exposing `.predict(dataframe)` with the exact same interface as sklearn Pipeline."""

    def __init__(self, cat_cols, num_cols, n_estimators=45, max_depth=10, random_state=42):
        self.encoder = PureOneHotEncoder(cat_cols, num_cols)
        self.n_estimators = n_estimators
        self.max_depth = max_depth
        self.random_state = random_state
        self.trees = []

    def fit(self, df, y):
        X = self.encoder.fit_transform(df)
        y_list = [float(v) for v in y]
        n = len(X)
        rng = random.Random(self.random_state)
        self.trees = []
        for t in range(self.n_estimators):
            sample_idx = [rng.randrange(n) for _ in range(n)]
            X_boot = [X[i] for i in sample_idx]
            y_boot = [y_list[i] for i in sample_idx]
            tree = _DecisionTreeRegressor(
                max_depth=self.max_depth,
                min_samples_leaf=3,
                max_features_ratio=0.75,
                rng=random.Random(self.random_state + t + 1),
            )
            tree.fit(X_boot, y_boot)
            self.trees.append(tree)
        return self

    def predict(self, df):
        X = self.encoder.transform(df)
        all_preds = [tree.predict(X) for tree in self.trees]
        n = len(X)
        return [sum(all_preds[t][i] for t in range(len(self.trees))) / len(self.trees) for i in range(n)]


def pure_train_test_split(X_df, y_series, test_size=0.2, random_state=42):
    rng = random.Random(random_state)
    indices = list(range(len(X_df)))
    rng.shuffle(indices)
    split = int(len(indices) * (1.0 - test_size))
    train_idx = indices[:split]
    test_idx = indices[split:]
    return (
        X_df.iloc[train_idx].reset_index(drop=True),
        X_df.iloc[test_idx].reset_index(drop=True),
        y_series.iloc[train_idx].reset_index(drop=True),
        y_series.iloc[test_idx].reset_index(drop=True),
    )


def pure_mae_and_r2(y_true, y_pred):
    y_t = [float(v) for v in y_true]
    y_p = [float(v) for v in y_pred]
    n = len(y_t)
    mae = sum(abs(a - b) for a, b in zip(y_t, y_p)) / n
    mean_y = sum(y_t) / n
    ss_res = sum((a - b) ** 2 for a, b in zip(y_t, y_p))
    ss_tot = sum((a - mean_y) ** 2 for a in y_t)
    r2 = 1.0 - (ss_res / ss_tot) if ss_tot > 0 else 0.0
    return round(mae, 2), round(r2, 4)
