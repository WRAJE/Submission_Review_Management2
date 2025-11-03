# app.py
from flask import Flask, render_template, redirect, url_for, flash, request, abort
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from models import db, User, Post
from forms import LoginForm, RegisterForm, PostForm
from datetime import datetime
import os

basedir = os.path.abspath(os.path.dirname(__file__))
app = Flask(__name__)
app.config['SECRET_KEY'] = 'drh090223'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(basedir, 'instance', 'site.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# --- 路由 ---

@app.route("/")
def index():
    # 只显示状态为 'approved' 的稿件
    posts = Post.query.filter_by(status='approved').order_by(Post.date_posted.desc()).all()
    return render_template('index.html', posts=posts)

@app.route("/register", methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    form = RegisterForm()
    if form.validate_on_submit():
        if User.query.filter_by(username=form.username.data).first():
            flash('用户名已存在，请换一个。', 'danger')
            return redirect(url_for('register'))
        
        user = User(username=form.username.data)
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.commit()
        flash('注册成功！请登录。', 'success')
        return redirect(url_for('login'))
    return render_template('register.html', form=form)

@app.route("/login", methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data).first()
        if user and user.check_password(form.password.data):
            login_user(user)
            next_page = request.args.get('next')
            return redirect(next_page) if next_page else redirect(url_for('index'))
        else:
            flash('登录失败，请检查用户名和密码。', 'danger')
    return render_template('login.html', form=form)

@app.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for('index'))

@app.route("/submit", methods=['GET', 'POST'])
@login_required
def submit():
    form = PostForm()
    if form.validate_on_submit():
        # 新提交的稿件状态为 'pending'
        post = Post(title=form.title.data, content=form.content.data, author=current_user, status='pending')
        db.session.add(post)
        db.session.commit()
        flash('你的稿件已提交，等待管理员审核。', 'info')
        return redirect(url_for('index'))
    return render_template('submit.html', form=form)

# --- 管理员路由 ---

@app.route("/admin")
@login_required
def admin():
    if not current_user.is_admin:
        abort(403)
    # 获取所有稿件，按状态和时间排序
    posts = Post.query.order_by(Post.status.asc(), Post.date_posted.desc()).all()
    return render_template('admin.html', posts=posts)

@app.route("/admin/approve/<int:post_id>")
@login_required
def approve_post(post_id):
    if not current_user.is_admin:
        abort(403)
    post = Post.query.get_or_404(post_id)
    post.status = 'approved'
    db.session.commit()
    flash(f'稿件 "{post.title}" 已批准。', 'success')
    return redirect(url_for('admin'))

@app.route("/admin/reject/<int:post_id>")
@login_required
def reject_post(post_id):
    if not current_user.is_admin:
        abort(403)
    post = Post.query.get_or_404(post_id)
    post.status = 'rejected'
    db.session.commit()
    flash(f'稿件 "{post.title}" 已拒绝。', 'warning')
    return redirect(url_for('admin'))

@app.route('/admin/edit_post/<int:post_id>', methods=['GET', 'POST'])
@login_required
def edit_post(post_id):
    if not current_user.is_admin:
        abort(403)
    post = Post.query.get_or_404(post_id)
    form = PostForm(obj=post) # 使用 obj=post 预填充表单
    if form.validate_on_submit():
        post.title = form.title.data
        post.content = form.content.data
        db.session.commit()
        flash('稿件内容已更新。', 'success')
        return redirect(url_for('admin'))
    return render_template('edit_post.html', form=form, title='编辑稿件')

@app.route('/admin/delete_post/<int:post_id>', methods=['POST'])
@login_required
def delete_post(post_id):
    if not current_user.is_admin:
        abort(403)
    post = Post.query.get_or_404(post_id)
    db.session.delete(post)
    db.session.commit()
    flash('稿件已被删除。', 'success')
    return redirect(url_for('admin'))




# 在 app.py 文件的末尾添加这两个函数

@app.route('/admin/users')
@login_required
def admin_users():
    # 确保只有管理员才能访问此页面
    if not current_user.is_admin:
        flash('你没有权限访问此页面。', 'error')
        return redirect(url_for('index'))
    
    # 从数据库获取所有用户
    users = User.query.all()
    return render_template('admin_users.html', users=users)

@app.route('/admin/users/<int:user_id>/delete', methods=['POST'])
@login_required
def delete_user(user_id):
    # 确保只有管理员才能执行此操作
    if not current_user.is_admin:
        flash('你没有权限执行此操作。', 'error')
        return redirect(url_for('index'))
    
    user_to_delete = User.query.get_or_404(user_id)
    
    # 【核心安全检查】防止管理员删除自己
    if user_to_delete.id == current_user.id:
        flash('你不能删除自己的账号！', 'error')
        return redirect(url_for('admin_users'))
    
    username = user_to_delete.username
    db.session.delete(user_to_delete)  # <-- 这一行是删除用户
    db.session.commit()
    
    flash(f'用户 "{username}" 已被成功删除。', 'success')
    
    return redirect(url_for('admin_users'))







if __name__ == '__main__':
    with app.app_context():
        if not os.path.exists('instance'):
            os.makedirs('instance')
        db.create_all()
    app.run(debug=True)
