# add_admin.py
import os
from app import app
from models import db, User

with app.app_context():
    # 确保数据库和文件夹存在
    os.makedirs('instance', exist_ok=True)
    db.create_all()

    # 获取新管理员的用户名和密码
    admin_username = input("请输入要添加的管理员用户名: ")
    admin_password = input("请输入要添加的管理员密码: ")

    # 检查用户名是否已被占用
    existing_user = User.query.filter_by(username=admin_username).first()
    if existing_user:
        print(f"错误：用户名 '{admin_username}' 已被占用。")
    else:
        # 创建新管理员
        new_admin = User(username=admin_username, is_admin=True)
        new_admin.set_password(admin_password)
        
        db.session.add(new_admin)
        db.session.commit()
        print(f"管理员 '{admin_username}' 添加成功！")
