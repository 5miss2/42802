from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from app import db
from app.models import User, Patient, Doctor, Department, Appointment, MedicalRecord, Payment, Hospitalization
from datetime import datetime, date, timedelta

admin = Blueprint('admin', __name__)

@admin.route('/')
@login_required
def index():
    if current_user.role != 'admin':
        flash('您没有权限访问此页面', 'danger')
        return redirect(url_for('main.index'))
    
    today = date.today()
    yesterday = today - timedelta(days=1)
    
    total_patients = Patient.query.count()
    total_doctors = Doctor.query.count()
    total_departments = Department.query.count()
    
    today_appointments = Appointment.query.filter(
        db.func.date(Appointment.appointment_date) == today
    ).count()
    
    today_new_patients = Patient.query.filter(
        db.func.date(Patient.created_at) == today
    ).count()
    
    today_payments = Payment.query.filter(
        db.func.date(Payment.created_at) == today,
        Payment.status == 'paid'
    ).all()
    today_revenue = sum(p.amount for p in today_payments)
    
    admitted_patients = Hospitalization.query.filter_by(status='admitted').count()
    
    recent_appointments = Appointment.query.order_by(
        Appointment.created_at.desc()
    ).limit(10).all()
    
    recent_payments = Payment.query.filter_by(status='paid').order_by(
        Payment.paid_at.desc()
    ).limit(10).all()
    
    return render_template('admin/dashboard.html',
                          total_patients=total_patients,
                          total_doctors=total_doctors,
                          total_departments=total_departments,
                          today_appointments=today_appointments,
                          today_new_patients=today_new_patients,
                          today_revenue=today_revenue,
                          admitted_patients=admitted_patients,
                          recent_appointments=recent_appointments,
                          recent_payments=recent_payments)

@admin.route('/users')
@login_required
def users():
    if current_user.role != 'admin':
        flash('您没有权限访问此页面', 'danger')
        return redirect(url_for('main.index'))
    
    page = request.args.get('page', 1, type=int)
    role = request.args.get('role', 'all')
    
    query = User.query
    
    if role != 'all':
        query = query.filter_by(role=role)
    
    users_pagination = query.order_by(
        User.created_at.desc()
    ).paginate(page=page, per_page=20, error_out=False)
    
    return render_template('admin/users.html',
                          users=users_pagination.items,
                          pagination=users_pagination,
                          current_role=role)

@admin.route('/users/<int:user_id>')
@login_required
def user_detail(user_id):
    if current_user.role != 'admin':
        flash('您没有权限访问此页面', 'danger')
        return redirect(url_for('main.index'))
    
    user = User.query.get_or_404(user_id)
    
    patient = Patient.query.filter_by(user_id=user_id).first()
    doctor = Doctor.query.filter_by(user_id=user_id).first()
    
    return render_template('admin/user_detail.html',
                          user=user,
                          patient=patient,
                          doctor=doctor)

@admin.route('/users/<int:user_id>/toggle_status', methods=['POST'])
@login_required
def toggle_user_status(user_id):
    if current_user.role != 'admin':
        flash('您没有权限执行此操作', 'danger')
        return redirect(url_for('main.index'))
    
    user = User.query.get_or_404(user_id)
    
    if user.id == current_user.id:
        flash('不能禁用自己的账户', 'warning')
        return redirect(url_for('admin.user_detail', user_id=user_id))
    
    user.is_active = not user.is_active
    db.session.commit()
    
    if user.is_active:
        flash('用户账户已启用', 'success')
    else:
        flash('用户账户已禁用', 'success')
    
    return redirect(url_for('admin.user_detail', user_id=user_id))

@admin.route('/users/<int:user_id>/change_role', methods=['POST'])
@login_required
def change_user_role(user_id):
    if current_user.role != 'admin':
        flash('您没有权限执行此操作', 'danger')
        return redirect(url_for('main.index'))
    
    user = User.query.get_or_404(user_id)
    new_role = request.form.get('role')
    
    valid_roles = ['patient', 'doctor', 'admin']
    if new_role not in valid_roles:
        flash('无效的角色', 'danger')
        return redirect(url_for('admin.user_detail', user_id=user_id))
    
    if user.id == current_user.id and new_role != 'admin':
        flash('不能更改自己的管理员角色', 'warning')
        return redirect(url_for('admin.user_detail', user_id=user_id))
    
    user.role = new_role
    db.session.commit()
    
    flash(f'用户角色已更改为{new_role}', 'success')
    return redirect(url_for('admin.user_detail', user_id=user_id))

@admin.route('/doctors/create', methods=['GET', 'POST'])
@login_required
def create_doctor():
    if current_user.role != 'admin':
        flash('您没有权限访问此页面', 'danger')
        return redirect(url_for('main.index'))
    
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        name = request.form.get('name')
        department_id = request.form.get('department_id', type=int)
        gender = request.form.get('gender')
        phone = request.form.get('phone')
        title = request.form.get('title')
        specialty = request.form.get('specialty')
        introduction = request.form.get('introduction')
        consultation_fee = request.form.get('consultation_fee', 0.0, type=float)
        
        if not all([username, email, password, name, department_id]):
            flash('请填写必填字段', 'danger')
            return redirect(url_for('admin.create_doctor'))
        
        if User.query.filter_by(username=username).first():
            flash('用户名已存在', 'danger')
            return redirect(url_for('admin.create_doctor'))
        
        if User.query.filter_by(email=email).first():
            flash('邮箱已被使用', 'danger')
            return redirect(url_for('admin.create_doctor'))
        
        user = User(
            username=username,
            email=email,
            role='doctor',
            is_active=True
        )
        user.set_password(password)
        
        db.session.add(user)
        db.session.flush()
        
        doctor = Doctor(
            user_id=user.id,
            department_id=department_id,
            name=name,
            gender=gender,
            phone=phone,
            title=title,
            specialty=specialty,
            introduction=introduction,
            consultation_fee=consultation_fee,
            is_available=True
        )
        
        birthday_str = request.form.get('birthday')
        if birthday_str:
            try:
                doctor.birthday = datetime.strptime(birthday_str, '%Y-%m-%d').date()
            except:
                pass
        
        db.session.add(doctor)
        db.session.commit()
        
        flash('医生账户创建成功', 'success')
        return redirect(url_for('admin.user_detail', user_id=user.id))
    
    departments = Department.query.order_by(Department.name).all()
    return render_template('admin/create_doctor.html', departments=departments)

@admin.route('/departments')
@login_required
def departments():
    if current_user.role != 'admin':
        flash('您没有权限访问此页面', 'danger')
        return redirect(url_for('main.index'))
    
    departments = Department.query.order_by(Department.name).all()
    return render_template('admin/departments.html', departments=departments)

@admin.route('/departments/create', methods=['GET', 'POST'])
@login_required
def create_department():
    if current_user.role != 'admin':
        flash('您没有权限访问此页面', 'danger')
        return redirect(url_for('main.index'))
    
    if request.method == 'POST':
        name = request.form.get('name')
        description = request.form.get('description')
        floor = request.form.get('floor', type=int)
        
        if not name:
            flash('科室名称为必填项', 'danger')
            return redirect(url_for('admin.create_department'))
        
        if Department.query.filter_by(name=name).first():
            flash('科室名称已存在', 'danger')
            return redirect(url_for('admin.create_department'))
        
        department = Department(
            name=name,
            description=description,
            floor=floor
        )
        
        db.session.add(department)
        db.session.commit()
        
        flash('科室创建成功', 'success')
        return redirect(url_for('admin.departments'))
    
    return render_template('admin/create_department.html')

@admin.route('/departments/<int:department_id>/edit', methods=['GET', 'POST'])
@login_required
def edit_department(department_id):
    if current_user.role != 'admin':
        flash('您没有权限访问此页面', 'danger')
        return redirect(url_for('main.index'))
    
    department = Department.query.get_or_404(department_id)
    
    if request.method == 'POST':
        name = request.form.get('name')
        
        if not name:
            flash('科室名称为必填项', 'danger')
            return redirect(url_for('admin.edit_department', department_id=department_id))
        
        existing = Department.query.filter(
            Department.name == name,
            Department.id != department_id
        ).first()
        
        if existing:
            flash('科室名称已存在', 'danger')
            return redirect(url_for('admin.edit_department', department_id=department_id))
        
        department.name = name
        department.description = request.form.get('description', department.description)
        department.floor = request.form.get('floor', department.floor, type=int)
        
        db.session.commit()
        flash('科室信息已更新', 'success')
        return redirect(url_for('admin.departments'))
    
    return render_template('admin/edit_department.html', department=department)

@admin.route('/appointments')
@login_required
def appointments():
    if current_user.role != 'admin':
        flash('您没有权限访问此页面', 'danger')
        return redirect(url_for('main.index'))
    
    page = request.args.get('page', 1, type=int)
    status = request.args.get('status', 'all')
    
    query = Appointment.query
    
    if status != 'all':
        query = query.filter_by(status=status)
    
    appointments_pagination = query.order_by(
        Appointment.appointment_date.desc(),
        Appointment.time_slot
    ).paginate(page=page, per_page=20, error_out=False)
    
    return render_template('admin/appointments.html',
                          appointments=appointments_pagination.items,
                          pagination=appointments_pagination,
                          current_status=status)

@admin.route('/statistics')
@login_required
def statistics():
    if current_user.role != 'admin':
        flash('您没有权限访问此页面', 'danger')
        return redirect(url_for('main.index'))
    
    today = date.today()
    this_month_start = date(today.year, today.month, 1)
    this_year_start = date(today.year, 1, 1)
    
    total_patients = Patient.query.count()
    total_doctors = Doctor.query.count()
    total_appointments = Appointment.query.count()
    
    today_patients = Patient.query.filter(
        db.func.date(Patient.created_at) == today
    ).count()
    
    today_appointments = Appointment.query.filter(
        db.func.date(Appointment.appointment_date) == today
    ).count()
    
    today_completed_appointments = Appointment.query.filter(
        db.func.date(Appointment.appointment_date) == today,
        Appointment.status == 'completed'
    ).count()
    
    this_month_revenue = db.session.query(
        db.func.sum(Payment.amount)
    ).filter(
        Payment.created_at >= this_month_start,
        Payment.status == 'paid'
    ).scalar() or 0
    
    this_year_revenue = db.session.query(
        db.func.sum(Payment.amount)
    ).filter(
        Payment.created_at >= this_year_start,
        Payment.status == 'paid'
    ).scalar() or 0
    
    department_stats = db.session.query(
        Department.name,
        db.func.count(Doctor.id).label('doctor_count')
    ).outerjoin(Doctor).group_by(Department.id).all()
    
    appointment_by_status = db.session.query(
        Appointment.status,
        db.func.count(Appointment.id).label('count')
    ).group_by(Appointment.status).all()
    
    return render_template('admin/statistics.html',
                          total_patients=total_patients,
                          total_doctors=total_doctors,
                          total_appointments=total_appointments,
                          today_patients=today_patients,
                          today_appointments=today_appointments,
                          today_completed_appointments=today_completed_appointments,
                          this_month_revenue=this_month_revenue,
                          this_year_revenue=this_year_revenue,
                          department_stats=department_stats,
                          appointment_by_status=appointment_by_status)
