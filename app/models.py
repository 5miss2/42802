from datetime import datetime, date
from app import db, bcrypt
from flask_login import UserMixin

class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(20), nullable=False, default='patient')
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    patient = db.relationship('Patient', backref='user', uselist=False)
    doctor = db.relationship('Doctor', backref='user', uselist=False)
    
    def set_password(self, password):
        self.password_hash = bcrypt.generate_password_hash(password).decode('utf-8')
    
    def check_password(self, password):
        return bcrypt.check_password_hash(self.password_hash, password)
    
    def __repr__(self):
        return f'<User {self.username}>'

class Department(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), unique=True, nullable=False)
    description = db.Column(db.Text)
    floor = db.Column(db.Integer)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    doctors = db.relationship('Doctor', backref='department', lazy='dynamic')
    
    def __repr__(self):
        return f'<Department {self.name}>'

class Doctor(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), unique=True)
    department_id = db.Column(db.Integer, db.ForeignKey('department.id'), nullable=False)
    name = db.Column(db.String(50), nullable=False)
    gender = db.Column(db.String(10))
    birthday = db.Column(db.Date)
    phone = db.Column(db.String(20))
    title = db.Column(db.String(50))
    specialty = db.Column(db.String(200))
    introduction = db.Column(db.Text)
    consultation_fee = db.Column(db.Float, default=0.0)
    is_available = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    schedules = db.relationship('Schedule', backref='doctor', lazy='dynamic')
    appointments = db.relationship('Appointment', backref='doctor', lazy='dynamic')
    medical_records = db.relationship('MedicalRecord', backref='doctor', lazy='dynamic')
    
    def __repr__(self):
        return f'<Doctor {self.name}>'

class Patient(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), unique=True)
    patient_number = db.Column(db.String(20), unique=True, nullable=False, index=True)
    name = db.Column(db.String(50), nullable=False)
    gender = db.Column(db.String(10))
    birthday = db.Column(db.Date)
    id_card = db.Column(db.String(18), unique=True)
    phone = db.Column(db.String(20))
    address = db.Column(db.String(200))
    emergency_contact = db.Column(db.String(50))
    emergency_phone = db.Column(db.String(20))
    blood_type = db.Column(db.String(10))
    allergy_history = db.Column(db.Text)
    past_history = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    appointments = db.relationship('Appointment', backref='patient', lazy='dynamic')
    medical_records = db.relationship('MedicalRecord', backref='patient', lazy='dynamic')
    payments = db.relationship('Payment', backref='patient', lazy='dynamic')
    hospitalizations = db.relationship('Hospitalization', backref='patient', lazy='dynamic')
    
    def generate_patient_number(self):
        today = date.today()
        count = Patient.query.filter(
            db.func.date(Patient.created_at) == today
        ).count() + 1
        return f"P{today.strftime('%Y%m%d')}{count:04d}"
    
    def __repr__(self):
        return f'<Patient {self.name}>'

class Schedule(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    doctor_id = db.Column(db.Integer, db.ForeignKey('doctor.id'), nullable=False)
    schedule_date = db.Column(db.Date, nullable=False)
    time_slot = db.Column(db.String(20), nullable=False)
    max_patients = db.Column(db.Integer, default=20)
    booked_patients = db.Column(db.Integer, default=0)
    status = db.Column(db.String(20), default='available')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    appointments = db.relationship('Appointment', backref='schedule', lazy='dynamic')
    
    __table_args__ = (db.UniqueConstraint('doctor_id', 'schedule_date', 'time_slot'),)
    
    def __repr__(self):
        return f'<Schedule {self.schedule_date} {self.time_slot}>'

class Appointment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    appointment_number = db.Column(db.String(20), unique=True, nullable=False, index=True)
    patient_id = db.Column(db.Integer, db.ForeignKey('patient.id'), nullable=False)
    doctor_id = db.Column(db.Integer, db.ForeignKey('doctor.id'), nullable=False)
    schedule_id = db.Column(db.Integer, db.ForeignKey('schedule.id'))
    appointment_date = db.Column(db.Date, nullable=False)
    time_slot = db.Column(db.String(20), nullable=False)
    status = db.Column(db.String(20), default='pending')
    queue_number = db.Column(db.Integer)
    is_urgent = db.Column(db.Boolean, default=False)
    symptoms = db.Column(db.Text)
    cancellation_reason = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    medical_record = db.relationship('MedicalRecord', backref='appointment', uselist=False)
    
    def generate_appointment_number(self):
        today = date.today()
        count = Appointment.query.filter(
            db.func.date(Appointment.created_at) == today
        ).count() + 1
        return f"A{today.strftime('%Y%m%d')}{count:06d}"
    
    def __repr__(self):
        return f'<Appointment {self.appointment_number}>'

class MedicalRecord(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    record_number = db.Column(db.String(20), unique=True, nullable=False, index=True)
    patient_id = db.Column(db.Integer, db.ForeignKey('patient.id'), nullable=False)
    doctor_id = db.Column(db.Integer, db.ForeignKey('doctor.id'), nullable=False)
    appointment_id = db.Column(db.Integer, db.ForeignKey('appointment.id'))
    visit_date = db.Column(db.Date, nullable=False)
    chief_complaint = db.Column(db.Text)
    present_illness = db.Column(db.Text)
    past_history = db.Column(db.Text)
    physical_examination = db.Column(db.Text)
    diagnosis = db.Column(db.Text)
    treatment_plan = db.Column(db.Text)
    notes = db.Column(db.Text)
    status = db.Column(db.String(20), default='draft')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    prescriptions = db.relationship('Prescription', backref='medical_record', lazy='dynamic')
    examinations = db.relationship('Examination', backref='medical_record', lazy='dynamic')
    
    def generate_record_number(self):
        today = date.today()
        count = MedicalRecord.query.filter(
            db.func.date(MedicalRecord.created_at) == today
        ).count() + 1
        return f"MR{today.strftime('%Y%m%d')}{count:06d}"
    
    def __repr__(self):
        return f'<MedicalRecord {self.record_number}>'

class Medication(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(20), unique=True, nullable=False, index=True)
    name = db.Column(db.String(100), nullable=False)
    generic_name = db.Column(db.String(100))
    category = db.Column(db.String(50))
    manufacturer = db.Column(db.String(100))
    unit = db.Column(db.String(20))
    price = db.Column(db.Float, nullable=False, default=0.0)
    stock_quantity = db.Column(db.Integer, default=0)
    minimum_stock = db.Column(db.Integer, default=10)
    usage_instructions = db.Column(db.Text)
    side_effects = db.Column(db.Text)
    contraindications = db.Column(db.Text)
    is_prescription = db.Column(db.Boolean, default=True)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    prescription_items = db.relationship('PrescriptionItem', backref='medication', lazy='dynamic')
    
    def __repr__(self):
        return f'<Medication {self.name}>'

class Prescription(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    prescription_number = db.Column(db.String(20), unique=True, nullable=False, index=True)
    medical_record_id = db.Column(db.Integer, db.ForeignKey('medical_record.id'), nullable=False)
    patient_id = db.Column(db.Integer, db.ForeignKey('patient.id'), nullable=False)
    doctor_id = db.Column(db.Integer, db.ForeignKey('doctor.id'), nullable=False)
    prescription_date = db.Column(db.Date, nullable=False)
    status = db.Column(db.String(20), default='pending')
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    items = db.relationship('PrescriptionItem', backref='prescription', lazy='dynamic', cascade='all, delete-orphan')
    
    def generate_prescription_number(self):
        today = date.today()
        count = Prescription.query.filter(
            db.func.date(Prescription.created_at) == today
        ).count() + 1
        return f"PR{today.strftime('%Y%m%d')}{count:06d}"
    
    def get_total_amount(self):
        return sum(item.quantity * item.unit_price for item in self.items)
    
    def __repr__(self):
        return f'<Prescription {self.prescription_number}>'

class PrescriptionItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    prescription_id = db.Column(db.Integer, db.ForeignKey('prescription.id'), nullable=False)
    medication_id = db.Column(db.Integer, db.ForeignKey('medication.id'), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    unit_price = db.Column(db.Float, nullable=False)
    dosage = db.Column(db.String(100))
    frequency = db.Column(db.String(50))
    duration = db.Column(db.String(50))
    instructions = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f'<PrescriptionItem {self.id}>'

class Examination(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    exam_number = db.Column(db.String(20), unique=True, nullable=False, index=True)
    medical_record_id = db.Column(db.Integer, db.ForeignKey('medical_record.id'))
    patient_id = db.Column(db.Integer, db.ForeignKey('patient.id'), nullable=False)
    doctor_id = db.Column(db.Integer, db.ForeignKey('doctor.id'), nullable=False)
    exam_type = db.Column(db.String(50), nullable=False)
    exam_name = db.Column(db.String(100), nullable=False)
    exam_date = db.Column(db.Date, nullable=False)
    exam_time = db.Column(db.Time)
    department = db.Column(db.String(50))
    status = db.Column(db.String(20), default='pending')
    fee = db.Column(db.Float, default=0.0)
    clinical_info = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    report = db.relationship('Report', backref='examination', uselist=False)
    
    def generate_exam_number(self):
        today = date.today()
        count = Examination.query.filter(
            db.func.date(Examination.created_at) == today
        ).count() + 1
        return f"EX{today.strftime('%Y%m%d')}{count:06d}"
    
    def __repr__(self):
        return f'<Examination {self.exam_number}>'

class Report(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    report_number = db.Column(db.String(20), unique=True, nullable=False, index=True)
    examination_id = db.Column(db.Integer, db.ForeignKey('examination.id'), nullable=False)
    patient_id = db.Column(db.Integer, db.ForeignKey('patient.id'), nullable=False)
    report_date = db.Column(db.Date, nullable=False)
    report_time = db.Column(db.Time)
    technician = db.Column(db.String(50))
    reviewer = db.Column(db.String(50))
    findings = db.Column(db.Text)
    impression = db.Column(db.Text)
    recommendations = db.Column(db.Text)
    status = db.Column(db.String(20), default='draft')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def generate_report_number(self):
        today = date.today()
        count = Report.query.filter(
            db.func.date(Report.created_at) == today
        ).count() + 1
        return f"RP{today.strftime('%Y%m%d')}{count:06d}"
    
    def __repr__(self):
        return f'<Report {self.report_number}>'

class Payment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    payment_number = db.Column(db.String(20), unique=True, nullable=False, index=True)
    patient_id = db.Column(db.Integer, db.ForeignKey('patient.id'), nullable=False)
    appointment_id = db.Column(db.Integer, db.ForeignKey('appointment.id'))
    prescription_id = db.Column(db.Integer, db.ForeignKey('prescription.id'))
    examination_id = db.Column(db.Integer, db.ForeignKey('examination.id'))
    hospitalization_id = db.Column(db.Integer, db.ForeignKey('hospitalization.id'))
    payment_type = db.Column(db.String(50), nullable=False)
    amount = db.Column(db.Float, nullable=False, default=0.0)
    payment_method = db.Column(db.String(50))
    status = db.Column(db.String(20), default='pending')
    transaction_id = db.Column(db.String(100))
    notes = db.Column(db.Text)
    paid_at = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def generate_payment_number(self):
        today = date.today()
        count = Payment.query.filter(
            db.func.date(Payment.created_at) == today
        ).count() + 1
        return f"PY{today.strftime('%Y%m%d')}{count:06d}"
    
    def __repr__(self):
        return f'<Payment {self.payment_number}>'

class Bed(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    bed_number = db.Column(db.String(20), unique=True, nullable=False, index=True)
    department = db.Column(db.String(50), nullable=False)
    ward = db.Column(db.String(20))
    room_number = db.Column(db.String(20))
    bed_type = db.Column(db.String(50))
    daily_rate = db.Column(db.Float, default=0.0)
    status = db.Column(db.String(20), default='available')
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    hospitalizations = db.relationship('Hospitalization', backref='bed', lazy='dynamic')
    
    def __repr__(self):
        return f'<Bed {self.bed_number}>'

class Hospitalization(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    admission_number = db.Column(db.String(20), unique=True, nullable=False, index=True)
    patient_id = db.Column(db.Integer, db.ForeignKey('patient.id'), nullable=False)
    bed_id = db.Column(db.Integer, db.ForeignKey('bed.id'))
    doctor_id = db.Column(db.Integer, db.ForeignKey('doctor.id'), nullable=False)
    department = db.Column(db.String(50), nullable=False)
    admission_date = db.Column(db.Date, nullable=False)
    admission_time = db.Column(db.Time)
    admission_diagnosis = db.Column(db.Text)
    admission_type = db.Column(db.String(50))
    discharge_date = db.Column(db.Date)
    discharge_time = db.Column(db.Time)
    discharge_diagnosis = db.Column(db.Text)
    discharge_summary = db.Column(db.Text)
    status = db.Column(db.String(20), default='admitted')
    total_amount = db.Column(db.Float, default=0.0)
    paid_amount = db.Column(db.Float, default=0.0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def generate_admission_number(self):
        today = date.today()
        count = Hospitalization.query.filter(
            db.func.date(Hospitalization.created_at) == today
        ).count() + 1
        return f"AD{today.strftime('%Y%m%d')}{count:06d}"
    
    def __repr__(self):
        return f'<Hospitalization {self.admission_number}>'
