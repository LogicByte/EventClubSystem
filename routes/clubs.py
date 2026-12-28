# routes/clubs.py
# club listing, joining, rankings, membership roles, and scores.
from flask import Blueprint, render_template, redirect, url_for, flash, session, request
from models import db, Club, ClubMembership, Student
from utils import is_club_manager, is_system_admin
from sqlalchemy import func

clubs_bp = Blueprint('clubs', __name__)

@clubs_bp.route('/clubs')
def list_clubs():
    # Show all clubs and mark the current student's memberships.
    clubs = Club.query.all()  # Students can browse every club.
    memberships = {}
    if 'student_id' in session:
        memberships = {
            membership.club_id: membership
            for membership in ClubMembership.query.filter_by(student_id=session['student_id']).all()
        }
    for club in clubs:
        membership = memberships.get(club.club_id)
        club.is_member = membership is not None
        club.my_role = membership.role if membership else None
    return render_template('clubs.html', clubs=clubs)

@clubs_bp.route('/clubs/join/<int:club_id>', methods=['POST'])
def join_club(club_id):
    # Add the logged-in student to a club once as a regular member.
    if 'student_id' not in session: return redirect(url_for('auth.login'))
    
    student_id = session['student_id']
    existing = ClubMembership.query.filter_by(student_id=student_id, club_id=club_id).first()  # Prevent duplicate joining.
    if existing:
        flash('You are already a member of this club.', 'warning')
    else:
        new_membership = ClubMembership(student_id=student_id, club_id=club_id, role='member')  # New joins start as members.
        db.session.add(new_membership)
        db.session.commit()
        flash('Successfully joined the club!', 'success')
    return redirect(url_for('clubs.list_clubs'))

@clubs_bp.route('/clubs/rankings')
def club_rankings():
    # Feature 5: Club Performance Ranking
    rankings = db.session.query(  # Calculate each club's average member score.
        Club.club_name, 
        func.avg(ClubMembership.performance_score).label('avg_score')
    ).join(ClubMembership).group_by(Club.club_id).order_by(func.avg(ClubMembership.performance_score).desc()).all()
    
    return render_template('ranking.html', rankings=rankings)

@clubs_bp.route('/clubs/<int:club_id>/members', methods=['GET', 'POST'])
def manage_members(club_id):
    # Let an authorized manager update members only inside this club.
    if 'student_id' not in session:
        return redirect(url_for('auth.login'))
    if not is_club_manager(session['student_id'], club_id):
        return 'Forbidden', 403
    if request.method == 'POST':
        membership = ClubMembership.query.filter_by(
            club_id=club_id, student_id=request.form.get('student_id')
        ).first_or_404()
        role = request.form.get('role')
        allowed_roles = ('member', 'organizer', 'admin')
        if is_system_admin(session['student_id']):
            allowed_roles += ('system_admin',)
        if role not in allowed_roles:
            flash('Invalid club role.', 'danger')
        else:
            membership.role = role  # Save the newly selected club role.
            try:
                membership.performance_score = max(0, min(100, float(request.form.get('performance_score', 0))))
            except ValueError:
                flash('Performance score must be numeric.', 'danger')
            else:
                db.session.commit()
                flash('Membership updated.', 'success')
    members = ClubMembership.query.filter_by(club_id=club_id).all()
    return render_template('club_members.html', club=Club.query.get_or_404(club_id), members=members)