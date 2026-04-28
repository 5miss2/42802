from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from app import db
from app.models import Hospitalization, Patient, Doctor, Bed, Department
from datetime import datetime, date

hospitalization = Blueprint('hospitalization', __name__)

@hospitalization.route('/')
@login_required
def index():
    if current_user.role not in ['admin', 'doctor']:
        flash('您没有权限访问此页面', 'danger')
        return redirect(url_for('main.index'))
    
    page = request.args.get('page', 1, type=int)
    status = request.args.get('status', 'all')
    
    query = Hospitalization.query
    
    if status != 'all':
        query = query.filter_by(status=status)
    
    hospitalizations_pagination = query.order_by(
        Hospitalization.admission_date.desc()
    ).paginate(page=page, per_page=20, error_out=False)
    
    return render_template('hospitalization/index.html',
                          hospitalizations=hospitalizations_pagination.items,
                          pagination=hospitalizations_pagination,
                          current_status=status)

@hospitalization.route('/<int:hospitalization_id>')
@login_required
def detail(hospitalization_id):
    if current_user.role not in ['admin', 'doctor']:
        flash('您没有权限访问此页面', 'danger')
        return redirect(url_for('main.index'))
    
    hospitalization = Hospitalization.query.get_or_404(hospitalization_id)
    
    bed = Bed.query.get(hospitalization.bed_id) if hospitalization.bed_id else None
    
    return render_template('hospitalization/detail.html',
                          hospitalization=hospitalization,
                          bed=bed)

@hospitalization.route('/create', methods=['GET', 'POST'])
@login_required
def create():
    if current_user.role not in ['admin', 'doctor']:
        flash('您没有权限访问此页面', 'danger')
        return redirect(url_for('main.index'))
    
    if request.method == 'POST':
        patient_id = request.form.get('patient_id', type=int)
        doctor_id = request.form.get('doctor_id', type=int)
        department = request.form.get('department')
        bed_id = request.form.get('bed_id', type=int)
        admission_type = request.form.get('admission_type')
        admission_diagnosis = request.form.get('admission_diagnosis')
        notes = request.form.get('notes')
        
        if not all([patient_id, doctor_id, department]):
            flash('请填写必填字段', 'danger')
            return redirect(url_for('hospitalization.create'))
        
        if bed_id:
            bed = Bed.query.get(bed_id)
            if bed and bed.status != 'available':
                flash('所选床位已被占用', 'danger')
                return redirect(url_for('hospitalization.create'))
        
        hospitalization_obj = Hospitalization(
            patient_id=patient_id,
            doctor_id=doctor_id,
            department=department,
            bed_id=bed_id,
            admission_date=date.today(),
            admission_type=admission_type,
            admission_diagnosis=admission_diagnosis,
            status='admitted'
        )
        hospitalization_obj.admission_number = hospitalization_obj.generate_admission_number()
        
        admission_time_str = request.form.get('admission_time')
        if admission_time_str:
            try:
                hospitalization_obj.admission_time = datetime.strptime(admission_time_str, '%H:%M').time()
            except:
                pass
        
        db.session.add(hospitalization_obj)
        
        if bed_id:
            bed = Bed.query.get(bed_id)
            if bed:
                bed.status = 'occupied'
        
        db.session.commit()
        
        flash('住院登记成功', 'success')
        return redirect(url_for('hospitalization.detail', hospitalization_id=hospitalization_obj.id))
    
    patients = Patient.query.order_by(Patient.name).all()
    doctors = Doctor.query.filter_by(is_available=True).order_by(Doctor.name).all()
    departments = Department.query.order_by(Department.name).all()
    available_beds = Bed.query.filter_by(status='available').all()
    
    return render_template('hospitalization/create.html',
                          patients=patients,
                          doctors=doctors,
                          departments=departments,
                          available_beds=available_beds)

@hospitalization.route('/<int:hospitalization_id>/discharge', methods=['GET', 'POST'])
@login_required
def discharge(hospitalization_id):
    if current_user.role not in ['admin', 'doctor']:
        flash('您没有权限访问此页面', 'danger')
        return redirect(url_for('main.index'))
    
    hospitalization_obj = Hospitalization.query.get_or_404(hospitalization_id)
    
    if hospitalization_obj.status != 'admitted':
        flash('只有住院中的患者才能办理出院', 'warning')
        return redirect(url_for('hospitalization.detail', hospitalization_id=hospitalization_id))
    
    if request.method == 'POST':
        hospitalization_obj.discharge_date = date.today()
        hospitalization_obj.discharge_diagnosis = request.form.get('discharge_diagnosis')
        hospitalization_obj.discharge_summary = request.form.get('discharge_summary')
        hospitalization_obj.status = 'discharged'
        
        discharge_time_str = request.form.get('discharge_time')
        if discharge_time_str:
            try:
                hospitalization_obj.discharge_time = datetime.strptime(discharge_time_str, '%H:%M').time()
            except:
                pass
        
        if hospitalization_obj.bed_id:
            bed = Bed.query.get(hospitalization_obj.bed_id)
            if bed:
                bed.status = 'available'
        
        db.session.commit()
        
        flash('出院手续已办理', 'success')
        return redirect(url_for('hospitalization.detail', hospitalization_id=hospitalization_id))
    
    return render_template('hospitalization/discharge.html', hospitalization=hospitalization_obj)

@hospitalization.route('/<int:hospitalization_id>/transfer_bed', methods=['GET', 'POST'])
@login_required
def transfer_bed(hospitalization_id):
    if current_user.role not in ['admin', 'doctor']:
        flash('您没有权限访问此页面', 'danger')
        return redirect(url_for('main.index'))
    
    hospitalization_obj = Hospitalization.query.get_or_404(hospitalization_id)
    
    if hospitalization_obj.status != 'admitted':
        flash('只有住院中的患者才能转床', 'warning')
        return redirect(url_for('hospitalization.detail', hospitalization_id=hospitalization_id))
    
    if request.method == 'POST':
        new_bed_id = request.form.get('new_bed_id', type=int)
        
        if not new_bed_id:
            flash('请选择新床位', 'danger')
            return redirect(url_for('hospitalization.transfer_bed', hospitalization_id=hospitalization_id))
        
        new_bed = Bed.query.get(new_bed_id)
        if not new_bed or new_bed.status != 'available':
            flash('所选床位不可用', 'danger')
            return redirect(url_for('hospitalization.transfer_bed', hospitalization_id=hospitalization_id))
        
        if hospitalization_obj.bed_id:
            old_bed = Bed.query.get(hospitalization_obj.bed_id)
            if old_bed:
                old_bed.status = 'available'
        
        hospitalization_obj.bed_id = new_bed_id
        new_bed.status = 'occupied'
        
        db.session.commit()
        
        flash('转床成功', 'success')
        return redirect(url_for('hospitalization.detail', hospitalization_id=hospitalization_id))
    
    available_beds = Bed.query.filter_by(status='available').all()
    current_bed = Bed.query.get(hospitalization_obj.bed_id) if hospitalization_obj.bed_id else None
    
    return render_template('hospitalization/transfer_bed.html',
                          hospitalization=hospitalization_obj,
                          available_beds=available_beds,
                          current_bed=current_bed)

@hospitalization.route('/beds')
@login_required
def beds():
    if current_user.role not in ['admin', 'doctor']:
        flash('您没有权限访问此页面', 'danger')
        return redirect(url_for('main.index'))
    
    page = request.args.get('page', 1, type=int)
    status = request.args.get('status', 'all')
    department = request.args.get('department', 'all')
    
    query = Bed.query
    
    if status != 'all':
        query = query.filter_by(status=status)
    
    if department != 'all':
        query = query.filter_by(department=department)
    
    beds_pagination = query.order_by(
        Bed.department,
        Bed.bed_number
    ).paginate(page=page, per_page=20, error_out=False)
    
    departments = db.session.query(Bed.department).distinct().all()
    departments = [d[0] for d in departments if d[0]]
    
    total_beds = Bed.query.count()
    available_beds = Bed.query.filter_by(status='available').count()
    occupied_beds = Bed.query.filter_by(status='occupied').count()
    
    return render_template('hospitalization/beds.html',
                          beds=beds_pagination.items,
                          pagination=beds_pagination,
                          current_status=status,
                          current_department=department,
                          departments=departments,
                          total_beds=total_beds,
                          available_beds=available_beds,
                          occupied_beds=occupied_beds)

@hospitalization.route('/beds/<int:bed_id>')
@login_required
def bed_detail(bed_id):
    if current_user.role not in ['admin', 'doctor']:
        flash('您没有权限访问此页面', 'danger')
        return redirect(url_for('main.index'))
    
    bed = Bed.query.get_or_404(bed_id)
    
    current_hospitalization = Hospitalization.query.filter_by(
        bed_id=bed_id,
        status='admitted'
    ).first()
    
    history_hospitalizations = Hospitalization.query.filter_by(
        bed_id=bed_id
    ).filter(
        Hospitalization.status != 'admitted'
    ).order_by(
        Hospitalization.admission_date.desc()
    ).limit(10).all()
    
    return render_template('hospitalization/bed_detail.html',
                          bed=bed,
                          current_hospitalization=current_hospitalization,
                          history_hospitalizations=history_hospitalizations)

@hospitalization.route('/beds/create', methods=['GET', 'POST'])
@login_required
def create_bed():
    if current_user.role != 'admin':
        flash('您没有权限执行此操作', 'danger')
        return redirect(url_for('main.index'))
    
    if request.method == 'POST':
        bed_number = request.form.get('bed_number')
        department = request.form.get('department')
        ward = request.form.get('ward')
        room_number = request.form.get('room_number')
        bed_type = request.form.get('bed_type')
        daily_rate = request.form.get('daily_rate', 0.0, type=float)
        notes = request.form.get('notes')
        
        if not bed_number or not department:
            flash('床位号和科室为必填项', 'danger')
            return redirect(url_for('hospitalization.create_bed'))
        
        if Bed.query.filter_by(bed_number=bed_number).first():
            flash('床位号已存在', 'danger')
            return redirect(url_for('hospitalization.create_bed'))
        
        bed = Bed(
            bed_number=bed_number,
            department=department,
            ward=ward,
            room_number=room_number,
            bed_type=bed_type,
            daily_rate=daily_rate,
            notes=notes,
            status='available'
        )
        
        db.session.add(bed)
        db.session.commit()
        
        flash('床位创建成功', 'success')
        return redirect(url_for('hospitalization.bed_detail', bed_id=bed.id))
    
    return render_template('hospitalization/create_bed.html')

@hospitalization.route('/beds/<int:bed_id>/edit', methods=['GET', 'POST'])
@login_required
def edit_bed(bed_id):
    if current_user.role != 'admin':
        flash('您没有权限执行此操作', 'danger')
        return redirect(url_for('main.index'))
    
    bed = Bed.query.get_or_404(bed_id)
    
    if request.method == 'POST':
        bed_number = request.form.get('bed_number')
        
        if not bed_number:
            flash('床位号为必填项', 'danger')
            return redirect(url_for('hospitalization.edit_bed', bed_id=bed_id))
        
        existing = Bed.query.filter(
            Bed.bed_number == bed_number,
            Bed.id != bed_id
        ).first()
        
        if existing:
            flash('床位号已存在', 'danger')
            return redirect(url_for('hospitalization.edit_bed', bed_id=bed_id))
        
        bed.bed_number = bed_number
        bed.department = request.form.get('department', bed.department)
        bed.ward = request.form.get('ward', bed.ward)
        bed.room_number = request.form.get('room_number', bed.room_number)
        bed.bed_type = request.form.get('bed_type', bed.bed_type)
        bed.daily_rate = request.form.get('daily_rate', bed.daily_rate, type=float)
        bed.notes = request.form.get('notes', bed.notes)
        
        db.session.commit()
        flash('床位信息已更新', 'success')
        return redirect(url_for('hospitalization.bed_detail', bed_id=bed_id))
    
    return render_template('hospitalization/edit_bed.html', bed=bed)
