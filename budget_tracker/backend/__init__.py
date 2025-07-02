# budget_tracker/backend/__init__.py

# This file signifies that 'backend' is a Python package.
# We will initialize the Flask app and database here.
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
import os

# Initialize Flask app
app = Flask(__name__)

# Configure SQLite database
# The database file will be created in the 'instance' folder at the root of the project.
# Make sure the 'instance' folder exists or Flask will create it.
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
instance_path = os.path.join(project_root, 'instance')
if not os.path.exists(instance_path):
    os.makedirs(instance_path)

app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{os.path.join(instance_path, "budget.db")}'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Initialize SQLAlchemy
db = SQLAlchemy(app)

# Import models and routes after app and db are initialized to avoid circular imports
from budget_tracker.backend import routes, models

# Optional: Create database tables if they don't exist
# This is often handled by migration tools in larger applications (e.g., Flask-Migrate)
# For simplicity, we can create them here if running this directly or on first import.
def create_tables():
    with app.app_context():
        db.create_all()

# create_tables() # Call this if you want tables to be created automatically on app start.
                  # It's better to have a separate script or command for this in production.

print(f"Database will be created at: {app.config['SQLALCHEMY_DATABASE_URI']}")
