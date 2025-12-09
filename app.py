from flask import Flask, render_template, request, jsonify, redirect, url_for, flash, session
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
import joblib
import numpy as np
import pandas as pd
from datetime import datetime, date
import os
import uuid
from config import config

# Initialize extensions
db = SQLAlchemy()
migrate = Migrate()

def create_app(config_name=None):
    """Application factory pattern"""
    app = Flask(__name__, 
                template_folder='app/templates',
                static_folder='app/static')
    
    # Load configuration
    if config_name is None:
        config_name = os.environ.get('FLASK_CONFIG', 'development')
    
    app.config.from_object(config[config_name])
    
    # Initialize extensions with app
    db.init_app(app)
    migrate.init_app(app, db)
    
    return app

app = create_app()

# Import models after app creation
from models import CrimeIncident, CrimePrediction, SystemAlert, UserActivity, SystemMetrics

# Load models and encoders
def load_models():
    """Load machine learning models"""
    try:
        rf_risk = joblib.load('models/risk_classification_model.pkl')
        rf_severity = joblib.load('models/severity_regression_model.pkl')
        rf_financial = joblib.load('models/financial_regression_model.pkl')
        scaler = joblib.load('models/feature_scaler.pkl')
        label_encoders = joblib.load('models/label_encoders.pkl')
        return rf_risk, rf_severity, rf_financial, scaler, label_encoders, True
    except FileNotFoundError:
        print("Warning: Model files not found. Please run the Jupyter notebook first to generate models.")
        return None, None, None, None, None, False

# Load models
rf_risk, rf_severity, rf_financial, scaler, label_encoders, models_loaded = load_models()

# Feature columns (must match the training data)
FEATURE_COLUMNS = [
    'hour', 'month', 'quarter', 'day_of_month', 'is_month_end', 'is_month_start',
    'criminal_age', 'victim_age', 'temperature', 'population_density', 
    'unemployment_rate', 'severity_score', 'financial_loss', 'response_time_minutes',
    'officers_involved', 'is_holiday_period', 'is_weekend', 'is_night_crime',
    'crimes_per_day', 'crimes_per_location', 'crimes_per_type', 'composite_risk_score'
]

# Add encoded categorical features
CATEGORICAL_COLUMNS = ['crime_type', 'location', 'criminal_gender', 'victim_gender', 
                      'weather_condition', 'area_socioeconomic_level', 'case_status',
                      'evidence_quality', 'risk_level', 'victim_relationship']

for col in CATEGORICAL_COLUMNS:
    FEATURE_COLUMNS.append(f'{col}_encoded')

# Crime types and locations for dropdowns
CRIME_TYPES = ['Murder', 'Assault', 'Homicide', 'Rape', 'Robbery', 'False Imprisonment', 
               'Theft', 'Burglary', 'Fraud', 'Drug Offenses', 'Vandalism', 'Domestic Violence',
               'Sexual Assault', 'Kidnapping', 'Arson', 'Cyber Crime']

LOCATIONS = ['Harare', 'Bulawayo', 'Chitungwiza', 'Mutare', 'Gweru', 'Kwekwe', 'Kadoma', 
             'Masvingo', 'Chinhoyi', 'Norton', 'Marondera', 'Ruwa', 'Chegutu', 'Bindura', 
             'Beitbridge', 'Victoria Falls', 'Hwange', 'Gwanda', 'Lupane', 'Plumtree']

WEATHER_CONDITIONS = ['Sunny', 'Rainy', 'Cloudy', 'Stormy', 'Foggy', 'Hot', 'Cold']
SOCIOECONOMIC_LEVELS = ['Low', 'Medium', 'High']
GENDERS = ['Male', 'Female']

def predict_crime_risk(crime_data):
    """Predict risk level, severity score, and financial loss for a new crime incident"""
    if not models_loaded:
        return None
    
    # Create feature vector
    features = np.zeros(len(FEATURE_COLUMNS))
    
    # Map input data to feature vector
    feature_mapping = {
        'hour': 'hour',
        'month': 'month',
        'criminal_age': 'criminal_age',
        'victim_age': 'victim_age',
        'temperature': 'temperature',
        'population_density': 'population_density',
        'unemployment_rate': 'unemployment_rate',
        'response_time_minutes': 'response_time_minutes',
        'officers_involved': 'officers_involved',
        'is_holiday_period': 'is_holiday_period',
        'is_weekend': 'is_weekend',
        'is_night_crime': 'is_night_crime'
    }
    
    for input_key, feature_key in feature_mapping.items():
        if input_key in crime_data and feature_key in FEATURE_COLUMNS:
            idx = FEATURE_COLUMNS.index(feature_key)
            features[idx] = crime_data[input_key]
    
    # Calculate derived features
    month = crime_data.get('month', 6)
    quarter = (month - 1) // 3 + 1
    day_of_month = 15  # Default to mid-month
    is_month_end = 1 if day_of_month >= 28 else 0
    is_month_start = 1 if day_of_month <= 3 else 0
    
    # Set derived features
    if 'quarter' in FEATURE_COLUMNS:
        features[FEATURE_COLUMNS.index('quarter')] = quarter
    if 'day_of_month' in FEATURE_COLUMNS:
        features[FEATURE_COLUMNS.index('day_of_month')] = day_of_month
    if 'is_month_end' in FEATURE_COLUMNS:
        features[FEATURE_COLUMNS.index('is_month_end')] = is_month_end
    if 'is_month_start' in FEATURE_COLUMNS:
        features[FEATURE_COLUMNS.index('is_month_start')] = is_month_start
    
    # Set default values for missing features
    if 'crimes_per_day' in FEATURE_COLUMNS:
        features[FEATURE_COLUMNS.index('crimes_per_day')] = 5.0  # Average daily crimes
    if 'crimes_per_location' in FEATURE_COLUMNS:
        features[FEATURE_COLUMNS.index('crimes_per_location')] = 50.0  # Average location crimes
    if 'crimes_per_type' in FEATURE_COLUMNS:
        features[FEATURE_COLUMNS.index('crimes_per_type')] = 30.0  # Average type crimes
    if 'composite_risk_score' in FEATURE_COLUMNS:
        features[FEATURE_COLUMNS.index('composite_risk_score')] = 0.5  # Default risk score
    
    # Handle categorical variables
    categorical_mapping = {
        'crime_type': 'crime_type_encoded',
        'location': 'location_encoded',
        'criminal_gender': 'criminal_gender_encoded',
        'weather_condition': 'weather_condition_encoded',
        'area_socioeconomic_level': 'area_socioeconomic_level_encoded'
    }
    
    for input_key, feature_key in categorical_mapping.items():
        if input_key in crime_data and feature_key in FEATURE_COLUMNS:
            idx = FEATURE_COLUMNS.index(feature_key)
            if input_key in label_encoders:
                try:
                    features[idx] = label_encoders[input_key].transform([crime_data[input_key]])[0]
                except ValueError:
                    # Handle unseen categories
                    features[idx] = 0
    
    # Use rule-based prediction for more realistic results
    # (ML models trained on synthetic data don't reflect real-world patterns)
    return predict_crime_risk_fallback(crime_data)

def predict_crime_risk_fallback(crime_data):
    """Fallback rule-based prediction when ML models fail"""
    crime_type = crime_data.get('crime_type', 'Robbery')
    hour = crime_data.get('hour', 12)
    is_night = crime_data.get('is_night_crime', False)
    is_weekend = crime_data.get('is_weekend', False)
    unemployment = crime_data.get('unemployment_rate', 15.0)
    location = crime_data.get('location', 'Harare')
    criminal_age = crime_data.get('criminal_age', 25)
    victim_age = crime_data.get('victim_age', 30)
    response_time = crime_data.get('response_time_minutes', 45)
    officers_involved = crime_data.get('officers_involved', 3)
    
    # Crime type specific configurations
    crime_configs = {
        'Murder': {
            'base_severity': 9.5,
            'base_financial': 75000,  # Investigation costs, court proceedings
            'risk_factors': ['immediate_danger', 'public_safety', 'investigation_complexity'],
            'response_priority': 'critical'
        },
        'Rape': {
            'base_severity': 9.0,
            'base_financial': 15000,  # Medical, counseling, legal costs
            'risk_factors': ['victim_trauma', 'repeat_offender_risk', 'evidence_preservation'],
            'response_priority': 'critical'
        },
        'Sexual Assault': {
            'base_severity': 8.5,
            'base_financial': 12000,  # Medical, counseling, legal costs
            'risk_factors': ['victim_trauma', 'repeat_offender_risk', 'evidence_preservation'],
            'response_priority': 'critical'
        },
        'Kidnapping': {
            'base_severity': 9.0,
            'base_financial': 100000,  # Ransom, investigation, rescue operations
            'risk_factors': ['victim_safety', 'time_critical', 'public_panic'],
            'response_priority': 'critical'
        },
        'Assault': {
            'base_severity': 6.5,
            'base_financial': 8000,  # Medical costs, legal proceedings
            'risk_factors': ['victim_injury', 'escalation_risk', 'public_disturbance'],
            'response_priority': 'high'
        },
        'Robbery': {
            'base_severity': 6.0,
            'base_financial': 25000,  # Stolen property, investigation
            'risk_factors': ['violence_potential', 'repeat_offender', 'area_impact'],
            'response_priority': 'high'
        },
        'Burglary': {
            'base_severity': 5.5,
            'base_financial': 12000,  # Property damage, stolen items
            'risk_factors': ['property_damage', 'repeat_offender', 'area_pattern'],
            'response_priority': 'medium'
        },
        'Theft': {
            'base_severity': 4.0,
            'base_financial': 5000,  # Stolen property value
            'risk_factors': ['property_value', 'repeat_offender', 'area_pattern'],
            'response_priority': 'medium'
        },
        'Fraud': {
            'base_severity': 3.5,
            'base_financial': 15000,  # Financial loss, investigation complexity
            'risk_factors': ['financial_impact', 'investigation_complexity', 'victim_count'],
            'response_priority': 'medium'
        },
        'Drug Offenses': {
            'base_severity': 5.0,
            'base_financial': 20000,  # Investigation, court proceedings
            'risk_factors': ['drug_quantity', 'distribution_network', 'public_health'],
            'response_priority': 'high'
        },
        'Arson': {
            'base_severity': 7.0,
            'base_financial': 40000,  # Property damage, investigation
            'risk_factors': ['property_damage', 'public_safety', 'investigation_complexity'],
            'response_priority': 'high'
        },
        'False Imprisonment': {
            'base_severity': 6.0,
            'base_financial': 18000,  # Legal proceedings, victim support
            'risk_factors': ['victim_safety', 'legal_complexity', 'investigation_urgency'],
            'response_priority': 'high'
        },
        'Domestic Violence': {
            'base_severity': 7.5,
            'base_financial': 10000,  # Medical, legal, counseling costs
            'risk_factors': ['victim_safety', 'escalation_risk', 'family_impact'],
            'response_priority': 'high'
        },
        'Vandalism': {
            'base_severity': 3.0,
            'base_financial': 3000,  # Property damage
            'risk_factors': ['property_damage', 'repeat_offender', 'area_impact'],
            'response_priority': 'low'
        },
        'Cyber Crime': {
            'base_severity': 4.5,
            'base_financial': 25000,  # Investigation, recovery costs
            'risk_factors': ['financial_impact', 'investigation_complexity', 'data_breach'],
            'response_priority': 'medium'
        }
    }
    
    config = crime_configs.get(crime_type, {
        'base_severity': 5.0,
        'base_financial': 10000,
        'risk_factors': ['general_risk'],
        'response_priority': 'medium'
    })
    
    base_severity = config['base_severity']
    base_financial = config['base_financial']
    
    # Adjust severity based on contextual factors
    severity_multiplier = 1.0
    
    # Time-based adjustments
    if is_night:
        severity_multiplier *= 1.2
    if is_weekend:
        severity_multiplier *= 1.1
    
    # Demographics adjustments
    if criminal_age < 18:
        severity_multiplier *= 0.9  # Juvenile offenders
    elif criminal_age > 50:
        severity_multiplier *= 1.1  # Older offenders may be more calculated
    
    if victim_age < 18 or victim_age > 65:
        severity_multiplier *= 1.3  # Vulnerable victims
    
    # Response factors
    if response_time > 60:
        severity_multiplier *= 1.2  # Delayed response increases risk
    if officers_involved < 2:
        severity_multiplier *= 1.1  # Insufficient personnel
    
    # Economic factors
    if unemployment > 20:
        severity_multiplier *= 1.15
    
    # Location-based adjustments (simplified)
    high_risk_locations = ['Harare', 'Bulawayo', 'Chitungwiza']
    if location in high_risk_locations:
        severity_multiplier *= 1.1
    
    final_severity = min(10.0, base_severity * severity_multiplier)
    
    # Financial loss adjustments (more conservative for non-financial crimes)
    financial_multiplier = 1.0
    if is_night:
        financial_multiplier *= 1.2
    if is_weekend:
        financial_multiplier *= 1.1
    
    # For crimes like rape, sexual assault, focus on support costs rather than "loss"
    if crime_type in ['Rape', 'Sexual Assault', 'Domestic Violence']:
        financial_multiplier *= 0.8  # Reduce emphasis on financial aspects
    
    final_financial = base_financial * financial_multiplier
    
    # Determine risk level
    if final_severity >= 8.5:
        risk_level = 'Critical'
    elif final_severity >= 6.5:
        risk_level = 'High'
    elif final_severity >= 4.5:
        risk_level = 'Medium'
    else:
        risk_level = 'Low'
    
    # Generate crime-type specific recommendations
    recommendations = generate_crime_recommendations(crime_type, risk_level, final_severity, final_financial, crime_data)
    
    return {
        'risk_level': risk_level,
        'severity_score': round(final_severity, 2),
        'financial_loss': round(final_financial, 2),
        'crime_config': config,
        'risk_factors': config['risk_factors'],
        'response_priority': config['response_priority'],
        'recommendations': recommendations
    }

def generate_crime_recommendations(crime_type, risk_level, severity_score, financial_loss, crime_data):
    """Generate crime-type specific recommendations"""
    recommendations = {
        'immediate_actions': [],
        'investigation_priorities': [],
        'victim_support': [],
        'prevention_measures': [],
        'resource_requirements': []
    }
    
    # Crime-type specific recommendations
    if crime_type == 'Rape' or crime_type == 'Sexual Assault':
        recommendations['immediate_actions'] = [
            'Ensure victim safety and immediate medical attention',
            'Preserve all physical evidence immediately',
            'Contact specialized sexual assault response team',
            'Separate victim and suspect immediately'
        ]
        recommendations['investigation_priorities'] = [
            'Secure crime scene and preserve DNA evidence',
            'Interview victim with trained specialist present',
            'Document all physical evidence thoroughly',
            'Check for previous similar incidents by suspect'
        ]
        recommendations['victim_support'] = [
            'Provide immediate access to medical care',
            'Connect with victim advocacy services',
            'Ensure victim has support person present',
            'Provide information about legal rights and options'
        ]
        recommendations['prevention_measures'] = [
            'Increase patrols in high-risk areas',
            'Implement community awareness programs',
            'Enhance lighting in vulnerable locations',
            'Coordinate with local support organizations'
        ]
        recommendations['resource_requirements'] = [
            'Specialized sexual assault investigator',
            'Medical examiner for evidence collection',
            'Victim advocate support',
            'Forensic evidence processing'
        ]
        
    elif crime_type == 'Murder':
        recommendations['immediate_actions'] = [
            'Secure crime scene immediately',
            'Preserve all evidence and prevent contamination',
            'Notify homicide division and medical examiner',
            'Establish perimeter and control access'
        ]
        recommendations['investigation_priorities'] = [
            'Conduct thorough crime scene analysis',
            'Interview all potential witnesses',
            'Review surveillance footage in area',
            'Check suspect criminal history and connections'
        ]
        recommendations['victim_support'] = [
            'Notify next of kin with appropriate support',
            'Provide family liaison officer',
            'Connect family with victim services',
            'Ensure proper victim identification procedures'
        ]
        recommendations['prevention_measures'] = [
            'Increase patrol presence in area',
            'Review recent similar incidents',
            'Coordinate with community leaders',
            'Implement targeted enforcement strategies'
        ]
        recommendations['resource_requirements'] = [
            'Homicide investigation team',
            'Crime scene processing unit',
            'Medical examiner services',
            'Forensic laboratory support'
        ]
        
    elif crime_type == 'Domestic Violence':
        recommendations['immediate_actions'] = [
            'Ensure victim safety and remove from danger',
            'Separate parties and assess immediate threats',
            'Document all injuries and evidence',
            'Check for weapons and secure them'
        ]
        recommendations['investigation_priorities'] = [
            'Interview victim in safe, private location',
            'Document history of domestic incidents',
            'Check for protective orders or restraining orders',
            'Assess risk of escalation and future violence'
        ]
        recommendations['victim_support'] = [
            'Provide immediate safety planning',
            'Connect with domestic violence services',
            'Explain legal options and protection orders',
            'Ensure victim has emergency contact information'
        ]
        recommendations['prevention_measures'] = [
            'Implement follow-up safety checks',
            'Coordinate with domestic violence organizations',
            'Provide community education programs',
            'Establish victim support networks'
        ]
        recommendations['resource_requirements'] = [
            'Domestic violence specialist officer',
            'Victim advocate services',
            'Legal aid connections',
            'Emergency shelter coordination'
        ]
        
    elif crime_type == 'Kidnapping':
        recommendations['immediate_actions'] = [
            'Activate emergency response protocols',
            'Establish command center and coordination',
            'Notify all available units and agencies',
            'Begin immediate search and rescue operations'
        ]
        recommendations['investigation_priorities'] = [
            'Gather all available information about victim',
            'Check for ransom demands or communications',
            'Review surveillance and witness accounts',
            'Coordinate with federal agencies if needed'
        ]
        recommendations['victim_support'] = [
            'Provide family support and regular updates',
            'Connect with victim advocacy services',
            'Ensure family has crisis counseling',
            'Maintain communication protocols'
        ]
        recommendations['prevention_measures'] = [
            'Implement immediate area lockdown if needed',
            'Coordinate with neighboring jurisdictions',
            'Activate emergency alert systems',
            'Deploy specialized search teams'
        ]
        recommendations['resource_requirements'] = [
            'Specialized kidnapping response team',
            'Federal agency coordination',
            'Search and rescue resources',
            'Crisis negotiation team'
        ]
        
    elif crime_type == 'Robbery':
        recommendations['immediate_actions'] = [
            'Secure crime scene and preserve evidence',
            'Obtain detailed suspect descriptions',
            'Check for surveillance footage',
            'Alert nearby units to watch for suspect'
        ]
        recommendations['investigation_priorities'] = [
            'Interview victim and witnesses thoroughly',
            'Review surveillance and security footage',
            'Check for similar incidents in area',
            'Analyze suspect\'s escape route and methods'
        ]
        recommendations['victim_support'] = [
            'Provide immediate medical attention if needed',
            'Document all stolen property and value',
            'Connect with victim services if traumatized',
            'Provide case number and follow-up information'
        ]
        recommendations['prevention_measures'] = [
            'Increase patrols in high-risk areas',
            'Implement targeted enforcement operations',
            'Coordinate with business security',
            'Provide community safety education'
        ]
        recommendations['resource_requirements'] = [
            'Robbery investigation specialist',
            'Crime scene processing',
            'Surveillance analysis capability',
            'Community outreach coordination'
        ]
        
    elif crime_type == 'Drug Offenses':
        recommendations['immediate_actions'] = [
            'Secure all evidence and contraband',
            'Document quantity and type of substances',
            'Ensure proper chain of custody',
            'Check for weapons and safety hazards'
        ]
        recommendations['investigation_priorities'] = [
            'Identify source and distribution network',
            'Document all evidence thoroughly',
            'Check for related criminal activity',
            'Coordinate with drug enforcement agencies'
        ]
        recommendations['victim_support'] = [
            'Provide information about addiction services',
            'Connect with community health resources',
            'Ensure proper legal representation',
            'Document any coercion or duress factors'
        ]
        recommendations['prevention_measures'] = [
            'Implement community drug awareness programs',
            'Coordinate with health and social services',
            'Establish drug-free zone enforcement',
            'Provide treatment and rehabilitation resources'
        ]
        recommendations['resource_requirements'] = [
            'Drug enforcement specialist',
            'Forensic drug analysis capability',
            'Community health partnerships',
            'Treatment and rehabilitation coordination'
        ]
        
    else:  # General recommendations for other crime types
        recommendations['immediate_actions'] = [
            'Secure crime scene and preserve evidence',
            'Ensure victim and public safety',
            'Document all relevant information',
            'Notify appropriate specialized units'
        ]
        recommendations['investigation_priorities'] = [
            'Conduct thorough investigation',
            'Interview all witnesses',
            'Preserve and analyze evidence',
            'Check for related incidents'
        ]
        recommendations['victim_support'] = [
            'Provide immediate assistance as needed',
            'Connect with appropriate support services',
            'Ensure proper documentation',
            'Provide case follow-up information'
        ]
        recommendations['prevention_measures'] = [
            'Implement appropriate patrol strategies',
            'Coordinate with community organizations',
            'Provide relevant safety education',
            'Monitor for repeat incidents'
        ]
        recommendations['resource_requirements'] = [
            'Appropriate investigation resources',
            'Evidence processing capability',
            'Community partnership coordination',
            'Follow-up and monitoring systems'
        ]
    
    # Add risk-level specific recommendations
    if risk_level == 'Critical':
        recommendations['immediate_actions'].insert(0, 'CRITICAL: Activate emergency response protocols immediately')
        recommendations['resource_requirements'].insert(0, 'Maximum available resources and personnel')
    elif risk_level == 'High':
        recommendations['immediate_actions'].insert(0, 'HIGH PRIORITY: Expedite response and investigation')
        recommendations['resource_requirements'].insert(0, 'Additional personnel and specialized resources')
    
    # Add severity-based recommendations
    if severity_score >= 8:
        recommendations['investigation_priorities'].insert(0, 'SEVERE CRIME: Prioritize comprehensive investigation')
    elif severity_score >= 6:
        recommendations['investigation_priorities'].insert(0, 'MODERATE-HIGH SEVERITY: Thorough investigation required')
    
    return recommendations

def log_user_activity(action, page, details=None):
    """Log user activity to database"""
    try:
        activity = UserActivity(
            session_id=session.get('session_id', str(uuid.uuid4())),
            user_ip=request.remote_addr,
            user_agent=request.headers.get('User-Agent'),
            action=action,
            page=page,
            details=details
        )
        
        db.session.add(activity)
        db.session.commit()
    except Exception as e:
        print(f"Error logging user activity: {e}")
        db.session.rollback()  # Rollback the failed transaction
        # Don't raise the error, just log it

def save_prediction_to_db(input_data, prediction):
    """Save prediction to database"""
    try:
        prediction_record = CrimePrediction(
            prediction_id=f"PRED_{uuid.uuid4().hex[:8].upper()}",
            input_data=input_data,
            predicted_risk_level=prediction['risk_level'],
            predicted_severity_score=prediction['severity_score'],
            predicted_financial_loss=prediction['financial_loss'],
            model_version='1.0'
        )
        
        db.session.add(prediction_record)
        db.session.commit()
        
        return prediction_record.prediction_id
    except Exception as e:
        print(f"Error saving prediction to database: {e}")
        db.session.rollback()  # Rollback the failed transaction
        # Return a fallback ID if database save fails
        return f"PRED_{uuid.uuid4().hex[:8].upper()}"

@app.route('/')
def index():
    """Home page"""
    log_user_activity('view_home', 'index')
    return render_template('index.html', models_loaded=models_loaded)

@app.route('/predict', methods=['GET', 'POST'])
def predict():
    """Crime prediction page"""
    if request.method == 'POST':
        try:
            # Get form data
            crime_data = {
                'hour': int(request.form.get('hour', 12)),
                'month': int(request.form.get('month', 6)),
                'criminal_age': int(request.form.get('criminal_age', 25)),
                'victim_age': int(request.form.get('victim_age', 30)),
                'temperature': float(request.form.get('temperature', 22.0)),
                'population_density': int(request.form.get('population_density', 1000)),
                'unemployment_rate': float(request.form.get('unemployment_rate', 15.0)),
                'response_time_minutes': int(request.form.get('response_time_minutes', 45)),
                'officers_involved': int(request.form.get('officers_involved', 3)),
                'is_holiday_period': request.form.get('is_holiday_period') == 'true',
                'is_weekend': request.form.get('is_weekend') == 'true',
                'is_night_crime': request.form.get('is_night_crime') == 'true',
                'crime_type': request.form.get('crime_type', 'Robbery'),
                'location': request.form.get('location', 'Harare'),
                'criminal_gender': request.form.get('criminal_gender', 'Male'),
                'weather_condition': request.form.get('weather_condition', 'Sunny'),
                'area_socioeconomic_level': request.form.get('area_socioeconomic_level', 'Medium')
            }
            
            # Make prediction
            prediction = predict_crime_risk(crime_data)
            
            if prediction:
                # Save prediction to database (non-blocking)
                try:
                    prediction_id = save_prediction_to_db(crime_data, prediction)
                except Exception as e:
                    print(f"Database save failed: {e}")
                    prediction_id = f"PRED_{uuid.uuid4().hex[:8].upper()}"
                
                # Log user activity (non-blocking)
                try:
                    log_user_activity('make_prediction', 'predict', {
                        'prediction_id': prediction_id,
                        'risk_level': prediction['risk_level'],
                        'severity_score': prediction['severity_score']
                    })
                except Exception as e:
                    print(f"Activity logging failed: {e}")
                
                return render_template('predict.html', 
                                     prediction=prediction, 
                                     crime_data=crime_data,
                                     prediction_id=prediction_id,
                                     crime_types=CRIME_TYPES,
                                     locations=LOCATIONS,
                                     weather_conditions=WEATHER_CONDITIONS,
                                     socioeconomic_levels=SOCIOECONOMIC_LEVELS,
                                     genders=GENDERS,
                                     models_loaded=models_loaded)
            else:
                flash('Error: Models not loaded. Please ensure model files are available.', 'error')
                
        except Exception as e:
            flash(f'Error making prediction: {str(e)}', 'error')
    
    log_user_activity('view_predict', 'predict')
    return render_template('predict.html', 
                         crime_types=CRIME_TYPES,
                         locations=LOCATIONS,
                         weather_conditions=WEATHER_CONDITIONS,
                         socioeconomic_levels=SOCIOECONOMIC_LEVELS,
                         genders=GENDERS,
                         models_loaded=models_loaded)

@app.route('/analytics')
def analytics():
    """Analytics dashboard"""
    log_user_activity('view_analytics', 'analytics')
    return render_template('analytics.html', models_loaded=models_loaded)


@app.route('/api/predict', methods=['POST'])
def api_predict():
    """API endpoint for predictions"""
    try:
        data = request.get_json()
        prediction = predict_crime_risk(data)
        
        if prediction:
            # Save prediction to database
            prediction_id = save_prediction_to_db(data, prediction)
            
            # Log API usage
            log_user_activity('api_prediction', 'api', {
                'prediction_id': prediction_id,
                'risk_level': prediction['risk_level']
            })
            
            return jsonify({
                'success': True,
                'prediction': prediction,
                'prediction_id': prediction_id
            })
        else:
            return jsonify({
                'success': False,
                'error': 'Models not loaded'
            }), 500
            
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 400

@app.route('/api/analytics/summary')
def api_analytics_summary():
    """API endpoint for analytics summary"""
    try:
        # Get basic statistics
        total_crimes = CrimeIncident.query.count()
        high_risk_crimes = CrimeIncident.query.filter_by(risk_level='High').count()
        critical_crimes = CrimeIncident.query.filter_by(risk_level='Critical').count()
        
        # Get recent metrics
        recent_metrics = SystemMetrics.query.order_by(SystemMetrics.recorded_at.desc()).limit(5).all()
        
        summary = {
            'total_crimes': total_crimes,
            'high_risk_crimes': high_risk_crimes,
            'critical_crimes': critical_crimes,
            'recent_metrics': [metric.to_dict() for metric in recent_metrics]
        }
        
        return jsonify({
            'success': True,
            'data': summary
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
