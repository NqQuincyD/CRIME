#!/usr/bin/env python3
"""
Simple script to create database tables
"""

import os
import sys
from flask import Flask
from config import config

# Create Flask app
app = Flask(__name__)
config_name = os.environ.get('FLASK_CONFIG', 'development')
app.config.from_object(config[config_name])

# Import db from app module to use the same instance
from app import db
from models import CrimeIncident, CrimePrediction, SystemAlert, UserActivity, SystemMetrics

# Initialize db with app
db.init_app(app)

def create_tables():
    """Create all database tables"""
    try:
        with app.app_context():
            db.create_all()
            print("Database tables created successfully!")
            return True
    except Exception as e:
        print(f"Error creating tables: {e}")
        return False

if __name__ == '__main__':
    success = create_tables()
    sys.exit(0 if success else 1)
