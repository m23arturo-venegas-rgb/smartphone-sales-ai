"""Estimadores candidatos: baselines y modelos de ML con preprocesamiento serializable."""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, RegressorMixin
from sklearn.compose import ColumnTransformer, TransformedTargetRegressor
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer, OrdinalEncoder

from ml.features.build import CATEGORICAL_FEATURES, NUMERIC_FEATURES

try:  # XGBoost es opcional: si no está disponible se omite de la comparación
    from xgboost import XGBRegressor
except ImportError:  # pragma: no cover
    XGBRegressor = None


def prepare_X(X: pd.DataFrame) -> pd.DataFrame:
    X = X[NUMERIC_FEATURES + CATEGORICAL_FEATURES].copy()
    for c in CATEGORICAL_FEATURES:
        X[c] = X[c].astype("object").where(X[c].notna(), "desconocido").astype(str)
    X[NUMERIC_FEATURES] = X[NUMERIC_FEATURES].astype(float)
    return X


class _ColumnBaseline(BaseEstimator, RegressorMixin):
    """Baseline que devuelve una columna de variables (con respaldo si falta)."""

    column = "lag_0"
    fallback = "lag_0"

    def fit(self, X, y=None):  # noqa: D401 - no aprende parámetros
        self.is_fitted_ = True
        return self

    def predict(self, X):
        primary = X[self.column].astype(float)
        pred = primary.fillna(X[self.fallback].astype(float)).fillna(0.0)
        return np.clip(pred.to_numpy(), 0, None)


class NaiveLast(_ColumnBaseline):
    """Ingenuo: el próximo mes vende lo mismo que el último mes observado."""
    column = "lag_0"


class SeasonalNaive(_ColumnBaseline):
    """Estacional ingenuo: mismo mes del año anterior (respaldo: último mes)."""
    column = "same_month_last_year"


class MovingAverage3(_ColumnBaseline):
    """Media móvil de los últimos 3 meses."""
    column = "roll_mean_3"


BASELINES = {"naive_last": NaiveLast, "seasonal_naive": SeasonalNaive, "moving_average_3": MovingAverage3}


def _preprocessor() -> Pipeline:
    ct = ColumnTransformer([
        ("num", SimpleImputer(strategy="median", add_indicator=True), NUMERIC_FEATURES),
        ("cat", OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=-1), CATEGORICAL_FEATURES),
    ])
    return Pipeline([("prepare", FunctionTransformer(prepare_X)), ("columns", ct)])


def make_ml_estimator(algorithm: str, params: dict, random_state: int = 42):
    params = dict(params)
    log_target = params.pop("log_target", True)
    if algorithm == "random_forest":
        reg = RandomForestRegressor(random_state=random_state, n_jobs=-1, **params)
    elif algorithm == "hist_gradient_boosting":
        reg = HistGradientBoostingRegressor(random_state=random_state, **params)
    elif algorithm == "xgboost":
        if XGBRegressor is None:
            raise RuntimeError("xgboost no está instalado")
        reg = XGBRegressor(random_state=random_state, n_jobs=-1, tree_method="hist", **params)
    else:
        raise ValueError(f"Algoritmo desconocido: {algorithm}")
    model = Pipeline([("pre", _preprocessor()), ("reg", reg)])
    if log_target:
        model = TransformedTargetRegressor(regressor=model, func=np.log1p, inverse_func=np.expm1,
                                           check_inverse=False)
    return model


SEARCH_SPACE: dict[str, list[dict]] = {
    "random_forest": [
        {"n_estimators": 300, "max_depth": d, "min_samples_leaf": leaf, "log_target": lt}
        for d in (None, 12) for leaf in (1, 5) for lt in (True, False)
    ],
    "hist_gradient_boosting": [
        {"learning_rate": lr, "max_leaf_nodes": n, "l2_regularization": 1.0, "max_iter": 300, "log_target": lt}
        for lr in (0.05, 0.1) for n in (15, 31) for lt in (True, False)
    ],
    "xgboost": [
        {"n_estimators": 400, "learning_rate": lr, "max_depth": d, "subsample": 0.9,
         "colsample_bytree": 0.9, "log_target": lt}
        for lr in (0.03, 0.08) for d in (3, 5) for lt in (True, False)
    ],
}
if XGBRegressor is None:  # pragma: no cover
    SEARCH_SPACE.pop("xgboost")


def build_candidate(algorithm: str, params: dict):
    if algorithm in BASELINES:
        return BASELINES[algorithm]()
    return make_ml_estimator(algorithm, params)


def predict_clipped(model, X: pd.DataFrame) -> np.ndarray:
    return np.clip(np.asarray(model.predict(X), dtype=float), 0, None)
