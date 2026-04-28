from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from app import db
from app.models import Medication, Prescription, PrescriptionItem
from datetime import datetime, date

pharmacy = Blueprint('pharmacy', __name__)

@pharmacy.route('/medications')
@login_required
def medications():
    if current_user.role not in ['admin', 'doctor']:
        flash('您没有权限访问此页面', 'danger')
        return redirect(url_for('main.index'))
    
    page = request.args.get('page', 1, type=int)
    category = request.args.get('category', 'all')
    search = request.args.get('search', '')
    
    query = Medication.query
    
    if category != 'all':
        query = query.filter_by(category=category)
    
    if search:
        query = query.filter(
            db.or_(
                Medication.name.contains(search),
                Medication.generic_name.contains(search),
                Medication.code.contains(search)
            )
        )
    
    meds_pagination = query.order_by(
        Medication.name
    ).paginate(page=page, per_page=20, error_out=False)
    
    categories = db.session.query(Medication.category).distinct().all()
    categories = [c[0] for c in categories if c[0]]
    
    return render_template('pharmacy/medications.html',
                          medications=meds_pagination.items,
                          pagination=meds_pagination,
                          categories=categories,
                          current_category=category,
                          search=search)

@pharmacy.route('/medications/<int:med_id>')
@login_required
def medication_detail(med_id):
    if current_user.role not in ['admin', 'doctor']:
        flash('您没有权限访问此页面', 'danger')
        return redirect(url_for('main.index'))
    
    medication = Medication.query.get_or_404(med_id)
    return render_template('pharmacy/medication_detail.html', medication=medication)

@pharmacy.route('/medications/create', methods=['GET', 'POST'])
@login_required
def create_medication():
    if current_user.role != 'admin':
        flash('您没有权限执行此操作', 'danger')
        return redirect(url_for('main.index'))
    
    if request.method == 'POST':
        code = request.form.get('code')
        name = request.form.get('name')
        category = request.form.get('category')
        manufacturer = request.form.get('manufacturer')
        unit = request.form.get('unit')
        price = request.form.get('price', 0.0, type=float)
        stock_quantity = request.form.get('stock_quantity', 0, type=int)
        minimum_stock = request.form.get('minimum_stock', 10, type=int)
        usage_instructions = request.form.get('usage_instructions')
        side_effects = request.form.get('side_effects')
        contraindications = request.form.get('contraindications')
        is_prescription = request.form.get('is_prescription') == 'on'
        
        if not code or not name:
            flash('药品编码和名称为必填项', 'danger')
            return redirect(url_for('pharmacy.create_medication'))
        
        if Medication.query.filter_by(code=code).first():
            flash('药品编码已存在', 'danger')
            return redirect(url_for('pharmacy.create_medication'))
        
        medication = Medication(
            code=code,
            name=name,
            generic_name=request.form.get('generic_name'),
            category=category,
            manufacturer=manufacturer,
            unit=unit,
            price=price,
            stock_quantity=stock_quantity,
            minimum_stock=minimum_stock,
            usage_instructions=usage_instructions,
            side_effects=side_effects,
            contraindications=contraindications,
            is_prescription=is_prescription
        )
        
        db.session.add(medication)
        db.session.commit()
        
        flash('药品创建成功', 'success')
        return redirect(url_for('pharmacy.medication_detail', med_id=medication.id))
    
    return render_template('pharmacy/create_medication.html')

@pharmacy.route('/medications/<int:med_id>/edit', methods=['GET', 'POST'])
@login_required
def edit_medication(med_id):
    if current_user.role != 'admin':
        flash('您没有权限执行此操作', 'danger')
        return redirect(url_for('main.index'))
    
    medication = Medication.query.get_or_404(med_id)
    
    if request.method == 'POST':
        code = request.form.get('code')
        
        if not code:
            flash('药品编码为必填项', 'danger')
            return redirect(url_for('pharmacy.edit_medication', med_id=med_id))
        
        existing = Medication.query.filter(
            Medication.code == code,
            Medication.id != med_id
        ).first()
        
        if existing:
            flash('药品编码已存在', 'danger')
            return redirect(url_for('pharmacy.edit_medication', med_id=med_id))
        
        medication.code = code
        medication.name = request.form.get('name', medication.name)
        medication.generic_name = request.form.get('generic_name', medication.generic_name)
        medication.category = request.form.get('category', medication.category)
        medication.manufacturer = request.form.get('manufacturer', medication.manufacturer)
        medication.unit = request.form.get('unit', medication.unit)
        medication.price = request.form.get('price', medication.price, type=float)
        medication.stock_quantity = request.form.get('stock_quantity', medication.stock_quantity, type=int)
        medication.minimum_stock = request.form.get('minimum_stock', medication.minimum_stock, type=int)
        medication.usage_instructions = request.form.get('usage_instructions', medication.usage_instructions)
        medication.side_effects = request.form.get('side_effects', medication.side_effects)
        medication.contraindications = request.form.get('contraindications', medication.contraindications)
        medication.is_prescription = request.form.get('is_prescription') == 'on'
        medication.is_active = request.form.get('is_active') == 'on'
        
        db.session.commit()
        flash('药品信息已更新', 'success')
        return redirect(url_for('pharmacy.medication_detail', med_id=medication.id))
    
    return render_template('pharmacy/edit_medication.html', medication=medication)

@pharmacy.route('/prescriptions')
@login_required
def prescriptions():
    if current_user.role not in ['admin', 'doctor']:
        flash('您没有权限访问此页面', 'danger')
        return redirect(url_for('main.index'))
    
    page = request.args.get('page', 1, type=int)
    status = request.args.get('status', 'all')
    
    query = Prescription.query
    
    if status != 'all':
        query = query.filter_by(status=status)
    
    presc_pagination = query.order_by(
        Prescription.prescription_date.desc()
    ).paginate(page=page, per_page=20, error_out=False)
    
    return render_template('pharmacy/prescriptions.html',
                          prescriptions=presc_pagination.items,
                          pagination=presc_pagination,
                          current_status=status)

@pharmacy.route('/prescriptions/<int:prescription_id>')
@login_required
def prescription_detail(prescription_id):
    if current_user.role not in ['admin', 'doctor']:
        flash('您没有权限访问此页面', 'danger')
        return redirect(url_for('main.index'))
    
    prescription = Prescription.query.get_or_404(prescription_id)
    items = prescription.items.all()
    
    return render_template('pharmacy/prescription_detail.html',
                          prescription=prescription,
                          items=items)

@pharmacy.route('/prescriptions/<int:prescription_id>/dispense', methods=['POST'])
@login_required
def dispense_prescription(prescription_id):
    if current_user.role not in ['admin', 'doctor']:
        flash('您没有权限执行此操作', 'danger')
        return redirect(url_for('main.index'))
    
    prescription = Prescription.query.get_or_404(prescription_id)
    
    if prescription.status not in ['submitted', 'pending']:
        flash('该处方状态不允许发药', 'warning')
        return redirect(url_for('pharmacy.prescription_detail', prescription_id=prescription_id))
    
    items = prescription.items.all()
    for item in items:
        if item.medication.stock_quantity < item.quantity:
            flash(f'药品 {item.medication.name} 库存不足', 'danger')
            return redirect(url_for('pharmacy.prescription_detail', prescription_id=prescription_id))
    
    for item in items:
        item.medication.stock_quantity -= item.quantity
    
    prescription.status = 'dispensed'
    db.session.commit()
    
    flash('处方已发药', 'success')
    return redirect(url_for('pharmacy.prescription_detail', prescription_id=prescription_id))

@pharmacy.route('/prescriptions/<int:prescription_id>/cancel', methods=['POST'])
@login_required
def cancel_prescription(prescription_id):
    if current_user.role not in ['admin', 'doctor']:
        flash('您没有权限执行此操作', 'danger')
        return redirect(url_for('main.index'))
    
    prescription = Prescription.query.get_or_404(prescription_id)
    
    if prescription.status == 'dispensed':
        flash('已发药的处方不能取消', 'warning')
        return redirect(url_for('pharmacy.prescription_detail', prescription_id=prescription_id))
    
    prescription.status = 'cancelled'
    db.session.commit()
    
    flash('处方已取消', 'success')
    return redirect(url_for('pharmacy.prescriptions'))
