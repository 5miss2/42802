from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from app import db
from app.models import Payment, Patient, Doctor, Appointment, Prescription, Examination, Hospitalization
from datetime import datetime, date

billing = Blueprint('billing', __name__)

@billing.route('/')
@login_required
def index():
    if current_user.role not in ['admin', 'doctor']:
        flash('您没有权限访问此页面', 'danger')
        return redirect(url_for('main.index'))
    
    page = request.args.get('page', 1, type=int)
    status = request.args.get('status', 'all')
    
    query = Payment.query
    
    if status != 'all':
        query = query.filter_by(status=status)
    
    payments_pagination = query.order_by(
        Payment.created_at.desc()
    ).paginate(page=page, per_page=20, error_out=False)
    
    return render_template('billing/index.html',
                          payments=payments_pagination.items,
                          pagination=payments_pagination,
                          current_status=status)

@billing.route('/<int:payment_id>')
@login_required
def detail(payment_id):
    if current_user.role not in ['admin', 'doctor']:
        flash('您没有权限访问此页面', 'danger')
        return redirect(url_for('main.index'))
    
    payment = Payment.query.get_or_404(payment_id)
    
    related_item = None
    if payment.appointment_id:
        related_item = Appointment.query.get(payment.appointment_id)
    elif payment.prescription_id:
        related_item = Prescription.query.get(payment.prescription_id)
    elif payment.examination_id:
        related_item = Examination.query.get(payment.examination_id)
    elif payment.hospitalization_id:
        related_item = Hospitalization.query.get(payment.hospitalization_id)
    
    return render_template('billing/detail.html',
                          payment=payment,
                          related_item=related_item)

@billing.route('/create', methods=['GET', 'POST'])
@login_required
def create():
    if current_user.role not in ['admin', 'doctor']:
        flash('您没有权限访问此页面', 'danger')
        return redirect(url_for('main.index'))
    
    if request.method == 'POST':
        patient_id = request.form.get('patient_id', type=int)
        payment_type = request.form.get('payment_type')
        amount = request.form.get('amount', type=float)
        payment_method = request.form.get('payment_method')
        appointment_id = request.form.get('appointment_id', type=int)
        prescription_id = request.form.get('prescription_id', type=int)
        examination_id = request.form.get('examination_id', type=int)
        hospitalization_id = request.form.get('hospitalization_id', type=int)
        notes = request.form.get('notes')
        
        if not patient_id or not payment_type or amount is None:
            flash('请填写必填字段', 'danger')
            return redirect(url_for('billing.create'))
        
        if amount <= 0:
            flash('金额必须大于0', 'danger')
            return redirect(url_for('billing.create'))
        
        payment = Payment(
            patient_id=patient_id,
            payment_type=payment_type,
            amount=amount,
            payment_method=payment_method,
            appointment_id=appointment_id,
            prescription_id=prescription_id,
            examination_id=examination_id,
            hospitalization_id=hospitalization_id,
            notes=notes,
            status='pending'
        )
        payment.payment_number = payment.generate_payment_number()
        
        db.session.add(payment)
        db.session.commit()
        
        flash('费用记录创建成功', 'success')
        return redirect(url_for('billing.detail', payment_id=payment.id))
    
    patients = Patient.query.order_by(Patient.name).all()
    return render_template('billing/create.html', patients=patients)

@billing.route('/<int:payment_id>/pay', methods=['POST'])
@login_required
def pay(payment_id):
    if current_user.role not in ['admin', 'doctor']:
        flash('您没有权限执行此操作', 'danger')
        return redirect(url_for('main.index'))
    
    payment = Payment.query.get_or_404(payment_id)
    
    if payment.status != 'pending':
        flash('该费用状态不允许支付', 'warning')
        return redirect(url_for('billing.detail', payment_id=payment_id))
    
    payment_method = request.form.get('payment_method')
    transaction_id = request.form.get('transaction_id')
    
    payment.status = 'paid'
    payment.payment_method = payment_method or payment.payment_method
    payment.transaction_id = transaction_id
    payment.paid_at = datetime.utcnow()
    
    if payment.hospitalization_id:
        hospitalization = Hospitalization.query.get(payment.hospitalization_id)
        if hospitalization:
            hospitalization.paid_amount += payment.amount
    
    db.session.commit()
    
    flash('支付成功', 'success')
    return redirect(url_for('billing.detail', payment_id=payment_id))

@billing.route('/<int:payment_id>/cancel', methods=['POST'])
@login_required
def cancel(payment_id):
    if current_user.role not in ['admin', 'doctor']:
        flash('您没有权限执行此操作', 'danger')
        return redirect(url_for('main.index'))
    
    payment = Payment.query.get_or_404(payment_id)
    
    if payment.status == 'paid':
        flash('已支付的费用不能取消', 'warning')
        return redirect(url_for('billing.detail', payment_id=payment_id))
    
    payment.status = 'cancelled'
    db.session.commit()
    
    flash('费用已取消', 'success')
    return redirect(url_for('billing.index'))

@billing.route('/statistics')
@login_required
def statistics():
    if current_user.role not in ['admin', 'doctor']:
        flash('您没有权限访问此页面', 'danger')
        return redirect(url_for('main.index'))
    
    today = date.today()
    
    today_payments = Payment.query.filter(
        db.func.date(Payment.created_at) == today,
        Payment.status == 'paid'
    ).all()
    
    today_amount = sum(p.amount for p in today_payments)
    today_count = len(today_payments)
    
    this_month_start = date(today.year, today.month, 1)
    this_month_payments = Payment.query.filter(
        Payment.created_at >= this_month_start,
        Payment.status == 'paid'
    ).all()
    
    this_month_amount = sum(p.amount for p in this_month_payments)
    this_month_count = len(this_month_payments)
    
    pending_payments = Payment.query.filter_by(status='pending').count()
    
    payment_types = db.session.query(
        Payment.payment_type,
        db.func.count(Payment.id),
        db.func.sum(Payment.amount)
    ).filter(
        Payment.status == 'paid'
    ).group_by(Payment.payment_type).all()
    
    return render_template('billing/statistics.html',
                          today_amount=today_amount,
                          today_count=today_count,
                          this_month_amount=this_month_amount,
                          this_month_count=this_month_count,
                          pending_payments=pending_payments,
                          payment_types=payment_types)

@billing.route('/patient/<int:patient_id>')
@login_required
def patient_billing(patient_id):
    if current_user.role not in ['admin', 'doctor']:
        flash('您没有权限访问此页面', 'danger')
        return redirect(url_for('main.index'))
    
    patient = Patient.query.get_or_404(patient_id)
    page = request.args.get('page', 1, type=int)
    
    payments_pagination = Payment.query.filter_by(
        patient_id=patient_id
    ).order_by(
        Payment.created_at.desc()
    ).paginate(page=page, per_page=20, error_out=False)
    
    total_amount = db.session.query(
        db.func.sum(Payment.amount)
    ).filter(
        Payment.patient_id == patient_id,
        Payment.status == 'paid'
    ).scalar() or 0
    
    pending_amount = db.session.query(
        db.func.sum(Payment.amount)
    ).filter(
        Payment.patient_id == patient_id,
        Payment.status == 'pending'
    ).scalar() or 0
    
    return render_template('billing/patient_billing.html',
                          patient=patient,
                          payments=payments_pagination.items,
                          pagination=payments_pagination,
                          total_amount=total_amount,
                          pending_amount=pending_amount)
