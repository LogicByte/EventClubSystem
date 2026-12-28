
from flask import Flask, session, redirect, url_for, flash, render_template, request
from sqlalchemy import create_engine, text
from werkzeug.security import generate_password_hash, check_password_hash
from models import db, Student, Club, ClubMembership, CurrentStudent, Alumni, Event, Registration, Feedback, Sponsorship, Venue
from auth import auth_bp
from routes.events import events_bp
from routes.registrations import registrations_bp
from routes.clubs import clubs_bp
from routes.sponsors import sponsors_bp
from routes.feedback import feedback_bp
from utils import interface_for, is_system_admin, system_admin_required
import os

app = Flask(__name__)

DEFAULT_DB_NAME = 'event_club_db'


def get_default_database_url():
    #  choose the configured MySQL connection, with SQLite as a local fallback.
    configured = os.getenv('DATABASE_URL')  # Read a database URL supplied by the user.
    if configured:
        return configured

    try:
        engine = create_engine('mysql+pymysql://root:@localhost')  # Try the default XAMPP MySQL server.
        with engine.connect() as conn:
            conn.execute(text('SELECT 1'))  # Confirm that MySQL is reachable.
        return f'mysql+pymysql://root:@localhost/{DEFAULT_DB_NAME}'
    except Exception:
        return 'sqlite:///event_club.db'


app.config['SQLALCHEMY_DATABASE_URI'] = get_default_database_url()  # Select the database connection.
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False  # Disable unnecessary change tracking.
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'dev-only-change-this-key')  # Sign user sessions.

# Initialize Database
db.init_app(app)


def ensure_database_exists():
    # Shared database setup: create the MySQL database when it does not exist.
    db_url = app.config['SQLALCHEMY_DATABASE_URI']  # Read the active database URL.
    if db_url.startswith('sqlite'):
        return

    if db_url.endswith('/' + DEFAULT_DB_NAME):
        base_url = db_url.rsplit('/', 1)[0]
    else:
        base_url = db_url

    try:
        engine = create_engine(base_url)
        with engine.begin() as conn:
            conn.execute(text(f"CREATE DATABASE IF NOT EXISTS `{DEFAULT_DB_NAME}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"))  # Create the database if needed.
    except Exception:
        pass


def seed_demo_accounts():
    # Shared demo setup: create accounts used to test all three interfaces.
    with app.app_context():
        # Create standard venues so the event form always has selectable choices.
        demo_venues = [
            ('Test Innovation Hall', '1', 'T101'),
            ('Test Science Lab', '2', 'T202'),
        ]
        for location, floor, auditorium_no in demo_venues:
            if not Venue.query.filter_by(location=location, auditorium_no=auditorium_no).first():
                db.session.add(Venue(location=location, floor=floor, auditorium_no=auditorium_no))
        db.session.flush()

        tech_club = Club.query.filter_by(club_name='Test Technology Club').first()
        if tech_club is None:
            tech_club = Club(club_name='Test Technology Club', club_category='Technology')
            db.session.add(tech_club)
            db.session.flush()

        arts_club = Club.query.filter_by(club_name='Test Arts Collective').first()
        if arts_club is None:
            arts_club = Club(club_name='Test Arts Collective', club_category='Arts & Culture')
            db.session.add(arts_club)
            db.session.flush()

        accounts = [
            ('systemadmin@university.edu', 'System Administrator', 'systemadmin1234', 'Administration', '0000000009', tech_club, 'system_admin', 100),
            ('manager@university.edu', 'Club Manager', 'manager1234', 'Information Systems', '0000000001', tech_club, 'admin', 95),
            ('demo@university.edu', 'Demo Student', 'demo1234', 'Computer Science', '0000000000', tech_club, 'organizer', 88),
            ('member@university.edu', 'Test Member', 'member1234', 'Business', '0000000002', tech_club, 'member', 76),
            ('waitlisted@university.edu', 'Waitlisted Student', 'wait1234', 'Design', '0000000003', arts_club, 'member', 81),
        ]

        for email, name, password, department, phone, club, role, score in accounts:
            student = Student.query.filter_by(email=email).first()
            if student is None:
                student = Student(
                    email=email,
                    name=name,
                    department=department,
                    phone=phone,
                    password_hash=generate_password_hash(password, method='pbkdf2:sha256'),
                )
                db.session.add(student)
                db.session.flush()
            else:
                student.name = name
                student.department = department
                student.phone = phone
                student.password_hash = generate_password_hash(password, method='pbkdf2:sha256')

            membership = ClubMembership.query.filter_by(student_id=student.student_id, club_id=club.club_id).first()
            if membership is None:
                membership = ClubMembership(
                    student_id=student.student_id,
                    club_id=club.club_id,
                    role=role,
                    performance_score=score,
                )
                db.session.add(membership)
            else:
                membership.role = role
                membership.performance_score = score

        db.session.commit()


# Shared route setup: connect each feature module to the Flask application.
app.register_blueprint(auth_bp)
app.register_blueprint(events_bp)
app.register_blueprint(registrations_bp)
app.register_blueprint(clubs_bp)
app.register_blueprint(sponsors_bp)
app.register_blueprint(feedback_bp)


@app.context_processor
def inject_interface_context():
    # Shared role handling: make interface information available to every page.
    student_id = session.get('student_id')
    return {
        'current_interface': interface_for(student_id) if student_id else None,
        'is_system_admin': is_system_admin(student_id),
    }

ensure_database_exists()
with app.app_context():
    db.create_all()
    seed_demo_accounts()

@app.route('/')
def index():
    # Show the public home page.
    return render_template('home.html')

@app.route('/dashboard')
def dashboard():
    #  show the signed-in student's profile and club memberships.
    if 'student_id' not in session:
        flash('Please log in to view your dashboard.', 'warning')
        return redirect(url_for('auth.login'))

    student = Student.query.get_or_404(session['student_id'])  # Load only the logged-in student.
    memberships = db.session.query(ClubMembership, Club).join(
        Club, Club.club_id == ClubMembership.club_id
    ).filter(ClubMembership.student_id == student.student_id).order_by(Club.club_name.asc()).all()

    club_roles = []
    for membership, club in memberships:
        role = (membership.role or 'member').lower()
        club_roles.append({
            'club_name': club.club_name,
            'club_category': club.club_category,
            'role': role,
            'performance_score': membership.performance_score,
        })
    primary_role = interface_for(student.student_id)

    return render_template(
        'dashboard.html',
        student=student,
        memberships=club_roles,
        primary_role=primary_role,
    )


@app.route('/profile', methods=['GET', 'POST'])
def profile():
    #  update the user's own student, subtype, and password information.
    if 'student_id' not in session:
        return redirect(url_for('auth.login'))
    student = Student.query.get_or_404(session['student_id'])
    current = CurrentStudent.query.get(student.student_id)
    alumni = Alumni.query.get(student.student_id)
    if request.method == 'POST':
        student.name = request.form.get('name', '').strip()  # Update the student's name.
        student.department = request.form.get('department', '').strip()  # Update the department.
        student.phone = request.form.get('phone', '').strip()  # Update the phone number.
        current_password = request.form.get('current_password', '')
        new_password = request.form.get('new_password', '')
        confirm_password = request.form.get('confirm_password', '')
        if new_password:
            if not check_password_hash(student.password_hash, current_password):
                flash('Current password is incorrect.', 'danger')
                return redirect(url_for('profile'))
            if len(new_password) < 8 or new_password != confirm_password:
                flash('New passwords must match and contain at least 8 characters.', 'danger')
                return redirect(url_for('profile'))
            student.password_hash = generate_password_hash(new_password, method='pbkdf2:sha256')  # Store only a secure hash.
        subtype = request.form.get('subtype', 'current')
        if subtype == 'alumni':
            current = None
            Alumni.query.get(student.student_id) or db.session.add(Alumni(student_id=student.student_id))
            CurrentStudent.query.filter_by(student_id=student.student_id).delete()
            alumni = Alumni.query.get(student.student_id)
            alumni.passing_year = request.form.get('passing_year') or None
            alumni.current_organization = request.form.get('current_organization', '').strip()
            alumni.contact_no = request.form.get('contact_no', '').strip()
        else:
            alumni = None
            Alumni.query.filter_by(student_id=student.student_id).delete()
            current = CurrentStudent.query.get(student.student_id) or CurrentStudent(student_id=student.student_id)
            current.current_semester = request.form.get('current_semester') or None
            current.program = request.form.get('program', '').strip()
            db.session.add(current)
        db.session.commit()
        flash('Profile updated successfully.', 'success')
        return redirect(url_for('profile'))
    return render_template('profile.html', student=student, current=current, alumni=alumni)


@app.route('/admin')
@system_admin_required
def admin_dashboard():
    # : show cross-club totals to system administrators only.
    return render_template(
        'admin_dashboard.html',
        students=Student.query.count(), clubs=Club.query.count(), events=Event.query.count(),
        registrations=Registration.query.count(), feedback=Feedback.query.count(),
        sponsorship_total=db.session.query(db.func.coalesce(db.func.sum(Sponsorship.sponsorship_amount), 0)).scalar(),
    )


@app.route('/reports')
def reports():
    # : build reports for one managed club or for all clubs as system admin.
    if 'student_id' not in session:
        return redirect(url_for('auth.login'))
    student_id = session['student_id']
    club_id = request.args.get('club_id', type=int)
    if not is_system_admin(student_id):
        managed = [membership.club_id for membership in ClubMembership.query.filter_by(student_id=student_id).all()
                   if membership.role in ('admin', 'organizer')]
        if club_id not in managed:
            club_id = managed[0] if managed else None
        if club_id is None:
            return 'Forbidden', 403
    event_query = Event.query
    if club_id:
        event_query = event_query.filter_by(club_id=club_id)
    events = event_query.all()
    event_ids = [event.event_id for event in events]  # Limit related data to these events.
    registrations = Registration.query.filter(Registration.event_id.in_(event_ids)).all() if event_ids else []
    feedback = Feedback.query.filter(Feedback.event_id.in_(event_ids)).all() if event_ids else []
    sponsorships = Sponsorship.query.filter(Sponsorship.event_id.in_(event_ids)).all() if event_ids else []
    return render_template('reports.html', events=events, registrations=registrations,
                           feedback=feedback, sponsorships=sponsorships, club_id=club_id)

if __name__ == '__main__':
    app.run(debug=os.getenv('FLASK_DEBUG', '0') == '1', port=5000)