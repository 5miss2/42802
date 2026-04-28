from app import create_app, db
from app.models import User, Department, Doctor, Patient, Schedule, Appointment, MedicalRecord, Prescription, Medication, Examination, Report, Payment, Hospitalization, Bed

app = create_app()

@app.shell_context_processor
def make_shell_context():
    return {
        'db': db,
        'User': User,
        'Department': Department,
        'Doctor': Doctor,
        'Patient': Patient,
        'Schedule': Schedule,
        'Appointment': Appointment,
        'MedicalRecord': MedicalRecord,
        'Prescription': Prescription,
        'Medication': Medication,
        'Examination': Examination,
        'Report': Report,
        'Payment': Payment,
        'Hospitalization': Hospitalization,
        'Bed': Bed
    }

@app.cli.command()
def initdb():
    """Initialize the database."""
    db.create_all()
    print('Database initialized!')

@app.cli.command()
def seeddb():
    """Seed the database with initial data."""
    from app.models import Department, User
    
    if not Department.query.first():
        departments = [
            Department(name='内科', description='内科学'),
            Department(name='外科', description='外科学'),
            Department(name='儿科', description='儿科学'),
            Department(name='妇产科', description='妇产科学'),
            Department(name='眼科', description='眼科学'),
            Department(name='耳鼻喉科', description='耳鼻咽喉科学'),
            Department(name='口腔科', description='口腔医学'),
            Department(name='皮肤科', description='皮肤病与性病学'),
            Department(name='精神科', description='精神病学'),
            Department(name='急诊科', description='急诊医学'),
            Department(name='中医科', description='中医学'),
            Department(name='康复科', description='康复医学'),
        ]
        db.session.add_all(departments)
        db.session.commit()
        print('Departments seeded!')
    
    if not User.query.filter_by(username='admin').first():
        from werkzeug.security import generate_password_hash
        admin = User(
            username='admin',
            email='admin@hospital.com',
            password_hash=generate_password_hash('admin123'),
            role='admin',
            is_active=True
        )
        db.session.add(admin)
        db.session.commit()
        print('Admin user created!')
    print('Database seeded!')

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
