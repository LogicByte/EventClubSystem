# auth.py
# Rahman: student account creation, authentication, sessions, and logout.
from flask import render_template
from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from werkzeug.security import generate_password_hash, check_password_hash
from models import db, Student

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/signup', methods=['GET', 'POST'])
def signup():
    # Create a student account after checking that the email is not already used.
    if request.method == 'POST':
        email = request.form.get('email')  # Read the student's email.
        name = request.form.get('name')  # Read the student's name.
        password = request.form.get('password')  # Read the password before hashing it.
        department = request.form.get('department')  # Read the academic department.
        phone = request.form.get('phone')  # Read the contact number.

        # Check if user already exists
        existing_user = Student.query.filter_by(email=email).first()  # Find an existing account.
        if existing_user:
            flash('Email address already exists. Please login.', 'danger')
            return redirect(url_for('auth.login'))

        # Hash the password
        hashed_pw = generate_password_hash(password, method='pbkdf2:sha256')  # Protect the password.

        # Create new student
        new_student = Student(
            email=email,
            name=name,
            password_hash=hashed_pw,
            department=department,
            phone=phone
        )
        db.session.add(new_student)  # Put the new student into the transaction.
        db.session.commit()  # Save the account in the database.

        flash('Account created successfully! Please login.', 'success')
        return redirect(url_for('auth.login'))

    return render_template('signup.html')

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    # Verify credentials and save the logged-in student's ID in the session.
    if request.method == 'POST':
        email = request.form.get('email')  # Read the login email.
        password = request.form.get('password')  # Read the login password.

        student = Student.query.filter_by(email=email).first()  # Find the matching account.

        if student and check_password_hash(student.password_hash, password):
            # Login successful, store in session
            session['student_id'] = student.student_id  # Remember who is logged in.
            session['student_name'] = student.name  # Show the name in navigation.
            flash('Login successful!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid email or password.', 'danger')

    return render_template('login.html')

@auth_bp.route('/logout')
def logout():
    # Remove all login information from the current browser session.
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('auth.login'))