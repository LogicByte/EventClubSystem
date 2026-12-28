# utils.py
# Shared authorization and event analytics helpers.
# Role ownership: all members use these checks; Singha owns engagement analytics.
from functools import wraps

from flask import abort, redirect, session, url_for

from models import db, ClubMembership

OFFICER_ROLES = ('admin', 'organizer')
SYSTEM_ADMIN_ROLE = 'system_admin'


def current_student_id():
    # Return the ID of the student currently logged in.
    return session.get('student_id')  # Return None when nobody is logged in.


def is_system_admin(student_id):
    """Return whether the student has the cross-club system role."""
    if not student_id:  # No ID means there is no authenticated user.
        return False
    return ClubMembership.query.filter_by(  # Search for the special system role.
        student_id=student_id, role=SYSTEM_ADMIN_ROLE
    ).first() is not None

def is_club_manager(student_id, club_id):
    """Check if a student can manage a club, including system admins."""
    if is_system_admin(student_id):  # System admins can manage every club.
        return True
    membership = ClubMembership.query.filter_by(student_id=student_id, club_id=club_id).first()  # Check this club only.
    if membership and membership.role in OFFICER_ROLES:
        return True
    return False


def get_student_roles(student_id):
    # Collect all roles assigned to one student.
    memberships = ClubMembership.query.filter_by(student_id=student_id).all()
    roles = {membership.role.lower() for membership in memberships if membership.role}  # Remove duplicate roles.
    return roles


def interface_for(student_id):
    """Return the interface name used by the shared dashboard/navigation."""
    roles = get_student_roles(student_id)
    if SYSTEM_ADMIN_ROLE in roles:  # Highest access level comes first.
        return 'system_admin'
    if roles.intersection(OFFICER_ROLES):
        return 'club_admin'
    return 'student'


def login_required(view):
    # Redirect visitors to login before opening a protected page.
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not current_student_id():  # Protected pages require login.
            return redirect(url_for('auth.login'))
        return view(*args, **kwargs)
    return wrapped


def system_admin_required(view):
    # Allow a page only when the logged-in student is a system administrator.
    @wraps(view)
    @login_required
    def wrapped(*args, **kwargs):
        if not is_system_admin(current_student_id()):  # Reject non-system administrators.
            abort(403)
        return view(*args, **kwargs)
    return wrapped

def update_event_popularity(event_id):
    # Singha: recalculate popularity from registration fill rate and ratings.
    """Recalculate and update the popularity score of an event."""
    from models import Event, Registration, Feedback
    event = Event.query.get(event_id)  # Load the event whose score will change.
    if not event or event.capacity == 0:
        return

    # Count registered students
    registered_count = Registration.query.filter_by(event_id=event_id, status='registered').count()  # Count confirmed places.
    
    # Formula: (Registered / Capacity) * 100
    fill_rate = (registered_count / event.capacity) * 100  # Convert occupancy to a percentage.
    
    # Optional: Blend with average feedback rating (if any)
    feedbacks = Feedback.query.filter_by(event_id=event_id).all()
    if feedbacks:
        avg_rating = sum(f.rating for f in feedbacks) / len(feedbacks)  # Find the average student rating.
        # Blend: 70% fill rate + 30% rating (scaled to 100)
        event.popularity_score = round((fill_rate * 0.7) + (avg_rating * 20 * 0.3), 2)  # Blend attendance interest and rating.
    else:
        event.popularity_score = round(fill_rate, 2)
        
    db.session.commit()
    