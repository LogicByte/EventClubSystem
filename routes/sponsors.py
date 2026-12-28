# routes/sponsors.py
#  sponsor records, event sponsorship links, dates, and amounts.
from flask import Blueprint, render_template, redirect, url_for, flash, session, request
from models import db, Sponsor, Sponsorship, Event
from utils import is_club_manager

sponsors_bp = Blueprint('sponsors', __name__)

@sponsors_bp.route('/sponsors/add/<int:event_id>', methods=['GET'])
def add_sponsor_form(event_id):
    # Show the sponsor form only for an event in a managed club.
    if 'student_id' not in session: return redirect(url_for('auth.login'))
    event = Event.query.get_or_404(event_id)
    if not is_club_manager(session['student_id'], event.club_id):
        flash('Permission denied.', 'danger')
        return redirect(url_for('events.list_events'))
    return render_template('add_sponsor.html', event=event)

@sponsors_bp.route('/sponsors/add', methods=['POST'])
def add_sponsorship():
    # Create or reuse a sponsor and link it to the selected event.
    if 'student_id' not in session: return redirect(url_for('auth.login'))
    
    event_id = request.form.get('event_id')
    event = Event.query.get_or_404(event_id)
    
    if not is_club_manager(session['student_id'], event.club_id):
        flash('Permission denied.', 'danger')
        return redirect(url_for('events.list_events'))

    sponsor_name = request.form.get('sponsor_name')
    sponsor = Sponsor.query.filter_by(sponsor_name=sponsor_name).first()  # Reuse a sponsor with the same name.
    if not sponsor:
        sponsor = Sponsor(sponsor_name=sponsor_name, email=request.form.get('email'), contact_no=request.form.get('contact_no'))
        db.session.add(sponsor)  # Create a new sponsor record.
        db.session.commit()  # Get its generated ID.

    existing_link = Sponsorship.query.filter_by(event_id=event_id, sponsor_id=sponsor.sponsor_id).first()  # Avoid duplicate links.
    if not existing_link:
        from datetime import date
        new_link = Sponsorship(
            event_id=event_id, 
            sponsor_id=sponsor.sponsor_id, 
            sponsorship_date=date.today(),
            sponsorship_amount=request.form.get('amount')
        )
        db.session.add(new_link)
        db.session.commit()
        flash('Sponsor added to event!', 'success')
    else:
        flash('Sponsor already linked to this event.', 'warning')
        
    return redirect(url_for('events.event_detail', event_id=event_id))