from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from app import db
from app.models import Doctor, User, Department, Schedule, Appointment, MedicalRecord, Prescription, Medication, Examination
from datetime import datetime, date, timedelta
from dateutil.relativedelta import relativedelta

doctor = Blueprint('doctor', __name__)

@doctor.route('/profile')
@login_required
def profile():
    if current_user.role != 'doctor':
        flash('您没有权限访问此页面', 'danger')
        return redirect(url_for('main.index'))
    
    doctor = Doctor.query.filter_by(user_id=current_user.id).first()
    if not doctor:
        flash('医生信息不存在', 'danger')
        return redirect(url_for('main.index'))
    
    department = Department.query.get(doctor.department_id)
    return render_template('doctor/profile.html', doctor=doctor, department=department)

@doctor.route('/schedules')
@login_required
def schedules():
    if current_user.role != 'doctor':
        flash('您没有权限访问此页面', 'danger')
        return redirect(url_for('main.index'))
    
    doctor = Doctor.query.filter_by(user_id=current_user.id).first()
    if not doctor:
        flash('医生信息不存在', 'danger')
        return redirect(url_for('main.index'))
    
    page = request.args.get('page', 1, type=int)
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    
    query = Schedule.query.filter_by(doctor_id=doctor.id)
    
    if start_date:
        try:
            start = datetime.strptime(start_date, '%Y-%m-%d').date()
            query = query.filter(Schedule.schedule_date >= start)
        except:
            pass
    
    if end_date:
        try:
            end = datetime.strptime(end_date, '%Y-%m-%d').date()
            query = query.filter(Schedule.schedule_date <= end)
        except:
            pass
    
    schedules_pagination = query.order_by(
        Schedule.schedule_date.desc(),
        Schedule.time_slot
    ).paginate(page=page, per_page=20, error_out=False)
    
    return render_template('doctor/schedules.html',
                          schedules=schedules_pagination.items,
                          pagination=schedules_pagination,
                          start_date=start_date,
                          end_date=end_date)

@doctor.route('/schedules/create', methods=['GET', 'POST'])
@login_required
def create_schedule():
    if current_user.role != 'doctor':
        flash('您没有权限访问此页面', 'danger')
        return redirect(url_for('main.index'))
    
    doctor = Doctor.query.filter_by(user_id=current_user.id).first()
    if not doctor:
        flash('医生信息不存在', 'danger')
        return redirect(url_for('main.index'))
    
    if request.method == 'POST':
        schedule_date_str = request.form.get('schedule_date')
        time_slot = request.form.get('time_slot')
        max_patients = request.form.get('max_patients', 20, type=int)
        
        if not schedule_date_str or not time_slot:
            flash('请填写完整的排班信息', 'danger')
            return redirect(url_for('doctor.create_schedule'))
        
        try:
            schedule_date = datetime.strptime(schedule_date_str, '%Y-%m-%d').date()
        except:
            flash('日期格式不正确', 'danger')
            return redirect(url_for('doctor.create_schedule'))
        
        if schedule_date < date.today():
            flash('排班日期不能早于今天', 'danger')
            return redirect(url_for('doctor.create_schedule'))
        
        existing = Schedule.query.filter_by(
            doctor_id=doctor.id,
            schedule_date=schedule_date,
            time_slot=time_slot
        ).first()
        
        if existing:
            flash('该时间段已存在排班', 'danger')
            return redirect(url_for('doctor.create_schedule'))
        
        schedule = Schedule(
            doctor_id=doctor.id,
            schedule_date=schedule_date,
            time_slot=time_slot,
            max_patients=max_patients,
            booked_patients=0,
            status='available'
        )
        db.session.add(schedule)
        db.session.commit()
        
        flash('排班创建成功', 'success')
        return redirect(url_for('doctor.schedules'))
    
    time_slots = [
        '上午 08:00-12:00',
        '下午 14:00-17:30',
        '晚上 18:00-21:00'
    ]
    
    return render_template('doctor/create_schedule.html', time_slots=time_slots)

@doctor.route('/appointments')
@login_required
def appointments():
    if current_user.role != 'doctor':
        flash('您没有权限访问此页面', 'danger')
        return redirect(url_for('main.index'))
    
    doctor = Doctor.query.filter_by(user_id=current_user.id).first()
    if not doctor:
        flash('医生信息不存在', 'danger')
        return redirect(url_for('main.index'))
    
    page = request.args.get('page', 1, type=int)
    status = request.args.get('status', 'all')
    appointment_date = request.args.get('appointment_date')
    
    query = Appointment.query.filter_by(doctor_id=doctor.id)
    
    if status != 'all':
        query = query.filter_by(status=status)
    
    if appointment_date:
        try:
            appt_date = datetime.strptime(appointment_date, '%Y-%m-%d').date()
            query = query.filter(Appointment.appointment_date == appt_date)
        except:
            pass
    
    appointments_pagination = query.order_by(
        Appointment.appointment_date.desc(),
        Appointment.queue_number
    ).paginate(page=page, per_page=20, error_out=False)
    
    return render_template('doctor/appointments.html',
                          appointments=appointments_pagination.items,
                          pagination=appointments_pagination,
                          current_status=status,
                          appointment_date=appointment_date)

@doctor.route('/appointments/<int:appointment_id>')
@login_required
def appointment_detail(appointment_id):
    if current_user.role != 'doctor':
        flash('您没有权限访问此页面', 'danger')
        return redirect(url_for('main.index'))
    
    doctor = Doctor.query.filter_by(user_id=current_user.id).first()
    appointment = Appointment.query.get_or_404(appointment_id)
    
    if appointment.doctor_id != doctor.id:
        flash('您没有权限查看此预约', 'danger')
        return redirect(url_for('doctor.appointments'))
    
    medical_record = MedicalRecord.query.filter_by(appointment_id=appointment_id).first()
    
    return render_template('doctor/appointment_detail.html',
                          appointment=appointment,
                          medical_record=medical_record)

@doctor.route('/appointments/<int:appointment_id>/start', methods=['POST'])
@login_required
def start_appointment(appointment_id):
    if current_user.role != 'doctor':
        flash('您没有权限执行此操作', 'danger')
        return redirect(url_for('main.index'))
    
    doctor = Doctor.query.filter_by(user_id=current_user.id).first()
    appointment = Appointment.query.get_or_404(appointment_id)
    
    if appointment.doctor_id != doctor.id:
        flash('您没有权限操作此预约', 'danger')
        return redirect(url_for('doctor.appointments'))
    
    if appointment.status != 'confirmed':
        flash('此预约状态不允许开始接诊', 'warning')
        return redirect(url_for('doctor.appointment_detail', appointment_id=appointment_id))
    
    appointment.status = 'in_progress'
    db.session.commit()
    
    flash('已开始接诊', 'success')
    return redirect(url_for('doctor.appointment_detail', appointment_id=appointment_id))

@doctor.route('/medical_records/create/<int:appointment_id>', methods=['GET', 'POST'])
@login_required
def create_medical_record(appointment_id):
    if current_user.role != 'doctor':
        flash('您没有权限访问此页面', 'danger')
        return redirect(url_for('main.index'))
    
    doctor = Doctor.query.filter_by(user_id=current_user.id).first()
    appointment = Appointment.query.get_or_404(appointment_id)
    
    if appointment.doctor_id != doctor.id:
        flash('您没有权限操作此预约', 'danger')
        return redirect(url_for('doctor.appointments'))
    
    existing_record = MedicalRecord.query.filter_by(appointment_id=appointment_id).first()
    if existing_record:
        flash('该预约已有病历记录', 'warning')
        return redirect(url_for('doctor.edit_medical_record', record_id=existing_record.id))
    
    if request.method == 'POST':
        record = MedicalRecord(
            patient_id=appointment.patient_id,
            doctor_id=doctor.id,
            appointment_id=appointment_id,
            visit_date=date.today(),
            chief_complaint=request.form.get('chief_complaint'),
            present_illness=request.form.get('present_illness'),
            past_history=request.form.get('past_history'),
            physical_examination=request.form.get('physical_examination'),
            diagnosis=request.form.get('diagnosis'),
            treatment_plan=request.form.get('treatment_plan'),
            notes=request.form.get('notes'),
            status='draft'
        )
        record.record_number = record.generate_record_number()
        
        db.session.add(record)
        db.session.commit()
        
        flash('病历创建成功', 'success')
        return redirect(url_for('doctor.edit_medical_record', record_id=record.id))
    
    return render_template('doctor/create_medical_record.html', appointment=appointment)

@doctor.route('/medical_records/<int:record_id>/edit', methods=['GET', 'POST'])
@login_required
def edit_medical_record(record_id):
    if current_user.role != 'doctor':
        flash('您没有权限访问此页面', 'danger')
        return redirect(url_for('main.index'))
    
    doctor = Doctor.query.filter_by(user_id=current_user.id).first()
    record = MedicalRecord.query.get_or_404(record_id)
    
    if record.doctor_id != doctor.id:
        flash('您没有权限编辑此病历', 'danger')
        return redirect(url_for('doctor.medical_records'))
    
    if record.status == 'completed':
        flash('该病历已完成，不能修改', 'warning')
        return redirect(url_for('doctor.medical_record_detail', record_id=record_id))
    
    if request.method == 'POST':
        record.chief_complaint = request.form.get('chief_complaint', record.chief_complaint)
        record.present_illness = request.form.get('present_illness', record.present_illness)
        record.past_history = request.form.get('past_history', record.past_history)
        record.physical_examination = request.form.get('physical_examination', record.physical_examination)
        record.diagnosis = request.form.get('diagnosis', record.diagnosis)
        record.treatment_plan = request.form.get('treatment_plan', record.treatment_plan)
        record.notes = request.form.get('notes', record.notes)
        
        action = request.form.get('action')
        if action == 'complete':
            record.status = 'completed'
            if record.appointment:
                record.appointment.status = 'completed'
            flash('病历已完成', 'success')
        else:
            flash('病历已更新', 'success')
        
        db.session.commit()
        return redirect(url_for('doctor.medical_record_detail', record_id=record_id))
    
    medications = Medication.query.filter_by(is_active=True).order_by(Medication.name).all()
    
    return render_template('doctor/edit_medical_record.html',
                          record=record,
                          medications=medications)

@doctor.route('/medical_records/<int:record_id>')
@login_required
def medical_record_detail(record_id):
    if current_user.role != 'doctor':
        flash('您没有权限访问此页面', 'danger')
        return redirect(url_for('main.index'))
    
    doctor = Doctor.query.filter_by(user_id=current_user.id).first()
    record = MedicalRecord.query.get_or_404(record_id)
    
    if record.doctor_id != doctor.id:
        flash('您没有权限查看此病历', 'danger')
        return redirect(url_for('doctor.medical_records'))
    
    prescriptions = record.prescriptions.all()
    examinations = record.examinations.all()
    
    return render_template('doctor/medical_record_detail.html',
                          record=record,
                          prescriptions=prescriptions,
                          examinations=examinations)

@doctor.route('/medical_records')
@login_required
def medical_records():
    if current_user.role != 'doctor':
        flash('您没有权限访问此页面', 'danger')
        return redirect(url_for('main.index'))
    
    doctor = Doctor.query.filter_by(user_id=current_user.id).first()
    if not doctor:
        flash('医生信息不存在', 'danger')
        return redirect(url_for('main.index'))
    
    page = request.args.get('page', 1, type=int)
    
    records_pagination = MedicalRecord.query.filter_by(
        doctor_id=doctor.id
    ).order_by(
        MedicalRecord.visit_date.desc()
    ).paginate(page=page, per_page=20, error_out=False)
    
    return render_template('doctor/medical_records.html',
                          records=records_pagination.items,
                          pagination=records_pagination)

@doctor.route('/prescriptions/create/<int:record_id>', methods=['POST'])
@login_required
def create_prescription(record_id):
    if current_user.role != 'doctor':
        flash('您没有权限执行此操作', 'danger')
        return redirect(url_for('main.index'))
    
    doctor = Doctor.query.filter_by(user_id=current_user.id).first()
    record = MedicalRecord.query.get_or_404(record_id)
    
    if record.doctor_id != doctor.id:
        flash('您没有权限操作此病历', 'danger')
        return redirect(url_for('doctor.medical_records'))
    
    if record.status == 'completed':
        flash('该病历已完成，不能添加处方', 'warning')
        return redirect(url_for('doctor.medical_record_detail', record_id=record_id))
    
    prescription = Prescription(
        medical_record_id=record_id,
        patient_id=record.patient_id,
        doctor_id=doctor.id,
        prescription_date=date.today(),
        status='pending'
    )
    prescription.prescription_number = prescription.generate_prescription_number()
    
    db.session.add(prescription)
    db.session.commit()
    
    flash('处方创建成功，请添加药品', 'success')
    return redirect(url_for('doctor.edit_prescription', prescription_id=prescription.id))

@doctor.route('/prescriptions/<int:prescription_id>/edit', methods=['GET', 'POST'])
@login_required
def edit_prescription(prescription_id):
    if current_user.role != 'doctor':
        flash('您没有权限访问此页面', 'danger')
        return redirect(url_for('main.index'))
    
    doctor = Doctor.query.filter_by(user_id=current_user.id).first()
    prescription = Prescription.query.get_or_404(prescription_id)
    
    if prescription.doctor_id != doctor.id:
        flash('您没有权限编辑此处方', 'danger')
        return redirect(url_for('doctor.medical_records'))
    
    if prescription.status not in ['pending', 'draft']:
        flash('该处方已提交，不能修改', 'warning')
        return redirect(url_for('doctor.prescription_detail', prescription_id=prescription_id))
    
    if request.method == 'POST':
        action = request.form.get('action')
        
        if action == 'add_item':
            medication_id = request.form.get('medication_id', type=int)
            quantity = request.form.get('quantity', type=int)
            dosage = request.form.get('dosage')
            frequency = request.form.get('frequency')
            duration = request.form.get('duration')
            instructions = request.form.get('instructions')
            
            if medication_id and quantity:
                medication = Medication.query.get(medication_id)
                if medication:
                    from app.models import PrescriptionItem
                    item = PrescriptionItem(
                        prescription_id=prescription_id,
                        medication_id=medication_id,
                        quantity=quantity,
                        unit_price=medication.price,
                        dosage=dosage,
                        frequency=frequency,
                        duration=duration,
                        instructions=instructions
                    )
                    db.session.add(item)
                    db.session.commit()
                    flash('药品已添加', 'success')
                else:
                    flash('药品不存在', 'danger')
        
        elif action == 'remove_item':
            item_id = request.form.get('item_id', type=int)
            from app.models import PrescriptionItem
            item = PrescriptionItem.query.get(item_id)
            if item and item.prescription_id == prescription_id:
                db.session.delete(item)
                db.session.commit()
                flash('药品已移除', 'success')
        
        elif action == 'submit':
            prescription.status = 'submitted'
            prescription.notes = request.form.get('notes')
            db.session.commit()
            flash('处方已提交', 'success')
            return redirect(url_for('doctor.prescription_detail', prescription_id=prescription_id))
        
        return redirect(url_for('doctor.edit_prescription', prescription_id=prescription_id))
    
    medications = Medication.query.filter_by(is_active=True).order_by(Medication.name).all()
    items = prescription.items.all()
    
    return render_template('doctor/edit_prescription.html',
                          prescription=prescription,
                          medications=medications,
                          items=items)

@doctor.route('/prescriptions/<int:prescription_id>')
@login_required
def prescription_detail(prescription_id):
    if current_user.role != 'doctor':
        flash('您没有权限访问此页面', 'danger')
        return redirect(url_for('main.index'))
    
    doctor = Doctor.query.filter_by(user_id=current_user.id).first()
    prescription = Prescription.query.get_or_404(prescription_id)
    
    if prescription.doctor_id != doctor.id:
        flash('您没有权限查看此处方', 'danger')
        return redirect(url_for('doctor.medical_records'))
    
    items = prescription.items.all()
    
    return render_template('doctor/prescription_detail.html',
                          prescription=prescription,
                          items=items)

@doctor.route('/examinations/create/<int:record_id>', methods=['POST'])
@login_required
def create_examination(record_id):
    if current_user.role != 'doctor':
        flash('您没有权限执行此操作', 'danger')
        return redirect(url_for('main.index'))
    
    doctor = Doctor.query.filter_by(user_id=current_user.id).first()
    record = MedicalRecord.query.get_or_404(record_id)
    
    if record.doctor_id != doctor.id:
        flash('您没有权限操作此病历', 'danger')
        return redirect(url_for('doctor.medical_records'))
    
    exam_type = request.form.get('exam_type')
    exam_name = request.form.get('exam_name')
    fee = request.form.get('fee', 0.0, type=float)
    clinical_info = request.form.get('clinical_info')
    
    if not exam_type or not exam_name:
        flash('请填写检查类型和名称', 'danger')
        return redirect(url_for('doctor.edit_medical_record', record_id=record_id))
    
    exam = Examination(
        medical_record_id=record_id,
        patient_id=record.patient_id,
        doctor_id=doctor.id,
        exam_type=exam_type,
        exam_name=exam_name,
        exam_date=date.today(),
        fee=fee,
        clinical_info=clinical_info,
        status='pending'
    )
    exam.exam_number = exam.generate_exam_number()
    
    db.session.add(exam)
    db.session.commit()
    
    flash('检查申请已创建', 'success')
    return redirect(url_for('doctor.edit_medical_record', record_id=record_id))
