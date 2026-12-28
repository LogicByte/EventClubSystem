# routes/registrations.py
# registration, tickets, waitlists, cancellations, and attendance.
from flask import Blueprint, redirect, url_for, flash, session, request
from models import db, Registration, Event
from utils import is_club_manager, update_event_popularity
import uuid

registrations_bp = Blueprint('registrations', __name__)

@registrations_bp.route('/register/<int:event_id>', methods=['POST'])
def register(event_id):
    # Register the student or place them on the waitlist when capacity is full.
    if 'student_id' not in session: return redirect(url_for('auth.login'))
    
    student_id = session['student_id']
    event = Event.query.get_or_404(event_id)  # Load the event being requested.

    # Prevent duplicate registration
    existing = Registration.query.filter_by(student_id=student_id, event_id=event_id).first()
    if existing:
        flash('You are already registered for this event.', 'warning')
        return redirect(url_for('events.list_events'))

    # Feature 3: Capacity & Waitlist Logic
    registered_count = Registration.query.filter_by(event_id=event_id, status='registered').count()  # Count occupied seats.
    
    if registered_count < (event.capacity or 0):
        status = 'registered'  # A free seat is available.
        ticket_code = str(uuid.uuid4())[:8].upper()  # Give the student a short ticket code.
        flash(f'Success! Your ticket code is {ticket_code}', 'success')
    else:
        status = 'waitlisted'  # No seat is available yet.
        ticket_code = None  # Waitlisted students have no ticket.
        flash('Event is full. You have been added to the waitlist.', 'warning')

    new_reg = Registration(
        student_id=student_id,
        event_id=event_id,
        status=status,
        ticket_code=ticket_code
    )
    db.session.add(new_reg)  # Store the registration state.
    db.session.commit()  # Make the change permanent.
    
    update_event_popularity(event_id)
    return redirect(url_for('events.list_events'))

@registrations_bp.route('/cancel/<int:event_id>', methods=['POST'])
def cancel(event_id):
    # Cancel the student's booking and promote the earliest waitlisted student.
    if 'student_id' not in session: return redirect(url_for('auth.login'))
    
    student_id = session['student_id']
    reg = Registration.query.filter_by(student_id=student_id, event_id=event_id).first()
    
    if reg and reg.status in ['registered', 'waitlisted']:
        was_registered = (reg.status == 'registered')
        reg.status = 'cancelled'
        reg.ticket_code = None
        db.session.commit()

        # Auto-promote earliest waitlisted student if a registered spot opened up
        if was_registered:
            next_waitlisted = Registration.query.filter_by(
                event_id=event_id, status='waitlisted'
            ).order_by(Registration.registration_date.asc()).first()
            
            if next_waitlisted:
                next_waitlisted.status = 'registered'
                next_waitlisted.ticket_code = str(uuid.uuid4())[:8].upper()
                db.session.commit()
                flash('Your registration is cancelled. A waitlisted student was promoted!', 'info')
            else:
                flash('Registration cancelled.', 'info')
        
        update_event_popularity(event_id)
    return redirect(url_for('events.list_events'))

@registrations_bp.route('/events/<int:event_id>/attendance/<int:student_id>', methods=['POST'])
def update_attendance(event_id, student_id):
    # Let a club manager mark a registration attended or absent.
    if 'student_id' not in session:
        return redirect(url_for('auth.login'))
    event = Event.query.get_or_404(event_id)
    if not is_club_manager(session['student_id'], event.club_id):
        return 'Forbidden', 403
    status = request.form.get('status')
    if status not in ('attended', 'absent'):
        flash('Invalid attendance status.', 'danger')
    else:
        registration = Registration.query.filter_by(student_id=student_id, event_id=event_id).first_or_404()
        registration.status = status
        db.session.commit()
        update_event_popularity(event_id)
        flash('Attendance updated.', 'success')
    return redirect(url_for('events.event_detail', event_id=event_id))