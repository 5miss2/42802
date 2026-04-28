from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from app import db
from app.models import Patient, User, Appointment, MedicalRecord, Payment, Examination, Report
from datetime import datetime, date

patient = Blueprint('patient', __name__)

@patient.route('/profile')
@login_required
def profile():
    if current_user.role != 'patient':
        flash('您没有权限访问此页面', 'danger')
        return redirect(url_for('main.index'))
    
    patient = Patient.query.filter_by(user_id=current_user.id).first()
    if not patient:
        flash('患者信息不存在', 'danger')
        return redirect(url_for('main.index'))
    
    return render_template('patient/profile.html', patient=patient)

@patient.route('/profile/edit', methods=['GET', 'POST'])
@login_required
def edit_profile():
    if current_user.role != 'patient':
        flash('您没有权限访问此页面', 'danger')
        return redirect(url_for('main.index'))
    
    patient = Patient.query.filter_by(user_id=current_user.id).first()
    if not patient:
        flash('患者信息不存在', 'danger')
        return redirect(url_for('main.index'))
    
    if request.method == 'POST':
        patient.name = request.form.get('name', patient.name)
        patient.gender = request.form.get('gender', patient.gender)
        patient.phone = request.form.get('phone', patient.phone)
        patient.id_card = request.form.get('id_card', patient.id_card)
        patient.address = request.form.get('address', patient.address)
        patient.emergency_contact = request.form.get('emergency_contact', patient.emergency_contact)
        patient.emergency_phone = request.form.get('emergency_phone', patient.emergency_phone)
        patient.blood_type = request.form.get('blood_type', patient.blood_type)
        patient.allergy_history = request.form.get('allergy_history', patient.allergy_history)
        patient.past_history = request.form.get('past_history', patient.past_history)
        
        birthday_str = request.form.get('birthday')
        if birthday_str:
            try:
                patient.birthday = datetime.strptime(birthday_str, '%Y-%m-%d').date()
            except:
                pass
        
        db.session.commit()
        flash('个人信息已更新', 'success')
        return redirect(url_for('patient.profile'))
    
    return render_template('patient/edit_profile.html', patient=patient)

@patient.route('/appointments')
@login_required
def appointments():
    if current_user.role != 'patient':
        flash('您没有权限访问此页面', 'danger')
        return redirect(url_for('main.index'))
    
    patient = Patient.query.filter_by(user_id=current_user.id).first()
    if not patient:
        flash('患者信息不存在', 'danger')
        return redirect(url_for('main.index'))
    
    page = request.args.get('page', 1, type=int)
    status = request.args.get('status', 'all')
    
    query = Appointment.query.filter_by(patient_id=patient.id)
    
    if status != 'all':
        query = query.filter_by(status=status)
    
    appointments_pagination = query.order_by(
        Appointment.appointment_date.desc(),
        Appointment.time_slot.desc()
    ).paginate(page=page, per_page=10, error_out=False)
    
    return render_template('patient/appointments.html',
                          appointments=appointments_pagination.items,
                          pagination=appointments_pagination,
                          current_status=status)

@patient.route('/appointments/<int:appointment_id>')
@login_required
def appointment_detail(appointment_id):
    if current_user.role != 'patient':
        flash('您没有权限访问此页面', 'danger')
        return redirect(url_for('main.index'))
    
    patient = Patient.query.filter_by(user_id=current_user.id).first()
    appointment = Appointment.query.get_or_404(appointment_id)
    
    if appointment.patient_id != patient.id:
        flash('您没有权限查看此预约', 'danger')
        return redirect(url_for('patient.appointments'))
    
    return render_template('patient/appointment_detail.html', appointment=appointment)

@patient.route('/medical_records')
@login_required
def medical_records():
    if current_user.role != 'patient':
        flash('您没有权限访问此页面', 'danger')
        return redirect(url_for('main.index'))
    
    patient = Patient.query.filter_by(user_id=current_user.id).first()
    if not patient:
        flash('患者信息不存在', 'danger')
        return redirect(url_for('main.index'))
    
    page = request.args.get('page', 1, type=int)
    
    records_pagination = MedicalRecord.query.filter_by(
        patient_id=patient.id,
        status='completed'
    ).order_by(
        MedicalRecord.visit_date.desc()
    ).paginate(page=page, per_page=10, error_out=False)
    
    return render_template('patient/medical_records.html',
                          records=records_pagination.items,
                          pagination=records_pagination)

@patient.route('/medical_records/<int:record_id>')
@login_required
def medical_record_detail(record_id):
    if current_user.role != 'patient':
        flash('您没有权限访问此页面', 'danger')
        return redirect(url_for('main.index'))
    
    patient = Patient.query.filter_by(user_id=current_user.id).first()
    record = MedicalRecord.query.get_or_404(record_id)
    
    if record.patient_id != patient.id:
        flash('您没有权限查看此病历', 'danger')
        return redirect(url_for('patient.medical_records'))
    
    prescriptions = record.prescriptions.all()
    examinations = record.examinations.all()
    
    return render_template('patient/medical_record_detail.html',
                          record=record,
                          prescriptions=prescriptions,
                          examinations=examinations)

@patient.route('/examinations')
@login_required
def examinations():
    if current_user.role != 'patient':
        flash('您没有权限访问此页面', 'danger')
        return redirect(url_for('main.index'))
    
    patient = Patient.query.filter_by(user_id=current_user.id).first()
    if not patient:
        flash('患者信息不存在', 'danger')
        return redirect(url_for('main.index'))
    
    page = request.args.get('page', 1, type=int)
    status = request.args.get('status', 'all')
    
    query = Examination.query.filter_by(patient_id=patient.id)
    
    if status != 'all':
        query = query.filter_by(status=status)
    
    exams_pagination = query.order_by(
        Examination.exam_date.desc()
    ).paginate(page=page, per_page=10, error_out=False)
    
    return render_template('patient/examinations.html',
                          examinations=exams_pagination.items,
                          pagination=exams_pagination,
                          current_status=status)

@patient.route('/examinations/<int:exam_id>/report')
@login_required
def examination_report(exam_id):
    if current_user.role != 'patient':
        flash('您没有权限访问此页面', 'danger')
        return redirect(url_for('main.index'))
    
    patient = Patient.query.filter_by(user_id=current_user.id).first()
    exam = Examination.query.get_or_404(exam_id)
    
    if exam.patient_id != patient.id:
        flash('您没有权限查看此检查', 'danger')
        return redirect(url_for('patient.examinations'))
    
    report = Report.query.filter_by(examination_id=exam_id).first()
    
    if not report or report.status != 'completed':
        flash('检查报告尚未生成或未发布', 'warning')
        return redirect(url_for('patient.examinations'))
    
    return render_template('patient/examination_report.html',
                          examination=exam,
                          report=report)

@patient.route('/payments')
@login_required
def payments():
    if current_user.role != 'patient':
        flash('您没有权限访问此页面', 'danger')
        return redirect(url_for('main.index'))
    
    patient = Patient.query.filter_by(user_id=current_user.id).first()
    if not patient:
        flash('患者信息不存在', 'danger')
        return redirect(url_for('main.index'))
    
    page = request.args.get('page', 1, type=int)
    status = request.args.get('status', 'all')
    
    query = Payment.query.filter_by(patient_id=patient.id)
    
    if status != 'all':
        query = query.filter_by(status=status)
    
    payments_pagination = query.order_by(
        Payment.created_at.desc()
    ).paginate(page=page, per_page=10, error_out=False)
    
    return render_template('patient/payments.html',
                          payments=payments_pagination.items,
                          pagination=payments_pagination,
                          current_status=status)
