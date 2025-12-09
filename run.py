#!/usr/bin/env python3
"""
Crime Rate Forecasting System - Application Runner
"""

import os
import sys
from app import app

def create_directories():
    """Create necessary directories if they don't exist"""
    directories = [
        'models',
        'uploads',
        'logs',
        'app/static/images'
    ]
    
    for directory in directories:
        if not os.path.exists(directory):
            os.makedirs(directory)
            print(f"Created directory: {directory}")

def check_models():
    """Check if model files exist"""
    model_files = [
        'models/risk_classification_model.pkl',
        'models/severity_regression_model.pkl',
        'models/financial_regression_model.pkl',
        'models/feature_scaler.pkl',
        'models/label_encoders.pkl'
    ]
    
    missing_models = []
    for model_file in model_files:
        if not os.path.exists(model_file):
            missing_models.append(model_file)
    
    if missing_models:
        print("WARNING: The following model files are missing:")
        for model in missing_models:
            print(f"  - {model}")
        print("\nPlease run the Jupyter notebook 'crime_forecasting_model.ipynb' to generate the models.")
        print("The application will run but prediction features will be disabled.")
        return False
    
    print("All model files found. Application ready for full functionality.")
    return True

def main():
    """Main application entry point"""
    print("=" * 60)
    print("Crime Rate Forecasting System")
    print("=" * 60)
    
    # Create necessary directories
    create_directories()
    
    # Check for model files
    models_available = check_models()
    
    # Set environment variables
    os.environ.setdefault('FLASK_ENV', 'development')
    os.environ.setdefault('FLASK_DEBUG', '1')
    
    # Get configuration
    config_name = os.environ.get('FLASK_CONFIG', 'development')
    app.config.from_object(f'config.{config_name.title()}Config')
    
    # Print startup information
    print(f"\nConfiguration: {config_name}")
    print(f"Debug Mode: {app.config['DEBUG']}")
    print(f"Models Available: {models_available}")
    print(f"Host: 0.0.0.0")
    print(f"Port: 5000")
    print("\nStarting application...")
    print("=" * 60)
    
    try:
        # Run the application
        app.run(
            host='0.0.0.0',
            port=5000,
            debug=app.config['DEBUG'],
            threaded=True
        )
    except KeyboardInterrupt:
        print("\n\nApplication stopped by user.")
    except Exception as e:
        print(f"\nError starting application: {e}")
        sys.exit(1)

if __name__ == '__main__':
    main()
