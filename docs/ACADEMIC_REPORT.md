# MemoryCare: Assistive Cognitive Engagement and Memory Assistance Platform for Elderly Dementia Care

## Academic Project Report & Viva Voce Technical Documentation
**Bachelor of Technology (B.Tech) Final-Year Major Project**  
**Department of Computer Science & Engineering / Information Technology**

---

> ### ⚠️ Mandatory Medical Disclaimer
> **"MemoryCare is a supportive cognitive engagement and memory assistance platform. It is not a medical diagnostic tool and does not replace professional medical advice, diagnosis, or treatment."**

---

## Abstract

Dementia and Alzheimer's disease represent a mounting global public health challenge, characterized by progressive deterioration in memory, orientation, communication, and executive functioning. In regional contexts such as North Eastern India, standard commercial cognitive stimulation applications fail to achieve sustained therapeutic efficacy due to linguistic barriers, Western cultural alienation, and inaccessible user interfaces. 

This project presents **MemoryCare**, a culturally grounded, multilingual assistive web platform developed using **Django 5.2**, **Python**, and modern assistive web technologies (HTML5, Bootstrap 5, Web Speech API, Chart.js). MemoryCare integrates:
1. Five culturally contextualized cognitive stimulation mini-games (Assam Cultural Match, Picture Recall, Word & Object Recognition, Daily Orientation, and Pattern Recognition);
2. A multimedia reminiscence therapy album ("People I Know" and "Life Stories") that reinforces familiar familial relationships and cherished regional festival milestones (Bihu, Hornbill, Losar);
3. An accessible medication and routine scheduling system ("My Today") with automated recurrence state machines;
4. An **explainable rule-based adaptive difficulty AI engine** that calibrates cognitive challenge strictly for engagement and stress reduction without clinical stigmatization;
5. A longitudinal clinical analytics dashboard providing family caregivers and physicians with objective telemetry on daily performance, mistake trends, and medication adherence.

The platform is strictly architected for multi-tenant data isolation, WCAG 2.1 AA accessibility compliance, and multilingual localization in **English, Assamese (অসমীয়া), and Hindi (हिन्दी)**. The system is validated through an automated suite of **198 unit, integration, and security tests**, demonstrating resilient performance and data safety.

---

## Chapter 1: Introduction & Problem Context

### 1.1 Clinical Background
Dementia is a neurodegenerative syndrome resulting in progressive impairment across multiple cognitive domains, including short-term memory, spatiotemporal orientation, linguistic comprehension, and visual-spatial reasoning. According to the World Health Organization (WHO), over 55 million individuals worldwide live with dementia, with the majority residing in low- and middle-income countries.

### 1.2 Gaps in Existing Assistive Systems
A systematic literature review and evaluation of existing digital cognitive platforms revealed four fundamental deficiencies:
1. **Cultural Alienation:** Most commercial cognitive tools employ Western artifacts, foreign landmarks, and unfamiliar cultural concepts. When an elderly Assamese patient is asked to recognize unfamiliar European buildings or items, cognitive confusion and anxiety are induced rather than therapeutic stimulation.
2. **Language Exclusion:** Existing healthcare apps primarily operate in English, completely excluding elderly rural and suburban populations in North Eastern India who communicate in Assamese, Bodo, or Hindi.
3. **Black-Box AI Stigmatization:** Machine learning systems that attempt to "predict cognitive decline" create anxiety and ethical liability. Dementia progression fluctuates daily due to fatigue, hydration, and mood; punitive or opaque difficulty spikes cause cognitive frustration and abandonment.
4. **Caregiver Information Asymmetry:** Family caregivers shoulder immense logistical and emotional burdens but lack objective, non-intrusive tools to assess whether a patient's routine is being maintained.

---

## Chapter 2: System Objectives & Scope

### 2.1 Project Objectives
- **Objective 1:** Implement five culturally resonant cognitive stimulation exercises reinforcing memory, language, visual recall, and spatiotemporal orientation.
- **Objective 2:** Construct a digital reminiscence therapy module archiving familiar family portraits, relationship cues, voice greetings, and festival stories.
- **Objective 3:** Build an accessible routine and medication reminder system featuring high-contrast visuals, single-tap confirmations, and automated daily/weekly recurrence.
- **Objective 4:** Design an explainable, deterministic rule-based adaptive difficulty system that personalizes task challenge to avoid cognitive fatigue.
- **Objective 5:** Provide caregivers with an aggregated clinical telemetry dashboard visualizing daily scores, time taken, mistake counts, and adherence metrics via Chart.js.
- **Objective 6:** Ensure multi-tenant data privacy, preventing unauthorized access across different family caregiver accounts.
- **Objective 7:** Implement full multilingual localization in Assamese, Hindi, and English with browser-based Text-to-Speech (TTS).

---

## Chapter 3: Software Requirements & Technical Specifications

### 3.1 Functional Requirements (FR)
- **FR-1 (User Management & RBAC):** Support four discrete roles: `PATIENT`, `CAREGIVER`, `DOCTOR`, and `ADMIN`.
- **FR-2 (Patient Enrollment):** Allow caregivers to register patients with demographic data, dementia stage, emergency contacts, and audio preferences.
- **FR-3 (Cognitive Minigames):** Execute 5 games with real-time scoring, mistake tracking, and duration measurement.
- **FR-4 (Secure Telemetry API):** Secure POST endpoint (`/games/session/api/`) verifying patient identity from session tokens before persisting game sessions.
- **FR-5 (Adaptive AI Engine):** Automatically analyze the last 3 game sessions to evaluate mastery (>=90%) or fatigue (mistakes >= 3), outputting transparent recommendations.
- **FR-6 (Caregiver Alerts):** Automatically generate proactive notifications for missed medications, engagement drops, and baseline shifts.
- **FR-7 (Reminiscence Management):** Upload, validate, and display familiar people and cultural stories with audio voice playback.
- **FR-8 (Analytics Aggregation):** Aggregate daily session records into `ProgressRecord` entries without duplicates.

### 3.2 Non-Functional Requirements (NFR)
- **NFR-1 (Accessibility - WCAG 2.1 AA):** Minimum contrast ratio of 4.5:1, dynamic font scaling (Normal, Large, XL), high-contrast mode, and tactile touch targets (>= 48px).
- **NFR-2 (Security & Isolation):** Zero data leakage between caregivers (`get_caregiver_patient` gate); parameterized SQL; CSRF protection on all mutating actions.
- **NFR-3 (Performance):** Dashboard and game arenas render in under 800ms on standard broadband.
- **NFR-4 (Reliability & Safety):** Safe reset barrier (`--reset --confirm`) preserving non-demo patient records.

---

## Chapter 4: System Architecture & Database Design

### 4.1 Architectural Pattern
The application implements Django's **Model-View-Template (MVT)** pattern combined with dedicated service layers:
- **Models (`models.py`):** Define relational entities, constraints, validators, and database indexes.
- **Services (`services/`):** Pure Python domain modules executing business logic (e.g., adaptive difficulty calculation, question generation, progress aggregation) isolated from HTTP request handling.
- **Views (`views.py`):** Orchestrate request validation, authentication checks, service calls, and response serialization.
- **Templates (`templates/`):** Semantic HTML5 templates utilizing Bootstrap 5 and custom accessibility CSS.

### 4.2 Entity-Relationship (ER) Model
The schema comprises 10 core relational models:

```mermaid
erDiagram
    User ||--o| PatientProfile : "1:1"
    User ||--o{ CaregiverPatientRelationship : "1:N"
    PatientProfile ||--o{ CaregiverPatientRelationship : "1:N"
    PatientProfile ||--o{ GameSession : "1:N"
    Game ||--o{ GameSession : "1:N"
    PatientProfile ||--o{ Reminder : "1:N"
    PatientProfile ||--o{ FamiliarPerson : "1:N"
    PatientProfile ||--o{ LifeMemory : "1:N"
    PatientProfile ||--o{ DifficultyRecommendation : "1:N"
    PatientProfile ||--o{ Alert : "1:N"
    PatientProfile ||--o{ ProgressRecord : "1:N"
```

### 4.3 Database Integrity Constraints
1. **One-to-One Profile Guarantee:** `PatientProfile.user` has `unique=True` and `on_delete=models.CASCADE`.
2. **Composite Uniqueness in Analytics:** `ProgressRecord` defines `unique_together = ('patient', 'record_date')`, preventing duplicate daily telemetry.
3. **Database Indexing:** Indexed on `['patient', 'is_resolved', '-created_at']` in `Alert` and `['patient', 'record_date']` in `ProgressRecord` for $O(\log n)$ query performance.

---

## Chapter 5: Implementation Details

### 5.1 Cognitive Minigame Suite
1. **Assam Cultural Memory Match:** Evaluates visual and short-term memory through paired card flipping. Easy (4 pairs), Medium (6 pairs), Hard (8 pairs).
2. **Who Is This? (Picture Recall):** Retrieves family portraits strictly from the authenticated patient's `FamiliarPerson` album. Generates dynamic distractors combining names and relationships.
3. **Word and Object Recognition:** Presents authentic regional objects (Gamosa, Japi, Dhol, Assam Tea) with localized translations in Assamese, Hindi, and English.
4. **Daily Orientation:** Spatiotemporal anchoring querying Day, Date, Month, Year, and configured residence.
5. **Pattern Recognition:** Challenges patients to identify missing sequence elements using shapes, colors, and cultural icons.

### 5.2 Mathematical Formulation of Adaptive Difficulty
Let $S = [s_1, s_2, s_3]$ denote the scores of the last $N=3$ completed sessions of game $G$ for patient $P$, where $s_i \in [0, 100]$. Let $M = [m_1, m_2, m_3]$ denote the corresponding mistake counts, and $D_{curr} \in \{\text{EASY}, \text{MEDIUM}, \text{HARD}\}$.

The rolling average score $\bar{S}$ and average mistake count $\bar{M}$ are defined as:
$$\bar{S} = \frac{1}{3} \sum_{i=1}^{3} s_i, \quad \bar{M} = \frac{1}{3} \sum_{i=1}^{3} m_i$$

The difficulty transition function $f(\bar{S}, \bar{M}, D_{curr})$ is evaluated as:
$$f(\bar{S}, \bar{M}, D_{curr}) = \begin{cases} 
\text{INCREASE}, & \text{if } \bar{S} \ge 90 \land \bar{M} \le 1 \land D_{curr} \ne \text{HARD} \\
\text{DECREASE}, & \text{if } (\bar{S} < 60 \lor m_3 \ge 3) \land D_{curr} \ne \text{EASY} \\
\text{MAINTAIN}, & \text{otherwise}
\end{cases}$$

Every transition records a machine-readable `reason_code` (`CONSISTENT_HIGH_MASTERY`, `SUSTAINED_CHALLENGE`, `RISING_MISTAKES`, `INSUFFICIENT_HISTORY`) along with a reassuring, non-stigmatizing explanation for caregivers.

---

## Chapter 6: Ethical AI & Non-Diagnostic Philosophy

A primary ethical imperative of MemoryCare is that **software must never present itself as a medical diagnostic authority**.

1. **Engagement vs. Pathology:** Software algorithms cannot discern whether a drop in score reflects neurological decline, poor sleep, cataracts, ambient distraction, or temporary emotional distress.
2. **Preventing Caregiver Panic:** Traditional algorithmic warnings like *"Cognitive score dropped 15% - potential deterioration"* cause severe emotional trauma to family caregivers. MemoryCare frames all observations compassionately: *"Gentle variance observed today. Difficulty calibrated to ensure an enjoyable, restful session."*
3. **Non-Competitive Interface:** Games do not display stressful countdown timers, loud buzzer sounds, or negative error messages. Correct answers trigger encouraging visual celebrations; incorrect choices prompt gentle guidance without penalty.

---

## Chapter 7: Testing & Experimental Verification

### 7.1 Test Suite Breakdown (198 Tests)
The project incorporates comprehensive automated unit and integration tests across 11 test modules:

```text
Ran 198 tests in 571.556s

OK (100% Passing)
```

| Test Module | Test Focus | Result |
| :--- | :--- | :---: |
| `accounts.tests` | Custom User, password hashing, 4 roles, login redirection | 13/13 Pass |
| `patients.tests` | Enrollment, profile creation, caregiver linking, unlinking | 20/20 Pass |
| `patients.test_voice` | Voice assistance API, bounds validation, language fallback | 14/14 Pass |
| `games.tests` | 5 minigames, secure telemetry API, score bounds, distractors | 33/33 Pass |
| `memories.tests` | Image/audio file validation, patient isolation, story albums | 16/16 Pass |
| `reminders.tests` | Medication schedules, recurrence calculation, patient isolation | 22/22 Pass |
| `ai_engine.tests` | Adaptive difficulty rules, alert generation, deduplication | 27/27 Pass |
| `analytics.tests` | Progress aggregation, Chart.js telemetry, rolling averages | 20/20 Pass |
| `core.test_i18n_accessibility` | Multilingual gettext catalog, a11y toolbar, font scaling | 14/14 Pass |
| `core.test_admin_and_demo` | Admin registration, demo data seeding, idempotency, reset | 11/11 Pass |
| `core.tests` | Public landing page, navigation routing | 8/8 Pass |

### 7.2 Security Verification
- **Cross-Caregiver Data Isolation:** Verified that Caregiver B attempting to query Caregiver A's patient receives an HTTP 404 response.
- **Cross-Patient Reminder Isolation:** Verified that Patient B attempting to mark Patient A's medication complete is rejected with HTTP 404.
- **SQL Injection Prevention:** 100% of database queries execute through the parameterized Django ORM with zero raw SQL queries.
- **CSRF Protection:** All state-changing POST endpoints enforce Django `CsrfViewMiddleware`.

---

## Chapter 8: Comprehensive Viva Voce Questions & Answers Guide

### Q1: What makes MemoryCare unique compared to generic brain-training apps like Lumosity or Elevate?
**Answer:** Generic apps rely on abstract mathematical puzzles or Western cultural concepts, impose stressful countdown timers, and lack accessibility for elderly dementia patients. MemoryCare is explicitly designed for dementia support: it utilizes culturally grounded regional artifacts (Assam tea, Gamosa, Bihu Dhol), incorporates personal family portraits and voice notes for reminiscence therapy, avoids punitive timers, supports Assamese/Hindi languages, and provides caregivers with medication adherence tracking.

### Q2: Why did you implement a rule-based AI engine instead of a deep learning model for difficulty adaptation?
**Answer:** In healthcare and dementia care, **explainability, determinism, and safety** are paramount. A deep learning model operates as a "black box" that requires vast amounts of training data, risks unpredictable outputs, and cannot explain to a doctor why a patient was moved to a harder or easier level. Our rule-based engine uses transparent, clinically vetted thresholds with deterministic outcomes and generates clear, human-readable rationales for every adjustment.

### Q3: How do you prevent cross-caregiver data leaks in a multi-tenant environment?
**Answer:** Access control is enforced at the ORM query level through the `get_caregiver_patient(user, patient_id)` security gate. Instead of querying `PatientProfile.objects.get(id=patient_id)`, all queries filter strictly on `patient__caregivers=user`. If an unlinked caregiver supplies an unauthorized `patient_id`, Django raises an `Http404` exception.

### Q4: How is internationalization implemented in Django for non-standard languages like Assamese?
**Answer:** Standard Django does not include Assamese (`as`) or Bodo (`brx`) in its default language dictionary. We extended Django's `conf.locale.LANG_INFO` in `settings.py` with custom metadata (`bidi=False`, native local names), configured gettext PO catalogs in `locale/as/LC_MESSAGES/django.po`, and created a pure Python PO-to-MO compiler (`scripts/compile_po.py`) to build binary translation files reliably across operating systems.

### Q5: How does the system handle reminder recurrence without duplicating database records?
**Answer:** The `Reminder` model implements a `mark_as_done()` state machine method. When a reminder is marked `DONE`, the method checks `repeat_pattern`. If set to `DAILY` or `WEEKLY`, it atomically computes the next datetime and creates the next scheduled instance while preserving the current instance's completion history for analytics aggregation.

### Q6: What is the significance of the "People I Know" module in dementia care?
**Answer:** Facial agnosia and loss of recognition of familiar family members are distressing symptoms of dementia. Reminiscence therapy using high-contrast portraits paired with familiar relationship tags (e.g., "Ananya - Loving Daughter") and warm voice greetings helps reinforce long-term memory pathways, reducing patient agitation and anxiety.

---

## Chapter 9: Conclusion & Future Scope

### 9.1 Conclusion
MemoryCare demonstrates that modern web frameworks, assistive technologies, and culturally grounded design can provide accessible, dignified, and effective cognitive support for individuals with dementia. By combining explainable AI personalization, family reminiscence albums, medication reminders, and longitudinal analytics, the platform empowers both patients and caregivers.

### 9.2 Future Scope
- **Native Offline Mobile App:** Progressive Web App (PWA) caching for rural areas with intermittent internet connectivity.
- **Voice Recognition Input:** Allowing patients with motor tremors to speak answers directly.
- **Smart Dispenser IoT Integration:** Hardware sensor integration to verify physical pillbox opening.

---

## Chapter 10: References

1. World Health Organization (WHO), *"Global Status Report on the Public Health Response to Dementia"*, WHO Guidelines, 2021.
2. Prince, M. et al., *"World Alzheimer Report 2016: Improving healthcare for people living with dementia"*, Alzheimer's Disease International (ADI).
3. Woods, B. et al., *"Reminiscence therapy for dementia"*, Cochrane Database of Systematic Reviews, 2018.
4. Django Software Foundation, *"Django Documentation (Version 5.2)"*, https://docs.djangoproject.com/.
5. W3C, *"Web Content Accessibility Guidelines (WCAG) 2.1"*, World Wide Web Consortium, 2018.
