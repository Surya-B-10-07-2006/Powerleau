import time
import numpy as np
import pandas as pd
from typing import Dict, Any, List, Tuple, Optional
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.preprocessing import StandardScaler, OneHotEncoder, LabelEncoder
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression, Ridge, LinearRegression
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier, RandomForestRegressor, GradientBoostingRegressor, IsolationForest
from sklearn.cluster import KMeans
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score, roc_auc_score,
    roc_curve, precision_recall_curve, average_precision_score,
    confusion_matrix, mean_absolute_error, mean_squared_error, r2_score,
    silhouette_score
)
from sklearn.calibration import calibration_curve
from sklearn.inspection import permutation_importance
from backend.schemas.analysis import MLModelBenchmark, FeatureImportanceItem
from backend.utils.logger import logger


class PredictiveMLEngine:

    @staticmethod
    def train_and_evaluate(df: pd.DataFrame, problem_type: str, target_col: Optional[str], feature_cols: List[str]) -> Dict[str, Any]:
        if problem_type == "Classification" and target_col:
            return PredictiveMLEngine._run_classification(df, target_col, feature_cols)
        elif problem_type == "Regression" and target_col:
            return PredictiveMLEngine._run_regression(df, target_col, feature_cols)
        elif problem_type == "Clustering":
            return PredictiveMLEngine._run_clustering(df, feature_cols)
        else:
            return PredictiveMLEngine._run_anomaly_detection(df, feature_cols)

    @staticmethod
    def generate_time_forecast(df: pd.DataFrame, target_col: Optional[str], date_columns: List[str], horizon: int = 6) -> Optional[Dict[str, Any]]:
        if not target_col or not date_columns:
            return None
        date_col = date_columns[0]
        temp = pd.DataFrame({
            "date": pd.to_datetime(df[date_col], errors="coerce"),
            "value": pd.to_numeric(df[target_col], errors="coerce")
        }).dropna()
        if len(temp) < 8:
            return None
        temp["period"] = temp["date"].dt.to_period("M")
        series = temp.groupby("period")["value"].mean().sort_index()
        if len(series) < 4 or float(series.std()) == 0:
            return None

        values = series.to_numpy(dtype=float)
        x = np.arange(len(values), dtype=float)
        slope, intercept = np.polyfit(x, values, 1)
        fitted = slope * x + intercept
        residual_std = float(np.std(values - fitted, ddof=1)) if len(values) > 2 else 0.0
        backtest_size = max(2, min(6, len(values) // 4))
        train_x, train_y = x[:-backtest_size], values[:-backtest_size]
        test_x, test_y = x[-backtest_size:], values[-backtest_size:]
        bt_slope, bt_intercept = np.polyfit(train_x, train_y, 1)
        backtest_predictions = bt_slope * test_x + bt_intercept
        mae = float(np.mean(np.abs(test_y - backtest_predictions)))
        future_periods = [series.index[-1] + i for i in range(1, horizon + 1)]
        points = []
        for index, period in enumerate(future_periods, start=len(values)):
            prediction = float(slope * index + intercept)
            points.append({
                "period": str(period),
                "forecast": round(prediction, 2),
                "lower_95": round(prediction - 1.96 * residual_std, 2),
                "upper_95": round(prediction + 1.96 * residual_std, 2)
            })
        return {
            "chart_type": "forecast",
            "title": f"{target_col} Forecast",
            "date_column": date_col,
            "target_column": target_col,
            "history": [{"period": str(period), "actual": round(float(value), 2)} for period, value in series.items()],
            "forecast": points,
            "metrics": {"backtest_mae": round(mae, 4), "residual_std": round(residual_std, 4), "horizon_periods": horizon},
            "method": "Linear trend on monthly aggregated observations with residual-based 95% intervals"
        }

    @staticmethod
    def _build_preprocessor(X: pd.DataFrame, num_features: List[str], cat_features: List[str]) -> ColumnTransformer:
        transformers = []
        if num_features:
            transformers.append(("num", Pipeline([
                ("imputer", SimpleImputer(strategy="median")),
                ("scaler", StandardScaler())
            ]), num_features))
        if cat_features:
            transformers.append(("cat", Pipeline([
                # amazonq-ignore-next-line
                ("imputer", SimpleImputer(strategy="constant", fill_value="missing")),
                ("onehot", OneHotEncoder(handle_unknown="ignore", sparse_output=False))
            ]), cat_features))
        return ColumnTransformer(transformers=transformers)

    @staticmethod
    def _run_classification(df: pd.DataFrame, target_col: str, feature_cols: List[str]) -> Dict[str, Any]:
        data = df.dropna(subset=[target_col]).copy()
        X = data[feature_cols]
        le = LabelEncoder()
        y = le.fit_transform(data[target_col].astype(str))
        classes = [str(c) for c in le.classes_]
        is_binary = len(classes) == 2

        num_features = [c for c in feature_cols if pd.api.types.is_numeric_dtype(X[c])]
        cat_features = [c for c in feature_cols if c not in num_features]
        preprocessor = PredictiveMLEngine._build_preprocessor(X, num_features, cat_features)

        stratify = y if min(np.bincount(y)) > 1 else None
        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.25, random_state=42, stratify=stratify)

        candidates = [
            ("Random Forest", RandomForestClassifier(n_estimators=100, max_depth=8, random_state=42)),
            ("Logistic Regression", LogisticRegression(max_iter=500, random_state=42)),
            ("Gradient Boosting", GradientBoostingClassifier(n_estimators=80, max_depth=4, random_state=42))
        ]

        benchmarks: List[MLModelBenchmark] = []
        best_score, best_name, best_pipe = -1.0, "", None

        for name, clf in candidates:
            pipe = Pipeline([("prep", preprocessor), ("model", clf)])
            t0 = time.time()
            try:
                pipe.fit(X_train, y_train)
                train_time = round(time.time() - t0, 3)
                preds = pipe.predict(X_test)
                acc = float(accuracy_score(y_test, preds))
                f1 = float(f1_score(y_test, preds, average="weighted", zero_division=0))
                prec = float(precision_score(y_test, preds, average="weighted", zero_division=0))
                rec = float(recall_score(y_test, preds, average="weighted", zero_division=0))
                metrics = {"accuracy": round(acc, 4), "f1_score": round(f1, 4),
                           "precision": round(prec, 4), "recall": round(rec, 4)}
                try:
                    cv_scores = cross_val_score(pipe, X_train, y_train, cv=3, scoring="accuracy")
                    metrics["cv_accuracy_mean"] = round(float(cv_scores.mean()), 4)
                    metrics["cv_accuracy_std"] = round(float(cv_scores.std()), 4)
                except Exception as cv_error:
                    logger.warning(f"Classification cross-validation notice: {cv_error}")
                if is_binary and hasattr(pipe, "predict_proba"):
                    try:
                        probs = pipe.predict_proba(X_test)[:, 1]
                        metrics["roc_auc"] = round(float(roc_auc_score(y_test, probs)), 4)
                        metrics["avg_precision"] = round(float(average_precision_score(y_test, probs)), 4)
                    # amazonq-ignore-next-line
                    except Exception:
                        pass
                benchmarks.append(MLModelBenchmark(
                    model_name=name, metrics=metrics, is_best=False,
                    training_time_seconds=train_time,
                    hyperparameters={"n_estimators": getattr(clf, "n_estimators", None), "max_depth": getattr(clf, "max_depth", None)}
                # amazonq-ignore-next-line
                ))
                if f1 > best_score:
                    best_score, best_name, best_pipe = f1, name, pipe
            except Exception as e:
                logger.warning(f"Classification {name} error: {e}")

        for b in benchmarks:
            b.is_best = (b.model_name == best_name)

        cm_data, roc_data, pr_data, calibration_data = None, None, None, None
        if best_pipe is not None:
            final_preds = best_pipe.predict(X_test)
            cm = confusion_matrix(y_test, final_preds)
            cm_data = {"labels": classes, "matrix": cm.tolist()}

            if is_binary and hasattr(best_pipe, "predict_proba"):
                try:
                    probs = best_pipe.predict_proba(X_test)[:, 1]
                    fraction_positive, mean_predicted = calibration_curve(
                        y_test, probs, n_bins=min(10, max(3, len(y_test) // 10)), strategy="quantile"
                    )
                    calibration_data = {
                        "fraction_positive": [round(float(v), 4) for v in fraction_positive.tolist()],
                        "mean_predicted": [round(float(v), 4) for v in mean_predicted.tolist()]
                    }
                    fpr, tpr, roc_thresh = roc_curve(y_test, probs)
                    roc_data = {
                        "fpr": [round(float(v), 4) for v in fpr.tolist()],
                        "tpr": [round(float(v), 4) for v in tpr.tolist()],
                        "thresholds": [round(float(v), 4) for v in roc_thresh.tolist()],
                        "auc": round(float(roc_auc_score(y_test, probs)), 4)
                    }
                    prec_vals, rec_vals, pr_thresh = precision_recall_curve(y_test, probs)
                    pr_data = {
                        "precision": [round(float(v), 4) for v in prec_vals.tolist()],
                        "recall": [round(float(v), 4) for v in rec_vals.tolist()],
                        "avg_precision": round(float(average_precision_score(y_test, probs)), 4)
                    }
                except Exception:
                    pass

        feature_importances = PredictiveMLEngine._extract_feature_importances(best_pipe, feature_cols, X_test, y_test)
        prediction_distribution = None
        if best_pipe is not None:
            predicted_labels = best_pipe.predict(X_test)
            prediction_distribution = {
                "labels": classes,
                "counts": {str(label): int((predicted_labels == index).sum()) for index, label in enumerate(classes)}
            }

        return {
            "best_model_name": best_name,
            "benchmarks": benchmarks,
            "evaluation_metrics": next((b.metrics for b in benchmarks if b.is_best), {}),
            "confusion_matrix": cm_data,
            "roc_curve": roc_data,
            "pr_curve": pr_data,
            "calibration": calibration_data,
            "prediction_distribution": prediction_distribution,
            "feature_importances": feature_importances,
            "trained_pipeline": best_pipe
        }

    @staticmethod
    def _run_regression(df: pd.DataFrame, target_col: str, feature_cols: List[str]) -> Dict[str, Any]:
        data = df.dropna(subset=[target_col]).copy()
        data[target_col] = pd.to_numeric(data[target_col], errors="coerce")
        data = data.dropna(subset=[target_col])
        X = data[feature_cols]
        y = data[target_col].values

        num_features = [c for c in feature_cols if pd.api.types.is_numeric_dtype(X[c])]
        cat_features = [c for c in feature_cols if c not in num_features]
        preprocessor = PredictiveMLEngine._build_preprocessor(X, num_features, cat_features)
        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.25, random_state=42)

        candidates = [
            ("Random Forest Regressor", RandomForestRegressor(n_estimators=100, max_depth=8, random_state=42)),
            ("Ridge Regression", Ridge(alpha=1.0, random_state=42)),
            ("Gradient Boosting Regressor", GradientBoostingRegressor(n_estimators=80, max_depth=4, random_state=42))
        ]

        benchmarks: List[MLModelBenchmark] = []
        best_score, best_name, best_pipe = -float("inf"), "", None

        for name, reg in candidates:
            pipe = Pipeline([("prep", preprocessor), ("model", reg)])
            t0 = time.time()
            try:
                pipe.fit(X_train, y_train)
                train_time = round(time.time() - t0, 3)
                preds = pipe.predict(X_test)
                mae = float(mean_absolute_error(y_test, preds))
                mse = float(mean_squared_error(y_test, preds))
                rmse = float(np.sqrt(mse))
                r2 = float(r2_score(y_test, preds))
                mape = float(np.mean(np.abs((y_test - preds) / np.where(y_test != 0, y_test, 1))) * 100)
                metrics = {"r2_score": round(r2, 4), "mae": round(mae, 4),
                           "rmse": round(rmse, 4), "mse": round(mse, 4), "mape_pct": round(mape, 2)}
                try:
                    cv_scores = cross_val_score(pipe, X_train, y_train, cv=3, scoring="r2")
                    metrics["cv_r2_mean"] = round(float(cv_scores.mean()), 4)
                    metrics["cv_r2_std"] = round(float(cv_scores.std()), 4)
                except Exception as cv_error:
                    logger.warning(f"Regression cross-validation notice: {cv_error}")
                benchmarks.append(MLModelBenchmark(
                    model_name=name, metrics=metrics, is_best=False,
                    training_time_seconds=train_time,
                    hyperparameters={"max_depth": getattr(reg, "max_depth", None)}
                ))
                if r2 > best_score:
                    best_score, best_name, best_pipe = r2, name, pipe
            except Exception as e:
                logger.warning(f"Regression {name} error: {e}")

        for b in benchmarks:
            b.is_best = (b.model_name == best_name)

        residuals_data, avp_data, pi_data, prediction_distribution = None, None, None, None
        if best_pipe is not None:
            preds = best_pipe.predict(X_test)
            residuals = y_test - preds
            residuals_data = {
                "actual_sample": [round(float(a), 2) for a in y_test[:50]],
                "predicted_sample": [round(float(p), 2) for p in preds[:50]],
                "residual_sample": [round(float(r), 2) for r in residuals[:50]],
                "residual_mean": round(float(residuals.mean()), 4),
                "residual_std": round(float(residuals.std()), 4),
                "residual_max_abs": round(float(np.abs(residuals).max()), 4)
            }
            avp_data = {
                "points": [{"actual": round(float(a), 2), "predicted": round(float(p), 2)}
                           for a, p in zip(y_test[:100], preds[:100])],
                "r2": round(float(r2_score(y_test, preds)), 4)
            }
            # Prediction intervals via residual std
            std_res = float(residuals.std())
            pi_data = {
                "points": [{"x": i + 1, "predicted": round(float(p), 2),
                            "lower_95": round(float(p) - 1.96 * std_res, 2),
                            "upper_95": round(float(p) + 1.96 * std_res, 2)}
                           for i, p in enumerate(preds[:50])]
            }
            hist, edges = np.histogram(preds, bins=min(10, max(4, len(preds) // 5)))
            prediction_distribution = {
                "bins": [{"range": f"{edges[index]:.2f}-{edges[index + 1]:.2f}", "count": int(hist[index])} for index in range(len(hist))]
            }

        feature_importances = PredictiveMLEngine._extract_feature_importances(best_pipe, feature_cols, X_test, y_test)

        return {
            "best_model_name": best_name,
            "benchmarks": benchmarks,
            "evaluation_metrics": next((b.metrics for b in benchmarks if b.is_best), {}),
            "residuals": residuals_data,
            "actual_vs_predicted": avp_data,
            "prediction_intervals": pi_data,
            "prediction_distribution": prediction_distribution,
            "feature_importances": feature_importances,
            "trained_pipeline": best_pipe
        }

    @staticmethod
    def _run_clustering(df: pd.DataFrame, feature_cols: List[str]) -> Dict[str, Any]:
        X = df[feature_cols].copy()
        imputer = SimpleImputer(strategy="median")
        scaler = StandardScaler()
        X_scaled = scaler.fit_transform(imputer.fit_transform(X))

        # Elbow method to pick best k
        best_k, best_sil = 2, -1.0
        sil_scores = {}
        for k in range(2, min(8, len(df) // 10 + 1)):
            try:
                km = KMeans(n_clusters=k, random_state=42, n_init=10)
                labels = km.fit_predict(X_scaled)
                if len(set(labels)) > 1:
                    sil = float(silhouette_score(X_scaled, labels))
                    sil_scores[k] = round(sil, 4)
                    if sil > best_sil:
                        best_sil, best_k = sil, k
            except Exception:
                continue

        kmeans = KMeans(n_clusters=best_k, random_state=42, n_init=10)
        labels = kmeans.fit_predict(X_scaled)
        cluster_counts = {int(k): int(v) for k, v in pd.Series(labels).value_counts().items()}

        # Cluster profiles
        df_clustered = df[feature_cols].copy()
        df_clustered["_cluster"] = labels
        cluster_profiles = []
        for cid in sorted(cluster_counts.keys()):
            grp = df_clustered[df_clustered["_cluster"] == cid][feature_cols]
            profile = {"cluster_id": cid, "count": cluster_counts[cid]}
            for col in feature_cols[:6]:
                s = pd.to_numeric(grp[col], errors="coerce").dropna()
                if len(s) > 0:
                    profile[f"{col}_mean"] = round(float(s.mean()), 2)
            cluster_profiles.append(profile)
        cluster_points = [{"x": round(float(row[0]), 4), "y": round(float(row[1] if X_scaled.shape[1] > 1 else 0.0), 4), "cluster": int(labels[index])} for index, row in enumerate(X_scaled)]

        return {
            "best_model_name": f"K-Means (k={best_k})",
            "benchmarks": [MLModelBenchmark(
                model_name=f"K-Means (k={best_k})",
                metrics={"silhouette_score": round(best_sil, 4), "clusters": float(best_k)},
                is_best=True, training_time_seconds=0.1, hyperparameters={"k": best_k}
            )],
            "evaluation_metrics": {
                "silhouette_score": round(best_sil, 4),
                "cluster_distribution": cluster_counts,
                "silhouette_by_k": sil_scores,
                "cluster_profiles": cluster_profiles
            },
            "cluster_visualization": {"points": cluster_points, "x_feature": feature_cols[0], "y_feature": feature_cols[1] if len(feature_cols) > 1 else feature_cols[0]},
            "feature_importances": [FeatureImportanceItem(feature_name=f, importance=round(1.0 / len(feature_cols), 3)) for f in feature_cols],
            "trained_pipeline": kmeans
        }

    @staticmethod
    def _run_anomaly_detection(df: pd.DataFrame, feature_cols: List[str]) -> Dict[str, Any]:
        X = df[feature_cols].copy() if feature_cols else pd.DataFrame({"dummy": np.arange(len(df))})
        imputer = SimpleImputer(strategy="median")
        X_imp = imputer.fit_transform(X)
        iso = IsolationForest(contamination=0.05, random_state=42)
        preds = iso.fit_predict(X_imp)
        anomalies_detected = int((preds == -1).sum())
        scores = iso.score_samples(X_imp)
        anomaly_points = [{"x": round(float(row[0]), 4), "y": round(float(row[1] if X_imp.shape[1] > 1 else 0.0), 4), "score": round(float(scores[index]), 4), "anomaly": bool(preds[index] == -1)} for index, row in enumerate(X_imp)]

        return {
            "best_model_name": "Isolation Forest",
            "benchmarks": [MLModelBenchmark(
                model_name="Isolation Forest",
                metrics={"contamination": 0.05, "anomalies_detected": float(anomalies_detected)},
                is_best=True, training_time_seconds=0.05, hyperparameters={"contamination": 0.05}
            )],
            "evaluation_metrics": {
                "anomalies_detected": anomalies_detected,
                "anomaly_rate_pct": round(anomalies_detected / len(df) * 100, 2),
                "score_mean": round(float(scores.mean()), 4),
                "score_std": round(float(scores.std()), 4)
            },
            "anomaly_visualization": {"points": anomaly_points, "x_feature": feature_cols[0] if feature_cols else "index", "y_feature": feature_cols[1] if len(feature_cols) > 1 else (feature_cols[0] if feature_cols else "index")},
            "feature_importances": [],
            "trained_pipeline": iso
        }

    @staticmethod
    def _extract_feature_importances(pipe: Any, raw_features: List[str], X_test: pd.DataFrame, y_test: Any) -> List[FeatureImportanceItem]:
        if pipe is None:
            return []
        try:
            res = permutation_importance(pipe, X_test, y_test, n_repeats=5, random_state=42)
            importances = res.importances_mean
            total = sum(max(0, v) for v in importances) or 1.0
            items = []
            for feat, val in zip(raw_features, importances):
                norm_val = max(0.0, float(val)) / total
                items.append(FeatureImportanceItem(
                    feature_name=feat, importance=round(norm_val, 4),
                    direction="Positive Impact" if val > 0 else "Neutral",
                    shap_mean_value=round(float(val), 4)
                ))
            items.sort(key=lambda x: x.importance, reverse=True)
            return items[:12]
        except Exception as e:
            logger.warning(f"Feature importance notice: {e}")
            eq = round(1.0 / len(raw_features), 4) if raw_features else 0.0
            return [FeatureImportanceItem(feature_name=f, importance=eq) for f in raw_features[:10]]
