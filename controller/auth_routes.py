# controller/auth_routes.py

from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from controller.models import User, db

auth_bp = Blueprint('auth', __name__)

# -------------------- LOGIN -------------------- #
@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'GET':
        if session.get('email'):
            flash('You are already logged in.', 'info')
            return redirect(url_for('main.home'))
        return render_template('login.html', context={'role': session.get('role', 'guest')})

    email = request.form.get('email')
    password = request.form.get('password')

    if not email or not password:
        flash('Both email and password must be provided.', 'danger')
        return redirect(url_for('auth.login'))

    user = User.query.filter_by(email=email).first()

    if not user:
        flash('Account not found.', 'danger')
        return redirect(url_for('auth.login'))

    if user.password != password:
        flash('Password does not match.', 'danger')
        return redirect(url_for('auth.login'))

    session['email'] = user.email
    session['role'] = user.role

    flash('Welcome back!', 'success')
    return redirect(url_for('main.home'))


# -------------------- LOGOUT -------------------- #
@auth_bp.route('/logout')
def logout():
    if 'email' not in session:
        flash('You are not currently logged in.', 'warning')
        return redirect(url_for('auth.login'))

    session.clear()
    flash('You have successfully logged out.', 'success')
    return redirect(url_for('auth.login'))


# -------------------- REGISTER -------------------- #
@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'GET':
        if session.get('email'):
            flash('Please logout before registering a new account.', 'info')
            return redirect(url_for('auth_home'))
        return render_template('register.html')

    name = request.form.get('name')
    email = request.form.get('email')
    address = request.form.get('address')
    pincode = request.form.get('pincode')
    password = request.form.get('password')
    confirm_password = request.form.get('password2')

    if not all([name, email, password, confirm_password]):
        flash('All required fields must be filled.', 'danger')
        return redirect(url_for('auth.register'))

    if password != confirm_password:
        flash('Passwords do not match.', 'danger')
        return redirect(url_for('auth.register'))

    if User.query.filter_by(email=email).first():
        flash('An account with this email already exists.', 'danger')
        return redirect(url_for('auth.register'))

    new_user = User(
        name=name,
        email=email,
        address=address,
        pincode=pincode,
        password=password,
        role='user'
    )

    db.session.add(new_user)
    db.session.commit()

    flash('Account created! Please log in.', 'success')
    return redirect(url_for('auth.login'))
