# run_backend.py
import os
from budget_tracker.backend import app, create_tables

if __name__ == '__main__':
    # Ensure the instance folder exists where the DB will be created
    # This path is relative to the backend package, so we go up two levels for project root
    project_root = os.path.abspath(os.path.join(os.path.dirname(__file__))) # This should be project root
    instance_path = os.path.join(project_root, 'instance')
    if not os.path.exists(instance_path):
        try:
            os.makedirs(instance_path)
            print(f"Created instance folder at {instance_path}")
        except OSError as e:
            print(f"Error creating instance folder: {e}")
            # Decide if you want to exit or let Flask try to handle it

    # Check if the database file exists, and if not, create tables.
    # This is a simple way to ensure tables are there for development.
    # For production, migrations (e.g. Flask-Migrate) are better.
    db_path = os.path.join(instance_path, 'budget.db')
    if not os.path.exists(db_path):
        print(f"Database not found at {db_path}. Initializing...")
        try:
            with app.app_context(): # Operations that need app context
                create_tables() # This function is in backend/__init__.py
            print("Database tables created successfully.")
        except Exception as e:
            print(f"Error creating database tables: {e}")
            print("Please ensure your database URI is correct and the instance folder is writable.")
            print(f"Attempted DB URI: {app.config.get('SQLALCHEMY_DATABASE_URI')}")
    else:
        print(f"Using existing database at {db_path}")

    # Load environment variables for Flask if you use a .flaskenv or .env file
    # from dotenv import load_dotenv
    # load_dotenv() # Searches for .env file and loads it

    # Set FLASK_APP and FLASK_ENV if not set via .flaskenv or shell
    # os.environ['FLASK_APP'] = 'budget_tracker.backend'
    # os.environ['FLASK_ENV'] = 'development' # or 'production'

    print("Starting Flask backend server...")
    app.run(debug=True) # debug=True is convenient for development
                        # For production, use a proper WSGI server like Gunicorn or Waitress.
