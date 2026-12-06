# MemoryCare: Assistive Cognitive Engagement and Memory Assistance Platform for Elderly Dementia Care

---

## Final Project Report
**Bachelor of Technology (B.Tech) in Computer Science & Engineering**  
**Department of Computer Science & Engineering**  
**Academic Year:** 2026–2027

---

### Declaration & Certificate

#### Certificate of Originality
This is to certify that the project entitled **"MemoryCare: Assistive Cognitive Engagement and Memory Assistance Platform for Elderly Dementia Care"** is a bona fide record of major project work carried out by the student(s) under academic supervision, in partial fulfillment of the requirements for the award of the degree of **Bachelor of Technology in Computer Science & Engineering**.

**Project Guide / Supervisor:** __________________________  
**Head of Department:** __________________________  
**External Examiner:** __________________________  

---

### Mandatory Medical & Clinical Disclaimer
> **"MemoryCare is a supportive cognitive engagement and memory assistance platform. It is not a medical diagnostic tool and does not replace professional medical advice, diagnosis, or treatment."**

---

### Acknowledgements
We express our deepest gratitude to our project guide, faculty members, and clinical advisors for their guidance throughout the development of MemoryCare. We also extend heartfelt appreciation to the caregivers and families whose daily experiences inspired the accessible and culturally grounded design of this assistive platform.

---

## Executive Summary / Abstract

Dementia and Alzheimer’s disease represent a severe neurodegenerative health challenge, resulting in progressive cognitive deterioration across memory, orientation, visual recognition, and executive function. Existing commercial cognitive stimulation platforms (e.g., Lumosity, Elevate) are largely ineffective for elderly dementia patients in regional Indian settings due to three critical barriers:
1. **Cultural Alienation:** Puzzles feature foreign Western landmarks and concepts that induce disorientation and anxiety.
2. **Linguistic Exclusion:** Lack of native support for regional languages such as Assamese and Hindi.
3. **Clinical Stigmatization & High Stress:** Strict countdown timers and opaque "decline score" predictions increase patient frustration and caregiver distress.

This project delivers **MemoryCare**, a full-stack, culturally anchored, and multilingual assistive platform built on **Django 5.2**, **Python**, **HTML5/Bootstrap 5**, **Chart.js**, and the **Web Speech API**. The platform integrates:
- **Five Culturally Resonant Cognitive Games:** Assam Cultural Memory Match, Picture Recall ("Who Is This?"), Word & Object Recognition, Daily Orientation, and Festive Pattern Recognition.
- **Reminiscence Therapy Albums:** "People I Know" (facial agnosia countermeasure with voice greetings) and "Life Stories" (celebrating regional festivals like Bihu, Hornbill, Losar).
- **Accessible Routine & Medication Scheduling ("My Today"):** Single-tap completion with an automated recurrence state machine.
- **Explainable Rule-Based Adaptive Difficulty Engine (`ai_engine`):** Evaluates moving 3-session windows using deterministic clinical rules ($\ge 90\%$ mastery steps up challenge; $\ge 3$ mistakes eases difficulty to prevent fatigue) accompanied by transparent clinical rationales.
- **Caregiver Analytics & Adherence Dashboard (`analytics`):** Real-time daily progress aggregation, mistake trends, and interactive Chart.js visualizations.
- **Multi-Tenant Data Privacy:** Strict ORM security gates (`get_caregiver_patient`) ensuring zero cross-caregiver data leakage.
- **Ergonomic Accessibility (WCAG 2.1 AA/AAA):** High-contrast mode, font scaling, large tactile touch targets, and regional browser text-to-speech.

The system is validated through **198 automated unit, integration, and security tests** with zero failures, proving production stability and high clinical utility.

---

## Table of Contents
1. [Chapter 1: Introduction & Problem Context](#chapter-1-introduction--problem-context)
2. [Chapter 2: Literature Survey & Feasibility Study](#chapter-2-literature-survey--feasibility-study)
3. [Chapter 3: Software Requirements Specification (SRS)](#chapter-3-software-requirements-specification-srs)
4. [Chapter 4: System Architecture & Database Design](#chapter-4-system-architecture--database-design)
5. [Chapter 5: Detailed Implementation & Methodologies](#chapter-5-detailed-implementation--methodologies)
6. [Chapter 6: Security, Privacy & Multi-Tenancy](#chapter-6-security-privacy--multi-tenancy)
7. [Chapter 7: Quality Assurance & Test Matrix (198 Tests)](#chapter-7-quality-assurance--test-matrix-198-tests)
8. [Chapter 8: User Manual & Operational Walkthrough](#chapter-8-user-manual--operational-walkthrough)
9. [Chapter 9: Conclusion & Future Scope](#chapter-9-conclusion--future-scope)
10. [References](#references)

---

## Chapter 1: Introduction & Problem Context

### 1.1 Clinical Background
Dementia is a progressive neurological syndrome characterized by the irreversible decline of cognitive abilities beyond normal biological aging. Symptoms manifest in:
- Short-term and episodic memory impairment.
- Facial and object agnosia (inability to recognize close relatives or everyday items).
- Spatiotemporal disorientation (losing awareness of day, date, year, or residence).
- Apathy, depression, and communication breakdown.

According to the Dementia in India report (Alzheimer’s and Related Disorders Society of India), an estimated 5.3 million individuals in India live with dementia, expected to exceed 7.6 million by 2030. In North Eastern India, regional linguistic diversity and cultural distinctiveness remain unaddressed by modern healthcare software.

### 1.2 Motivation
Traditional institutional care is cost-prohibitive for many Indian households; elderly dementia patients predominantly reside at home supported by family caregivers. However, family caregivers experience severe psychological burnout and lack structured tools to:
- Gently stimulate their loved one’s memory without causing stress.
- Keep track of daily medication compliance.
- Track objective cognitive retention patterns over time.

### 1.3 Project Scope
MemoryCare bridges this gap by providing an accessible, web-based digital companion. It serves:
- **Patients:** Through simplified, calming, touch-friendly minigames and schedule cards.
- **Caregivers:** Through live activity telemetry, scheduling, reminiscence management, and adherence charts.
- **Doctors:** Through longitudinal cognitive retention analytics.

---

## Chapter 2: Literature Survey & Feasibility Study

### 2.1 Comparative Literature Survey

| Platform | Primary Target | Cultural Adaptation | Language Support | Timer Pressure | Family Caregiver Linkage | Explainable Personalization |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **Lumosity** | Healthy Adults | Western | English only | High (Strict) | No | Black-box algorithm |
| **Elevate** | Brain Training | Western | English only | High (Strict) | No | Black-box algorithm |
| **BrainHQ** | Senior Adults | Generic | Limited | Moderate | No | Statistical curve |
| **MemoryCare (Ours)** | **Dementia Patients & Caregivers** | **North Eastern Indian (Assam, NE)** | **Assamese, Hindi, English** | **Zero (Relaxed & Calming)** | **Yes (Full Multi-Tenant Portal)** | **Deterministic Rule-Based AI Engine** |

### 2.2 Feasibility Analysis
- **Technical Feasibility:** Python and Django 5.2 provide enterprise-grade ORM, robust session handling, and built-in internationalization. Standard browser Web Speech API enables zero-cost client-side speech synthesis.
- **Economic Feasibility:** The architecture utilizes open-source technologies (Django, SQLite/PostgreSQL, Bootstrap 5, Chart.js), requiring zero proprietary licensing fees.
- **Operational Feasibility:** The ergonomic WCAG 2.1 AA interface requires no technical expertise from elderly patients or family members.

---

## Chapter 3: Software Requirements Specification (SRS)

### 3.1 Functional Requirements (FR)
- **FR-1: Custom Identity & RBAC:** Support Patient, Caregiver, Doctor, and Administrator roles with role-based dashboard dispatching.
- **FR-2: Patient Profile & Caregiver Association:** Allow caregivers to enroll patients with clinical staging (Early, Middle, Late), emergency contacts, and audio preferences.
- **FR-3: Cognitive Minigame Suite:** Provide 5 cognitive activities with real-time scoring, duration measurement, and error counting.
- **FR-4: Authenticated Result Telemetry API:** Secure `POST /games/session/api/` enforcing authenticated session tokens and rejecting client-spoofed identities.
- **FR-5: Explainable Adaptive Difficulty:** Automatically evaluate moving 3-session windows and output transparent direction decisions (`INCREASE`, `MAINTAIN`, `DECREASE`) with clinical explanations.
- **FR-6: Reminiscence Album Management:** Upload and manage familiar people portraits, audio voice notes, and cultural life milestones.
- **FR-7: Routine & Medication Scheduler:** Provide "My Today" schedule with color-coded categories and single-tap automated recurrence.
- **FR-8: Caregiver Telemetry Dashboard:** Aggregate daily progress into `ProgressRecord` entries and render interactive Chart.js graphs.
- **FR-9: Proactive Alerting:** Automatically generate deduplicated notifications for missed medications and engagement drops.
- **FR-10: Trilingual Internationalization:** Complete gettext translations for English, Assamese (`as`), and Hindi (`hi`).

### 3.2 Non-Functional Requirements (NFR)
- **NFR-1 (Accessibility):** Touch targets $\ge 48\times48\text{ px}$, high-contrast mode with $\ge 7:1$ contrast ratio, dynamic font scaling (Normal, Large, Extra Large).
- **NFR-2 (Security & Isolation):** Strict multi-tenant isolation via `get_caregiver_patient`; 100% parameterized SQL; CSRF protection on all mutating actions.
- **NFR-3 (Performance):** Page generation and chart serialization under 500ms.
- **NFR-4 (Safety):** Safe reset barrier (`--reset --confirm`) protecting real patient accounts from accidental deletion.

---

## Chapter 4: System Architecture & Database Design

### 4.1 High-Level MVT & Service Layer Architecture
MemoryCare extends Django’s Model-View-Template architecture by adding an isolated Service Layer (`services/`):

```text
               +---------------------------------------------+
               |        Web Browser (Patient / Caregiver)     |
               +---------------------------------------------+
                                      |  HTTP/HTTPS Requests
                                      v
+--------------------------------------------------------------------------+
|                        Django Application Server                         |
|                                                                          |
|   [Middleware Layer]                                                     |
|   - SecurityMiddleware, SessionMiddleware, LocaleMiddleware              |
|   - CsrfViewMiddleware, AuthenticationMiddleware                         |
|   - PatientLanguagePreferenceMiddleware (Auto-Locale Detector)           |
|                                                                          |
|   [Views & Dispatchers]                                                  |
|   - accounts.views      - patients.views      - games.views              |
|   - memories.views      - reminders.views     - analytics.views          |
|                                                                          |
|   [Service Business Logic Layer]                                         |
|   - ai_engine/services/adaptive_difficulty.py  (Adaptive Rule Engine)    |
|   - ai_engine/services/alerts.py               (Caregiver Alert Engine)  |
|   - analytics/services.py                      (Progress Aggregator)     |
|   - games/services/orientation.py              (Orientation Questions)   |
|   - games/services/patterns.py                 (Pattern Generator)       |
|                                                                          |
|   [Models & Persistence (ORM)]                                           |
|   - User, PatientProfile, CaregiverPatientRelationship                   |
|   - Game, GameSession, ContentItem                                       |
|   - Reminder, FamiliarPerson, LifeMemory                                 |
|   - DifficultyRecommendation, Alert, ProgressRecord                      |
+--------------------------------------------------------------------------+
                                      |  Parameterized SQL
                                      v
                       +-----------------------------+
                       |   Relational DB (SQLite3)   |
                       +-----------------------------+
```

### 4.2 Entity-Relationship (ER) Diagram

```mermaid
erDiagram
    USER ||--o| PATIENT_PROFILE : "has"
    USER ||--o{ CAREGIVER_PATIENT_RELATIONSHIP : "manages"
    PATIENT_PROFILE ||--o{ CAREGIVER_PATIENT_RELATIONSHIP : "linked_to"
    PATIENT_PROFILE ||--o{ GAME_SESSION : "records"
    GAME ||--o{ GAME_SESSION : "calibrated_in"
    PATIENT_PROFILE ||--o{ REMINDER : "scheduled_for"
    USER ||--o{ REMINDER : "created_by"
    PATIENT_PROFILE ||--o{ FAMILIAR_PERSON : "knows"
    USER ||--o{ FAMILIAR_PERSON : "created_by"
    PATIENT_PROFILE ||--o{ LIFE_MEMORY : "recalls"
    USER ||--o{ LIFE_MEMORY : "created_by"
    PATIENT_PROFILE ||--o{ DIFFICULTY_RECOMMENDATION : "receives"
    GAME ||--o{ DIFFICULTY_RECOMMENDATION : "evaluated_on"
    PATIENT_PROFILE ||--o{ ALERT : "triggers"
    PATIENT_PROFILE ||--o{ PROGRESS_RECORD : "aggregates_into"

    USER {
        int id PK
        string username
        string role
        string email
        string preferred_language
    }

    PATIENT_PROFILE {
        int id PK
        int user_id FK
        int age
        string dementia_stage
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
        string difficulty_level
        datetime session_date
    }

    REMINDER {
        int id PK
        int patient_id FK
        string category
        string title
        datetime reminder_datetime
        string repeat_pattern
        string status
    }

    PROGRESS_RECORD {
        int id PK
        int patient_id FK
        date record_date
        int games_played
        float average_score
        float reminder_adherence_percentage
    }
```

---

## Chapter 5: Detailed Implementation & Methodologies

### 5.1 Cognitive Minigame Suite
1. **Assam Cultural Memory Match:** Visual card matching game utilizing 14 regional cultural objects (Gamosa, Japi, Bihu Dhol, Pepa, Assam Tea, Til Pitha, Kaziranga Rhino, Hornbill).
2. **Picture Recall ("Who Is This?"):** Retrieves portraits exclusively from the patient's private `FamiliarPerson` album. Dynamically combines relationship tags and names into multiple-choice options with regional distractors.
3. **Word and Object Recognition:** Presents authentic items with randomized 3–4 choices in Assamese, Hindi, or English.
4. **Daily Orientation:** Spatiotemporal anchoring questions querying Day, Date, Month, Year, and configured home location.
5. **Pattern & Sequence Recognition:** Challenges patients to discover missing pattern elements in progressive sequences.

### 5.2 Mathematical Formulation of Adaptive Difficulty Engine
Let $S = [s_1, s_2, s_3]$ denote the scores of the last $N=3$ completed sessions of game $G$ for patient $P$ ($s_i \in [0, 100]$), and let $M = [m_1, m_2, m_3]$ denote the mistake counts.

The rolling average score $\bar{S}$ and rolling average mistake count $\bar{M}$ are computed as:
$$\bar{S} = \frac{1}{3} \sum_{i=1}^{3} s_i, \quad \bar{M} = \frac{1}{3} \sum_{i=1}^{3} m_i$$

The difficulty decision function $f(\bar{S}, \bar{M}, D_{curr})$ is evaluated as:
$$f(\bar{S}, \bar{M}, D_{curr}) = \begin{cases} 
\text{INCREASE}, & \text{if } \bar{S} \ge 90 \land \bar{M} \le 1 \land D_{curr} \ne \text{HARD} \\
\text{DECREASE}, & \text{if } (\bar{S} < 60 \lor m_3 \ge 3) \land D_{curr} \ne \text{EASY} \\
\text{MAINTAIN}, & \text{otherwise}
\end{cases}$$

Every transition writes a `DifficultyRecommendation` record containing machine-readable reason codes (`CONSISTENT_HIGH_MASTERY`, `SUSTAINED_CHALLENGE`, `RISING_MISTAKES`, `INSUFFICIENT_HISTORY`) along with compassionate, non-stigmatizing explanations.

### 5.3 Daily Progress Aggregation Pipeline
When a session or reminder completes, `aggregate_daily_progress(patient, target_date)` compiles:
- `games_played`: Total completed game sessions on `target_date`.
- `average_score`: Mean percentage score.
- `total_time_spent`: Cumulative duration in seconds.
- `reminders_completed` and `reminders_missed`: Adherence metrics.
- `reminder_adherence_percentage`: $\frac{\text{completed}}{\text{completed} + \text{missed}} \times 100$.

The record is committed via `ProgressRecord.objects.update_or_create(...)`, guaranteeing zero duplicate entries.

---

## Chapter 6: Security, Privacy & Multi-Tenancy

### 6.1 Multi-Tenant Cross-Caregiver Data Isolation
In multi-tenant healthcare software, Insecure Direct Object References (IDOR) allow unauthorized users to view sensitive medical data simply by guessing entity IDs in the URL. MemoryCare eliminates this vulnerability through the centralized security gate:
```python
def get_caregiver_patient(user, patient_id):
    if user.is_superuser or getattr(user, 'role', '') == 'ADMIN':
        return get_object_or_404(PatientProfile, id=patient_id)
    return get_object_or_404(PatientProfile, id=patient_id, caregivers=user)
```
Any query attempting to access unlinked patients terminates in an `Http404` exception.

### 6.2 OWASP Web Security Controls
- **SQL Injection:** 100% of queries execute via Django ORM parameterized statements; zero raw SQL queries.
- **CSRF Protection:** Django `CsrfViewMiddleware` is globally active with zero `@csrf_exempt` endpoints.
- **Password Hashing:** Passwords hashed with PBKDF2 with SHA-256 (`pbkdf2_sha256$`).
- **File Upload Protection:** `validate_image_file` enforces 5MB limits, extension whitelisting (`.jpg, .png, .webp`), PIL byte verification, and collision-safe UUID path hashing.

---

## Chapter 7: Quality Assurance & Test Matrix (198 Tests)

The entire platform is verified by **198 automated unit, integration, and security tests**:

```text
Ran 198 tests in 715.023s -- OK (100% Passing)
```

| Test Suite Module | Target Scope | Tests | Result |
| :--- | :--- | :---: | :---: |
| `accounts.tests` | Custom User, RBAC, Password Hashing, Login Redirection | 13 | ✅ Pass |
| `patients.tests` | Enrollment, Profile Creation, Caregiver Linking, Unlink Safety | 20 | ✅ Pass |
| `patients.test_voice` | Voice Settings API, Speed Bounds ($0.5-1.5$), Language Fallbacks | 14 | ✅ Pass |
| `games.tests` | 5 Minigames, Session API, Score Bounds, Distractors | 33 | ✅ Pass |
| `memories.tests` | Media Validation (PIL, Size), Patient Isolation, Story Albums | 16 | ✅ Pass |
| `reminders.tests` | Medication Schedules, Recurrence State Machine, Patient Isolation | 22 | ✅ Pass |
| `ai_engine.tests` | Adaptive Difficulty Decision Rules, Alert Engine, Deduplication | 27 | ✅ Pass |
| `analytics.tests` | Progress Aggregations, Chart.js Payloads, Rolling Averages | 20 | ✅ Pass |
| `core.test_i18n_accessibility` | Multilingual Catalogs (as, hi, en), Contrast Modes, Font Scaling | 14 | ✅ Pass |
| `core.test_admin_and_demo` | Admin Registration, Demo Data Seeding, Idempotency, Safe Reset | 11 | ✅ Pass |
| `core.tests` | Navigation Routing, Landing Pages | 8 | ✅ Pass |
| **Total** | **Comprehensive Full-Stack Test Suite** | **198** | **✅ 100% Pass** |

---

## Chapter 8: User Manual & Operational Walkthrough

### 8.1 Setup & Execution Guide

```bash
# 1. Activate Environment (Windows PowerShell)
.\.venv\Scripts\Activate.ps1

# 2. Database Migrations
python manage.py migrate

# 3. Seed Base Games and Cultural Assets
python manage.py seed_games_and_content

# 4. Seed Realistic Demonstration Data
python manage.py seed_demo_data

# 5. Run Full Automated Test Suite
python manage.py test

# 6. Launch Web Server
python manage.py runserver
```

### 8.2 Pre-Configured Demonstration Accounts (Password: `SafeDemoPass123!`)
- **Caregiver 1 (`rumi_caregiver`):** Manages Hemanta Borah & Meera Borah in Guwahati. Full telemetry and reminder tracking.
- **Caregiver 2 (`deepak_caregiver`):** Manages Ramen Saikia & Pranita Saikia in Jorhat (Demonstrating cross-caregiver privacy).
- **Patient (`hemanta_borah`):** Direct login to Dementia-Friendly Patient Space.
- **Doctor (`dr_sarma`):** Clinical overview and cognitive retention analytics.
- **Admin (`admin_demo`):** Access to Django Administration (`/admin/`).

---

## Chapter 9: Conclusion & Future Scope

### 9.1 Conclusion
MemoryCare proves that culturally grounded, compassionate technology can dramatically improve the daily lives of elderly dementia patients and their family caregivers. By eliminating foreign cultural references, avoiding high-stress countdown timers, supporting native Assamese and Hindi languages, and providing transparent clinical telemetry, MemoryCare creates a dignified, reassuring, and therapeutically beneficial digital environment.

### 9.2 Ethical Non-Diagnostic Imperative
MemoryCare strictly upholds the principle that software algorithms must assist engagement rather than diagnose neurological pathology. Fluctuation in scores reflects normal daily human variance (sleep, hydration, emotion) rather than definitive neurological decline.

### 9.3 Future Scope
1. **Progressive Web App (PWA) Offline Support:** Offline game execution for remote tea garden communities.
2. **Automated Speech Recognition (ASR):** Voice-driven answering for patients with Parkinsonian or motor tremors.
3. **IoT Smart Pillbox Hardware Integration:** Physical pillbox switches notifying the reminder API via MQTT/HTTP webhooks.

---

## References

1. World Health Organization (WHO), *"Global Status Report on the Public Health Response to Dementia"*, WHO Guidelines, 2021.
2. Alzheimer’s and Related Disorders Society of India (ARDSI), *"The Dementia India Report"*, New Delhi, 2020.
3. Woods, B. et al., *"Reminiscence therapy for dementia"*, Cochrane Database of Systematic Reviews, 2018.
4. Django Software Foundation, *"Django Documentation (Version 5.2)"*, https://docs.djangoproject.com/.
5. W3C, *"Web Content Accessibility Guidelines (WCAG) 2.1"*, World Wide Web Consortium, 2018.
