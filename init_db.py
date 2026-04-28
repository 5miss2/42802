import os
import sys
from datetime import date, datetime, timedelta
from werkzeug.security import generate_password_hash

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import create_app, db
from app.models import (
    User, Department, Doctor, Patient, Schedule, Appointment,
    MedicalRecord, Medication, Prescription, PrescriptionItem,
    Examination, Report, Payment, Bed, Hospitalization
)

app = create_app()

with app.app_context():
    print("正在创建数据库...")
    db.create_all()
    print("数据库创建完成！")
    
    print("\n正在初始化科室数据...")
    if not Department.query.first():
        departments = [
            Department(name='内科', description='内科学：主要诊疗呼吸、循环、消化、泌尿等系统疾病', floor=1),
            Department(name='外科', description='外科学：主要诊疗创伤、肿瘤、畸形等需要手术治疗的疾病', floor=2),
            Department(name='儿科', description='儿科学：儿童疾病诊断与治疗', floor=3),
            Department(name='妇产科', description='妇产科学：妇科疾病及产科服务', floor=4),
            Department(name='眼科', description='眼科学：眼部疾病诊断与治疗', floor=5),
            Department(name='耳鼻喉科', description='耳鼻咽喉科学：耳、鼻、喉疾病诊断与治疗', floor=5),
            Department(name='口腔科', description='口腔医学：口腔疾病诊断与治疗', floor=6),
            Department(name='皮肤科', description='皮肤病与性病学：皮肤疾病诊断与治疗', floor=6),
            Department(name='精神科', description='精神病学：精神疾病诊断与治疗', floor=7),
            Department(name='急诊科', description='急诊医学：危急重症救治', floor=1),
            Department(name='中医科', description='中医学：中医诊断与治疗', floor=8),
            Department(name='康复科', description='康复医学：康复训练与治疗', floor=8),
        ]
        db.session.add_all(departments)
        db.session.commit()
        print(f"已添加 {len(departments)} 个科室")
    else:
        print("科室数据已存在")
    
    print("\n正在创建管理员账户...")
    if not User.query.filter_by(username='admin').first():
        admin = User(
            username='admin',
            email='admin@hospital.com',
            password_hash=generate_password_hash('admin123'),
            role='admin',
            is_active=True
        )
        db.session.add(admin)
        db.session.commit()
        print("管理员账户已创建: admin / admin123")
    else:
        print("管理员账户已存在")
    
    print("\n正在创建测试医生账户...")
    internal_dept = Department.query.filter_by(name='内科').first()
    surgery_dept = Department.query.filter_by(name='外科').first()
    
    if not User.query.filter_by(username='doctor1').first():
        doctor_user1 = User(
            username='doctor1',
            email='doctor1@hospital.com',
            password_hash=generate_password_hash('doctor123'),
            role='doctor',
            is_active=True
        )
        db.session.add(doctor_user1)
        db.session.flush()
        
        doctor1 = Doctor(
            user_id=doctor_user1.id,
            department_id=internal_dept.id if internal_dept else 1,
            name='张医生',
            gender='男',
            birthday=date(1978, 5, 15),
            phone='13800138001',
            title='主任医师',
            specialty='心血管内科',
            introduction='毕业于北京医科大学，从事心血管内科临床工作20余年，擅长冠心病、高血压、心律失常等疾病的诊断与治疗。',
            consultation_fee=50.0
        )
        db.session.add(doctor1)
        db.session.commit()
        print("医生账户已创建: doctor1 / doctor123 (张医生 - 心内科)")
    
    if not User.query.filter_by(username='doctor2').first():
        doctor_user2 = User(
            username='doctor2',
            email='doctor2@hospital.com',
            password_hash=generate_password_hash('doctor123'),
            role='doctor',
            is_active=True
        )
        db.session.add(doctor_user2)
        db.session.flush()
        
        doctor2 = Doctor(
            user_id=doctor_user2.id,
            department_id=surgery_dept.id if surgery_dept else 2,
            name='李医生',
            gender='女',
            birthday=date(1982, 8, 20),
            phone='13800138002',
            title='副主任医师',
            specialty='普外科',
            introduction='擅长普外科常见疾病的诊断与治疗，尤其在胃肠外科、疝外科方面有丰富经验。',
            consultation_fee=40.0
        )
        db.session.add(doctor2)
        db.session.commit()
        print("医生账户已创建: doctor2 / doctor123 (李医生 - 普外科)")
    
    print("\n正在创建测试患者账户...")
    if not User.query.filter_by(username='patient1').first():
        patient_user1 = User(
            username='patient1',
            email='patient1@hospital.com',
            password_hash=generate_password_hash('patient123'),
            role='patient',
            is_active=True
        )
        db.session.add(patient_user1)
        db.session.flush()
        
        patient1 = Patient(
            user_id=patient_user1.id,
            name='王小明',
            gender='男',
            birthday=date(1990, 3, 10),
            id_card='110101199003101234',
            phone='13900139001',
            address='北京市朝阳区某某小区123号',
            emergency_contact='王建国',
            emergency_phone='13900139002',
            blood_type='A型',
            allergy_history='青霉素过敏',
            past_history='无'
        )
        patient1.patient_number = patient1.generate_patient_number()
        db.session.add(patient1)
        db.session.commit()
        print("患者账户已创建: patient1 / patient123 (王小明)")
    
    print("\n正在创建药品数据...")
    if not Medication.query.first():
        medications = [
            Medication(
                code='MED001',
                name='阿莫西林胶囊',
                generic_name='阿莫西林',
                category='抗生素',
                manufacturer='某制药厂',
                unit='盒',
                price=25.50,
                stock_quantity=100,
                minimum_stock=20,
                usage_instructions='口服，一次0.5g，一日3次',
                side_effects='可能有恶心、呕吐、腹泻等胃肠道反应',
                contraindications='青霉素过敏者禁用',
                is_prescription=True
            ),
            Medication(
                code='MED002',
                name='布洛芬缓释胶囊',
                generic_name='布洛芬',
                category='解热镇痛药',
                manufacturer='某制药厂',
                unit='盒',
                price=18.80,
                stock_quantity=150,
                minimum_stock=30,
                usage_instructions='口服，一次300mg，一日2次',
                side_effects='可能有胃肠道不适、头痛等',
                contraindications='对非甾体抗炎药过敏者禁用',
                is_prescription=False
            ),
            Medication(
                code='MED003',
                name='硝苯地平缓释片',
                generic_name='硝苯地平',
                category='心血管用药',
                manufacturer='某制药厂',
                unit='盒',
                price=35.00,
                stock_quantity=80,
                minimum_stock=20,
                usage_instructions='口服，一次20mg，一日1-2次',
                side_effects='可能有头痛、面部潮红、下肢水肿等',
                contraindications='对硝苯地平过敏者禁用',
                is_prescription=True
            ),
            Medication(
                code='MED004',
                name='奥美拉唑肠溶胶囊',
                generic_name='奥美拉唑',
                category='消化系统用药',
                manufacturer='某制药厂',
                unit='盒',
                price=42.00,
                stock_quantity=120,
                minimum_stock=25,
                usage_instructions='口服，一次20mg，一日1-2次',
                side_effects='可能有头痛、腹泻、恶心等',
                contraindications='对奥美拉唑过敏者禁用',
                is_prescription=True
            ),
            Medication(
                code='MED005',
                name='氯雷他定片',
                generic_name='氯雷他定',
                category='抗过敏药',
                manufacturer='某制药厂',
                unit='盒',
                price=28.00,
                stock_quantity=200,
                minimum_stock=40,
                usage_instructions='口服，一次10mg，一日1次',
                side_effects='可能有乏力、头痛、嗜睡等',
                contraindications='对氯雷他定过敏者禁用',
                is_prescription=False
            ),
        ]
        db.session.add_all(medications)
        db.session.commit()
        print(f"已添加 {len(medications)} 种药品")
    else:
        print("药品数据已存在")
    
    print("\n正在创建床位数据...")
    if not Bed.query.first():
        beds = []
        bed_types = ['普通病床', '高级病床', 'ICU病床']
        departments = Department.query.all()
        
        for dept in departments[:5]:
            for i in range(1, 5):
                beds.append(Bed(
                    bed_number=f"{dept.name[:2]}{i:03d}",
                    department=dept.name,
                    ward=f"{dept.name}病房",
                    room_number=f"{i//2 + 101}",
                    bed_type=bed_types[i % 3],
                    daily_rate=100.0 if bed_types[i % 3] == '普通病床' else 200.0 if bed_types[i % 3] == '高级病床' else 500.0,
                    status='available'
                ))
        
        db.session.add_all(beds)
        db.session.commit()
        print(f"已添加 {len(beds)} 个床位")
    else:
        print("床位数据已存在")
    
    print("\n正在创建医生排班数据...")
    doctor1 = Doctor.query.filter_by(name='张医生').first()
    doctor2 = Doctor.query.filter_by(name='李医生').first()
    
    if doctor1 and not Schedule.query.filter_by(doctor_id=doctor1.id).first():
        today = date.today()
        time_slots = ['上午', '下午']
        
        for i in range(7):
            schedule_date = today + timedelta(days=i)
            for slot in time_slots:
                schedule = Schedule(
                    doctor_id=doctor1.id,
                    schedule_date=schedule_date,
                    time_slot=slot,
                    max_patients=20,
                    booked_patients=0,
                    status='available'
                )
                db.session.add(schedule)
        
        db.session.commit()
        print(f"已为张医生创建7天排班")
    
    if doctor2 and not Schedule.query.filter_by(doctor_id=doctor2.id).first():
        today = date.today()
        time_slots = ['上午', '下午']
        
        for i in range(7):
            schedule_date = today + timedelta(days=i)
            for slot in time_slots:
                schedule = Schedule(
                    doctor_id=doctor2.id,
                    schedule_date=schedule_date,
                    time_slot=slot,
                    max_patients=15,
                    booked_patients=0,
                    status='available'
                )
                db.session.add(schedule)
        
        db.session.commit()
        print(f"已为李医生创建7天排班")
    
    print("\n" + "="*50)
    print("数据库初始化完成！")
    print("="*50)
    print("\n测试账户信息:")
    print("  管理员: admin / admin123")
    print("  医生:   doctor1 / doctor123 (张医生)")
    print("          doctor2 / doctor123 (李医生)")
    print("  患者:   patient1 / patient123 (王小明)")
    print("\n访问地址: http://localhost:5000")
