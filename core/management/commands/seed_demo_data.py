import datetime
from django.core.management import call_command
from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.utils import timezone
from django.db import transaction

from patients.models import PatientProfile, CaregiverPatientRelationship
from games.models import Game, GameSession
from reminders.models import Reminder
from memories.models import FamiliarPerson, LifeMemory
from ai_engine.models import Alert, DifficultyRecommendation
from analytics.services import aggregate_daily_progress

User = get_user_model()

DEMO_DOMAIN = '@demo.memorycare.local'
DEMO_PASSWORD = 'SafeDemoPass123!'

DEMO_USERS_MAP = [
    # Caregivers
    {
        'username': 'rumi_caregiver',
        'email': f'rumi.borah{DEMO_DOMAIN}',
        'first_name': 'Rumi',
        'last_name': 'Borah',
        'role': User.Role.CAREGIVER,
        'phone_number': '+91 9876543201',
        'relationship_to_patient': 'Daughter',
        'preferred_language': 'Assamese',
    },
    {
        'username': 'deepak_caregiver',
        'email': f'deepak.saikia{DEMO_DOMAIN}',
        'first_name': 'Deepak',
        'last_name': 'Saikia',
        'role': User.Role.CAREGIVER,
        'phone_number': '+91 9876543202',
        'relationship_to_patient': 'Son',
        'preferred_language': 'Assamese',
    },
    {
        'username': 'anita_caregiver',
        'email': f'anita.roy{DEMO_DOMAIN}',
        'first_name': 'Anita',
        'last_name': 'Roy',
        'role': User.Role.CAREGIVER,
        'phone_number': '+91 9876543203',
        'relationship_to_patient': 'Daughter',
        'preferred_language': 'Hindi',
    },
    # Doctors
    {
        'username': 'dr_sarma',
        'email': f'dr.sarma{DEMO_DOMAIN}',
        'first_name': 'Nayan',
        'last_name': 'Sarma',
        'role': User.Role.DOCTOR,
        'phone_number': '+91 9876543291',
        'relationship_to_patient': 'Geriatric Specialist',
        'preferred_language': 'English',
        'is_staff': True,
    },
    {
        'username': 'dr_das',
        'email': f'dr.das{DEMO_DOMAIN}',
        'first_name': 'Priti',
        'last_name': 'Das',
        'role': User.Role.DOCTOR,
        'phone_number': '+91 9876543292',
        'relationship_to_patient': 'Neurologist',
        'preferred_language': 'English',
        'is_staff': True,
    },
    # Administrator
    {
        'username': 'admin_demo',
        'email': f'admin{DEMO_DOMAIN}',
        'first_name': 'System',
        'last_name': 'Administrator',
        'role': User.Role.ADMIN,
        'phone_number': '+91 9876543200',
        'preferred_language': 'English',
        'is_staff': True,
        'is_superuser': True,
    },
]

DEMO_PATIENTS_MAP = [
    # Managed by Rumi Borah
    {
        'username': 'hemanta_borah',
        'email': f'hemanta.borah{DEMO_DOMAIN}',
        'first_name': 'Hemanta',
        'last_name': 'Borah',
        'role': User.Role.PATIENT,
        'phone_number': '+91 9876543211',
        'age': 73,
        'dementia_stage': PatientProfile.DementiaStage.EARLY,
        'preferred_language': 'Assamese',
        'voice_language': 'as',
        'emergency_contact_name': 'Rumi Borah',
        'emergency_contact_number': '+91 9876543201',
        'address': 'Uzan Bazar, Riverside Road, Guwahati, Assam',
        'interests_and_hobbies': 'Upper Assam tea gardens, Bihu folk songs, traditional bamboo crafts',
        'caregiver_username': 'rumi_caregiver',
        'relationship_type': 'Daughter',
        'is_primary': True,
    },
    {
        'username': 'meera_borah',
        'email': f'meera.borah{DEMO_DOMAIN}',
        'first_name': 'Meera',
        'last_name': 'Borah',
        'role': User.Role.PATIENT,
        'phone_number': '+91 9876543212',
        'age': 70,
        'dementia_stage': PatientProfile.DementiaStage.MIDDLE,
        'preferred_language': 'Assamese',
        'voice_language': 'as',
        'emergency_contact_name': 'Rumi Borah',
        'emergency_contact_number': '+91 9876543201',
        'address': 'Uzan Bazar, Riverside Road, Guwahati, Assam',
        'interests_and_hobbies': 'Traditional Assamese culinary recipes, gardening, naam prasanga',
        'caregiver_username': 'rumi_caregiver',
        'relationship_type': 'Daughter-in-law',
        'is_primary': False,
    },
    # Managed by Deepak Saikia
    {
        'username': 'ramen_saikia',
        'email': f'ramen.saikia{DEMO_DOMAIN}',
        'first_name': 'Ramen',
        'last_name': 'Saikia',
        'role': User.Role.PATIENT,
        'phone_number': '+91 9876543213',
        'age': 76,
        'dementia_stage': PatientProfile.DementiaStage.EARLY,
        'preferred_language': 'Assamese',
        'voice_language': 'as',
        'emergency_contact_name': 'Deepak Saikia',
        'emergency_contact_number': '+91 9876543202',
        'address': 'Cinnamara Tea Estate Area, Jorhat, Assam',
        'interests_and_hobbies': 'Tea tasting history, Majuli sattras, flute music',
        'caregiver_username': 'deepak_caregiver',
        'relationship_type': 'Son',
        'is_primary': True,
    },
    {
        'username': 'pranita_saikia',
        'email': f'pranita.saikia{DEMO_DOMAIN}',
        'first_name': 'Pranita',
        'last_name': 'Saikia',
        'role': User.Role.PATIENT,
        'phone_number': '+91 9876543214',
        'age': 71,
        'dementia_stage': PatientProfile.DementiaStage.MIDDLE,
        'preferred_language': 'Assamese',
        'voice_language': 'as',
        'emergency_contact_name': 'Deepak Saikia',
        'emergency_contact_number': '+91 9876543202',
        'address': 'Gar-Ali, Jorhat, Assam',
        'interests_and_hobbies': 'Handloom weaving, Assamese folktales, classical devotional songs',
        'caregiver_username': 'deepak_caregiver',
        'relationship_type': 'Mother',
        'is_primary': True,
    },
    # Managed by Anita Roy
    {
        'username': 'bhaben_roy',
        'email': f'bhaben.roy{DEMO_DOMAIN}',
        'first_name': 'Bhaben',
        'last_name': 'Roy',
        'role': User.Role.PATIENT,
        'phone_number': '+91 9876543215',
        'age': 79,
        'dementia_stage': PatientProfile.DementiaStage.ADVANCED,
        'preferred_language': 'Hindi',
        'voice_language': 'hi',
        'emergency_contact_name': 'Anita Roy',
        'emergency_contact_number': '+91 9876543203',
        'address': 'Police Bazar, Shillong, Meghalaya',
        'interests_and_hobbies': 'Pine hill walks, old radio ghazals, scenic nature photography',
        'caregiver_username': 'anita_caregiver',
        'relationship_type': 'Daughter',
        'is_primary': True,
    },
]


class Command(BaseCommand):
    help = "Seeds realistic, culturally authentic demonstration data for MemoryCare with multi-caregiver isolation."

    def add_arguments(self, parser):
        parser.add_argument(
            '--reset',
            action='store_true',
            help='Resets and deletes existing demonstration data safely. Requires --confirm.',
        )
        parser.add_argument(
            '--confirm',
            action='store_true',
            help='Explicitly confirms the reset operation.',
        )

    def handle(self, *args, **options):
        # 1. Check Reset Option
        if options.get('reset'):
            if not options.get('confirm'):
                self.stdout.write(
                    self.style.ERROR(
                        "Safety Warning: Resetting demo data deletes all sample accounts and records.\n"
                        "To proceed, run: python manage.py seed_demo_data --reset --confirm"
                    )
                )
                return

            self.stdout.write(self.style.WARNING("Resetting existing demonstration data..."))
            self.reset_demo_data()
            self.stdout.write(self.style.SUCCESS("Demo data successfully purged."))
            return

        # 2. Seed Foundation Content Items & Games
        self.stdout.write("Ensuring base cognitive games and cultural content items exist...")
        call_command('seed_games_and_content')

        # 3. Create Demo Users & Relationships
        self.stdout.write("Seeding realistic caregivers, doctors, and patients...")
        with transaction.atomic():
            created_users, created_patients = self.seed_users_and_patients()

        # 4. Seed Memories, Reminders, and Game Sessions
        self.stdout.write("Seeding reminiscence memories, medication schedules, and cognitive game telemetry...")
        with transaction.atomic():
            self.seed_memories_and_reminders()
            self.seed_game_sessions_and_progress()
            self.seed_alerts_and_recommendations()

        self.stdout.write(
            self.style.SUCCESS(
                "\n======================================================\n"
                "  MemoryCare Demonstration Data Seeded Successfully!  \n"
                "======================================================\n"
                f"• Caregivers: rumi_caregiver, deepak_caregiver, anita_caregiver\n"
                f"• Doctors:    dr_sarma, dr_das\n"
                f"• Admin:      admin_demo\n"
                f"• Patients:   hemanta_borah, meera_borah (under Rumi)\n"
                f"              ramen_saikia, pranita_saikia (under Deepak)\n"
                f"              bhaben_roy (under Anita)\n"
                f"• Default Password: {DEMO_PASSWORD}\n"
                "• Cross-caregiver data isolation is fully active & ready for demonstration."
            )
        )

    def reset_demo_data(self):
        """Safely purges ONLY demo data tagged with DEMO_DOMAIN without touching real patient data."""
        demo_users = User.objects.filter(email__endswith=DEMO_DOMAIN)
        count = demo_users.count()
        # Deleting users cascades to PatientProfile, CaregiverPatientRelationship, GameSession, Reminder, LifeMemory, FamiliarPerson, Alert
        demo_users.delete()
        self.stdout.write(f"Removed {count} demo user accounts and cascaded clinical records.")

    def seed_users_and_patients(self):
        created_users = {}
        for u_info in DEMO_USERS_MAP:
            user, created = User.objects.get_or_create(
                username=u_info['username'],
                defaults={
                    'email': u_info['email'],
                    'first_name': u_info['first_name'],
                    'last_name': u_info['last_name'],
                    'role': u_info['role'],
                    'phone_number': u_info['phone_number'],
                    'relationship_to_patient': u_info.get('relationship_to_patient', ''),
                    'preferred_language': u_info.get('preferred_language', 'English'),
                    'is_staff': u_info.get('is_staff', False),
                    'is_superuser': u_info.get('is_superuser', False),
                }
            )
            if created or not user.has_usable_password():
                user.set_password(DEMO_PASSWORD)
                user.save()
            created_users[user.username] = user

        created_patients = {}
        for p_info in DEMO_PATIENTS_MAP:
            p_user, created = User.objects.get_or_create(
                username=p_info['username'],
                defaults={
                    'email': p_info['email'],
                    'first_name': p_info['first_name'],
                    'last_name': p_info['last_name'],
                    'role': User.Role.PATIENT,
                    'phone_number': p_info['phone_number'],
                    'preferred_language': p_info['preferred_language'],
                }
            )
            if created or not p_user.has_usable_password():
                p_user.set_password(DEMO_PASSWORD)
                p_user.save()

            profile, _ = PatientProfile.objects.get_or_create(
                user=p_user,
                defaults={
                    'age': p_info['age'],
                    'dementia_stage': p_info['dementia_stage'],
                    'preferred_language': p_info['preferred_language'],
                    'voice_language': p_info['voice_language'],
                    'voice_assistance_enabled': True,
                    'voice_speed': 0.9,
                    'emergency_contact_name': p_info['emergency_contact_name'],
                    'emergency_contact_number': p_info['emergency_contact_number'],
                    'address': p_info['address'],
                    'interests_and_hobbies': p_info['interests_and_hobbies'],
                }
            )

            # Link with managing caregiver
            cg_user = created_users.get(p_info['caregiver_username'])
            if cg_user:
                CaregiverPatientRelationship.objects.get_or_create(
                    caregiver=cg_user,
                    patient=profile,
                    defaults={
                        'relationship_type': p_info['relationship_type'],
                        'is_primary': p_info['is_primary'],
                    }
                )
            created_patients[p_user.username] = profile

        return created_users, created_patients

    def seed_memories_and_reminders(self):
        """Seeds familiar family album and daily medication & routine schedules."""
        now = timezone.now()

        # 1. Familiar People & Stories for Hemanta Borah
        try:
            hemanta = PatientProfile.objects.get(user__username='hemanta_borah')
            rumi = User.objects.get(username='rumi_caregiver')

            FamiliarPerson.objects.get_or_create(
                patient=hemanta,
                name='Rumi Borah',
                relationship='Daughter',
                defaults={
                    'short_description': 'Your eldest daughter who lives with you in Guwahati and takes care of your morning tea.',
                    'created_by': rumi,
                }
            )
            FamiliarPerson.objects.get_or_create(
                patient=hemanta,
                name='Kalyan Borah',
                relationship='Son',
                defaults={
                    'short_description': 'Your son who works as an environmental engineer in Tezpur. He calls every Sunday.',
                    'created_by': rumi,
                }
            )
            FamiliarPerson.objects.get_or_create(
                patient=hemanta,
                name='Ananya',
                relationship='Grandchild',
                defaults={
                    'short_description': 'Your little granddaughter who loves singing Bihu songs with you.',
                    'created_by': rumi,
                }
            )

            LifeMemory.objects.get_or_create(
                patient=hemanta,
                title='Rongali Bihu Gathering at Latasil Ground',
                category=LifeMemory.Category.CULTURAL_FESTIVAL,
                defaults={
                    'festival_name': 'Rongali Bihu 1985',
                    'event_date': datetime.date(1985, 4, 14),
                    'description': 'Singing traditional folk melodies with community elders and wearing a newly woven Muga Gamosa.',
                    'created_by': rumi,
                }
            )
            LifeMemory.objects.get_or_create(
                patient=hemanta,
                title='Upper Assam Tea Garden Morning Reminiscence',
                category=LifeMemory.Category.NATURE_FOLKLORE,
                defaults={
                    'festival_name': 'Tea Garden Harvest',
                    'event_date': datetime.date(1992, 10, 5),
                    'description': 'Walking through emerald green tea rows under the fresh morning mist and smelling fresh CTC tea.',
                    'created_by': rumi,
                }
            )

            # Hemanta's Reminders
            Reminder.objects.get_or_create(
                patient=hemanta,
                title='Morning Blood Pressure Tablet (Amlodipine 5mg)',
                defaults={
                    'reminder_datetime': now.replace(hour=8, minute=30, second=0, microsecond=0),
                    'category': Reminder.Category.MEDICATION,
                    'repeat_pattern': Reminder.RepeatPattern.DAILY,
                    'status': Reminder.Status.DONE,
                    'description': 'Take with a glass of warm water after light breakfast.',
                    'created_by': rumi,
                    'completed_at': now.replace(hour=8, minute=45, second=0, microsecond=0),
                }
            )
            Reminder.objects.get_or_create(
                patient=hemanta,
                title='Evening Joint Health Tablet (Calcium & Vitamin D)',
                defaults={
                    'reminder_datetime': now.replace(hour=19, minute=30, second=0, microsecond=0),
                    'category': Reminder.Category.MEDICATION,
                    'repeat_pattern': Reminder.RepeatPattern.DAILY,
                    'status': Reminder.Status.PENDING,
                    'description': 'Take after dinner with warm milk or water.',
                    'created_by': rumi,
                }
            )
            Reminder.objects.get_or_create(
                patient=hemanta,
                title='Morning Garden Walk & Fresh Sunlight',
                defaults={
                    'reminder_datetime': now.replace(hour=7, minute=30, second=0, microsecond=0),
                    'category': Reminder.Category.ROUTINE,
                    'repeat_pattern': Reminder.RepeatPattern.DAILY,
                    'status': Reminder.Status.DONE,
                    'description': 'Gentle stroll in the courtyard garden to enjoy morning sunshine.',
                    'created_by': rumi,
                    'completed_at': now.replace(hour=7, minute=50, second=0, microsecond=0),
                }
            )
            Reminder.objects.get_or_create(
                patient=hemanta,
                title='Afternoon Assam Tea & Relaxing Music',
                defaults={
                    'reminder_datetime': now.replace(hour=16, minute=0, second=0, microsecond=0),
                    'category': Reminder.Category.ROUTINE,
                    'repeat_pattern': Reminder.RepeatPattern.DAILY,
                    'status': Reminder.Status.PENDING,
                    'description': 'Enjoy warm freshly brewed tea and peaceful sitar melodies.',
                    'created_by': rumi,
                }
            )
            Reminder.objects.get_or_create(
                patient=hemanta,
                title='Quarterly Geriatric Review with Dr. Nayan Sarma',
                defaults={
                    'reminder_datetime': now + datetime.timedelta(days=4, hours=2),
                    'category': Reminder.Category.APPOINTMENT,
                    'repeat_pattern': Reminder.RepeatPattern.ONCE,
                    'status': Reminder.Status.PENDING,
                    'description': 'Routine health and memory review at Guwahati Senior Care Center.',
                    'created_by': rumi,
                }
            )
        except PatientProfile.DoesNotExist:
            pass

        # 2. Familiar People & Reminders for Ramen Saikia (Deepak's Father)
        try:
            ramen = PatientProfile.objects.get(user__username='ramen_saikia')
            deepak = User.objects.get(username='deepak_caregiver')

            FamiliarPerson.objects.get_or_create(
                patient=ramen,
                name='Deepak Saikia',
                relationship='Son',
                defaults={
                    'short_description': 'Your caring son who manages the family tea business and stays with you in Jorhat.',
                    'created_by': deepak,
                }
            )

            Reminder.objects.get_or_create(
                patient=ramen,
                title='Morning Thyroid Medicine (Thyronorm 50mcg)',
                defaults={
                    'reminder_datetime': now.replace(hour=7, minute=0, second=0, microsecond=0),
                    'category': Reminder.Category.MEDICATION,
                    'repeat_pattern': Reminder.RepeatPattern.DAILY,
                    'status': Reminder.Status.DONE,
                    'description': 'Take on empty stomach 30 minutes before breakfast.',
                    'created_by': deepak,
                    'completed_at': now.replace(hour=7, minute=15, second=0, microsecond=0),
                }
            )
            # Past due medication to demonstrate alert generation
            Reminder.objects.get_or_create(
                patient=ramen,
                title='Midday Neuro-Protective Vitamin Capsule',
                defaults={
                    'reminder_datetime': now - datetime.timedelta(hours=3),
                    'category': Reminder.Category.MEDICATION,
                    'repeat_pattern': Reminder.RepeatPattern.DAILY,
                    'status': Reminder.Status.MISSED,
                    'description': 'Prescribed midday cognitive support supplement.',
                    'created_by': deepak,
                }
            )
        except PatientProfile.DoesNotExist:
            pass

    def seed_game_sessions_and_progress(self):
        """Generates realistic cognitive telemetry across the past 14 days and builds analytics records."""
        games = list(Game.objects.filter(is_active=True))
        if not games:
            return

        today = timezone.now().date()
        target_patients = PatientProfile.objects.filter(
            user__email__endswith=DEMO_DOMAIN
        )

        for patient in target_patients:
            for day_offset in range(14, -1, -1):
                session_date = today - datetime.timedelta(days=day_offset)

                # Simulate 1 to 3 games per day for realistic activity
                num_games = 2 if day_offset % 2 == 0 else 1
                for idx in range(num_games):
                    game = games[(day_offset + idx) % len(games)]
                    
                    # Calibrate score and duration
                    score = 85 + ((day_offset * 3 + idx * 5) % 16) # 85 to 100
                    mistakes = 0 if score >= 95 else (1 if score >= 90 else 2)
                    time_taken = 35 + ((day_offset * 7 + idx * 11) % 45) # 35s to 80s

                    s_datetime = timezone.make_aware(
                        datetime.datetime.combine(session_date, datetime.time(10 + idx * 3, 30))
                    )
                    existing_session = GameSession.objects.filter(
                        patient=patient,
                        game=game,
                        session_date=s_datetime,
                    ).first()

                    if not existing_session:
                        GameSession.objects.create(
                            patient=patient,
                            game=game,
                            score=score,
                            max_score=100,
                            time_taken_seconds=time_taken,
                            mistakes_count=mistakes,
                            difficulty_level=Game.Difficulty.EASY,
                            completion_status=GameSession.CompletionStatus.COMPLETED,
                            session_date=s_datetime,
                        )

                # Aggregate daily progress records for analytics dashboard
                aggregate_daily_progress(patient, session_date)

    def seed_alerts_and_recommendations(self):
        """Creates sample caregiver alerts and explainable difficulty adjustments."""
        now = timezone.now()

        # Alert for Ramen Saikia (Missed midday medication)
        try:
            ramen = PatientProfile.objects.get(user__username='ramen_saikia')
            Alert.objects.get_or_create(
                patient=ramen,
                alert_type=Alert.AlertType.MISSED_MEDICATION,
                defaults={
                    'title': 'Critical Medication Missed: Midday Neuro-Protective Capsule',
                    'description': 'Ramen Saikia has a scheduled midday medication that has not been marked as taken. Please verify with patient.',
                    'severity': Alert.Severity.CRITICAL,
                    'is_read': False,
                    'is_resolved': False,
                    'dedup_key': f'demo_med_missed_{ramen.id}_{now.date()}',
                }
            )
        except PatientProfile.DoesNotExist:
            pass

        # Alert for Hemanta Borah (Gentle routine missed warning)
        try:
            hemanta = PatientProfile.objects.get(user__username='hemanta_borah')
            Alert.objects.get_or_create(
                patient=hemanta,
                alert_type=Alert.AlertType.PERFORMANCE_SHIFT,
                defaults={
                    'title': 'Steady Cognitive Progress Observed',
                    'description': 'Hemanta has achieved an average score of 93% over the past 7 days with zero mistakes in Memory Match.',
                    'severity': Alert.Severity.INFO,
                    'is_read': True,
                    'is_resolved': True,
                    'resolved_at': now - datetime.timedelta(days=1),
                    'dedup_key': f'demo_perf_progress_{hemanta.id}_{now.date()}',
                }
            )

            # Difficulty recommendation
            match_game = Game.objects.filter(category=Game.Category.MEMORY).first()
            if match_game:
                DifficultyRecommendation.objects.get_or_create(
                    patient=hemanta,
                    game=match_game,
                    defaults={
                        'current_difficulty': Game.Difficulty.EASY,
                        'recommended_difficulty': Game.Difficulty.MEDIUM,
                        'decision': DifficultyRecommendation.Decision.INCREASE,
                        'reason_code': DifficultyRecommendation.ReasonCode.CONSISTENT_HIGH_MASTERY,
                        'explanation': 'Consistent scores >= 90% across 3 consecutive sessions with minimal mistakes. Patient is comfortable moving to 6-pair match.',
                    }
                )
        except PatientProfile.DoesNotExist:
            pass
