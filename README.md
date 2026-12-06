# AI Smart University Assistant

## Project Overview

AI Smart University Assistant is a web-based academic
support platform that helps university students manage
courses, grades, timetables, GPA estimates, graduation
requirements and personalized study plans.

The system includes a regulation-based AI assistant using
retrieval-augmented generation (RAG), source citations
and deterministic grounding checks.

## Academic Information

- University: Istinye University
- Department: Software Engineering
- Course: SWE307 - Software Systems Analysis and Design
- Instructor: Dr. Alper ÖNER
- Semester: Fall 2026

## Core Features

- Student and administrator authentication
- Student dashboard
- Course and grade management
- Academic period management
- Weekly timetable management
- Automatic timetable conflict detection
- Semester and cumulative GPA assessment
- Graduation requirements assessment
- Regulation-based AI assistant with citations
- Personalized study plan generation
- Academic reference import and version management
- English and Arabic interfaces
- Responsive layout and accessibility features

## Project Team

| Member | Assigned Role |
|---|---|
| Mustafa | Project Manager |
| Faisal | Business Analyst |
| Raneem | System Architect |
| Ghina | UX/UI Designer |
| Ahmad | Backend Developer |
| Mahmoud | Frontend Developer |
| Abdulilah | QA / Test Engineer |
| Ghaith | Value / Finance Analyst |

## Implemented Technology Stack

| Component | Technology |
|---|---|
| Frontend | React, TypeScript, Vite |
| Styling | Tailwind CSS |
| Backend | Python, FastAPI |
| Database | PostgreSQL 16 |
| ORM | SQLAlchemy |
| Database migrations | Alembic |
| Authentication | Server-side sessions |
| AI model | Qwen3 4B |
| AI provider | Ollama |
| AI architecture | Retrieval-Augmented Generation |
| API | REST, JSON, OpenAPI |
| Backend testing | Pytest |
| Frontend testing | Vitest |
| Browser testing | Playwright |
| Accessibility testing | axe |
| Version control | Git and GitHub |

## Repository Structure

    AI-Smart-University-Assistant/
    ├── backend/
    │   ├── app/
    │   ├── alembic/
    │   └── tests/
    ├── frontend/
    │   ├── src/
    │   └── e2e/
    ├── docs/
    │   ├── 02-business-analysis/
    │   ├── architecture/
    │   └── implementation-handoff/
    ├── .github/
    ├── START_ALL_MAC.command
    └── README.md

## Prerequisites

- Python 3.13
- Node.js and npm
- Docker Desktop
- PostgreSQL 16 Docker container
- Ollama with qwen3:4b
- Homebrew for the macOS startup script

## Initial Local Database Setup

For a fresh local development environment:

    docker run -d \
      --name sua-postgres \
      -e POSTGRES_USER=sua \
      -e POSTGRES_PASSWORD=sua_local_dev_2026 \
      -e POSTGRES_DB=sua_db \
      -p 127.0.0.1:5433:5432 \
      -v sua_pgdata:/var/lib/postgresql/data \
      postgres:16

The credentials above are disposable local development
credentials, not production secrets.

Do not recreate an existing database container.

## Quick Start on macOS

After installing the prerequisites and creating the database:

    chmod +x START_ALL_MAC.command
    ./START_ALL_MAC.command

The startup script starts or reuses local services, applies
database migrations and launches the application.

It does not automatically create or reset demo accounts.

## Initial Demo Data Setup

Run these commands in the backend directory after dependencies
are installed and PostgreSQL is available:

    source .venv/bin/activate
    export APP_ENV=development
    export DATABASE_URL="postgresql+psycopg://sua:sua_local_dev_2026@127.0.0.1:5433/sua_db"
    export SUA_SEED_STUDENT_PASSWORD='StudentDemo2026!'
    alembic upgrade head
    python -m app.cli seed --profile dev
    unset SUA_SEED_STUDENT_PASSWORD

Create a local administrator:

    python -m app.cli create-user --email admin@sua.test --role admin

Choose a password when prompted.

The default seed includes synthetic academic records.
Additional evaluation references may require separate import.

## Application URLs

| Service | URL |
|---|---|
| Website | http://localhost:5173 |
| Backend | http://127.0.0.1:8000 |
| API documentation | http://127.0.0.1:8000/api/v1/docs |
| Health endpoint | http://127.0.0.1:8000/api/v1/health |

## Demo Student Accounts

For local synthetic demonstration only:

| Email | Password |
|---|---|
| demo.student1@example.test | StudentDemo2026! |
| demo.student2@example.test | StudentDemo2026! |

These are not real university accounts.

## Testing Results

Latest recorded local test results, December 6, 2026:

| Test Suite | Passed | Failed | Skipped |
|---|---:|---:|---:|
| Backend and PostgreSQL | 277 | 0 | 0 |
| Frontend unit tests | 63 | 0 | 0 |
| Browser E2E tests | 41 | 0 | 0 |
| Total | 381 | 0 | 0 |

Additional checks:

- TypeScript type checking: Passed
- Frontend lint: Passed
- Production build: Passed
- Automated accessibility checks: Passed
- Arabic RTL browser test: Passed
- Mobile overflow browser test: Passed

Browser E2E tests use a contract mock API.
Live functional testing is performed separately.

## Running Backend Tests

Create a separate test database once:

    docker exec sua-postgres psql -U sua -d postgres -c "CREATE DATABASE sua_test;"

Then:

    cd backend
    source .venv/bin/activate
    export TEST_POSTGRES_URL="postgresql+psycopg://sua:sua_local_dev_2026@127.0.0.1:5433/sua_test"
    python -m pytest tests -q -rs

Never use the application database as the test database.

## Running Frontend Tests

    cd frontend
    npm ci
    npm run typecheck
    npm run lint
    npm run build
    npm run test

For browser tests, ensure Python and PyYAML are available:

    npx playwright install chromium
    npm run test:e2e

Playwright uses an isolated frontend on port 5174 and a
contract mock API on port 4010.

## Project Documentation

- [Business Analysis V1.1](docs/02-business-analysis/)
- [System Architecture](docs/architecture/)
- [Implementation Handoff](docs/implementation-handoff/)
- [Backend Integration Notes](backend/INTEGRATION_NOTES.md)

Additional project deliverables are maintained separately
until their final review and upload.

## Security and Privacy

The system implements server-side authentication,
role-based authorization, CSRF protection, optimistic
concurrency controls and academic reference versioning.

The AI assistant includes a best-effort personal-data
screen and uses a local model.

Production security hardening and formal KVKK compliance
assessment remain outside the verified prototype scope.

## Known Limitations

- Academic reference data includes synthetic and
  provisional information.
- Official academic rules require human verification.
- Complete GPA and graduation results are withheld
  when required academic rules remain unresolved.
- The local AI model can associate a numerical value
  with the wrong subject.
- Numerical validation rejects the observed incorrect
  practical-attendance claim, but the assistant may
  withhold an answer even when relevant evidence exists.
- Automated tests do not establish universal AI accuracy
  or complete production readiness.
- Live university information system integration is
  not implemented.
- Local startup and deployment require final verification.

## Academic Disclaimer

This project is an academic software prototype.

It does not perform official course registration,
modify official university grades, approve graduation
or replace decisions made by university authorities.
