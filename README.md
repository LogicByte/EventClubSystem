<<<<<<< HEAD
# EventClubSystem
=======
# University Event and Club Management System

**CSE 370 | Database Design Project | Team Project**

A Flask application backed by a relational database for managing university clubs, events, registrations, sponsors, and feedback. The project emphasizes translating requirements into entities, relationships, keys, and integrity rules.

| Focus | Technologies | Database |
| --- | --- | --- |
| Relational modeling and integrity | Python, Flask, SQLAlchemy | MySQL / MariaDB |

## Database Design

The model separates core entities from relationship records that carry their own data. Membership roles and scores live on `Club_Membership`; registration status and ticket details live on `Registration`.

```mermaid
erDiagram
    STUDENT ||--o| CURRENT_STUDENT : subtype
    STUDENT ||--o| ALUMNI : subtype
    STUDENT ||--o{ CLUB_MEMBERSHIP : joins
    CLUB ||--o{ CLUB_MEMBERSHIP : has
    CLUB ||--o{ EVENT : organizes
    VENUE o|--o{ EVENT : hosts
    STUDENT ||--o{ REGISTRATION : registers
    EVENT ||--o{ REGISTRATION : receives
    EVENT ||--o{ SPONSORSHIP : receives
    SPONSOR ||--o{ SPONSORSHIP : provides
    STUDENT ||--o{ FEEDBACK : writes
    EVENT ||--o{ FEEDBACK : receives

    STUDENT {
        int student_id PK
        string email UK
        string password_hash
    }
    CURRENT_STUDENT {
        int student_id PK, FK
        int current_semester
    }
    ALUMNI {
        int student_id PK, FK
        int passing_year
    }
    CLUB {
        int club_id PK
        string club_name
    }
    CLUB_MEMBERSHIP {
        int student_id PK, FK
        int club_id PK, FK
        string role
        decimal performance_score
    }
    EVENT {
        int event_id PK
        int club_id FK
        int venue_id FK
        string event_name
        int capacity
    }
    VENUE {
        int venue_id PK
        string location
    }
    REGISTRATION {
        int student_id PK, FK
        int event_id PK, FK
        string status
        string ticket_code
    }
    SPONSOR {
        int sponsor_id PK
        string sponsor_name
    }
    SPONSORSHIP {
        int event_id PK, FK
        int sponsor_id PK, FK
        decimal sponsorship_amount
    }
    FEEDBACK {
        int FNo PK
        int student_id FK
        int event_id FK
        int rating
    }
```

### Modeling Decisions

| Pattern | Application in this project |
| --- | --- |
| Composite primary keys | Identify a membership by student and club, and a registration by student and event. |
| Associative entities | Store relationship-specific attributes such as role, score, status, and ticket code. |
| Subtype tables | Keep current-student and alumni details separate from shared student account data. |
| Foreign keys | Connect dependent records and define delete behavior for related data. |
| Application-level rules | Handle waitlists, capacity, venue conflicts, attendance-gated feedback, and club-scoped permissions. |

The human-maintained MySQL DDL is in [`schema.sql`](schema.sql), and the SQLAlchemy models are in [`models.py`](models.py). [`event_club_db.sql`](event_club_db.sql) is a phpMyAdmin MariaDB export; treat it as a database snapshot, not the canonical schema definition.

## Application Scope

| User role | Example workflows |
| --- | --- |
| Student | Browse and join clubs, find events, register, manage a profile, and submit feedback after attendance. |
| Club admin / organizer | Manage events and participation for clubs where the user has an authorized role. |
| System admin | Access cross-club administration and reports. |

Additional workflows include ticketing, waitlists, attendance, sponsorship records, event rankings, and club-scoped reports.

## Stack

- **Backend:** Python, Flask, Flask-SQLAlchemy, SQLAlchemy
- **Database:** MySQL/MariaDB with PyMySQL; SQLite fallback for local development
- **Frontend:** Jinja templates, HTML, CSS, Bootstrap

## Run Locally

### Prerequisites

- Python
- MySQL or MariaDB for the default database configuration; the app falls back to SQLite if the local MySQL connection is unavailable

### Install and start

Run from the directory containing `app.py`:

```bash
python -m venv .venv
source .venv/bin/activate  # Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python app.py
```

Open [http://127.0.0.1:5000](http://127.0.0.1:5000). At startup, the app creates SQLAlchemy tables and demo accounts. The MySQL database-creation attempt requires a local account with database-creation permission. The current non-SQLite startup path assumes MySQL; PostgreSQL is not configured.

Set `SECRET_KEY` to a private value outside local development. Do not use the bundled demo accounts or development defaults with real data.

## Team Contributions

Collaborative course work, summarized by the feature areas recorded in the project documentation:

| Area | Contribution |
| --- | --- |
| Student management | Authentication, profiles and student subtypes, club browsing and joining, rankings. |
| Club and event management | Memberships, event and venue workflows, filtering, event authorization. |
| Registration and engagement | Registrations, tickets and waitlists, attendance, sponsorships, feedback, reports. |
| Shared | Database integration, role checks, navigation and styling, integration, manual verification. |

See [`CODE_NAVIGATION_BY_MEMBER.txt`](CODE_NAVIGATION_BY_MEMBER.txt) for implementation locations and the detailed contribution notes.

## Validation and Limitations

- Manual feature scenarios are documented in [`TEST_DATA_AND_TEST_CASES.txt`](TEST_DATA_AND_TEST_CASES.txt).
- No automated test suite or standalone seed script is present. The course notes reference `seed.py`, but that file is not included; demo-account setup runs from the application.
- Some business rules are enforced in application logic rather than entirely by database constraints.
- This is an academic project, not a production-ready service. Replace development defaults, review access controls, and add automated tests and database migrations before using real data.
>>>>>>> origin/Main
