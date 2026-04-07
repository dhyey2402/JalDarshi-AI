#!/usr/bin/env python
import os
import sys
import django
from pathlib import Path

if __name__ == '__main__':
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'flood_system.settings')
    django.setup()

    from services.advanced_ml_model import advanced_model
    from services.feature_engineering import feature_engineer

    print("="*60)
    print("FLOOD PREDICTION ML MODEL TRAINING (v4.0)")
    print("="*60)

    accuracy = advanced_model.train_advanced_model(feature_engineer)

    print(f"\n{'='*60}")
    print(f"Training Complete! Model Accuracy: {accuracy*100:.2f}%")
    print(f"{'='*60}")