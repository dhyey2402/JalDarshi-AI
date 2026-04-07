from services.advanced_ml_model import advanced_model
import pandas as pd

class MLModel:
    """Legacy v2.0 bridge for the ML model."""
    def __init__(self):
        # Ensure model is ready
        try:
            advanced_model.load_model()
        except:
            pass

    def predict(self, feature_dict):
        """
        Bridge v2.0 feature dictionary to v4.0 DataFrame input.
        Returns v2.0 style prediction dictionary.
        """
        if advanced_model.model is None:
            advanced_model.load_model()
            
        # Standardize features for the v4.0 model
        # The v2.0 views pass: rainfall_intensity, river_water_level, soil_moisture
        df = pd.DataFrame([feature_dict])
        
        # Map soil_moisture (%) to soil_saturation (0-1) if needed, 
        # but advanced_model handles its own feature engineering 
        # based on the historical context it usually gets.
        # Since this is a single point prediction, we'll pass it through.
        
        res = advanced_model.predict(df)
        
        return {
            'risk_level': res['risk_level'],
            'risk_probability': res['flood_probability'],
            'confidence_score': res['confidence_score'],
            'probabilities': res['probabilities']
        }

model_instance = MLModel()
