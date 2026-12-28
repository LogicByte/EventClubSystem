# routes/feedback.py
# : attended-student feedback, ratings, duplicate checks, and analytics.
from flask import Blueprint, redirect, url_for, flash, session, request
from models import db, Feedback, Registration, Event
from utils import update_event_popularity

feedback_bp = Blueprint('feedback', __name__)

@feedback_bp.route('/feedback/submit', methods=['POST'])
def submit_feedback():
    # Accept one valid rating and comment only after attendance is recorded.
    if 'student_id' not in session: return redirect(url_for('auth.login'))
    
    student_id = session['student_id']
    event_id = request.form.get('event_id')
    
    # Feedback is limited to students whose attendance was recorded.
    reg = Registration.query.filter_by(student_id=student_id, event_id=event_id).first()  # Check this student's attendance.
    if not reg or reg.status != 'attended':
        flash('You can only submit feedback after attending the event.', 'danger')
        return redirect(url_for('events.list_events'))

    # Prevent duplicate feedback
    existing = Feedback.query.filter_by(student_id=student_id, event_id=event_id).first()  # Allow only one response.
    if existing:
        flash('You have already submitted feedback for this event.', 'warning')
        return redirect(url_for('events.list_events'))

    try:
        rating = int(request.form.get('rating'))  # Convert the submitted rating to a number.
    except (TypeError, ValueError):
        rating = 0
    if rating not in range(1, 6):
        flash('Rating must be between 1 and 5.', 'danger')
        return redirect(url_for('events.event_detail', event_id=event_id))

    new_feedback = Feedback(
        student_id=student_id,
        event_id=event_id,
        rating=rating,
        comment=request.form.get('comment')
    )
    db.session.add(new_feedback)  # Add the student's response.
    db.session.commit()  # Save the feedback.
    
    update_event_popularity(event_id) # Recalculate popularity with new rating
    flash('Thank you for your feedback!', 'success')
    return redirect(url_for('events.list_events'))