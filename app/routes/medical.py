from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from app import db
from app.models import Doctor, Examination, Report, MedicalRecord
from datetime import datetime, date

medical = Blueprint('medical', __name__)

@medical.route('/examinations')
@login_required
def examinations():
    if current_user.role not in ['doctor', 'admin']:
        flash('您没有权限访问此页面', 'danger')
        return redirect(url_for('main.index'))
    
    page = request.args.get('page', 1, type=int)
    status = request.args.get('status', 'all')
    
    query = Examination.query
    
    if current_user.role == 'doctor':
        doctor = Doctor.query.filter_by(user_id=current_user.id).first()
        if doctor:
            query = query.filter_by(doctor_id=doctor.id)
    
    if status != 'all':
        query = query.filter_by(status=status)
    
    exams_pagination = query.order_by(
        Examination.exam_date.desc()
    ).paginate(page=page, per_page=20, error_out=False)
    
    return render_template('medical/examinations.html',
                          examinations=exams_pagination.items,
                          pagination=exams_pagination,
                          current_status=status)

@medical.route('/examinations/<int:exam_id>')
@login_required
def examination_detail(exam_id):
    if current_user.role not in ['doctor', 'admin']:
        flash('您没有权限访问此页面', 'danger')
        return redirect(url_for('main.index'))
    
    exam = Examination.query.get_or_404(exam_id)
    report = Report.query.filter_by(examination_id=exam_id).first()
    
    return render_template('medical/examination_detail.html',
                          examination=exam,
                          report=report)

@medical.route('/examinations/<int:exam_id>/update_status', methods=['POST'])
@login_required
def update_examination_status(exam_id):
    if current_user.role not in ['doctor', 'admin']:
        flash('您没有权限执行此操作', 'danger')
        return redirect(url_for('main.index'))
    
    exam = Examination.query.get_or_404(exam_id)
    status = request.form.get('status')
    
    valid_statuses = ['pending', 'in_progress', 'completed', 'cancelled']
    if status not in valid_statuses:
        flash('无效的状态', 'danger')
        return redirect(url_for('medical.examination_detail', exam_id=exam_id))
    
    exam.status = status
    db.session.commit()
    
    flash('检查状态已更新', 'success')
    return redirect(url_for('medical.examination_detail', exam_id=exam_id))

@medical.route('/reports/create/<int:exam_id>', methods=['GET', 'POST'])
@login_required
def create_report(exam_id):
    if current_user.role not in ['doctor', 'admin']:
        flash('您没有权限访问此页面', 'danger')
        return redirect(url_for('main.index'))
    
    exam = Examination.query.get_or_404(exam_id)
    
    existing_report = Report.query.filter_by(examination_id=exam_id).first()
    if existing_report:
        flash('该检查已有报告', 'warning')
        return redirect(url_for('medical.edit_report', report_id=existing_report.id))
    
    if request.method == 'POST':
        report = Report(
            examination_id=exam_id,
            patient_id=exam.patient_id,
            report_date=date.today(),
            technician=request.form.get('technician'),
            reviewer=request.form.get('reviewer'),
            findings=request.form.get('findings'),
            impression=request.form.get('impression'),
            recommendations=request.form.get('recommendations'),
            status='draft'
        )
        report.report_number = report.generate_report_number()
        
        report_time_str = request.form.get('report_time')
        if report_time_str:
            try:
                report.report_time = datetime.strptime(report_time_str, '%H:%M').time()
            except:
                pass
        
        db.session.add(report)
        db.session.commit()
        
        flash('报告创建成功', 'success')
        return redirect(url_for('medical.edit_report', report_id=report.id))
    
    return render_template('medical/create_report.html', examination=exam)

@medical.route('/reports/<int:report_id>/edit', methods=['GET', 'POST'])
@login_required
def edit_report(report_id):
    if current_user.role not in ['doctor', 'admin']:
        flash('您没有权限访问此页面', 'danger')
        return redirect(url_for('main.index'))
    
    report = Report.query.get_or_404(report_id)
    
    if report.status == 'completed':
        flash('该报告已完成，不能修改', 'warning')
        return redirect(url_for('medical.report_detail', report_id=report_id))
    
    if request.method == 'POST':
        report.technician = request.form.get('technician', report.technician)
        report.reviewer = request.form.get('reviewer', report.reviewer)
        report.findings = request.form.get('findings', report.findings)
        report.impression = request.form.get('impression', report.impression)
        report.recommendations = request.form.get('recommendations', report.recommendations)
        
        report_time_str = request.form.get('report_time')
        if report_time_str:
            try:
                report.report_time = datetime.strptime(report_time_str, '%H:%M').time()
            except:
                pass
        
        action = request.form.get('action')
        if action == 'complete':
            report.status = 'completed'
            if report.examination:
                report.examination.status = 'completed'
            flash('报告已完成并发布', 'success')
        else:
            flash('报告已更新', 'success')
        
        db.session.commit()
        return redirect(url_for('medical.report_detail', report_id=report_id))
    
    return render_template('medical/edit_report.html', report=report)

@medical.route('/reports/<int:report_id>')
@login_required
def report_detail(report_id):
    if current_user.role not in ['doctor', 'admin']:
        flash('您没有权限访问此页面', 'danger')
        return redirect(url_for('main.index'))
    
    report = Report.query.get_or_404(report_id)
    exam = Examination.query.get(report.examination_id)
    
    return render_template('medical/report_detail.html', report=report, examination=exam)

@medical.route('/reports')
@login_required
def reports():
    if current_user.role not in ['doctor', 'admin']:
        flash('您没有权限访问此页面', 'danger')
        return redirect(url_for('main.index'))
    
    page = request.args.get('page', 1, type=int)
    status = request.args.get('status', 'all')
    
    query = Report.query
    
    if status != 'all':
        query = query.filter_by(status=status)
    
    reports_pagination = query.order_by(
        Report.report_date.desc()
    ).paginate(page=page, per_page=20, error_out=False)
    
    return render_template('medical/reports.html',
                          reports=reports_pagination.items,
                          pagination=reports_pagination,
                          current_status=status)
