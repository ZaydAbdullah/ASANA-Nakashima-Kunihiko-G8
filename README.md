# ASANA — Public Transport Route and Stop Locator

![Django](https://img.shields.io/badge/Django-6.1-092E20)
![Python](https://img.shields.io/badge/Python-3.14-3776AB)
![PostgreSQL](https://img.shields.io/badge/Database-PostgreSQL-4169E1)
![Supabase](https://img.shields.io/badge/Database_Host-Supabase-3ECF8E)
![Render](https://img.shields.io/badge/Deployment-Render-000000)

### Final Increment — PD4

| Information | Details |
|---|---|
| Student | Kunihiko J. Nakashima |
| Section | CSIT327 — G8 |
| Program | Bachelor of Science in Information Technology |
| System | ASANA — Public Transport Route and Stop Locator |

## Project Links

- **Live Deployment:** [ASANA on Render](https://asana-498e.onrender.com/)
- **GitHub Repository:** [ASANA-Nakashima-Kunihiko-G8](https://github.com/ZaydAbdullah/ASANA-Nakashima-Kunihiko-G8)
- **Final SDD:** [System Design Document](docs/ASANA-Nakashima-Kunihiko-G8-SDD.pdf)

---

## Overview

ASANA is a web-based public transportation route and stop locator
designed to help commuters navigate Cebu's transportation network.

The system provides route discovery, transportation stop information,
simulated arrival schedules, interactive maps, favorite routes,
and administrative transportation data management.

ASANA aims to make public transportation information more accessible
through a centralized, responsive, and user-friendly platform.

---

## System Features

### 1. Account Management

- Public commuter account registration
- Secure login and logout
- Case-insensitive username authentication
- Case-insensitive username uniqueness
- Password hashing and validation
- Role-based access control
- Separate administrator and commuter dashboards
- User profile management
- Profile photo uploads
- Password change functionality

Public registration is restricted to commuter accounts.
Administrative privileges cannot be assigned through public registration.

### 2. Transportation Route Management

- Public transportation route directory
- Route code and route name search
- Transportation stop information
- Ordered route stop sequences
- Transportation timetables
- Simulated arrival information
- Favorite routes, limited to 10 per user
- Administrator management of transportation records

### 3. Interactive Transit Map

- Interactive geographical map using Leaflet
- OpenStreetMap background tiles
- Transportation route visualization
- Transportation stop markers
- Transportation type filtering
- Nearby stop discovery using browser geolocation
- Fullscreen map functionality
- Road-following geometry support
- Simulated vehicle tracking
- Simulation playback controls
- Adjustable simulation time and speed

Vehicle positions and transportation schedules are simulated.
They do not represent live GPS tracking.

### 4. Route Studio

Route Studio provides authorized administrators with tools for
manually correcting transportation route geometry.

Its implementation includes:

- Route selection
- Editable route segments
- Draggable waypoints
- Waypoint insertion and removal
- Database-backed route geometry storage
- Integration with the commuter Transit Map
- Route geometry change detection

Route geometry remains subject to manual validation and should
not be treated as officially verified transportation information.

### 5. Administrative Management

- User account management
- Role management
- Transportation route management
- Transportation stop management
- Timetable management
- Route geometry management
- Django administration interface

### 6. Security and System Hardening

- Django password hashing
- Server-side form validation
- Authentication-required pages
- Role-based authorization
- CSRF protection
- POST-based logout
- Restricted public registration
- Secure production session cookies
- Secure production CSRF cookies
- HTTPS redirection
- Environment-based secret management
- Custom 404 and 500 error pages
- Production DEBUG disabled

---

## Technology Stack

| Layer | Technology |
|---|---|
| Backend | Django / Python |
| Frontend | Django Templates, Bootstrap 5, JavaScript, CSS |
| Icons | Bootstrap Icons |
| Interactive Maps | Leaflet and OpenStreetMap |
| Database | PostgreSQL |
| Database Hosting | Supabase |
| Application Hosting | Render |
| Production Server | Gunicorn |
| Static File Management | WhiteNoise |
| Authentication | Django Authentication |
| Version Control | Git and GitHub |

---

## System Architecture

```mermaid
flowchart TD
    A[Commuter / Administrator] --> B[Web Browser]
    B -->|HTTPS| C[Render Web Service]
    C --> D[Gunicorn]
    D --> E[Django Application]
    E --> F[Account Management]
    E --> G[Transit Management]
    E --> H[Interactive Map]
    E --> I[Route Studio]
    E -->|PostgreSQL SSL| J[Supabase Database]
    B --> K[OpenStreetMap Tile Service]
```

---

## User Roles

| Feature | Commuter | Administrator |
|---|---|---|
| Public registration | Yes | No |
| Login and logout | Yes | Yes |
| Manage own profile | Yes | Yes |
| Search transportation routes | Yes | Yes |
| View transportation stops | Yes | Yes |
| View timetables | Yes | Yes |
| Manage own favorites | Yes | Yes |
| View Transit Map | Yes | Yes |
| Access administrative dashboard | No | Yes |
| Manage transportation data | No | Authorized only |
| Edit route geometry | No | Authorized only |
| Manage user accounts | No | Authorized only |

Administrative operations require the appropriate permissions.

---

## Demonstration Accounts

The following dedicated test accounts are provided for system evaluation.

| Role | Username | Password |
|---|---|---|
| Commuter | testcommuter | TestPass!2024 |
| Administrator | admin_demo | DemoAdminAccount2026! |

These must be dedicated demonstration accounts.

Personal accounts, database credentials, production secrets,
and private administrator passwords must not be published.

---

## Local Development Setup

### 1. Clone the repository

```bash
git clone https://github.com/ZaydAbdullah/ASANA-Nakashima-Kunihiko-G8.git
cd ASANA-Nakashima-Kunihiko-G8
```

### 2. Create a virtual environment

```bash
python -m venv venv
```

Windows:

```cmd
venv\Scripts\activate
```

macOS / Linux:

```bash
source venv/bin/activate
```

### 3. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 4. Configure environment variables

Create a local `.env` file using your own credentials.

```dotenv
SECRET_KEY=your_secure_secret_key
DB_NAME=your_database_name
DB_USER=your_database_username
DB_PASSWORD=your_database_password
DB_HOST=your_database_host
DB_PORT=5432
DB_SSLMODE=require
```

The `.env` file must not be committed to version control.

### 5. Apply database migrations

```bash
python manage.py migrate
```

### 6. Collect static files

```bash
python manage.py collectstatic --noinput
```

### 7. Run system checks

```bash
python manage.py check
```

### 8. Start the development server

```bash
python manage.py runserver
```

Open:

http://127.0.0.1:8000/

---

## Production Deployment

ASANA uses Render for application hosting and Supabase
for its hosted PostgreSQL database.

The production deployment is configured to use the main branch.

### Deployment Steps

1. Create a hosted PostgreSQL database using Supabase.
2. Create a Python web service on Render.
3. Connect the existing ASANA GitHub repository.
4. Configure the deployment branch as `main`.
5. Set the required environment variables.
6. Install the application dependencies.
7. Collect static files using Django and WhiteNoise.
8. Apply database migrations to the hosted database.
9. Start the application using Gunicorn.
10. Verify public HTTPS access and system functionality.

### Build Command

```bash
pip install -r requirements.txt && python manage.py collectstatic --noinput && python manage.py migrate --noinput
```

### Start Command

```bash
gunicorn config.wsgi:application
```

### Production Configuration

- DEBUG disabled in production
- Secret key and database credentials stored in environment variables
- Deployment hostname included in ALLOWED_HOSTS
- Deployment origin included in CSRF_TRUSTED_ORIGINS
- Secure session and CSRF cookies
- HTTPS redirection
- HSTS enabled
- Static files served using WhiteNoise
- PostgreSQL connection secured using SSL

---

## Database Design

The main database entities include:

| Entity | Description |
|---|---|
| CustomUser | User accounts, roles, and profile information |
| Route | Transportation route information |
| Stop | Transportation stop coordinates and information |
| RouteStop | Ordered stops associated with a route |
| FavoriteRoute | User-saved transportation routes |
| Timetable | Transportation arrival and departure schedules |
| EditedRouteShape | Administrator-edited route geometry |

Django migrations are used to maintain the database schema.

---

## Testing and Validation

The following results were recorded during local PD4 validation:

| Test | Result |
|---|---|
| Automated application tests | 15/15 passed |
| Django system checks | Passed |
| Migration consistency | No changes detected |
| Hosted PostgreSQL connection | Successful |
| Static file collection | 135 files collected |
| Local production security checks | Passed with two intentional HSTS warnings |

HSTS subdomain enforcement and browser preload submission
remain disabled intentionally.

An initial automated test run encountered a temporary test
database cleanup error after all tests passed. A subsequent
run using `--keepdb` completed successfully.

### Run Automated Tests

Use a dedicated test database environment.

```bash
python manage.py test --keepdb --noinput
```

---

## Git Branching Strategy

The project follows the required development and deployment workflow:

```mermaid
flowchart LR
    A[develop] --> B[Work Branch]
    B -->|Pull Request| C[develop]
    C -->|Pull Request| D[main]
    D --> E[Render Deployment]
```

### Branch Naming Conventions

- `feature/<feature-name>`
- `fix/<issue-name>`
- `deploy/<task-name>`
- `docs/<document-name>`
- `test/<test-name>`

The main branch contains the production release.

---

## Current Limitations

- Transportation schedules and vehicle positions are simulated.
- Live GPS hardware and fleet telemetry are not integrated.
- Transportation stop locations and route geometry require validation.
- Road-following paths depend on available route geometry.
- Browser geolocation requires user permission.
- OpenStreetMap tiles require an internet connection.
- Free hosting may experience cold-start delays.
- Uploaded profile photos may not persist across hosting restarts
  without persistent media storage.

---

## Future Enhancements

- Intelligent origin-to-destination journey recommendations
- Multiple-transfer journey planning
- Transportation fare estimation
- Complete journey visualization
- Official GTFS data integration
- Automatic road snapping
- Live GPS vehicle tracking
- Crowdsourced delay reporting
- Advanced route verification and revision history

---

## Documentation

The final project documentation is located in the `docs/` directory.

```text
docs/
└── ASANA-Nakashima-Kunihiko-G8-SDD.pdf
```

---

## Author

**Kunihiko J. Nakashima**

Bachelor of Science in Information Technology  
CSIT327 — G8

ASANA — Public Transport Route and Stop Locator

*Built for the everyday journey.*