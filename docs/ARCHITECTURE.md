# MemoryCare: Technical Architecture & System Design Documentation

> ### ⚠️ Mandatory Medical Disclaimer
> **"MemoryCare is a supportive cognitive engagement and memory assistance platform. It is not a medical diagnostic tool and does not replace professional medical advice, diagnosis, or treatment."**

---

## 1. Executive Architectural Overview

MemoryCare is developed as a modular, loosely coupled web application on the **Django 5.2** framework. The architecture adheres strictly to the **Model-View-Template (MVT)** design pattern, augmented with dedicated service layers (`services/`) to encapsulate core business and clinical logic outside Django views and models.

The system is designed with three foundational engineering principles:
1. **Clinical Safety & Non-Diagnostic Personalization:** Algorithmic adjustments are explainable, compassionate, and non-stigmatizing.
2. **Multi-Tenant Cross-Caregiver Data Isolation:** Zero data leakage across caregiver boundaries via strict ORM filtering and ownership gates.
3. **Inclusive Ergonomics & Accessibility (WCAG 2.1 AA):** High-contrast UI, adjustable typography, accessible touch targets, and regional multilingual speech support.

---

## 2. Django Application Decomposition

The project is structured into eight focused Django applications, each governing an isolated domain:

```
MemoryCare/
├── accounts/          # Identity, role-based access control (RBAC), and session management
├── patients/          # Clinical profiles, caregiver-patient links, and voice assistance preferences
├── games/             # 5 cognitive minigames, cultural objects, and telemetry result API
├── memories/          # Reminiscence albums ("People I Know" and "Life Stories")
├── reminders/         # Medication, appointment, and routine scheduler with recurrence
├── ai_engine/         # Rule-based adaptive difficulty engine and clinical caregiver alerts
├── analytics/         # Progress aggregation, rolling historical summaries, and Chart.js telemetry
├── core/              # Global layout, i18n middleware, seed management commands
└── memorycare/        # Project settings, URL routing, and WSGI/ASGI handlers
```

### Module Responsibilities Matrix

| Application | Primary Responsibility | Key Models | Key Services / Entrypoints |
| :--- | :--- | :--- | :--- |
| **`accounts`** | User credentials, role assignment, login/logout, RBAC enforcement. | `User` (extends `AbstractUser`) | `@role_required` decorator, `dashboard_redirect_view` |
| **`patients`** | Clinical demographics, dementia staging, emergency contacts, caregiver links. | `PatientProfile`, `CaregiverPatientRelationship` | `get_caregiver_patient`, `voice_settings_api_view` |
| **`games`** | Cognitive stimulation games, cultural assets, result telemetry recording. | `Game`, `GameSession`, `ContentItem` | `api_save_session_view`, `orientation.py`, `patterns.py` |
| **`memories`** | Familiar people recognition, life milestone chronicles, audio notes. | `FamiliarPerson`, `LifeMemory` | `validate_image_file`, `validate_audio_file` |
| **`reminders`** | Medication, clinical appointment, and gentle routine scheduling. | `Reminder` | `Reminder.mark_as_done()`, `my_today_view` |
| **`ai_engine`** | Explainable adaptive difficulty calibration, caregiver alert generation. | `DifficultyRecommendation`, `Alert` | `process_session_adaptive_difficulty`, `evaluate_and_generate_alerts` |
| **`analytics`** | Daily telemetry aggregation, adherence rates, Chart.js datasets. | `ProgressRecord` | `aggregate_daily_progress`, `get_analytics_summary`, `get_chart_data` |
| **`core`** | Multilingual preferences, landing pages, realistic demo data seeding. | None (Coordinates core) | `PatientLanguagePreferenceMiddleware`, `seed_demo_data.py` |

---

## 3. Comprehensive Database Schema & Model Relationships

### Entity-Relationship Diagram (ERD)

```mermaid
erDiagram
    USER ||--o| PATIENT_PROFILE : "has profile"
    USER ||--o{ CAREGIVER_PATIENT_RELATIONSHIP : "acts as caregiver"
    PATIENT_PROFILE ||--o{ CAREGIVER_PATIENT_RELATIONSHIP : "linked with"
    PATIENT_PROFILE ||--o{ GAME_SESSION : "records"
    GAME ||--o{ GAME_SESSION : "evaluated in"
    PATIENT_PROFILE ||--o{ REMINDER : "receives"
    USER ||--o{ REMINDER : "schedules"
    PATIENT_PROFILE ||--o{ FAMILIAR_PERSON : "recognizes"
    USER ||--o{ FAMILIAR_PERSON : "created by"
    PATIENT_PROFILE ||--o{ LIFE_MEMORY : "recalls"
    USER ||--o{ LIFE_MEMORY : "created by"
    PATIENT_PROFILE ||--o{ DIFFICULTY_RECOMMENDATION : "receives"
    GAME ||--o{ DIFFICULTY_RECOMMENDATION : "calibrates"
    PATIENT_PROFILE ||--o{ ALERT : "triggers"
    PATIENT_PROFILE ||--o{ PROGRESS_RECORD : "aggregates into"

    USER {
        int id PK
        string username UK
        string email
        string password
        string role "PATIENT|CAREGIVER|DOCTOR|ADMIN"
        string first_name
        string last_name
        string phone_number
        string relationship_to_patient
        string preferred_language
        boolean is_staff
        boolean is_superuser
    }

    PATIENT_PROFILE {
        int id PK
        int user_id FK,UK "OneToOne"
        int age
        string dementia_stage "EARLY|MIDDLE|LATE"
        string preferred_language
        string emergency_contact_name
        string emergency_contact_number
        string address
        string profile_photo
        boolean voice_assistance_enabled
        float voice_speed
        string voice_language
        datetime created_at
        datetime updated_at
    }

    CAREGIVER_PATIENT_RELATIONSHIP {
        int id PK
        int caregiver_id FK
        int patient_id FK
        string relationship_type
        datetime created_at
    }

    GAME {
        int id PK
        string title
        string slug UK
        string description
        string instructions
        string category "MEMORY|RECALL|ORIENTATION|PATTERN"
        string difficulty_level "EASY|MEDIUM|HARD"
        string thumbnail
        boolean is_active
        datetime created_at
    }

    CONTENT_ITEM {
        int id PK
        string name
        string category "HOUSEHOLD|FOOD|ATTIRE|NATURE|CULTURAL|MONUMENT"
        string difficulty_level "EASY|MEDIUM|HARD"
        string image
        string english_translation
        string assamese_translation
        string hindi_translation
        json additional_translations
        boolean is_active
    }

    GAME_SESSION {
        int id PK
        int patient_id FK
        int game_id FK
        int score
        int max_score
        int time_taken_seconds
        int mistakes_count
        string difficulty_level "EASY|MEDIUM|HARD"
        string completion_status "COMPLETED|ABANDONED"
        datetime session_date
    }

    REMINDER {
        int id PK
        int patient_id FK
        string category "MEDICATION|APPOINTMENT|ROUTINE"
        string title
        string description
        datetime reminder_datetime
        string repeat_pattern "ONCE|DAILY|WEEKLY|CUSTOM"
        string status "PENDING|DONE|MISSED"
        int created_by_id FK
        datetime completed_at
        datetime created_at
        datetime updated_at
    }

    FAMILIAR_PERSON {
        int id PK
        int patient_id FK
        string name
        string relationship
        string photograph
        string short_description
        string voice_note
        int created_by_id FK
        datetime created_at
        datetime updated_at
    }

    LIFE_MEMORY {
        int id PK
        int patient_id FK
        string title
        string description
        string photograph
        date event_date
        string category "CULTURAL_FESTIVAL|FAMILY_MILESTONE|CHILDHOOD_YOUTH|WORK_CAREER|PLACES_TRAVEL|NATURE_FOLKLORE|OTHER"
        string festival_name
        string voice_recording
        int created_by_id FK
        datetime created_at
        datetime updated_at
    }

    DIFFICULTY_RECOMMENDATION {
        int id PK
        int patient_id FK
        int game_id FK
        string current_difficulty "EASY|MEDIUM|HARD"
        string recommended_difficulty "EASY|MEDIUM|HARD"
        string decision "INCREASE|MAINTAIN|DECREASE"
        string reason_code
        string explanation
        json metrics_evaluated
        datetime created_at
    }

    ALERT {
        int id PK
        int patient_id FK
        string alert_type "ENGAGEMENT_DROP|PERFORMANCE_SHIFT|MISSED_MEDICATION|REPEATED_MISSED_ROUTINES|GENERAL"
        string severity "INFO|WARNING|CRITICAL"
        string title
        string description
        string dedup_key
        boolean is_read
        boolean is_resolved
        datetime resolved_at
        datetime created_at
        json context_data
    }

    PROGRESS_RECORD {
        int id PK
        int patient_id FK
        date record_date UK "with patient_id"
        int games_played_count
        float average_score
        int total_time_spent_seconds
        int total_mistakes_count
        int reminders_completed_count
        int reminders_missed_count
        float reminder_adherence_percentage
        datetime created_at
        datetime updated_at
    }
```

---

## 4. Authentication Flow & Role-Based Access Control (RBAC)

### Role Hierarchy & Permissions Matrix

MemoryCare defines four discrete user roles managed via `accounts.models.User.Role`:

| Role | Accessible Views & Portals | Access Boundary |
| :--- | :--- | :--- |
| **`PATIENT`** | Patient Dashboard (`/accounts/patient/`), 5 Mini-Games (`/games/`), "My Today" Schedule (`/reminders/today/`), Reminiscence Albums (`/memories/patient/`). | Strictly restricted to self records. Cannot access caregiver analytics, management, or other patients. |
| **`CAREGIVER`**| Caregiver Dashboard (`/accounts/caregiver/`), Patient Management (`/patients/`), Reminders Manager (`/reminders/`), Album Manager (`/memories/`), Clinical Analytics (`/analytics/`), Adaptive Insights (`/ai/insights/`). | Restricted strictly to patients linked via `CaregiverPatientRelationship`. Cannot view unlinked patients. |
| **`DOCTOR`**   | Doctor Overview (`/accounts/doctor/`), Clinical Analytics Dashboard (`/analytics/`), Adaptive Difficulty Insights (`/ai/insights/`). | Read-only clinical telemetry across assigned patients. |
| **`ADMIN`**    | Complete System Access, Django Administration Panel (`/admin/`), Content Item Management, Seed Commands. | Global superuser access. |

### Authentication & Redirection Workflow

```mermaid
flowchart TD
    Start([User navigates to /accounts/login/]) --> Input[User submits credentials]
    Input --> ValidAuth{Credentials Valid?}
    ValidAuth -- No --> ErrorMsg[Render Error: Incorrect username or password] --> Start
    ValidAuth -- Yes --> CheckRole{Inspect User.role}
    CheckRole -- PATIENT --> PtDash[/accounts/patient/ - Patient Dashboard/]
    CheckRole -- CAREGIVER --> CgDash[/accounts/caregiver/ - Caregiver Portal/]
    CheckRole -- DOCTOR --> DocDash[/accounts/doctor/ - Clinical Telemetry/]
    CheckRole -- ADMIN --> AdminDash[/admin/ - Django Administration/]
```

### Security Gate Implementation (`get_caregiver_patient`)
Any caregiver attempting to access patient details, memory albums, reminders, or analytics is routed through `get_caregiver_patient`:
```python
def get_caregiver_patient(user, patient_id):
    if user.is_superuser or getattr(user, 'role', '') == 'ADMIN':
        return get_object_or_404(PatientProfile, id=patient_id)
    return get_object_or_404(PatientProfile, id=patient_id, caregivers=user)
```
If an unlinked caregiver attempts to manipulate or query an arbitrary `patient_id`, the ORM query raises an HTTP 404 (Not Found), preventing information disclosure and Insecure Direct Object References (IDOR).

---

## 5. Cognitive Game Telemetry & Submission Architecture

The cognitive games arena runs on client-side JavaScript that communicates with the Django backend via an authenticated JSON API.

```mermaid
sequenceDiagram
    autonumber
    actor Patient
    participant Browser as Game Arena (JS)
    participant GameAPI as api_save_session_view
    participant AdaptiveService as process_session_adaptive_difficulty
    participant DB as Relational Database

    Patient->>Browser: Interacts with game (e.g. Word & Object Recognition)
    Browser->>Browser: Tracks score, duration, mistakes, and difficulty
    Browser->>GameAPI: POST /games/session/api/ (JSON Payload)
    Note over GameAPI: Server enforces patient identity strictly<br/>from request.user. Reject client-spoofed patient_id.
    GameAPI->>GameAPI: Validate data types (score >= 0, time >= 0, mistakes >= 0)
    GameAPI->>DB: INSERT INTO games_gamesession (...)
    GameAPI->>AdaptiveService: Evaluate session for difficulty adjustment
    AdaptiveService->>DB: Fetch last 3 sessions for (patient, game)
    AdaptiveService->>AdaptiveService: Execute deterministic rule logic
    AdaptiveService->>DB: INSERT INTO ai_engine_difficultyrecommendation (...)
    GameAPI-->>Browser: HTTP 201 Created + recommended_difficulty + explanation
    Browser-->>Patient: Celebrate session completion & offer replay or return
```

---

## 6. Explainable Rule-Based Adaptive Difficulty System (`ai_engine`)

The adaptive difficulty service in `ai_engine/services/adaptive_difficulty.py` adjusts cognitive game complexity to maintain patient engagement without inducing anxiety or cognitive fatigue.

### Core Deterministic Decision Rules

```mermaid
flowchart TD
    Start([Session Completed]) --> HistoryCheck{Recent Sessions < 3?}
    HistoryCheck -- Yes --> Rule0[Decision: MAINTAIN<br/>Reason: INSUFFICIENT_HISTORY<br/>Action: Keep baseline difficulty]
    HistoryCheck -- No --> CheckMastery{Avg Score >= 90% and<br/>Mistakes <= 1 and<br/>Trend Positive?}
    CheckMastery -- Yes --> CheckMaxDiff{At Maximum Difficulty?}
    CheckMaxDiff -- Yes --> RuleMax[Decision: MAINTAIN<br/>Reason: MAX_DIFFICULTY_REACHED]
    CheckMaxDiff -- No --> RuleIncrease[Decision: INCREASE<br/>Reason: CONSISTENT_HIGH_MASTERY<br/>Action: Step up challenge e.g. Easy -> Medium]
    CheckMastery -- No --> CheckStruggle{Avg Score < 60% or<br/>Latest Mistakes >= 3 or<br/>Struggling trend?}
    CheckStruggle -- Yes --> CheckMinDiff{At Minimum Difficulty?}
    CheckMinDiff -- Yes --> RuleMin[Decision: MAINTAIN<br/>Reason: MIN_DIFFICULTY_REACHED<br/>Action: Remain at comforting baseline]
    CheckMinDiff -- No --> RuleDecrease[Decision: DECREASE<br/>Reason: SUSTAINED_CHALLENGE / RISING_MISTAKES<br/>Action: Ease challenge e.g. Medium -> Easy]
    CheckStruggle -- No --> RuleMaintain[Decision: MAINTAIN<br/>Reason: INCONSISTENT_PERFORMANCE<br/>Action: Maintain current level for stability]
```

### Ethical Guardrails
1. **No Medical Inference:** Explanations state explicitly: *"Observed day-to-day variance. Calibrating difficulty to promote comfort."*
2. **Never Cross-Compare Patients:** Performance is strictly evaluated against the patient's own historical baseline window.

---

## 7. Clinical Analytics & Aggregation Engine (`analytics`)

The analytics module continuously compiles granular session telemetry into aggregated daily and weekly clinical adherence records.

### Aggregation Pipeline (`analytics.services.aggregate_daily_progress`)

```mermaid
flowchart LR
    Sessions[(Game Sessions for Date)] --> Aggregator[analytics.services.aggregate_daily_progress]
    Reminders[(Reminders for Date)] --> Aggregator
    Aggregator --> ComputeScores[Compute Average Score, Total Duration & Mistakes]
    Aggregator --> ComputeAdherence[Compute Completed vs Missed Reminders & Adherence %]
    ComputeScores --> UpsertRecord[atomic get_or_create ProgressRecord]
    ComputeAdherence --> UpsertRecord
    UpsertRecord --> Output[(ProgressRecord Table)]
```

### Chart.js Telemetry Serializer (`get_chart_data`)
The service compiles records into JSON payloads powering five interactive charts:
1. **Daily Score Trend:** Chronological average accuracy percentage.
2. **Weekly Score Trend:** Weekly moving average scores.
3. **Games Played Bar Chart:** Frequency of daily cognitive engagement.
4. **Time Spent Line Chart:** Total duration in minutes.
5. **Medication & Routine Adherence Chart:** Percentage compliance tracking.

---

## 8. Routine & Medication Scheduling Workflow (`reminders`)

Reminders follow an automated state machine that guarantees recurrence without duplicate records.

```mermaid
stateDiagram-v2
    [*] --> PENDING: Scheduled by Caregiver
    PENDING --> DONE: Patient or Caregiver taps "Done"
    PENDING --> MISSED: System detects reminder_datetime < now
    DONE --> PENDING: If repeat_pattern != ONCE, calculate next datetime
    MISSED --> PENDING: If recurring, next period creates future instance
    DONE --> [*]: If repeat_pattern == ONCE
```

When a reminder is completed:
1. Status is marked `DONE` and `completed_at` is stamped.
2. If `repeat_pattern` is `DAILY`, a new reminder is calculated at `current_datetime + 1 day`.
3. If `repeat_pattern` is `WEEKLY`, next occurrence is set to `current_datetime + 7 days`.
4. Idempotent checking prevents duplicate scheduling for the same target window.

---

## 9. Multilingual Translation & Accessibility Engine

### Django Internationalization Architecture
Translations are compiled using binary `.mo` catalogs generated from GNU gettext `.po` files:
- **`locale/as/LC_MESSAGES/django.po`:** Assamese (অসমীয়া) UI strings.
- **`locale/hi/LC_MESSAGES/django.po`:** Hindi (हिन्दी) UI strings.
- **`locale/en/LC_MESSAGES/django.po`:** English base strings.

### Language Preference Middleware (`core.middleware.PatientLanguagePreferenceMiddleware`)
Executes on every incoming request:
1. If the authenticated user is a patient with a configured `preferred_language` (`as`, `hi`, `en`), the middleware activates that locale automatically.
2. If language session cookie is set via the UI selector (`/i18n/setlang/`), that preference is preserved.
3. If no preference is detected, falls back to browser `Accept-Language` or default `en`.

---

## 10. Verification & Test Suite Summary

The entire architecture is verified by **198 automated unit, integration, and security tests**:

```text
Ran 198 tests in 571.556s

OK (All tests passing)
```

The system demonstrates zero regressions, full cross-caregiver isolation, idempotent seeding, and resilient error recovery across all clinical and cognitive modules.
