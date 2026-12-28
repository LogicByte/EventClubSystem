# routes/events.py
# Moon: event browsing, filtering, venue selection, event CRUD, and conflicts.
from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from models import db, Event, Venue, Club, ClubMembership, Registration, Feedback, Sponsor, Sponsorship
from utils import is_club_manager, update_event_popularity
from datetime import datetime

events_bp = Blueprint('events', __name__)

@events_bp.route('/events')
def list_events():
    # Apply the optional club, category, location, and date filters.
    club_id = request.args.get('club')
    category = request.args.get('category')
    location = request.args.get('location')
    event_date = request.args.get('date')
    
    query = Event.query.join(Venue, isouter=True)  # Include events even without a venue.
    if club_id: query = query.filter(Event.club_id == club_id)  # Filter by club.
    if category: query = query.filter(Event.event_category == category)  # Filter by category.
    if location: query = query.filter(Venue.location.ilike(f'%{location}%'))  # Search venue text.
    if event_date:
        try:
            query = query.filter(Event.date == datetime.strptime(event_date, '%Y-%m-%d').date())
        except ValueError:
            flash('Please enter a valid date.', 'danger')
    
    events = query.all()
    clubs = Club.query.all()
    return render_template('events.html', events=events, clubs=clubs, filters=request.args)

@events_bp.route('/events/<int:event_id>')
def event_detail(event_id):
    # Show one event with its venue, sponsors, registration, and feedback data.
    event = Event.query.get_or_404(event_id)  # Load the selected event or return 404.
    feedbacks = Feedback.query.filter_by(event_id=event_id).order_by(Feedback.submitted_date.desc()).all()
    
    # Get sponsors and their sponsorship amount
    sponsors = db.session.query(Sponsor, Sponsorship.sponsorship_amount).join(Sponsorship).filter(Sponsorship.event_id == event_id).all()
    average_rating = db.session.query(db.func.avg(Feedback.rating)).filter_by(event_id=event_id).scalar()
    
    # Check if current user is registered and if they are an admin for this club
    user_reg = None
    is_admin = False
    if 'student_id' in session:
        user_reg = Registration.query.filter_by(student_id=session['student_id'], event_id=event_id).first()
        is_admin = is_club_manager(session['student_id'], event.club_id)

    return render_template('event_detail.html', event=event, feedbacks=feedbacks, sponsors=sponsors,
                           average_rating=average_rating, user_reg=user_reg, is_admin=is_admin)

@events_bp.route('/events/create', methods=['GET', 'POST'])
def create_event():
    # Allow an organizer to create an event for a club they manage.
    if 'student_id' not in session:
        return redirect(url_for('auth.login'))
    
    if request.method == 'POST':
        club_id = request.form.get('club_id')
        if not is_club_manager(session['student_id'], club_id):  # Enforce club ownership.
            flash('You do not have permission to create events for this club.', 'danger')
            return redirect(url_for('events.list_events'))

        try:
            venue_id = int(request.form.get('venue_id'))
            event_date = datetime.strptime(request.form.get('date'), '%Y-%m-%d').date()
            event_time = datetime.strptime(request.form.get('time'), '%H:%M').time()
            capacity = int(request.form.get('capacity'))
        except (TypeError, ValueError):
            flash('Enter a valid date, time, venue, and capacity.', 'danger')
            return redirect(url_for('events.create_event'))
        if capacity < 1 or not Club.query.get(club_id) or not Venue.query.get(venue_id):
            flash('Capacity must be positive and the selected club and venue must exist.', 'danger')
            return redirect(url_for('events.create_event'))

        # Venue Conflict Check
        conflict = Event.query.filter_by(venue_id=venue_id, date=event_date, time=event_time).first()  # Find a booking collision.
        if conflict:
            flash('Venue is already booked at this date and time!', 'danger')
            return redirect(url_for('events.create_event'))

        new_event = Event(
            club_id=int(club_id), event_name=request.form.get('event_name', '').strip(),
            date=event_date, time=event_time, venue_id=venue_id,
            capacity=capacity, status=request.form.get('status', 'upcoming'),
            event_category=request.form.get('category', '').strip(), popularity_score=0.0
        )
        if not new_event.event_name:
            flash('Event name is required.', 'danger')
            return redirect(url_for('events.create_event'))
        db.session.add(new_event)  # Stage the new event.
        db.session.commit()  # Save it to MySQL.
        flash('Event created successfully!', 'success')
        return redirect(url_for('events.list_events'))

    clubs = Club.query.join(ClubMembership).filter(
        ClubMembership.student_id == session['student_id'],
        ClubMembership.role.in_(['admin', 'organizer', 'system_admin'])
    ).all()
    venues = Venue.query.all()
    return render_template('create_event.html', clubs=clubs, venues=venues)

@events_bp.route('/events/<int:event_id>/edit', methods=['GET', 'POST'])
def edit_event(event_id):
    # Allow an organizer to change only an event belonging to their club.
    event = Event.query.get_or_404(event_id)
    if 'student_id' not in session:
        return redirect(url_for('auth.login'))
    if not is_club_manager(session['student_id'], event.club_id):
        return 'Forbidden', 403
    if request.method == 'POST':
        try:
            event.date = datetime.strptime(request.form.get('date'), '%Y-%m-%d').date()
            event.time = datetime.strptime(request.form.get('time'), '%H:%M').time()
            event.capacity = int(request.form.get('capacity'))
            event.venue_id = int(request.form.get('venue_id'))
        except (TypeError, ValueError):
            flash('Enter valid event values.', 'danger')
            return redirect(url_for('events.edit_event', event_id=event_id))
        if event.capacity < 1 or Event.query.filter(
            Event.event_id != event_id, Event.venue_id == event.venue_id,
            Event.date == event.date, Event.time == event.time
        ).first():
            flash('The venue is already booked at that date and time.', 'danger')
            return redirect(url_for('events.edit_event', event_id=event_id))
        event.event_name = request.form.get('event_name', '').strip()
        event.event_category = request.form.get('category', '').strip()
        event.status = request.form.get('status', 'upcoming')
        db.session.commit()
        flash('Event updated successfully.', 'success')
        return redirect(url_for('events.event_detail', event_id=event_id))
    return render_template('create_event.html', event=event, clubs=[event.club], venues=Venue.query.all(), edit=True)

@events_bp.route('/events/<int:event_id>/delete', methods=['POST'])
def delete_event(event_id):
    # Remove an event after checking that the current user manages its club.
    event = Event.query.get_or_404(event_id)
    if 'student_id' not in session:
        return redirect(url_for('auth.login'))
    if not is_club_manager(session['student_id'], event.club_id):
        return 'Forbidden', 403
    db.session.delete(event)
    db.session.commit()
    flash('Event deleted.', 'info')
    return redirect(url_for('events.list_events'))