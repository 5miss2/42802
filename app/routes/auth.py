from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, current_user, login_required
from app import db
from app.models import User, Patient, Doctor
from datetime import datetime, date

auth = Blueprint('auth', __name__)

@auth.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))
    
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')
        
        if not all([username, email, password, confirm_password]):
            flash('请填写所有必填字段', 'danger')
            return redirect(url_for('auth.register'))
        
        if password != confirm_password:
            flash('两次输入的密码不一致', 'danger')
            return redirect(url_for('auth.register'))
        
        if User.query.filter_by(username=username).first():
            flash('用户名已存在', 'danger')
            return redirect(url_for('auth.register'))
        
        if User.query.filter_by(email=email).first():
            flash('邮箱已被注册', 'danger')
            return redirect(url_for('auth.register'))
        
        user = User(
            username=username,
            email=email,
            role='patient'
        )
        user.set_password(password)
        db.session.add(user)
        db.session.flush()
        
        patient = Patient(
            user_id=user.id,
            name=request.form.get('name', username),
            gender=request.form.get('gender'),
            phone=request.form.get('phone')
        )
        patient.patient_number = patient.generate_patient_number()
        
        birthday_str = request.form.get('birthday')
        if birthday_str:
            try:
                patient.birthday = datetime.strptime(birthday_str, '%Y-%m-%d').date()
            except:
                pass
        
        db.session.add(patient)
        db.session.commit()
        
        flash('注册成功！请登录', 'success')
        return redirect(url_for('auth.login'))
    
    return render_template('auth/register.html')

@auth.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))
    
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        remember = request.form.get('remember', False)
        
        user = User.query.filter_by(username=username).first()
        
        if user and user.check_password(password):
            if not user.is_active:
                flash('账户已被禁用，请联系管理员', 'danger')
                return redirect(url_for('auth.login'))
            
            login_user(user, remember=remember)
            flash(f'欢迎回来，{user.username}！', 'success')
            
            next_page = request.args.get('next')
            if next_page:
                return redirect(next_page)
            return redirect(url_for('main.dashboard'))
        else:
            flash('用户名或密码错误', 'danger')
    
    return render_template('auth/login.html')

@auth.route('/logout')
@login_required
def logout():
    logout_user()
    flash('您已成功登出', 'info')
    return redirect(url_for('main.index'))

@auth.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    if request.method == 'POST':
        user = User.query.get(current_user.id)
        email = request.form.get('email')
        
        if User.query.filter(User.email == email, User.id != user.id).first():
            flash('邮箱已被使用', 'danger')
            return redirect(url_for('auth.profile'))
        
        user.email = email
        new_password = request.form.get('new_password')
        if new_password:
            current_password = request.form.get('current_password')
            if not user.check_password(current_password):
                flash('当前密码错误', 'danger')
                return redirect(url_for('auth.profile'))
            user.set_password(new_password)
            flash('密码已更新', 'success')
        
        db.session.commit()
        flash('个人信息已更新', 'success')
    
    return render_template('auth/profile.html')
