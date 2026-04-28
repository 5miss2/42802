from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_required, current_user
from app import db
from app.models import Patient, Doctor, Department, Schedule, Appointment
from datetime import datetime, date, timedelta

appointment = Blueprint('appointment', __name__)

@appointment.route('/')
@login_required
def index():
    if current_user.role != 'patient':
        flash('只有患者可以预约挂号', 'warning')
        return redirect(url_for('main.doctors'))
    
    patient = Patient.query.filter_by(user_id=current_user.id).first()
    if not patient:
        flash('请先完善患者信息', 'warning')
        return redirect(url_for('patient.edit_profile'))
    
    departments = Department.query.all()
    return render_template('appointment/index.html', departments=departments)

@appointment.route('/create', methods=['GET', 'POST'])
@login_required
def create():
    if current_user.role != 'patient':
        flash('只有患者可以预约挂号', 'warning')
        return redirect(url_for('main.index'))
    
    patient = Patient.query.filter_by(user_id=current_user.id).first()
    if not patient:
        flash('请先完善患者信息', 'warning')
        return redirect(url_for('patient.edit_profile'))
    
    if request.method == 'POST':
        doctor_id = request.form.get('doctor_id', type=int)
        schedule_id = request.form.get('schedule_id', type=int)
        appointment_date_str = request.form.get('appointment_date')
        time_slot = request.form.get('time_slot')
        symptoms = request.form.get('symptoms')
        is_urgent = request.form.get('is_urgent') == 'on'
        
        if not doctor_id or not appointment_date_str or not time_slot:
            flash('请选择医生和预约时间', 'danger')
            return redirect(url_for('appointment.create'))
        
        doctor = Doctor.query.get(doctor_id)
        if not doctor or not doctor.is_available:
            flash('医生不存在或已停诊', 'danger')
            return redirect(url_for('appointment.create'))
        
        try:
            appointment_date = datetime.strptime(appointment_date_str, '%Y-%m-%d').date()
        except:
            flash('日期格式不正确', 'danger')
            return redirect(url_for('appointment.create'))
        
        if appointment_date < date.today():
            flash('预约日期不能早于今天', 'danger')
            return redirect(url_for('appointment.create'))
        
        if schedule_id:
            schedule = Schedule.query.get(schedule_id)
            if schedule:
                if schedule.booked_patients >= schedule.max_patients:
                    flash('该排班已满', 'danger')
                    return redirect(url_for('appointment.create'))
                schedule.booked_patients += 1
        else:
            schedule = None
        
        existing_appointment = Appointment.query.filter_by(
            patient_id=patient.id,
            doctor_id=doctor_id,
            appointment_date=appointment_date,
            time_slot=time_slot
        ).filter(Appointment.status.in_(['pending', 'confirmed'])).first()
        
        if existing_appointment:
            flash('您已在该时段预约过该医生', 'warning')
            return redirect(url_for('patient.appointments'))
        
        appointments_count = Appointment.query.filter_by(
            doctor_id=doctor_id,
            appointment_date=appointment_date,
            time_slot=time_slot
        ).filter(Appointment.status.in_(['pending', 'confirmed'])).count()
        
        queue_number = appointments_count + 1
        
        new_appointment = Appointment(
            patient_id=patient.id,
            doctor_id=doctor_id,
            schedule_id=schedule_id,
            appointment_date=appointment_date,
            time_slot=time_slot,
            status='pending',
            queue_number=queue_number,
            is_urgent=is_urgent,
            symptoms=symptoms
        )
        new_appointment.appointment_number = new_appointment.generate_appointment_number()
        
        db.session.add(new_appointment)
        db.session.commit()
        
        flash(f'预约成功！预约号：{new_appointment.appointment_number}', 'success')
        return redirect(url_for('patient.appointment_detail', appointment_id=new_appointment.id))
    
    departments = Department.query.all()
    selected_department = request.args.get('department_id', type=int)
    selected_doctor = request.args.get('doctor_id', type=int)
    
    doctors = []
    schedules = []
    
    if selected_department:
        doctors = Doctor.query.filter_by(
            department_id=selected_department, 
            is_available=True
        ).all()
    
    if selected_doctor:
        today = date.today()
        two_weeks_later = today + timedelta(weeks=2)
        schedules = Schedule.query.filter(
            Schedule.doctor_id == selected_doctor,
            Schedule.schedule_date >= today,
            Schedule.schedule_date <= two_weeks_later,
            Schedule.status == 'available',
            Schedule.booked_patients < Schedule.max_patients
        ).order_by(Schedule.schedule_date, Schedule.time_slot).all()
    
    time_slots = [
        '上午 08:00-12:00',
        '下午 14:00-17:30',
        '晚上 18:00-21:00'
    ]
    
    return render_template('appointment/create.html',
                          departments=departments,
                          doctors=doctors,
                          schedules=schedules,
                          time_slots=time_slots,
                          selected_department=selected_department,
                          selected_doctor=selected_doctor)

@appointment.route('/cancel/<int:appointment_id>', methods=['POST'])
@login_required
def cancel(appointment_id):
    appointment_obj = Appointment.query.get_or_404(appointment_id)
    
    if current_user.role == 'patient':
        patient = Patient.query.filter_by(user_id=current_user.id).first()
        if appointment_obj.patient_id != patient.id:
            flash('您没有权限取消此预约', 'danger')
            return redirect(url_for('patient.appointments'))
    elif current_user.role == 'doctor':
        doctor = Doctor.query.filter_by(user_id=current_user.id).first()
        if appointment_obj.doctor_id != doctor.id:
            flash('您没有权限取消此预约', 'danger')
            return redirect(url_for('doctor.appointments'))
    elif current_user.role != 'admin':
        flash('您没有权限执行此操作', 'danger')
        return redirect(url_for('main.index'))
    
    if appointment_obj.status not in ['pending', 'confirmed']:
        flash('此预约状态不允许取消', 'warning')
        return redirect(url_for('patient.appointments'))
    
    if appointment_obj.schedule_id:
        schedule = Schedule.query.get(appointment_obj.schedule_id)
        if schedule and schedule.booked_patients > 0:
            schedule.booked_patients -= 1
    
    appointment_obj.status = 'cancelled'
    appointment_obj.cancellation_reason = request.form.get('reason', '用户取消')
    db.session.commit()
    
    flash('预约已取消', 'success')
    
    if current_user.role == 'patient':
        return redirect(url_for('patient.appointments'))
    elif current_user.role == 'doctor':
        return redirect(url_for('doctor.appointments'))
    else:
        return redirect(url_for('admin.appointments'))

@appointment.route('/confirm/<int:appointment_id>', methods=['POST'])
@login_required
def confirm(appointment_id):
    if current_user.role not in ['doctor', 'admin']:
        flash('您没有权限执行此操作', 'danger')
        return redirect(url_for('main.index'))
    
    appointment_obj = Appointment.query.get_or_404(appointment_id)
    
    if appointment_obj.status != 'pending':
        flash('此预约状态不允许确认', 'warning')
        return redirect(url_for('doctor.appointment_detail', appointment_id=appointment_id))
    
    appointment_obj.status = 'confirmed'
    db.session.commit()
    
    flash('预约已确认', 'success')
    return redirect(url_for('doctor.appointment_detail', appointment_id=appointment_id))

@appointment.route('/api/doctors/<int:department_id>')
@login_required
def get_doctors(department_id):
    doctors = Doctor.query.filter_by(
        department_id=department_id,
        is_available=True
    ).all()
    
    return jsonify([
        {
            'id': d.id,
            'name': d.name,
            'title': d.title,
            'specialty': d.specialty,
            'consultation_fee': d.consultation_fee
        } for d in doctors
    ])

@appointment.route('/api/schedules/<int:doctor_id>')
@login_required
def get_schedules(doctor_id):
    today = date.today()
    two_weeks_later = today + timedelta(weeks=2)
    
    schedules = Schedule.query.filter(
        Schedule.doctor_id == doctor_id,
        Schedule.schedule_date >= today,
        Schedule.schedule_date <= two_weeks_later,
        Schedule.status == 'available',
        Schedule.booked_patients < Schedule.max_patients
    ).order_by(Schedule.schedule_date, Schedule.time_slot).all()
    
    grouped_schedules = {}
    for s in schedules:
        date_str = s.schedule_date.strftime('%Y-%m-%d')
        if date_str not in grouped_schedules:
            grouped_schedules[date_str] = []
        grouped_schedules[date_str].append({
            'id': s.id,
            'time_slot': s.time_slot,
            'max_patients': s.max_patients,
            'booked_patients': s.booked_patients,
            'available': s.max_patients - s.booked_patients
        })
    
    return jsonify(grouped_schedules)
