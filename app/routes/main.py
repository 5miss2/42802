from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from app.models import Department, Doctor, Patient, Appointment, Schedule
from datetime import date, datetime

main = Blueprint('main', __name__)

@main.route('/')
@main.route('/index')
def index():
    if current_user.is_authenticated:
        return redirect(url_for('main.dashboard'))
    return render_template('index.html')

@main.route('/dashboard')
@login_required
def dashboard():
    if current_user.role == 'admin':
        return render_template('admin/dashboard.html')
    elif current_user.role == 'doctor':
        today = date.today()
        doctor = Doctor.query.filter_by(user_id=current_user.id).first()
        appointments_today = Appointment.query.filter(
            Appointment.doctor_id == doctor.id,
            Appointment.appointment_date == today,
            Appointment.status.in_(['pending', 'confirmed', 'in_progress'])
        ).count()
        schedules = Schedule.query.filter_by(
            doctor_id=doctor.id,
            schedule_date=today
        ).all()
        return render_template('doctor/dashboard.html', 
                              appointments_today=appointments_today,
                              schedules=schedules)
    elif current_user.role == 'patient':
        patient = Patient.query.filter_by(user_id=current_user.id).first()
        upcoming_appointments = Appointment.query.filter(
            Appointment.patient_id == patient.id,
            Appointment.appointment_date >= date.today(),
            Appointment.status.in_(['pending', 'confirmed'])
        ).order_by(Appointment.appointment_date).limit(5).all()
        return render_template('patient/dashboard.html',
                              upcoming_appointments=upcoming_appointments)
    return render_template('dashboard.html')

@main.route('/departments')
def departments():
    departments = Department.query.all()
    return render_template('departments.html', departments=departments)

@main.route('/departments/<int:department_id>')
def department_detail(department_id):
    department = Department.query.get_or_404(department_id)
    doctors = Doctor.query.filter_by(
        department_id=department_id, 
        is_available=True
    ).all()
    return render_template('department_detail.html', 
                          department=department, 
                          doctors=doctors)

@main.route('/doctors')
def doctors():
    page = request.args.get('page', 1, type=int)
    department_id = request.args.get('department', type=int)
    
    query = Doctor.query.filter_by(is_available=True)
    if department_id:
        query = query.filter_by(department_id=department_id)
    
    doctors_pagination = query.order_by(Doctor.name).paginate(
        page=page, per_page=12, error_out=False
    )
    departments = Department.query.all()
    
    return render_template('doctors.html',
                          doctors=doctors_pagination.items,
                          pagination=doctors_pagination,
                          departments=departments,
                          selected_department=department_id)

@main.route('/doctors/<int:doctor_id>')
def doctor_profile(doctor_id):
    doctor = Doctor.query.get_or_404(doctor_id)
    department = Department.query.get(doctor.department_id)
    return render_template('doctor_profile.html', 
                          doctor=doctor, 
                          department=department)
