from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_bcrypt import Bcrypt
from flask_migrate import Migrate
from config import config

db = SQLAlchemy()
bcrypt = Bcrypt()
migrate = Migrate()
login_manager = LoginManager()
login_manager.login_view = 'auth.login'
login_manager.login_message = '请先登录以访问此页面。'

def create_app(config_name='default'):
    app = Flask(__name__)
    app.config.from_object(config[config_name])
    
    db.init_app(app)
    bcrypt.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    
    from app.routes.main import main as main_blueprint
    app.register_blueprint(main_blueprint)
    
    from app.routes.auth import auth as auth_blueprint
    app.register_blueprint(auth_blueprint, url_prefix='/auth')
    
    from app.routes.patient import patient as patient_blueprint
    app.register_blueprint(patient_blueprint, url_prefix='/patient')
    
    from app.routes.doctor import doctor as doctor_blueprint
    app.register_blueprint(doctor_blueprint, url_prefix='/doctor')
    
    from app.routes.appointment import appointment as appointment_blueprint
    app.register_blueprint(appointment_blueprint, url_prefix='/appointment')
    
    from app.routes.medical import medical as medical_blueprint
    app.register_blueprint(medical_blueprint, url_prefix='/medical')
    
    from app.routes.pharmacy import pharmacy as pharmacy_blueprint
    app.register_blueprint(pharmacy_blueprint, url_prefix='/pharmacy')
    
    from app.routes.billing import billing as billing_blueprint
    app.register_blueprint(billing_blueprint, url_prefix='/billing')
    
    from app.routes.hospitalization import hospitalization as hospitalization_blueprint
    app.register_blueprint(hospitalization_blueprint, url_prefix='/hospitalization')
    
    from app.routes.admin import admin as admin_blueprint
    app.register_blueprint(admin_blueprint, url_prefix='/admin')
    
    return app

from app.models import User

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))
