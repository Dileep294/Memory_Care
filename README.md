# MemoryCare: Assistive Cognitive & Reminiscence Platform for Elderly Dementia Care

[![Django](https://img.shields.io/badge/Django-5.2-092E20?logo=django&logoColor=white)](https://www.djangoproject.com/)
[![Python](https://img.shields.io/badge/Python-3.11%20%7C%203.12%20%7C%203.13-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Tests](https://img.shields.io/badge/Tests-198%20Passing-brightgreen.svg)]()
[![Accessibility](https://img.shields.io/badge/Accessibility-WCAG%202.1%20AA%20Compliant-blue.svg)]()

> ### ⚠️ Important Disclaimer
> **"MemoryCare is a supportive cognitive engagement and memory assistance platform. It is not a medical diagnostic tool and does not replace professional medical advice, diagnosis, or treatment."**

---

## 1. Project Overview

**MemoryCare** is an assistive healthcare platform engineered to enhance the daily lives, cognitive comfort, and reminiscence therapy of elderly individuals living with early-to-moderate dementia, Alzheimer's disease, and age-related memory impairment. 

Designed with deep cultural resonance for North Eastern India (Assam, Meghalaya, Nagaland, and Manipur) and broader multilingual communities, MemoryCare bridges the communication gap between dementia patients and their family caregivers. It integrates culturally tailored cognitive games, multimedia reminiscence albums ("People I Know" and "Life Stories"), accessible routine schedules, an explainable rule-based adaptive difficulty engine, and a caregiver clinical analytics dashboard.

---

## 2. Problem Statement

Dementia and Alzheimer's disease present profound cognitive, emotional, and logistical challenges:
1. **Cognitive Alienation & Anxiety:** Generic cognitive stimulation tools often use unfamiliar Western concepts that disorient elderly patients in non-Western cultures, creating frustration rather than comfort.
2. **Loss of Personal & Cultural Grounding:** As short-term memory fades, patients struggle to recognize close family members and forget cherished life milestones.
3. **Medication & Routine Non-Adherence:** Daily medication and hydration routines are frequently missed, leading to secondary health crises.
4. **Caregiver Burnout & Guesswork:** Caregivers lack transparent, objective telemetry to track daily cognitive engagement without imposing stressful clinical tests.
5. **Accessibility & Digital Divide:** Standard software interfaces feature small touch targets, complex navigation, low-contrast text, and lack regional voice assistance for elderly users with vision or motor limitations.

---

## 3. Key Objectives

- **Provide Culturally Grounded Reminiscence Therapy:** Stimulate long-term memory retrieval using familiar cultural objects (Gamosa, Japi, Bihu Dhol, Assam Tea, Hornbill, Rhinoceros) and personal family media.
- **Ensure Accessibility for Elderly Users:** Deliver a calming, tactile UI featuring high contrast, adjustable typography, large touch buttons, visible focus rings, and browser-native voice assistance (Text-to-Speech).
- **Deliver Explainable, Ethical AI Personalization:** Automatically calibrate cognitive game difficulty using transparent, rule-based clinical thresholds rather than opaque "black-box" models.
- **Support Multilingual Engagement:** Provide first-class localization for **English, Assamese (অসমীয়া), and Hindi (हिन्दी)**, architected for regional language expansion (Bodo, Manipuri, Khasi, Mizo).
- **Equip Caregivers with Longitudinal Analytics:** Aggregate daily cognitive scores, time spent, mistakes, and medication adherence trends into intuitive Chart.js dashboards.
- **Enforce Strict Privacy & Multi-Tenant Data Isolation:** Ensure zero cross-caregiver data leakage so caregivers only access clinical records of their directly linked patients.

---

## 4. System Features

### 🧩 Cognitive Stimulation Mini-Games
1. **Assam Cultural Memory Match:** Tactile card-matching game featuring regional treasures (Easy: 4 pairs, Medium: 6 pairs, Hard: 8 pairs).
2. **Who Is This? (Picture Recall):** Patient-isolated personal photo recognition quizzing face portraits against family relationship cues.
3. **Word and Object Recognition:** Multilingual object-naming activity displaying authentic regional items with 3–4 randomized choices.
4. **Daily Orientation & Awareness:** Compassionate time-and-place anchoring querying current day, date, month, year, and caregiver-configured residence.
5. **Festive Pattern Recognition:** Sequence recognition challenging patients to identify the missing next item in colorful shape and cultural motif sequences.

### 📖 Reminiscence Albums ("People I Know" & "Life Stories")
- **"People I Know" Directory:** Large portrait cards of family members, caregivers, and doctors with familiar names, relationship tags, and optional audio voice greetings.
- **"Life Story & Memories" Chronicle:** Cherished milestones, festival celebrations (Rongali Bihu, Hornbill Festival, Wangala), and life memories with archival photographs and gentle narratives.

### ⏰ Routine & Medication Reminders ("My Today")
- **Elderly-Friendly Schedule View:** Color-coded cards for morning, afternoon, and evening medications, doctor appointments, and gentle daily routines (e.g., garden strolls, evening tea).
- **Single-Tap Completion:** Simple confirmation with warm, positive feedback and automated next-instance calculation for daily/weekly recurring schedules.

### 🧠 Explainable Rule-Based Adaptive Difficulty (`ai_engine`)
- **Non-Diagnostic Philosophy:** Calibrates cognitive challenge strictly for engagement and stress reduction—never as a medical diagnostic score.
- **Transparent Directional Rules:**
  - *Consistently high accuracy (>=90%) with minimal mistakes over 3 sessions* -> Increases challenge level.
  - *Sustained difficulty (<60%) or rising mistake counts (>=3)* -> Gently eases difficulty to prevent frustration and fatigue.
  - *Insufficient baseline (<3 sessions) or inconsistent variance* -> Maintains comfortable baseline level.
- **Clinical Explanations:** Every adjustment generates human-readable clinical rationale accessible to caregivers.

### 📊 Caregiver Analytics & Clinical Adherence Dashboard (`analytics`)
- **Aggregated Telemetry:** Daily and weekly average scores, total duration, mistake trends, and medication adherence percentages.
- **Interactive Chart.js Visualizations:** Score trends, activity frequency, duration charts, and medication adherence trackers.
- **Multi-Range Presets:** 7-day, 14-day, 30-day, and custom date range filters.
- **Caregiver Alert System:** Proactive notifications for missed medications, sustained engagement drops, and notable progress milestones.

### 🌐 Multilingual Support & Assistive Accessibility
- **Django Internationalization (i18n):** Complete gettext translation catalogs for English, Assamese, and Hindi.
- **Accessibility Toolbar:** Real-time font size adjustment (Normal, Large, Extra Large), High Contrast toggle, and screen-reader compliant ARIA labels.
- **Browser Text-to-Speech (TTS):** Spoken game instructions, reminder announcements, and celebratory feedback in the patient's chosen language.

### 🛡️ Administrative Control & Data Safety
- **Customized Django Admin:** Filtered, searchable admin modules for Users, Patients, Games, Reminders, Memories, Alerts, and Progress Records.
- **Realistic Demonstration Seeding:** `python manage.py seed_demo_data` populates authentic test fixtures with complete multi-caregiver isolation and 14 days of telemetry.
- **Safe Reset Barrier:** `--reset --confirm` safely purges `@demo.memorycare.local` data without ever modifying real patient data.

---

## 5. Technology Stack

| Layer | Technology / Library | Purpose |
| :--- | :--- | :--- |
| **Backend Framework** | **Django 5.2** (Python 3.11+) | Core web framework, ORM, authentication, admin, and internationalization. |
| **Database** | **SQLite 3** (Dev) / **PostgreSQL** (Prod ready) | Relational data persistence with foreign key constraints and transactional integrity. |
| **Frontend Templates** | **Django Templates (DTL) + HTML5** | Server-rendered accessible templates with semantic WCAG 2.1 AA markup. |
| **Styling & Design** | **Bootstrap 5.3 + Custom MemoryCare CSS** | Responsive, high-contrast, large-touch interface styled for elderly ergonomics. |
| **Client-Side Scripting**| **Vanilla JavaScript (ES6+)** | Accessible modal management, game mechanics, voice synthesis, and dynamic charts. |
| **Data Visualization** | **Chart.js 4.4** | Interactive canvas-based line, bar, and doughnut charts for clinical telemetry. |
| **Image Processing** | **Pillow 13.0** | Verification, dimension validation, and format checking for uploaded patient media. |
| **Internationalization**| **GNU gettext (`.po` / `.mo`)** | Bilingual and trilingual UI catalog compilation. |
| **Audio & Speech** | **Web Speech API (`SpeechSynthesis`)** | Zero-latency, privacy-preserving browser text-to-speech without cloud audio recording. |

---

## 6. Installation & Setup Instructions

### Prerequisites
- Python 3.11, 3.12, or 3.13 installed.
- Git installed on your system.

### Step 1: Clone the Repository
```bash
git clone https://github.com/your-username/MemoryCare.git
cd MemoryCare
```

### Step 2: Create and Activate Virtual Environment

**On Windows (PowerShell):**
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**On Linux / macOS:**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### Step 3: Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 4: Apply Database Migrations
```bash
python manage.py migrate
```

### Step 5: Seed Base Games and Cultural Content Items
```bash
python manage.py seed_games_and_content
```

### Step 6: Seed Demonstration Data (Optional but Recommended)
Populates realistic fictional patients, caregivers, doctors, 14 days of historical game telemetry, reminders, and alerts:
```bash
python manage.py seed_demo_data
```

*(To reset demonstration data safely at any time, run: `python manage.py seed_demo_data --reset --confirm`)*

### Step 7: Start the Development Server
```bash
python manage.py runserver
```
Visit `http://127.0.0.1:8000/` in your browser.

---

## 7. Demonstration Accounts

When `seed_demo_data` is executed, the following pre-configured demonstration accounts are available (Default password for all demo accounts: **`SafeDemoPass123!`**):

| Username | Role | Managed Patients / Focus | Cultural Context |
| :--- | :--- | :--- | :--- |
| **`rumi_caregiver`** | Caregiver | Hemanta Borah (74, Mild), Meera Borah (71, Moderate) | Guwahati, Assam (Assamese) |
| **`deepak_caregiver`** | Caregiver | Ramen Saikia (78, Moderate), Pranita Saikia (75, Early) | Jorhat, Assam (Tea Gardens) |
| **`anita_caregiver`** | Caregiver | Bhaben Roy (69, Early Stage) | Shillong / Guwahati (Hindi/English) |
| **`dr_sarma`** | Doctor | Clinical Consultant (Geriatric Specialist) | Senior Memory Clinic |
| **`admin_demo`** | Administrator | Full Django Admin & System Access (`/admin/`) | Staff Superuser |
| **`hemanta_borah`** | Patient | Direct login for elderly patient game & schedule portal | Assamese / Mild Stage |

---

## 8. Running Automated Tests

MemoryCare includes an extensive suite of **198 unit, integration, and security tests**:

```bash
# Run all tests across the entire application
python manage.py test

# Run tests for specific modules
python manage.py test accounts       # Authentication, RBAC, Password Hashing
python manage.py test patients       # Patient enrollment, Caregiver isolation
python manage.py test patients.test_voice # Voice assistance API & fallbacks
python manage.py test games          # Mini-games, Result API, scoring
python manage.py test memories       # Photo albums, stories, file validators
python manage.py test reminders      # Medication schedules, recurrence
python manage.py test ai_engine      # Adaptive difficulty rules, alerts
python manage.py test analytics      # Progress records, Chart.js telemetry
python manage.py test core.test_admin_and_demo       # Admin customization & seeding
python manage.py test core.test_i18n_accessibility   # Multilingual & a11y toolbar
```

---

## 9. System Architecture & Workflows

### Django Project Directory Layout
```text
MemoryCare/
├── accounts/          # Custom User model, authentication, login/logout, RBAC decorators
├── patients/          # Patient profiles, caregiver relationships, voice settings API
├── games/             # 5 cognitive games, cultural content items, session result API
│   └── services/      # Question generators for Daily Orientation and Patterns
├── memories/          # Reminiscence albums ("People I Know", "Life Stories"), file validators
├── reminders/         # Medication, appointment & routine scheduler, recurrence engine
├── ai_engine/         # Explainable adaptive difficulty service, caregiver alert engine
│   └── services/      # Rule-based difficulty evaluation, baseline analyzer, alerts
├── analytics/         # Progress aggregation service, Chart.js telemetry API, dashboard
├── core/              # Landing page, navigation routing, language preference middleware
│   └── management/    # seed_demo_data and seed_games_and_content commands
├── memorycare/        # Project settings, URL dispatching, WSGI/ASGI configuration
├── locale/            # Multilingual gettext catalogs (as, hi, en)
├── static/            # CSS styles, accessible JavaScript, icons, illustrations
├── templates/         # DTL templates organized by application
└── manage.py          # Django administrative entrypoint
```

### Entity Relationship Diagram (ERD)

```mermaid
erDiagram
    USER ||--o| PATIENT_PROFILE : "has"
    USER ||--o{ CAREGIVER_PATIENT_RELATIONSHIP : "manages"
    PATIENT_PROFILE ||--o{ CAREGIVER_PATIENT_RELATIONSHIP : "linked_to"
    PATIENT_PROFILE ||--o{ GAME_SESSION : "plays"
    GAME ||--o{ GAME_SESSION : "recorded_for"
    PATIENT_PROFILE ||--o{ REMINDER : "scheduled_for"
    USER ||--o{ REMINDER : "created_by"
    PATIENT_PROFILE ||--o{ FAMILIAR_PERSON : "knows"
    PATIENT_PROFILE ||--o{ LIFE_MEMORY : "cherishes"
    PATIENT_PROFILE ||--o{ DIFFICULTY_RECOMMENDATION : "calibrated_for"
    GAME ||--o{ DIFFICULTY_RECOMMENDATION : "calibrated_on"
    PATIENT_PROFILE ||--o{ ALERT : "monitored_for"
    PATIENT_PROFILE ||--o{ PROGRESS_RECORD : "aggregated_into"

    USER {
        int id PK
        string username
        string role "PATIENT|CAREGIVER|DOCTOR|ADMIN"
        string email
        string preferred_language
    }

    PATIENT_PROFILE {
        int id PK
        int user_id FK
        int age
        string dementia_stage "EARLY|MIDDLE|LATE"
        string emergency_contact_name
        string emergency_contact_number
        boolean voice_assistance_enabled
        float voice_speed
        string voice_language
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
        datetime session_date
    }

    REMINDER {
        int id PK
        int patient_id FK
        string category "MEDICATION|APPOINTMENT|ROUTINE"
        string title
        datetime reminder_datetime
        string repeat_pattern "ONCE|DAILY|WEEKLY|CUSTOM"
        string status "PENDING|DONE|MISSED"
    }

    ALERT {
        int id PK
        int patient_id FK
        string alert_type "MISSED_MEDICATION|ENGAGEMENT_DROP|PERFORMANCE_SHIFT"
        string severity "INFO|WARNING|CRITICAL"
        string title
        boolean is_resolved
    }

    PROGRESS_RECORD {
        int id PK
        int patient_id FK
        date record_date
        int games_played_count
        float average_score
        float reminder_adherence_percentage
    }
```

---

## 10. Data Flow Architecture

### 1. Patient Registration & Caregiver Association
```mermaid
sequenceDiagram
    autonumber
    actor Caregiver
    participant Browser
    participant PatientView as patients.views.patient_create_view
    participant DB as SQLite / PostgreSQL

    Caregiver->>Browser: Enrolls loved one (Name, Age, Dementia Stage, Emergency Contact)
    Browser->>PatientView: POST /patients/add/ (CSRF protected)
    PatientView->>DB: Atomic Transaction: Create User (Role=PATIENT)
    PatientView->>DB: Create PatientProfile linked to User
    PatientView->>DB: Create CaregiverPatientRelationship (caregiver, patient, relationship_type)
    DB-->>PatientView: Committed
    PatientView-->>Browser: Redirect to /patients/<id>/ (Patient Detail)
```

### 2. Cognitive Game Session & Adaptive Calibration Loop
```mermaid
sequenceDiagram
    autonumber
    actor Patient
    participant GameArena as Client-Side Game (JS)
    participant GameAPI as games.views.api_save_session_view
    participant AdaptiveAI as ai_engine.services.adaptive_difficulty
    participant DB as Relational Database

    Patient->>GameArena: Completes mini-game (e.g. Memory Match)
    GameArena->>GameAPI: POST /games/session/api/ (Score, Duration, Mistakes)
    GameAPI->>GameAPI: Validate session belongs strictly to request.user
    GameAPI->>DB: Save GameSession record
    GameAPI->>AdaptiveAI: process_session_adaptive_difficulty(session)
    AdaptiveAI->>DB: Query last 3 sessions for this patient & game
    AdaptiveAI->>AdaptiveAI: Evaluate mastery (>=90%) vs fatigue (mistakes >= 3)
    AdaptiveAI->>DB: Save DifficultyRecommendation (INCREASE / MAINTAIN / DECREASE)
    GameAPI-->>GameArena: Return 201 Created + Recommended Next Level
    GameArena-->>Patient: Display gentle celebratory summary
```

---

## 11. Screenshots & Interface Previews

| Interface | View Description | Placeholder / Preview |
| :--- | :--- | :---: |
| **Caregiver Analytics Dashboard** | Telemetry overview, score trends, Chart.js activity graph, and medication adherence. | `[ Screenshot: /analytics/ ]` |
| **"My Today" Daily Schedule** | Calming high-contrast schedule showing daily medication cards and single-tap "Done" buttons. | `[ Screenshot: /reminders/today/ ]` |
| **Assam Cultural Memory Match** | Tactile card grid with familiar items: Gamosa, Japi, Tea, Dhol, Rhino. | `[ Screenshot: /games/play/assam-cultural-match/ ]` |
| **"People I Know" Album** | High-visibility portrait gallery with relationship tags and warm voice greetings. | `[ Screenshot: /memories/patient/people/ ]` |
| **Accessibility Control Bar** | Font scaling controls (Normal, Large, XL), high-contrast toggle, and language selector. | `[ Screenshot: Fixed Top Header ]` |

---

## 12. Known Limitations & Future Scope

### Known Limitations
1. **Browser-Dependent Text-to-Speech:** Speech synthesis relies on the client browser's Web Speech API (`window.speechSynthesis`). While standard voices exist for English and Hindi on modern browsers, native Assamese voice synthesis depends on operating system language pack availability, gracefully falling back to visual cues.
2. **Development Concurrency:** The default development configuration uses SQLite. For multi-caregiver concurrent clinics with heavy write traffic, migrating to PostgreSQL is recommended.
3. **Local Media Serving:** In development (`DEBUG=True`), uploaded media is served directly by Django's static server. Production deployments should use an S3-compatible object storage service or Nginx with authenticated media access controls.

### Future Scope
- **Edge Speech Recognition:** Voice-driven response selection for patients with severe motor tremors.
- **Wearable Device Integration:** Heart rate and sleep tracking synchronization to correlate sleep patterns with cognitive session performance.
- **Expansion to Additional North Eastern Languages:** Complete translation catalogs for Bodo, Manipuri (Meiteilon), Khasi, and Mizo.

---

## 13. Project Links & Technical Documentation

- **[Detailed Technical Architecture Documentation](file:///c:/Users/dilee/OneDrive/Desktop/MemoryCare/docs/ARCHITECTURE.md)**: In-depth breakdown of module responsibilities, security models, and algorithms.
- **[Academic Report & Viva Examination Guide](file:///c:/Users/dilee/OneDrive/Desktop/MemoryCare/docs/ACADEMIC_REPORT.md)**: Comprehensive report structured for B.Tech Computer Science final-year project reviews and viva voce.

---

## 14. License

This project is licensed under the MIT License - see the `LICENSE` file for details.
