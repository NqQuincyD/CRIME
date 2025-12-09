from datetime import datetime
from sqlalchemy import Index
from flask_sqlalchemy import SQLAlchemy

# This will be initialized in app.py
db = SQLAlchemy()

class CrimeIncident(db.Model):
    """Model for storing crime incident data"""
    __tablename__ = 'crime_incidents'
    
    id = db.Column(db.Integer, primary_key=True)
    crime_id = db.Column(db.String(50), unique=True, nullable=False, index=True)
    incident_date = db.Column(db.Date, nullable=False, index=True)
    day_of_week = db.Column(db.String(20), nullable=False)
    time_of_day = db.Column(db.String(50), nullable=False)
    hour = db.Column(db.Integer, nullable=False)
    month = db.Column(db.Integer, nullable=False)
    season = db.Column(db.String(20), nullable=False)
    crime_type = db.Column(db.String(50), nullable=False, index=True)
    location = db.Column(db.String(50), nullable=False, index=True)
    latitude = db.Column(db.Float, nullable=False)
    longitude = db.Column(db.Float, nullable=False)
    criminal_age = db.Column(db.Integer, nullable=False)
    criminal_age_group = db.Column(db.String(20), nullable=False)
    criminal_gender = db.Column(db.String(10), nullable=False)
    victim_age = db.Column(db.Integer, nullable=False)
    victim_gender = db.Column(db.String(10), nullable=False)
    victim_relationship = db.Column(db.String(30), nullable=False)
    weather_condition = db.Column(db.String(20), nullable=False)
    temperature = db.Column(db.Float, nullable=False)
    area_socioeconomic_level = db.Column(db.String(20), nullable=False)
    population_density = db.Column(db.Integer, nullable=False)
    unemployment_rate = db.Column(db.Float, nullable=False)
    severity_score = db.Column(db.Integer, nullable=False)
    risk_level = db.Column(db.String(20), nullable=False, index=True)
    financial_loss = db.Column(db.Float, nullable=False)
    case_status = db.Column(db.String(30), nullable=False)
    resolution_time_days = db.Column(db.Float, nullable=True)
    is_holiday_period = db.Column(db.Boolean, default=False)
    response_time_minutes = db.Column(db.Integer, nullable=False)
    officers_involved = db.Column(db.Integer, nullable=False)
    evidence_quality = db.Column(db.String(20), nullable=False)
    is_weekend = db.Column(db.Boolean, default=False)
    is_night_crime = db.Column(db.Boolean, default=False)
    is_high_severity = db.Column(db.Boolean, default=False)
    is_high_risk_area = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Indexes for better query performance
    __table_args__ = (
        Index('idx_date_location', 'incident_date', 'location'),
        Index('idx_crime_type_date', 'crime_type', 'incident_date'),
        Index('idx_risk_severity', 'risk_level', 'severity_score'),
        Index('idx_location_risk', 'location', 'risk_level'),
    )
    
    def to_dict(self):
        """Convert model to dictionary"""
        return {
            'id': self.id,
            'crime_id': self.crime_id,
            'incident_date': self.incident_date.isoformat() if self.incident_date else None,
            'day_of_week': self.day_of_week,
            'time_of_day': self.time_of_day,
            'hour': self.hour,
            'month': self.month,
            'season': self.season,
            'crime_type': self.crime_type,
            'location': self.location,
            'latitude': self.latitude,
            'longitude': self.longitude,
            'criminal_age': self.criminal_age,
            'criminal_age_group': self.criminal_age_group,
            'criminal_gender': self.criminal_gender,
            'victim_age': self.victim_age,
            'victim_gender': self.victim_gender,
            'victim_relationship': self.victim_relationship,
            'weather_condition': self.weather_condition,
            'temperature': self.temperature,
            'area_socioeconomic_level': self.area_socioeconomic_level,
            'population_density': self.population_density,
            'unemployment_rate': self.unemployment_rate,
            'severity_score': self.severity_score,
            'risk_level': self.risk_level,
            'financial_loss': self.financial_loss,
            'case_status': self.case_status,
            'resolution_time_days': self.resolution_time_days,
            'is_holiday_period': self.is_holiday_period,
            'response_time_minutes': self.response_time_minutes,
            'officers_involved': self.officers_involved,
            'evidence_quality': self.evidence_quality,
            'is_weekend': self.is_weekend,
            'is_night_crime': self.is_night_crime,
            'is_high_severity': self.is_high_severity,
            'is_high_risk_area': self.is_high_risk_area,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }

class CrimePrediction(db.Model):
    """Model for storing crime predictions"""
    __tablename__ = 'crime_predictions'
    
    id = db.Column(db.Integer, primary_key=True)
    prediction_id = db.Column(db.String(50), unique=True, nullable=False, index=True)
    input_data = db.Column(db.JSON, nullable=False)  # Store the input parameters
    predicted_risk_level = db.Column(db.String(20), nullable=False)
    predicted_severity_score = db.Column(db.Float, nullable=False)
    predicted_financial_loss = db.Column(db.Float, nullable=False)
    confidence_score = db.Column(db.Float, nullable=True)
    model_version = db.Column(db.String(20), default='1.0')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        """Convert model to dictionary"""
        return {
            'id': self.id,
            'prediction_id': self.prediction_id,
            'input_data': self.input_data,
            'predicted_risk_level': self.predicted_risk_level,
            'predicted_severity_score': self.predicted_severity_score,
            'predicted_financial_loss': self.predicted_financial_loss,
            'confidence_score': self.confidence_score,
            'model_version': self.model_version,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

class SystemAlert(db.Model):
    """Model for storing system alerts"""
    __tablename__ = 'system_alerts'
    
    id = db.Column(db.Integer, primary_key=True)
    alert_id = db.Column(db.String(50), unique=True, nullable=False, index=True)
    alert_type = db.Column(db.String(50), nullable=False)  # 'high_risk', 'threshold_exceeded', etc.
    severity = db.Column(db.String(20), nullable=False)  # 'low', 'medium', 'high', 'critical'
    message = db.Column(db.Text, nullable=False)
    location = db.Column(db.String(50), nullable=True)
    crime_type = db.Column(db.String(50), nullable=True)
    threshold_value = db.Column(db.Float, nullable=True)
    current_value = db.Column(db.Float, nullable=True)
    is_active = db.Column(db.Boolean, default=True)
    is_acknowledged = db.Column(db.Boolean, default=False)
    acknowledged_by = db.Column(db.String(100), nullable=True)
    acknowledged_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        """Convert model to dictionary"""
        return {
            'id': self.id,
            'alert_id': self.alert_id,
            'alert_type': self.alert_type,
            'severity': self.severity,
            'message': self.message,
            'location': self.location,
            'crime_type': self.crime_type,
            'threshold_value': self.threshold_value,
            'current_value': self.current_value,
            'is_active': self.is_active,
            'is_acknowledged': self.is_acknowledged,
            'acknowledged_by': self.acknowledged_by,
            'acknowledged_at': self.acknowledged_at.isoformat() if self.acknowledged_at else None,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

class UserActivity(db.Model):
    """Model for storing user activity logs"""
    __tablename__ = 'user_activities'
    
    id = db.Column(db.Integer, primary_key=True)
    session_id = db.Column(db.String(100), nullable=False, index=True)
    user_ip = db.Column(db.String(45), nullable=False)
    user_agent = db.Column(db.Text, nullable=True)
    action = db.Column(db.String(100), nullable=False)  # 'prediction', 'view_analytics', etc.
    page = db.Column(db.String(100), nullable=False)
    details = db.Column(db.JSON, nullable=True)  # Additional action details
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        """Convert model to dictionary"""
        return {
            'id': self.id,
            'session_id': self.session_id,
            'user_ip': self.user_ip,
            'user_agent': self.user_agent,
            'action': self.action,
            'page': self.page,
            'details': self.details,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

class SystemMetrics(db.Model):
    """Model for storing system performance metrics"""
    __tablename__ = 'system_metrics'
    
    id = db.Column(db.Integer, primary_key=True)
    metric_name = db.Column(db.String(100), nullable=False, index=True)
    metric_value = db.Column(db.Float, nullable=False)
    metric_unit = db.Column(db.String(20), nullable=True)
    metric_category = db.Column(db.String(50), nullable=False)  # 'performance', 'accuracy', 'usage'
    recorded_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    
    def to_dict(self):
        """Convert model to dictionary"""
        return {
            'id': self.id,
            'metric_name': self.metric_name,
            'metric_value': self.metric_value,
            'metric_unit': self.metric_unit,
            'metric_category': self.metric_category,
            'recorded_at': self.recorded_at.isoformat() if self.recorded_at else None
        }
