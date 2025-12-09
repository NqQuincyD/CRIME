#!/usr/bin/env python3
"""
Database initialization script for Crime Rate Forecasting System
"""

import os
import sys
import pandas as pd
from datetime import datetime
from sqlalchemy import create_engine, text
from sqlalchemy.exc import OperationalError

# Add the current directory to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app import create_app, db
from models import CrimeIncident, CrimePrediction, SystemAlert, UserActivity, SystemMetrics
from config import config

def create_database():
    """Create the MySQL database if it doesn't exist"""
    try:
        # Connect to MySQL server without specifying database
        config_name = os.environ.get('FLASK_CONFIG', 'development')
        config_obj = config[config_name]
        
        # Create connection string without database name
        base_uri = f"mysql+pymysql://{config_obj.MYSQL_USER}:{config_obj.MYSQL_PASSWORD}@{config_obj.MYSQL_HOST}:{config_obj.MYSQL_PORT}/"
        
        engine = create_engine(base_uri)
        
        # Create database if it doesn't exist
        with engine.connect() as conn:
            conn.execute(text(f"CREATE DATABASE IF NOT EXISTS {config_obj.MYSQL_DATABASE} CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"))
            print(f"Database '{config_obj.MYSQL_DATABASE}' created or already exists.")
        
        engine.dispose()
        return True
        
    except OperationalError as e:
        print(f"Error creating database: {e}")
        print("Please ensure MySQL server is running and credentials are correct.")
        return False
    except Exception as e:
        print(f"Unexpected error: {e}")
        return False

def init_database():
    """Initialize the database with tables"""
    try:
        app = create_app()
        
        with app.app_context():
            # Create all tables
            db.create_all()
            print("Database tables created successfully.")
            
            # Check if we have existing data
            try:
                if CrimeIncident.query.count() == 0:
                    print("No existing data found. You can import data from CSV file.")
                else:
                    print(f"Found {CrimeIncident.query.count()} existing crime incidents.")
            except Exception as query_error:
                print(f"Note: Could not query existing data: {query_error}")
            
            return True
            
    except Exception as e:
        print(f"Error initializing database: {e}")
        return False

def import_csv_data(csv_file='crime_forecasting_dataset.csv'):
    """Import data from CSV file to database"""
    try:
        if not os.path.exists(csv_file):
            print(f"CSV file '{csv_file}' not found.")
            return False
        
        app = create_app()
        
        with app.app_context():
            # Ensure tables exist
            db.create_all()
            # Read CSV file
            print(f"Reading data from {csv_file}...")
            df = pd.read_csv(csv_file)
            
            # Convert date column
            df['incident_date'] = pd.to_datetime(df['incident_date']).dt.date
            
            # Handle NaN values
            df = df.fillna({
                'resolution_time_days': 0,  # Replace NaN with 0 for resolution time
                'composite_risk_score': 0   # Replace NaN with 0 for risk score
            })
            
            # Convert boolean columns
            boolean_columns = ['is_holiday_period', 'is_weekend', 'is_night_crime', 'is_high_severity', 'is_high_risk_area']
            for col in boolean_columns:
                if col in df.columns:
                    df[col] = df[col].astype(bool)
            
            # Insert data in batches
            batch_size = 1000
            total_rows = len(df)
            
            print(f"Importing {total_rows} records in batches of {batch_size}...")
            
            for i in range(0, total_rows, batch_size):
                batch_df = df.iloc[i:i+batch_size]
                
                # Convert DataFrame to list of dictionaries
                records = batch_df.to_dict('records')
                
                # Create CrimeIncident objects
                incidents = []
                for record in records:
                    incident = CrimeIncident(**record)
                    incidents.append(incident)
                
                # Bulk insert
                db.session.bulk_save_objects(incidents)
                db.session.commit()
                
                print(f"Imported batch {i//batch_size + 1}/{(total_rows-1)//batch_size + 1} ({len(incidents)} records)")
            
            print(f"Successfully imported {total_rows} crime incidents.")
            
            # Create some sample system metrics
            sample_metrics = [
                SystemMetrics(
                    metric_name='total_crimes',
                    metric_value=total_rows,
                    metric_unit='count',
                    metric_category='usage'
                ),
                SystemMetrics(
                    metric_name='model_accuracy',
                    metric_value=95.2,
                    metric_unit='percent',
                    metric_category='accuracy'
                ),
                SystemMetrics(
                    metric_name='avg_response_time',
                    metric_value=45.5,
                    metric_unit='minutes',
                    metric_category='performance'
                )
            ]
            
            for metric in sample_metrics:
                db.session.add(metric)
            
            db.session.commit()
            print("Sample system metrics created.")
            
            return True
            
    except Exception as e:
        print(f"Error importing CSV data: {e}")
        return False

def create_sample_alerts():
    """Create some sample system alerts"""
    try:
        app = create_app()
        
        with app.app_context():
            sample_alerts = [
                SystemAlert(
                    alert_id='ALERT_001',
                    alert_type='high_risk_area',
                    severity='high',
                    message='High crime activity detected in Norton area',
                    location='Norton',
                    threshold_value=50.0,
                    current_value=75.0,
                    is_active=True
                ),
                SystemAlert(
                    alert_id='ALERT_002',
                    alert_type='threshold_exceeded',
                    severity='medium',
                    message='Cyber crime incidents exceeded monthly threshold',
                    crime_type='Cyber Crime',
                    threshold_value=100.0,
                    current_value=125.0,
                    is_active=True
                )
            ]
            
            for alert in sample_alerts:
                existing_alert = SystemAlert.query.filter_by(alert_id=alert.alert_id).first()
                if not existing_alert:
                    db.session.add(alert)
            
            db.session.commit()
            print("Sample alerts created.")
            
            return True
            
    except Exception as e:
        print(f"Error creating sample alerts: {e}")
        return False

def main():
    """Main initialization function"""
    print("=" * 60)
    print("Crime Rate Forecasting System - Database Initialization")
    print("=" * 60)
    
    # Step 1: Create database
    print("\n1. Creating database...")
    if not create_database():
        print("Failed to create database. Exiting.")
        return False
    
    # Step 2: Initialize tables
    print("\n2. Initializing database tables...")
    if not init_database():
        print("Failed to initialize database tables. Exiting.")
        return False
    
    # Step 3: Import CSV data
    print("\n3. Importing CSV data...")
    import_csv_data()
    
    # Step 4: Create sample alerts
    print("\n4. Creating sample alerts...")
    create_sample_alerts()
    
    print("\n" + "=" * 60)
    print("Database initialization completed successfully!")
    print("=" * 60)
    
    return True

if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)
