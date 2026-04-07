import os
import sys
import joblib
import pandas as pd
import numpy as np
from pathlib import Path

# Fix path to include backend
backend_path = Path('c:/Users/Admin/Downloads/test/archive/backend')
sys.path.append(str(backend_path))

def audit_model_integrity():
    print("--- ML Model Integrity Audit ---")
    
    model_dir = backend_path / 'ml_models'
    model_path = model_dir / 'advanced_flood_model.pkl'
    scaler_path = model_dir / 'advanced_scaler.pkl'
    feats_path = model_dir / 'feature_names.pkl'
    metrics_path = model_dir / 'model_metrics.pkl'
    
    # 1. Existence Check
    files = [model_path, scaler_path, feats_path, metrics_path]
    for f in files:
        if f.exists():
            print(f"✓ Found: {f.name} ({f.stat().st_size} bytes)")
        else:
            print(f"✗ MISSING: {f.name}")
            return False
            
    # 2. Loading Check
    try:
        print("\nAttempting to load model and scaler...")
        model = joblib.load(model_path)
        scaler = joblib.load(scaler_path)
        feature_names = joblib.load(feats_path)
        metrics = joblib.load(metrics_path)
        
        print(f"✓ Model loaded: {type(model).__name__}")
        print(f"✓ Scaler loaded: {type(scaler).__name__}")
        print(f"✓ Feature names count: {len(feature_names)}")
        print(f"✓ Model metrics: Acc={metrics.get('accuracy', 'N/A'):.2%}, Version={metrics.get('version', 'N/A')}")
        
        # 3. Dummy Inference Check
        print("\nRunning dummy inference test...")
        # Create a single row of dummy features matching the expected names
        dummy_df = pd.DataFrame(np.random.randn(1, len(feature_names)), columns=feature_names)
        
        # Scale
        X_scaled = scaler.transform(dummy_df)
        
        # Predict
        prediction = model.predict(X_scaled)
        probs = model.predict_proba(X_scaled)
        
        print(f"✓ Inference successful: Prediction={prediction[0]}, Probs={probs[0]}")
        
        return True
    except Exception as e:
        print(f"✗ LOAD/INFERENCE FAILED: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

def audit_dependencies():
    print("\n--- Dependency Audit ---")
    required = ['pandas', 'numpy', 'sklearn', 'xgboost', 'joblib', 'statsmodels']
    optional = ['pmdarima']
    
    for lib in required:
        try:
            __import__(lib)
            print(f"✓ Required library present: {lib}")
        except ImportError:
            print(f"✗ MISSING REQUIRED LIBRARY: {lib}")
            
    for lib in optional:
        try:
            __import__(lib)
            print(f"✓ Optional library present: {lib}")
        except ImportError:
            print(f"! Optional library missing: {lib} (ARIMA auto-tuning will use fallback)")

if __name__ == "__main__":
    success = audit_model_integrity()
    audit_dependencies()
    
    if success:
        print("\n✅ SYSTEM STATUS: ML Pipeline components are VALID.")
        sys.exit(0)
    else:
        print("\n❌ SYSTEM STATUS: ML Pipeline components are BROKEN.")
        sys.exit(1)
