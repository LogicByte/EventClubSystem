# models.py
# Shared database layer: SQLAlchemy models mirror the MySQL tables.
# Rahman: Student, CurrentStudent, and Alumni. Moon: clubs/events. Singha:
# registrations, sponsors, sponsorships, and feedback.
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

# Initialize SQLAlchemy
db = SQLAlchemy()

# --- 1. STUDENT & SUBTYPES ---
class Student(db.Model):
    # Rahman: stores the main student account and contact information.
    __tablename__ = 'Student'
    student_id = db.Column(db.Integer, primary_key=True, autoincrement=True)  # Unique student ID.
    email = db.Column(db.String(255), unique=True, nullable=False)  # Login email.
    name = db.Column(db.String(255), nullable=False)  # Student's full name.
    department = db.Column(db.String(255))
    phone = db.Column(db.String(50))
    password_hash = db.Column(db.String(255), nullable=False)  # Never store the plain password.
    memberships = db.relationship('ClubMembership', backref='student', cascade='all, delete-orphan')

class CurrentStudent(db.Model):
    # Rahman: stores semester and academic program data for current students.
    __tablename__ = 'Current_Student'
    student_id = db.Column(db.Integer, db.ForeignKey('Student.student_id', ondelete='CASCADE'), primary_key=True)
    current_semester = db.Column(db.Integer)
    program = db.Column(db.String(255))

class Alumni(db.Model):
    # Rahman: stores passing year, organization, and contact data for alumni.
    __tablename__ = 'Alumni'
    student_id = db.Column(db.Integer, db.ForeignKey('Student.student_id', ondelete='CASCADE'), primary_key=True)
    passing_year = db.Column(db.Integer)
    current_organization = db.Column(db.String(255))
    contact_no = db.Column(db.String(50))

# --- 2. CLUBS & MEMBERSHIPS ---
class Club(db.Model):
    # Moon: stores clubs and connects them to memberships and events.
    __tablename__ = 'Club'
    club_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    club_name = db.Column(db.String(255), nullable=False)
    club_category = db.Column(db.String(255))
    memberships = db.relationship('ClubMembership', backref='club', cascade='all, delete-orphan')
    events = db.relationship('Event', backref='club', cascade='all, delete-orphan')

class ClubMembership(db.Model):
    # Moon: stores joining details, roles, assigned dates, and scores.
    __tablename__ = 'Club_Membership'
    student_id = db.Column(db.Integer, db.ForeignKey('Student.student_id', ondelete='CASCADE'), primary_key=True)
    club_id = db.Column(db.Integer, db.ForeignKey('Club.club_id', ondelete='CASCADE'), primary_key=True)
    join_date = db.Column(db.Date, default=datetime.utcnow)
    role = db.Column(db.String(50), default='member')  # member, organizer, admin, or system_admin.
    assigned_date = db.Column(db.Date)
    performance_score = db.Column(db.Numeric(5, 2), default=0.00)

# --- 3. VENUES & EVENTS ---
class Venue(db.Model):
    # Moon: stores locations where events can take place.
    __tablename__ = 'Venue'
    venue_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    location = db.Column(db.String(255))
    floor = db.Column(db.String(50))
    auditorium_no = db.Column(db.String(50))
    events = db.relationship('Event', backref='venue')

class Event(db.Model):
    # Moon: stores event details and links events to clubs, venues, and engagement.
    __tablename__ = 'Event'
    event_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    club_id = db.Column(db.Integer, db.ForeignKey('Club.club_id', ondelete='CASCADE'))
    event_name = db.Column(db.String(255), nullable=False)  # Name shown to users.
    date = db.Column(db.Date)
    time = db.Column(db.Time)
    venue_id = db.Column(db.Integer, db.ForeignKey('Venue.venue_id', ondelete='SET NULL'))
    capacity = db.Column(db.Integer)  # Maximum registered students.
    status = db.Column(db.String(50), default='upcoming')  # Current event state.
    event_category = db.Column(db.String(255))
    popularity_score = db.Column(db.Numeric(5, 2), default=0.00)  # Calculated engagement score.
    registrations = db.relationship('Registration', backref='event', cascade='all, delete-orphan')
    feedback = db.relationship('Feedback', backref='event', cascade='all, delete-orphan')
    sponsorships = db.relationship('Sponsorship', backref='event', cascade='all, delete-orphan')

# --- 4. REGISTRATIONS ---
class Registration(db.Model):
    # Singha: stores a student's event status and ticket information.
    __tablename__ = 'Registration'
    student_id = db.Column(db.Integer, db.ForeignKey('Student.student_id', ondelete='CASCADE'), primary_key=True)
    event_id = db.Column(db.Integer, db.ForeignKey('Event.event_id', ondelete='CASCADE'), primary_key=True)
    registration_date = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.String(50), default='registered')  # Registration or attendance state.
    ticket_code = db.Column(db.String(100))  # Ticket for a confirmed place.

# --- 5. SPONSORS ---
class Sponsor(db.Model):
    # Singha: stores sponsor contact details.
    __tablename__ = 'Sponsor'
    sponsor_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    sponsor_name = db.Column(db.String(255), nullable=False)
    email = db.Column(db.String(255))
    contact_no = db.Column(db.String(50))
    sponsorships = db.relationship('Sponsorship', backref='sponsor', cascade='all, delete-orphan')

class Sponsorship(db.Model):
    # Singha: links sponsors to events and stores sponsorship amounts.
    __tablename__ = 'Sponsorship'
    event_id = db.Column(db.Integer, db.ForeignKey('Event.event_id', ondelete='CASCADE'), primary_key=True)
    sponsor_id = db.Column(db.Integer, db.ForeignKey('Sponsor.sponsor_id', ondelete='CASCADE'), primary_key=True)
    sponsorship_date = db.Column(db.Date)
    sponsorship_amount = db.Column(db.Numeric(10, 2))  # Money provided for the event.

# --- 6. FEEDBACK ---
class Feedback(db.Model):
    # Singha: stores student ratings, comments, and submission dates.
    __tablename__ = 'Feedback'
    FNo = db.Column(db.Integer, primary_key=True, autoincrement=True)
    student_id = db.Column(db.Integer, db.ForeignKey('Student.student_id', ondelete='CASCADE'))
    event_id = db.Column(db.Integer, db.ForeignKey('Event.event_id', ondelete='CASCADE'))
    comment = db.Column(db.Text)
    submitted_date = db.Column(db.DateTime, default=datetime.utcnow)
    rating = db.Column(db.Integer)  # Student rating from 1 to 5.