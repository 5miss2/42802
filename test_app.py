import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import create_app

app = create_app()

print("=" * 60)
print("医院挂号系统 - 应用测试")
print("=" * 60)

print("\n1. 检查应用配置...")
print(f"   - 应用名称: {app.name}")
print(f"   - 调试模式: {app.debug}")
print(f"   - 数据库URI: {app.config['SQLALCHEMY_DATABASE_URI']}")

print("\n2. 检查注册的蓝图...")
for name, blueprint in app.blueprints.items():
    print(f"   - {name}: {blueprint.import_name}")

print("\n3. 检查路由...")
routes = []
for rule in app.url_map.iter_rules():
    if not rule.endpoint.startswith('static'):
        routes.append(f"   - {rule.endpoint}: {rule}")
routes.sort()
for route in routes:
    print(route)

print("\n4. 测试应用上下文...")
with app.app_context():
    from app import db
    from app.models import User, Department, Doctor
    
    print("   - 数据库连接正常")
    
    users = User.query.all()
    print(f"   - 用户数量: {len(users)}")
    
    departments = Department.query.all()
    print(f"   - 科室数量: {len(departments)}")
    
    doctors = Doctor.query.all()
    print(f"   - 医生数量: {len(doctors)}")

print("\n" + "=" * 60)
print("应用测试完成！")
print("=" * 60)
print("\n可用的测试账户:")
print("  - 管理员: admin / admin123")
print("  - 医生: doctor1 / doctor123, doctor2 / doctor123")
print("  - 患者: patient1 / patient123")
print("\n启动命令: python run.py")
print("访问地址: http://127.0.0.1:5000")
