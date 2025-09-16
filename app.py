from flask import Flask
from flask_login import LoginManager
from flask_migrate import Migrate
from models import db, User
from sqlalchemy import event, text, Engine
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

app = Flask(__name__)

# Configuration from environment variables
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'your-secret-key-change-in-production')
app.config['FLASK_ENV'] = os.getenv('FLASK_ENV', 'development')
app.config['FLASK_DEBUG'] = os.getenv('FLASK_DEBUG', 'True').lower() == 'true'

# Database configuration
database_url = os.getenv('DATABASE_URL')
if database_url:
    app.config['SQLALCHEMY_DATABASE_URI'] = database_url
    print(f"Using database from environment: {database_url.split('://')[0]}")
else:
    # Try MySQL first, fallback to SQLite
    try:
        # Test MySQL connection
        from sqlalchemy import create_engine
        test_engine = create_engine('mysql://root:@localhost/customer_feedbacks')
        test_engine.connect()
        test_engine.dispose()
        app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql://root:@localhost/customer_feedbacks'
        print("Using MySQL database")
    except:
        app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///customer_feedbacks.db'
        print("Using SQLite database")

app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SQLALCHEMY_ENGINE_OPTIONS'] = {
    'pool_size': 10,
    'pool_recycle': 3600,
    'pool_pre_ping': True,
    'pool_timeout': 30
}

# Initialize extensions
db.init_app(app)
migrate = Migrate(app, db)

# Initialize login manager
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'faculty_login'

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

def init_db():
    try:
        # Create database if it doesn't exist (for MySQL)
        if 'mysql' in app.config['SQLALCHEMY_DATABASE_URI']:
            with db.engine.connect() as conn:
                conn.execute(text("CREATE DATABASE IF NOT EXISTS customerfeedbacks"))
                print("Database 'customerfeedbacks' is ready")
        
        # Create all tables
        db.create_all()
        
        # Initialize categories if they don't exist
        from routes import init_categories
        init_categories()
        
        print("Database initialized successfully")
        
    except Exception as e:
        print(f"Error initializing database: {str(e)}")
        db.session.rollback()
        raise

@event.listens_for(Engine, "connect")
def ping_connection(connection, branch):
    if branch:
        return
    try:
        connection.execute(text("SELECT 1"))
    except Exception as e:
        print(f"Database connection error: {str(e)}")
        raise Exception("Database connection failed")

# Import and register routes
from routes import init_app as init_routes
init_routes(app)

if __name__ == '__main__':
    with app.app_context():
        init_db()
    
    # Get port from environment or use default
    port = int(os.getenv('PORT', 8080))
    debug = app.config['FLASK_DEBUG']
    
    app.run(host='0.0.0.0', port=port, debug=debug)