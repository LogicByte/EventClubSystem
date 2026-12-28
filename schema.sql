-- Shared database definition. Rahman owns student tables; Moon owns club/event
-- tables; Singha owns registration, sponsor, and feedback tables.
CREATE DATABASE IF NOT EXISTS event_club_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE event_club_db;

CREATE TABLE IF NOT EXISTS Student ( -- Rahman: main student account data.
    student_id INT AUTO_INCREMENT PRIMARY KEY,
    email VARCHAR(255) NOT NULL UNIQUE,
    name VARCHAR(255) NOT NULL,
    department VARCHAR(255),
    phone VARCHAR(50),
    password_hash VARCHAR(255) NOT NULL
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS Current_Student ( -- Rahman: current academic data.
    student_id INT PRIMARY KEY,
    current_semester INT,
    program VARCHAR(255),
    CONSTRAINT fk_current_student_student FOREIGN KEY (student_id) REFERENCES Student(student_id) ON DELETE CASCADE
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS Alumni ( -- Rahman: former-student data.
    student_id INT PRIMARY KEY,
    passing_year INT,
    current_organization VARCHAR(255),
    contact_no VARCHAR(50),
    CONSTRAINT fk_alumni_student FOREIGN KEY (student_id) REFERENCES Student(student_id) ON DELETE CASCADE
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS Club ( -- Moon: club names and categories.
    club_id INT AUTO_INCREMENT PRIMARY KEY,
    club_name VARCHAR(255) NOT NULL,
    club_category VARCHAR(255)
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS Venue ( -- Moon: event location data.
    venue_id INT AUTO_INCREMENT PRIMARY KEY,
    location VARCHAR(255),
    floor VARCHAR(50),
    auditorium_no VARCHAR(50)
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS Club_Membership ( -- Moon: student-club roles and scores.
    student_id INT,
    club_id INT,
    join_date DATE,
    role VARCHAR(50) DEFAULT 'member',
    assigned_date DATE,
    performance_score DECIMAL(5,2) DEFAULT 0.00,
    PRIMARY KEY (student_id, club_id),
    FOREIGN KEY (student_id) REFERENCES Student(student_id) ON DELETE CASCADE,
    FOREIGN KEY (club_id) REFERENCES Club(club_id) ON DELETE CASCADE
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS Event ( -- Moon: event schedule and capacity.
    event_id INT AUTO_INCREMENT PRIMARY KEY,
    club_id INT,
    event_name VARCHAR(255) NOT NULL,
    date DATE,
    time TIME,
    venue_id INT,
    capacity INT,
    status VARCHAR(50) DEFAULT 'upcoming',
    event_category VARCHAR(255),
    popularity_score DECIMAL(5,2) DEFAULT 0.00,
    FOREIGN KEY (club_id) REFERENCES Club(club_id) ON DELETE CASCADE,
    FOREIGN KEY (venue_id) REFERENCES Venue(venue_id) ON DELETE SET NULL
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS Registration ( -- Singha: event bookings and attendance.
    student_id INT,
    event_id INT,
    registration_date DATETIME,
    status VARCHAR(50) DEFAULT 'registered',
    ticket_code VARCHAR(100),
    PRIMARY KEY (student_id, event_id),
    FOREIGN KEY (student_id) REFERENCES Student(student_id) ON DELETE CASCADE,
    FOREIGN KEY (event_id) REFERENCES Event(event_id) ON DELETE CASCADE
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS Sponsor ( -- Singha: sponsor contact data.
    sponsor_id INT AUTO_INCREMENT PRIMARY KEY,
    sponsor_name VARCHAR(255) NOT NULL,
    email VARCHAR(255),
    contact_no VARCHAR(50)
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS Sponsorship ( -- Singha: sponsor-event relationships.
    event_id INT,
    sponsor_id INT,
    sponsorship_date DATE,
    sponsorship_amount DECIMAL(10,2),
    PRIMARY KEY (event_id, sponsor_id),
    FOREIGN KEY (event_id) REFERENCES Event(event_id) ON DELETE CASCADE,
    FOREIGN KEY (sponsor_id) REFERENCES Sponsor(sponsor_id) ON DELETE CASCADE
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS Feedback ( -- Singha: ratings and comments.
    FNo INT AUTO_INCREMENT PRIMARY KEY,
    student_id INT,
    event_id INT,
    comment TEXT,
    submitted_date DATETIME,
    rating INT,
    FOREIGN KEY (student_id) REFERENCES Student(student_id) ON DELETE CASCADE,
    FOREIGN KEY (event_id) REFERENCES Event(event_id) ON DELETE CASCADE
) ENGINE=InnoDB;
