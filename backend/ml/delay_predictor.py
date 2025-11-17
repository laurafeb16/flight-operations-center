import pandas as pd
import numpy as np
from xgboost import XGBRegressor
from lightgbm import LGBMClassifier
from sklearn.model_selection import TimeSeriesSplit
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score
from sklearn.metrics import roc_auc_score, precision_recall_curve
import joblib
import json
from datetime import datetime

class DelayPredictor:
    """
    XGBoost-based model for predicting departure delays.
    """
    
    def __init__(self):
        self.model = XGBRegressor(
            n_estimators=200,
            max_depth=6,
            learning_rate=0.05,
            subsample=0.8,
            colsample_bytree=0.8,
            random_state=42,
            objective='reg:squarederror'
            # Remove early_stopping_rounds from constructor
        )
        
        self.feature_columns = [
        # Original features (filtered)
        'route_avg_delay_30d', 'route_std_delay_30d', 
        'origin_avg_delay_7d', 'dest_avg_delay_7d',
        'origin_congestion_7d',
        'origin_prcp', 'origin_wspd', 'origin_temp',
        'dest_prcp', 'dest_wspd',
        'day_of_week', 'is_weekend', 'month', 'departure_time_key',
        'aircraft_age',
        
        # Engineered features
        'weather_severity', 'total_congestion', 'route_reliability',
        'is_morning_rush', 'is_evening_rush', 'is_winter', 'is_summer'
        ]
        
        self.metrics = {}
        self.feature_importance = None
        
    def prepare_features(self, df):
        """Enhanced feature engineering."""
        # First, select only the original features that exist in the DataFrame
        original_features = [
            'route_avg_delay_30d', 'route_std_delay_30d', 
            'origin_avg_delay_7d', 'dest_avg_delay_7d',
            'origin_congestion_7d',
            'origin_prcp', 'origin_wspd', 'origin_temp',
            'dest_prcp', 'dest_wspd',
            'day_of_week', 'is_weekend', 'month', 'departure_time_key',
            'aircraft_age'
        ]
        
        # Only select features that actually exist in the DataFrame
        available_features = [f for f in original_features if f in df.columns]
        X = df[available_features].copy()
        
        # Fill missing values
        historical_cols = [col for col in available_features if 'avg' in col or 'std' in col]
        X[historical_cols] = X[historical_cols].fillna(X[historical_cols].median())
        
        weather_cols = [col for col in available_features if 'prcp' in col or 'wspd' in col or 'temp' in col]
        X[weather_cols] = X[weather_cols].fillna(X[weather_cols].median())
        
        X = X.fillna(0)
        
        # === ADD FEATURE ENGINEERING ===
        
        # 1. Create combined weather severity score
        X['weather_severity'] = (
            X['origin_prcp'] * 0.5 + 
            X['dest_prcp'] * 0.3 +
            X['origin_wspd'] * 0.2
        )
        
        # 2. Create airport congestion combined metric
        X['total_congestion'] = (
            X['origin_avg_delay_7d'] * 0.6 +
            X['origin_congestion_7d'] * 0.4
        )
        
        # 3. Create route reliability score (handle division by zero)
        X['route_reliability'] = X['route_avg_delay_30d'] / (X['route_std_delay_30d'] + 1)
        
        # 4. Time-based features
        X['is_morning_rush'] = ((X['departure_time_key'] >= 1.5) & (X['departure_time_key'] <= 2.5)).astype(int)
        X['is_evening_rush'] = ((X['departure_time_key'] >= 4.0) & (X['departure_time_key'] <= 5.5)).astype(int)
        
        # 5. Seasonal features
        X['is_winter'] = (X['month'].isin([12, 1, 2])).astype(int)
        X['is_summer'] = (X['month'].isin([6, 7, 8])).astype(int)
        
        return X
    
    # In delay_predictor.py, update the train method:
    def train(self, df, target_col='actual_dep_delay'):
        X = self.prepare_features(df)
        y = df[target_col].clip(upper=300)
        
        print(f"\n=== ENHANCED FEATURE ANALYSIS ===")
        print(f"Original features: {len([f for f in X.columns if f not in ['weather_severity', 'total_congestion', 'route_reliability', 'is_morning_rush', 'is_evening_rush', 'is_winter', 'is_summer']])}")
        print(f"Engineered features: {len([f for f in X.columns if f in ['weather_severity', 'total_congestion', 'route_reliability', 'is_morning_rush', 'is_evening_rush', 'is_winter', 'is_summer']])}")
        print(f"Total features: {len(X.columns)}")
        
        # Check engineered feature correlations
        engineered_features = ['weather_severity', 'total_congestion', 'route_reliability']
        for col in engineered_features:
            if col in X.columns:
                corr = np.corrcoef(X[col], y)[0, 1]
                print(f"  {col:20}: corr={corr:7.3f}")
        
        print(f"\n=== DATA DIAGNOSTICS ===")
        print(f"Target stats: mean={y.mean():.2f}, std={y.std():.2f}, min={y.min():.2f}, max={y.max():.2f}")
        
        # Check feature correlations with target
        print(f"\n=== FEATURE CORRELATIONS WITH DELAY ===")
        correlations = []
        for col in self.feature_columns:
            if col in X.columns:
                corr = np.corrcoef(X[col], y)[0, 1] if len(X[col].unique()) > 1 else 0
                correlations.append((col, corr, X[col].mean(), X[col].std()))
        
        # Sort by absolute correlation
        correlations.sort(key=lambda x: abs(x[1]), reverse=True)
        
        for col, corr, mean, std in correlations[:15]:  # Top 15
            print(f"  {col:30}: corr={corr:7.3f}, mean={mean:7.2f}, std={std:7.2f}")
        
        # Check for constant features
        constant_features = [col for col in self.feature_columns 
                            if col in X.columns and (X[col].std() == 0 or len(X[col].unique()) == 1)]
        if constant_features:
            print(f"\n❌ CONSTANT FEATURES: {constant_features}")
        
        # Time-based split
        tscv = TimeSeriesSplit(n_splits=3)  # Use fewer splits for more stable results
        
        cv_scores = []
        for fold, (train_idx, val_idx) in enumerate(tscv.split(X)):
            X_train, X_val = X.iloc[train_idx], X.iloc[val_idx]
            y_train, y_val = y.iloc[train_idx], y.iloc[val_idx]
            
            # More robust model parameters
            fold_model = XGBRegressor(
                n_estimators=1000,        # Increased
                max_depth=6,              # Reasonable depth
                learning_rate=0.01,       # Lower learning rate
                subsample=0.8,
                colsample_bytree=0.8,
                reg_alpha=1.0,            # L1 regularization
                reg_lambda=1.0,           # L2 regularization
                random_state=42 + fold,   # Different seed per fold
                objective='reg:squarederror'
            )
            
            fold_model.fit(X_train, y_train)
            
            # Calculate baseline (mean) performance
            y_baseline = np.full_like(y_val, y_train.mean())
            baseline_rmse = np.sqrt(mean_squared_error(y_val, y_baseline))
            baseline_r2 = r2_score(y_val, y_baseline)
            
            y_pred = fold_model.predict(X_val)
            rmse = np.sqrt(mean_squared_error(y_val, y_pred))
            mae = mean_absolute_error(y_val, y_pred)
            r2 = r2_score(y_val, y_pred)
            
            cv_scores.append({
                'fold': fold, 
                'rmse': rmse, 
                'mae': mae, 
                'r2': r2,
                'baseline_rmse': baseline_rmse,
                'baseline_r2': baseline_r2
            })
            
            print(f"Fold {fold}: RMSE={rmse:.2f} (baseline: {baseline_rmse:.2f}), "
                f"MAE={mae:.2f}, R²={r2:.3f} (baseline: {baseline_r2:.3f})")
            
            if fold == tscv.n_splits - 1:
                self.model = fold_model
        
        # Final model with all data
        print("\nTraining final model on full dataset...")
        self.model = XGBRegressor(
            n_estimators=1000,
            max_depth=6,
            learning_rate=0.01,
            subsample=0.8,
            colsample_bytree=0.8,
            reg_alpha=1.0,
            reg_lambda=1.0,
            random_state=42,
            objective='reg:squarederror'
        )
        self.model.fit(X, y)
        
        # Calculate final baseline
        y_baseline = np.full_like(y, y.mean())
        final_baseline_rmse = np.sqrt(mean_squared_error(y, y_baseline))
        final_baseline_r2 = r2_score(y, y_baseline)
        
        y_pred_final = self.model.predict(X)
        final_rmse = np.sqrt(mean_squared_error(y, y_pred_final))
        final_r2 = r2_score(y, y_pred_final)
        
        self.metrics = {
            'cv_scores': cv_scores,
            'avg_rmse': np.mean([s['rmse'] for s in cv_scores]),
            'avg_mae': np.mean([s['mae'] for s in cv_scores]),
            'avg_r2': np.mean([s['r2'] for s in cv_scores]),
            'final_rmse': final_rmse,
            'final_r2': final_r2,
            'baseline_rmse': final_baseline_rmse,
            'baseline_r2': final_baseline_r2,
            'training_date': datetime.now().isoformat(),
            'n_samples': len(df)
        }
        
        # Feature importance
        self.feature_importance = pd.DataFrame({
            'feature': self.feature_columns,
            'importance': self.model.feature_importances_
        }).sort_values('importance', ascending=False)
        
        print("\n=== TRAINING COMPLETE ===")
        print(f"Final RMSE: {final_rmse:.2f} (baseline: {final_baseline_rmse:.2f})")
        print(f"Final R²: {final_r2:.3f} (baseline: {final_baseline_r2:.3f})")
        print(f"Improvement over baseline: {final_r2 - final_baseline_r2:.3f}")
        
        return self.metrics
    
    def predict(self, df, return_intervals=True):
        """
        Generate predictions with confidence intervals.
        
        Intervals:
        - Use quantile regression or bootstrap
        - p10/p90 = 80% confidence interval
        """
        X = self.prepare_features(df)
        predictions = self.model.predict(X)
        
        result = pd.DataFrame({
            'predicted_delay_min': np.clip(predictions, 0, None),  # No negative delays
            'prediction_confidence': self._calculate_confidence(X)
        })
        
        if return_intervals:
            # Simple interval: ±1 std dev from prediction
            std_dev = self.metrics['avg_rmse']
            result['prediction_lower_bound'] = np.clip(predictions - std_dev, 0, None)
            result['prediction_upper_bound'] = predictions + std_dev
        
        return result
    
    def _calculate_confidence(self, X):
        """
        Confidence based on data quality indicators.
        
        High confidence = typical conditions + reliable routes
        Low confidence = extreme weather + unreliable routes
        """
        confidence_scores = []
        
        for idx, row in X.iterrows():
            # Base confidence on route reliability
            reliability_score = min(abs(row.get('route_reliability', 0)) / 2, 1.0) * 0.4
            
            # Weather confidence (inverse of severity)
            weather_confidence = max(0, 1 - row.get('weather_severity', 0) / 50) * 0.4
            
            # Time of day confidence (rush hours are less predictable)
            time_confidence = 0.2
            if row.get('is_morning_rush', 0) == 1 or row.get('is_evening_rush', 0) == 1:
                time_confidence = 0.1
            
            confidence = reliability_score + weather_confidence + time_confidence
            confidence_scores.append(np.clip(confidence, 0.1, 1.0))
        
        return confidence_scores
    
    def save(self, path='ml/saved/delay_predictor.pkl'):
        """Save model and metadata."""
        joblib.dump({
            'model': self.model,
            'feature_columns': self.feature_columns,
            'metrics': self.metrics,
            'feature_importance': self.feature_importance.to_dict()
        }, path)
        print(f"Model saved to {path}")
    
    @classmethod
    def load(cls, path='ml/saved/delay_predictor.pkl'):
        """Load trained model."""
        data = joblib.load(path)
        instance = cls()
        instance.model = data['model']
        instance.feature_columns = data['feature_columns']
        instance.metrics = data['metrics']
        instance.feature_importance = pd.DataFrame(data['feature_importance'])
        return instance


class CancellationPredictor:
    """
    LightGBM classifier for cancellation risk.
    
    Why LightGBM:
    - Handles class imbalance (cancellations are rare)
    - Faster training than XGBoost
    - Outputs calibrated probabilities
    """
    
    def __init__(self):
        self.model = LGBMClassifier(
            n_estimators=150,
            max_depth=5,
            learning_rate=0.05,
            num_leaves=31,
            class_weight='balanced',  # Handle imbalance
            random_state=42
        )
        
        self.feature_columns = [
            # Same as delay predictor
            'route_avg_delay_30d',
            'route_std_delay_30d',
            'route_cancellation_rate_30d',  # Extra important for cancellations
            'origin_avg_delay_7d',
            'origin_congestion_7d',
            'origin_prcp',
            'origin_wspd',
            'origin_temp',
            'dest_prcp',
            'day_of_week',
            'is_weekend',
            'is_holiday',
            'month',
            'aircraft_age',
            'departure_time_key'
        ]
        
        self.metrics = {}
        self.threshold = 0.5  # Will be optimized
    
    def prepare_features(self, df):
        """Same as DelayPredictor."""
        X = df[self.feature_columns].copy()
        X = X.fillna(0)  # Simplified for brevity
        return X
    
    def train(self, df, target_col='was_cancelled'):
        """Train with focus on recall (don't miss cancellations)."""
        X = self.prepare_features(df)
        y = df[target_col].astype(int)
        
        # Time series split
        tscv = TimeSeriesSplit(n_splits=5)
        
        cv_scores = []
        all_probs = []
        all_labels = []
        
        for fold, (train_idx, val_idx) in enumerate(tscv.split(X)):
            X_train, X_val = X.iloc[train_idx], X.iloc[val_idx]
            y_train, y_val = y.iloc[train_idx], y.iloc[val_idx]
            
            self.model.fit(X_train, y_train)
            
            y_prob = self.model.predict_proba(X_val)[:, 1]
            auc = roc_auc_score(y_val, y_prob)
            
            # Find optimal threshold (maximize F1)
            precision, recall, thresholds = precision_recall_curve(y_val, y_prob)
            f1_scores = 2 * (precision * recall) / (precision + recall + 1e-10)
            optimal_idx = np.argmax(f1_scores)
            optimal_threshold = thresholds[optimal_idx]
            
            cv_scores.append({
                'fold': fold,
                'auc': auc,
                'optimal_threshold': optimal_threshold,
                'best_f1': f1_scores[optimal_idx]
            })
            
            all_probs.extend(y_prob)
            all_labels.extend(y_val)
        
        # Set threshold as median of optimal thresholds
        self.threshold = np.median([s['optimal_threshold'] for s in cv_scores])
        
        # Final train
        self.model.fit(X, y)
        
        self.metrics = {
            'cv_scores': cv_scores,
            'avg_auc': np.mean([s['auc'] for s in cv_scores]),
            'threshold': float(self.threshold),
            'training_date': datetime.now().isoformat()
        }
        
        print(f"\n=== Cancellation Model Trained ===")
        print(f"Average AUC: {self.metrics['avg_auc']:.3f}")
        print(f"Optimal Threshold: {self.threshold:.3f}")
        
        return self.metrics
    
    def predict(self, df):
        """Predict cancellation risk with categories."""
        X = self.prepare_features(df)
        probs = self.model.predict_proba(X)[:, 1]
        
        # Risk categories
        risk_categories = pd.cut(
            probs,
            bins=[0, 0.05, 0.15, 1.0],
            labels=['Low', 'Medium', 'High']
        )
        
        result = pd.DataFrame({
            'cancellation_probability': probs,
            'risk_category': risk_categories,
            'primary_risk_factor': self._identify_risk_factor(X)
        })
        
        return result
    
    def _identify_risk_factor(self, X):
        """
        Determine main risk driver using SHAP-like logic.
        
        For simplicity, check which feature is most extreme.
        """
        risk_factors = []
        
        for idx, row in X.iterrows():
            factors = {}
            
            if row['origin_prcp'] > 15 or row['dest_prcp'] > 15:
                factors['Weather'] = row['origin_prcp'] + row['dest_prcp']
            
            if row['route_cancellation_rate_30d'] > 0.10:
                factors['Route History'] = row['route_cancellation_rate_30d']
            
            if row['origin_congestion_7d'] > 200:
                factors['Airport Congestion'] = row['origin_congestion_7d']
            
            if not factors:
                risk_factors.append('Normal Operations')
            else:
                risk_factors.append(max(factors, key=factors.get))
        
        return risk_factors
    
    def save(self, path='ml/saved/cancellation_predictor.pkl'):
        """Save model."""
        joblib.dump({
            'model': self.model,
            'feature_columns': self.feature_columns,
            'metrics': self.metrics,
            'threshold': self.threshold
        }, path)
    
    @classmethod
    def load(cls, path='ml/saved/cancellation_predictor.pkl'):
        """Load model."""
        data = joblib.load(path)
        instance = cls()
        instance.model = data['model']
        instance.feature_columns = data['feature_columns']
        instance.metrics = data['metrics']
        instance.threshold = data['threshold']
        return instance