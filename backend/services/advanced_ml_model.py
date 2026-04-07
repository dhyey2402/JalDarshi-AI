import os
import joblib
import numpy as np
import pandas as pd
from pathlib import Path
from sklearn.ensemble import RandomForestClassifier, HistGradientBoostingClassifier, VotingClassifier
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import (
    accuracy_score, classification_report, confusion_matrix,
    precision_score, recall_score, f1_score, roc_auc_score,
)
import xgboost as xgb
import warnings
warnings.filterwarnings('ignore')

class AdvancedFloodPredictionModel:
    def __init__(self):
        self.model = None
        self.scaler = StandardScaler()
        self.model_path = Path(__file__).resolve().parent.parent / 'ml_models' / 'advanced_flood_model.pkl'
        self.scaler_path = Path(__file__).resolve().parent.parent / 'ml_models' / 'advanced_scaler.pkl'
        self.feature_names = []
        self.model_metrics = {}

    def _report_progress(self, current, total, stage="Processing"):
        """Utility for percentage-based logging (10%, 20%...)"""
        import sys
        percent = int((current / total) * 100)
        # Ensure we don't spam, but show 10, 20, 30...
        sys.stdout.write(f"\r[Training Progress] {stage}: {percent}% complete... ")
        sys.stdout.flush()
        if percent >= 100:
            sys.stdout.write("Done!\n")
            sys.stdout.flush()

    def load_real_training_data(self, csv_dir=None):
        """
        Load clean, real-world historical data collected via Open-Meteo.
        Computes dynamic river levels and soil saturation dynamically using the 
        existing physics/heuristic models. Applies configurable label thresholds.
        """
        if csv_dir is None:
            csv_dir = Path(__file__).resolve().parent.parent / 'data'
        
        import glob
        csv_files = glob.glob(str(csv_dir / 'historical_weather_data_*.csv'))
        if not csv_files:
            raise Exception("No real data found. Please run 'python manage.py collect_historical_data' first.")
            
        latest_csv = max(csv_files, key=os.path.getctime)
        print(f"Loading real data from: {Path(latest_csv).name}")
        df = pd.read_csv(latest_csv)
        
        # Sort by location and then time. (Using location_name as it's guaranteed to exist in the CSV)
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        df = df.sort_values(['location_name', 'timestamp']).reset_index(drop=True)

        from services.forecasting_engine import FloodForecastingEngine
        engine = FloodForecastingEngine(None, None)
        
        def calculate_hydrology(group):
            group = group.copy()
            river = engine.estimate_river_level(group)
            soil = engine.compute_soil_saturation(group)
            group['river_level_estimated'] = river.values
            group['soil_saturation'] = soil.values
            return group
            
        print("Computing river levels and soil saturation...")
        hydro_dfs = []
        groups = list(df.groupby('location_name'))
        total_loc = len(groups)
        for i, (loc_name, group) in enumerate(groups, 1):
            self._report_progress(i, total_loc, "Hydrology Estimation")
            hydro_dfs.append(calculate_hydrology(group))
        df = pd.concat(hydro_dfs, ignore_index=True)
        
        print("Generating rule-based flood labels (Real Data thresholds)...")
        def assign_labels(group):
            group = group.copy()
            labels = np.zeros(len(group), dtype=int)
            rain_series = group['rainfall_intensity']
            cum_6h = rain_series.rolling(6, min_periods=1).sum().values
            cum_24h = rain_series.rolling(24, min_periods=1).sum().values
            cum_72h = rain_series.rolling(72, min_periods=1).sum().values
            max_3h = rain_series.rolling(3, min_periods=1).max().values
            rain_hours_24h = (rain_series > 0.1).astype(int).rolling(24, min_periods=1).sum().values
            humidity = group['humidity'].values
            soil = group['soil_saturation'].values
            
            # Rule based evaluation, similar to what we modeled previously but 
            # with soil saturation explicitly checked.
            for i in range(len(group)):
                score = 0.0
                
                # Precipitation rules
                if cum_72h[i] > 80: score += 0.35
                elif cum_72h[i] > 40: score += 0.18
                elif cum_72h[i] > 15: score += 0.08
                
                if cum_24h[i] > 40: score += 0.30
                elif cum_24h[i] > 20: score += 0.15
                elif cum_24h[i] > 8: score += 0.07
                
                if cum_6h[i] > 20: score += 0.25
                elif cum_6h[i] > 10: score += 0.12
                
                if max_3h[i] > 15: score += 0.20
                elif max_3h[i] > 5: score += 0.08
                
                if rain_hours_24h[i] > 16: score += 0.10
                elif rain_hours_24h[i] > 8: score += 0.05
                
                if humidity[i] > 85 and cum_24h[i] > 10: score += 0.05
                
                # Saturated soil amplifies flood risk
                if soil[i] > 0.8:
                    score += 0.20
                elif soil[i] > 0.6:
                    score += 0.10
                
                if score >= 0.65: labels[i] = 2  # HIGH
                elif score >= 0.35: labels[i] = 1  # MEDIUM
                else: labels[i] = 0  # LOW
                
            group['flood_label'] = labels
            return group

        label_dfs = []
        groups = list(df.groupby('location_name'))
        total_loc = len(groups)
        for i, (loc_name, group) in enumerate(groups, 1):
            self._report_progress(i, total_loc, "Label Assignment")
            label_dfs.append(assign_labels(group))
        df = pd.concat(label_dfs, ignore_index=True)
        
        labels = df['flood_label'].values
        low_count = (labels == 0).sum()
        med_count = (labels == 1).sum()
        high_count = (labels == 2).sum()
        
        print(f"Loaded {len(df)} real training samples out of {len(df['location_name'].unique())} locations.")
        print(f"  LOW: {low_count} ({low_count/len(df)*100:.1f}%), "
              f"MEDIUM: {med_count} ({med_count/len(df)*100:.1f}%), "
              f"HIGH: {high_count} ({high_count/len(df)*100:.1f}%)")
        return df

    def evaluate_flood_prediction(
        self,
        y_true: np.ndarray,
        y_pred: np.ndarray,
        y_proba: np.ndarray,
        class_names: list = None,
    ) -> dict:
        """
        Comprehensive flood prediction evaluation.

        Returns dict with accuracy, per-class precision/recall/F1,
        confusion matrix, macro averages, and AUC-ROC.
        """
        if class_names is None:
            class_names = ['LOW', 'MEDIUM', 'HIGH']

        accuracy = float(accuracy_score(y_true, y_pred))
        prec     = precision_score(y_true, y_pred, average=None, zero_division=0)
        rec      = recall_score(y_true, y_pred, average=None, zero_division=0)
        f1s      = f1_score(y_true, y_pred, average=None, zero_division=0)
        cm       = confusion_matrix(y_true, y_pred).tolist()

        roc_auc = None
        if y_proba is not None:
            try:
                roc_auc = float(roc_auc_score(y_true, y_proba, multi_class='ovr', average='macro'))
            except Exception:
                pass

        metrics = {
            'accuracy':           round(accuracy, 4),
            'confusion_matrix':   cm,
            'roc_auc_macro':      round(roc_auc, 4) if roc_auc else None,
            'f1_macro':           round(float(f1_score(y_true, y_pred, average='macro', zero_division=0)), 4),
            'f1_weighted':        round(float(f1_score(y_true, y_pred, average='weighted', zero_division=0)), 4),
            'precision_macro':    round(float(precision_score(y_true, y_pred, average='macro', zero_division=0)), 4),
            'recall_macro':       round(float(recall_score(y_true, y_pred, average='macro', zero_division=0)), 4),
            'precision': {n: round(float(v), 4) for n, v in zip(class_names, prec)},
            'recall':    {n: round(float(v), 4) for n, v in zip(class_names, rec)},
            'f1':        {n: round(float(v), 4) for n, v in zip(class_names, f1s)},
        }
        return metrics

    def train_advanced_model(self, feature_engineer, use_real_data=False):
        print("=" * 70)
        print("ADVANCED FLOOD PREDICTION MODEL TRAINING (v4.0 - Multi-Variable)")
        print("=" * 70)

        raw_df = self.load_real_training_data()
        print("\nEngineering 50+ time-series features (per location)...")
        features_list = []
        labels_list = []
        
        groups = list(raw_df.groupby('location_name'))
        total_loc = len(groups)
        for i, (loc_id, group_df) in enumerate(groups, 1):
            self._report_progress(i, total_loc, "Feature Engineering")
            group_feats = feature_engineer.engineer_features(group_df)
            group_labels = group_df['flood_label'].values
            
            # Ensure length match
            min_len = min(len(group_feats), len(group_labels))
            features_list.append(group_feats.tail(min_len))
            labels_list.append(group_labels[-min_len:])
            
        features_df = pd.concat(features_list, ignore_index=True)
        labels = np.concatenate(labels_list)
        self.feature_names = features_df.columns.tolist()
        print(f"\nFeature engineering complete: {len(self.feature_names)} features")

        X_train, X_test, y_train, y_test = train_test_split(
            features_df, labels, test_size=0.2, random_state=42, stratify=labels
        )

        print("\nScaling features...")
        X_train_scaled = self.scaler.fit_transform(X_train)
        X_test_scaled = self.scaler.transform(X_test)

        print("\nTraining ensemble model (calibrated for real weather data)...")
        print("  - XGBoost (300 estimators, max_depth=6)")
        print("  - Random Forest (200 estimators)")
        print("  - Gradient Boosting (150 estimators)")

        print(f"\nTraining ensemble model on {len(X_train_scaled)} samples...")
        self._report_progress(0, 4, "Fitting Models")
        print("\n  [1/4] Fitting XGBoost...")
        xgb_model = xgb.XGBClassifier(
            n_estimators=150, max_depth=6, learning_rate=0.08,
            subsample=0.8, colsample_bytree=0.8, objective='multi:softprob',
            random_state=42, n_jobs=-1, eval_metric='mlogloss',
            min_child_weight=5, reg_alpha=0.1, reg_lambda=1.0,
            verbosity=1, tree_method='hist',
        )

        self._report_progress(1, 4, "Fitting Models")
        print("\n  [2/4] Fitting Random Forest...")
        rf_model = RandomForestClassifier(
            n_estimators=100, max_depth=10, min_samples_split=10,
            min_samples_leaf=4, random_state=42, n_jobs=-1,
            class_weight='balanced', verbose=0,
        )

        self._report_progress(2, 4, "Fitting Models")
        print("\n  [3/4] Fitting Hist-Gradient Boosting...")
        gb_model = HistGradientBoostingClassifier(
            max_iter=80, max_depth=5, learning_rate=0.1,
            random_state=42, verbose=0,
        )

        self.model = VotingClassifier(
            estimators=[('xgb', xgb_model), ('rf', rf_model), ('gb', gb_model)],
            voting='soft', weights=[2, 1, 1], n_jobs=-1,
        )

        self._report_progress(3, 4, "Fitting Models")
        print("\n  [4/4] Fitting Ensemble (Voting)...")
        self.model.fit(X_train_scaled, y_train)
        self._report_progress(4, 4, "Fitting Models")
        print("  Done fitting models.")
        y_pred       = self.model.predict(X_test_scaled)
        y_pred_proba = self.model.predict_proba(X_test_scaled)
        accuracy     = accuracy_score(y_test, y_pred)

        print("\n" + "=" * 70)
        print("MODEL EVALUATION RESULTS (v4.0 - Multi-Variable)")
        print("=" * 70)
        print(f"\nOverall Accuracy: {accuracy * 100:.2f}%")
        print("\nClassification Report:")
        print(classification_report(y_test, y_pred, target_names=['LOW', 'MEDIUM', 'HIGH']))

        # Full evaluation metrics
        eval_metrics = self.evaluate_flood_prediction(
            y_test, y_pred, y_pred_proba, class_names=['LOW', 'MEDIUM', 'HIGH']
        )

        print("\n" + "-"*70)
        print("PHASE 2: CROSS-VALIDATION (Stability Check)")
        print("-"*70)
        print("Running parallelized 3-fold cross-validation...")
        from sklearn.model_selection import KFold
        from joblib import Parallel, delayed
        
        kf = KFold(n_splits=3, shuffle=True, random_state=42)
        
        def run_fold(i, train_index, test_index):
            X_cv_train, X_cv_test = X_train_scaled[train_index], X_train_scaled[test_index]
            y_cv_train, y_cv_test = y_train[train_index], y_train[test_index]
            
            # Using same ensemble structure for each fold
            fold_model = VotingClassifier(
                estimators=[('xgb', xgb_model), ('rf', rf_model), ('gb', gb_model)],
                voting='soft', weights=[2, 1, 1], n_jobs=-1
            )
            fold_model.fit(X_cv_train, y_cv_train)
            score = fold_model.score(X_cv_test, y_cv_test)
            return score

        cv_results = Parallel(n_jobs=3)(
            delayed(run_fold)(i, train_idx, test_idx) 
            for i, (train_idx, test_idx) in enumerate(kf.split(X_train_scaled), 1)
        )
        
        cv_scores = np.array(cv_results)
        for i, score in enumerate(cv_scores, 1):
            print(f"  Fold {i} Accuracy: {score:.4f}")
        
        print(f"\nMean CV Accuracy: {cv_scores.mean():.4f} (+/- {cv_scores.std() * 2:.4f})")

        self.model_metrics = {
            'accuracy':         accuracy,
            'cv_mean':          float(cv_scores.mean()),
            'cv_std':           float(cv_scores.std()),
            'version':          'v4.0',
            'n_features':       len(self.feature_names),
            # Full evaluation dict merged in
            **eval_metrics,
        }

        os.makedirs(self.model_path.parent, exist_ok=True)
        joblib.dump(self.model, self.model_path)
        joblib.dump(self.scaler, self.scaler_path)
        # Save feature names and metrics for compatibility checks
        feature_names_path = self.model_path.parent / 'feature_names.pkl'
        joblib.dump(self.feature_names, feature_names_path)
        metrics_path = self.model_path.parent / 'model_metrics.pkl'
        joblib.dump(self.model_metrics, metrics_path)
        print(f"\nModel saved to {self.model_path}")
        print(f"Features: {len(self.feature_names)} | v4.0 Multi-Variable")
        print("=" * 70)
        return accuracy

    def load_model(self):
        if self.model_path.exists() and self.scaler_path.exists():
            self.model = joblib.load(self.model_path)
            self.scaler = joblib.load(self.scaler_path)
            feature_names_path = self.model_path.parent / 'feature_names.pkl'
            if feature_names_path.exists():
                self.feature_names = joblib.load(feature_names_path)
            metrics_path = self.model_path.parent / 'model_metrics.pkl'
            if metrics_path.exists():
                self.model_metrics = joblib.load(metrics_path)
            print(f"Advanced flood prediction model loaded "
                  f"({len(self.feature_names)} features | "
                  f"acc={self.model_metrics.get('accuracy', '?'):.2%})")
        else:
            print("Model not found. Train the model first.")

    def predict(self, features_df):
        if self.model is None:
            raise Exception("Model not loaded. Call load_model() first.")

        # Align features to match training columns
        if self.feature_names:
            missing_cols = set(self.feature_names) - set(features_df.columns)
            for col in missing_cols:
                features_df[col] = 0
            features_df = features_df[self.feature_names]

        features_scaled = self.scaler.transform(features_df)
        prediction = self.model.predict(features_scaled)[0]
        probabilities = self.model.predict_proba(features_scaled)[0]
        risk_levels = ['LOW', 'MEDIUM', 'HIGH']
        risk_level = risk_levels[prediction]
        return {
            'risk_level': risk_level,
            'flood_probability': float(probabilities[prediction]),
            'confidence_score': float(max(probabilities)),
            'probabilities': {
                'LOW': float(probabilities[0]),
                'MEDIUM': float(probabilities[1]),
                'HIGH': float(probabilities[2]),
            }
        }

    def predict_batch(self, features_df):
        """Predict for multiple time steps at once (used by forecasting engine)."""
        if self.model is None:
            raise Exception("Model not loaded. Call load_model() first.")

        if self.feature_names:
            missing_cols = set(self.feature_names) - set(features_df.columns)
            for col in missing_cols:
                features_df[col] = 0
            features_df = features_df[self.feature_names]

        features_scaled = self.scaler.transform(features_df)
        probabilities = self.model.predict_proba(features_scaled)
        return probabilities


advanced_model = AdvancedFloodPredictionModel()
