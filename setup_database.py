#!/usr/bin/env python3
"""
Database setup script for Crime Rate Forecasting System
This script will create the MySQL database and import the CSV data
"""

import os
import sys
import subprocess

def install_requirements():
    """Install required packages"""
    print("Installing required packages...")
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
        print("[SUCCESS] Requirements installed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"[ERROR] Error installing requirements: {e}")
        return False

def setup_database():
    """Setup the database"""
    print("\nSetting up MySQL database...")
    try:
        # Run the database initialization script
        subprocess.check_call([sys.executable, "init_db.py"])
        print("[SUCCESS] Database setup completed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"[ERROR] Error setting up database: {e}")
        return False

def main():
    """Main setup function"""
    print("=" * 60)
    print("Crime Rate Forecasting System - Database Setup")
    print("=" * 60)
    
    # Check if MySQL is available
    print("Checking MySQL connection...")
    try:
        import pymysql
        print("[SUCCESS] PyMySQL is available")
    except ImportError:
        print("[ERROR] PyMySQL not found. Installing...")
        if not install_requirements():
            return False
    
    # Setup database
    if not setup_database():
        print("\nDatabase setup failed. Please check your MySQL configuration.")
        print("Make sure:")
        print("1. MySQL server is running")
        print("2. Database 'crime' exists or can be created")
        print("3. User has proper permissions")
        print("4. Password 'Nqopzen23#' is correct")
        return False
    
    print("\n" + "=" * 60)
    print("Database setup completed successfully!")
    print("You can now run the Flask application with: python run.py")
    print("=" * 60)
    
    return True

if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)
