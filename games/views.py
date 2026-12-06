import json
import random
from django.contrib import messages
from django.http import JsonResponse, Http404
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse
from django.views.decorators.http import require_POST
from accounts.decorators import role_required
from patients.models import PatientProfile
from .models import Game, GameSession, ContentItem
from .services.orientation import get_daily_orientation_questions, get_patient_configured_location
from .services.patterns import generate_pattern_questions

FALLBACK_CULTURAL_ITEMS = [
    {'id': 1, 'name': 'Gamosa', 'assamese': 'গামোচা', 'english': 'Woven Scarf of Honor', 'icon': '🧣'},
    {'id': 2, 'name': 'Japi', 'assamese': 'জাপি', 'english': 'Traditional Conical Hat', 'icon': '👒'},
    {'id': 3, 'name': 'Bihu Dhol', 'assamese': 'ঢোল', 'english': 'Folk Festival Drum', 'icon': '🥁'},
    {'id': 4, 'name': 'Pepa', 'assamese': 'পেঁপা', 'english': 'Buffalo Horn Pipe', 'icon': '🎺'},
    {'id': 5, 'name': 'Assam Tea', 'assamese': 'অসমৰ চাহ', 'english': 'Fresh Orthodox Tea', 'icon': '🍵'},
    {'id': 6, 'name': 'Til Pitha', 'assamese': 'তিল পিঠা', 'english': 'Sesame Rice Sweet', 'icon': '🥟'},
    {'id': 7, 'name': 'Kaziranga Rhino', 'assamese': 'এশিঙীয়া গঁড়', 'english': 'One-Horned Rhinoceros', 'icon': '🦏'},
    {'id': 8, 'name': 'Great Hornbill', 'assamese': 'ধনেশ পক্ষী', 'english': 'Hornbill of the Hills', 'icon': '🪶'},
]

ICON_MAP = {
    'Gamosa': '🧣',
    'Japi': '👒',
    'Bihu Dhol': '🥁',
    'Pepa': '🎺',
    'Assam Orthodox Tea': '🍵',
    'Assam Tea': '🍵',
    'Til Pitha': '🥟',
    'Kaziranga One-Horned Rhino': '🦏',
    'Kaziranga Rhino': '🦏',
    'Great Hornbill': '🪶',
    'Steamed Rice': '🍚',
    'Traditional Home': '🏡',
    'Flower': '🌸',
    'Water Pitcher': '🏺',
    'Brahmaputra River': '🌊',
    'Xorai': '🏆',
}

NE_FAMILY_DISTRACTORS = [
    "Loving Daughter",
    "Kind Grandchild",
    "Friendly Neighbor",
    "Caring Family Doctor",
    "Lifelong Schoolmate",
    "Elder Brother",
    "Devoted Son",
    "Gentle Niece",
]


def get_current_patient(user):
    """
    Resolves the PatientProfile strictly from the authenticated session.
    Never trusts client-supplied identifiers.
    """
    if hasattr(user, 'patient_profile'):
        return user.patient_profile
    if user.is_superuser or getattr(user, 'role', '') == 'ADMIN':
        return PatientProfile.objects.first()
    return None


@role_required(['PATIENT', 'ADMIN'])
def games_list_view(request):
    """Gallery of available cognitive mini-games for elderly patients."""
    patient = get_current_patient(request.user)

    # Ensure all foundational games are registered
    Game.objects.get_or_create(
        slug='assam-cultural-match',
        defaults={
            'title': 'Assam Cultural Memory Match',
            'description': 'A gentle card-matching game featuring familiar cultural treasures of Assam.',
            'category': Game.Category.MEMORY,
            'difficulty_level': Game.Difficulty.EASY,
            'instructions': 'Tap two cards at a time to find identical cultural pairs.',
            'is_active': True,
        }
    )
    Game.objects.get_or_create(
        slug='who-is-this',
        defaults={
            'title': 'Who Is This? (Picture Recall)',
            'description': 'Recognize beloved family members and close friends from your personal photo album.',
            'category': Game.Category.RECALL,
            'difficulty_level': Game.Difficulty.EASY,
            'instructions': 'Look at the photograph and choose the name of the familiar person.',
            'is_active': True,
        }
    )
    Game.objects.get_or_create(
        slug='word-object-recall',
        defaults={
            'title': 'Word & Object Recognition',
            'description': 'Identify familiar everyday objects, local foods, rivers, and cultural items in Assamese, English, or Hindi.',
            'category': Game.Category.RECALL,
            'difficulty_level': Game.Difficulty.EASY,
            'instructions': 'Look at the picture and choose the matching name in your preferred language.',
            'is_active': True,
        }
    )
    Game.objects.get_or_create(
        slug='daily-orientation',
        defaults={
            'title': 'Daily Orientation & Time Awareness',
            'description': 'Gently orient your mind with today\'s day, date, month, year, and your caregiver-configured residence.',
            'category': Game.Category.ORIENTATION,
            'difficulty_level': Game.Difficulty.EASY,
            'instructions': 'Look at each gentle question and choose the option that matches today. Take all the time you need.',
            'is_active': True,
        }
    )
    Game.objects.get_or_create(
        slug='pattern-recognition',
        defaults={
            'title': 'Pattern & Sequence Recognition',
            'description': 'Observe colorful shapes, symbols, and cultural objects to discover what comes next in the sequence.',
            'category': Game.Category.PATTERN,
            'difficulty_level': Game.Difficulty.EASY,
            'instructions': 'Look at the sequence of shapes or items and select what fills the missing question mark (❓).',
            'is_active': True,
        }
    )
    games = Game.objects.filter(is_active=True)

    return render(request, 'games/game_list.html', {
        'patient': patient,
        'games': games,
        'title': 'Cognitive Games & Memory Fun',
    })


@role_required(['PATIENT', 'ADMIN'])
def game_instructions_view(request, slug):
    """Dementia-friendly instructions with large step-by-step guidance."""
    game = get_object_or_404(Game, slug=slug, is_active=True)
    patient = get_current_patient(request.user)

    return render(request, 'games/game_instructions.html', {
        'game': game,
        'patient': patient,
        'title': f"How to Play: {game.title}",
    })


@role_required(['PATIENT', 'ADMIN'])
def game_launch_view(request, slug):
    """Dispatcher: routes to the specific game arena."""
    if slug == 'who-is-this':
        return who_is_this_play_view(request)
    elif slug in ['word-object-recall', 'ne-object-recall']:
        return word_object_recall_view(request)
    elif slug in ['daily-orientation', 'orientation-awareness']:
        return daily_orientation_view(request)
    elif slug in ['pattern-recognition', 'festive-pattern-recognition', 'pattern-sequence']:
        return pattern_recognition_view(request)

    game = get_object_or_404(Game, slug=slug, is_active=True)
    patient = get_current_patient(request.user)

    # Prepare culturally rich items for the memory game
    db_items = ContentItem.objects.filter(is_active=True)
    cultural_items = []

    for item in db_items:
        cultural_items.append({
            'id': item.id,
            'name': item.name,
            'assamese': item.assamese_translation,
            'english': item.english_translation,
            'icon': ICON_MAP.get(item.name, '🌿'),
            'image_url': item.image.url if item.image else ''
        })

    # Ensure at least 8 items are available for Easy (4), Medium (6), and Hard (8)
    if len(cultural_items) < 8:
        existing_names = {x['name'] for x in cultural_items}
        for fb in FALLBACK_CULTURAL_ITEMS:
            if fb['name'] not in existing_names:
                cultural_items.append(fb)
                existing_names.add(fb['name'])

    return render(request, 'games/memory_match.html', {
        'game': game,
        'patient': patient,
        'cultural_items_json': json.dumps(cultural_items),
        'title': f"Memory Match: {game.title}",
    })


@role_required(['PATIENT', 'ADMIN'])
def who_is_this_play_view(request):
    """
    "Who Is This?" Picture Recall Game:
    - Strictly filters FamiliarPerson objects belonging to the current patient only.
    - Avoids showing entries without a photograph or missing name.
    - Displays an encouraging empty state if patient has no photos yet.
    - Generates 3-option multiple-choice answers combining Name and Relationship.
    - Provides gentle feedback after every answer.
    """
    patient = get_current_patient(request.user)
    game, _ = Game.objects.get_or_create(
        slug='who-is-this',
        defaults={
            'title': 'Who Is This? (Picture Recall)',
            'description': 'Recognize beloved family members and close friends from your personal photo album.',
            'category': Game.Category.RECALL,
            'difficulty_level': Game.Difficulty.EASY,
            'instructions': '1. Look at the photograph of the familiar person.\n2. Choose who it is from the buttons below.\n3. Enjoy the memories and take your time!',
            'is_active': True,
        }
    )

    if not patient:
        messages.error(request, "No patient profile associated with this account.")
        return redirect('games:list')

    from memories.models import FamiliarPerson
    # Strictly patient-isolated query: photographs belonging exclusively to this patient
    people_qs = FamiliarPerson.objects.filter(
        patient=patient
    ).exclude(photograph='').exclude(photograph__isnull=True).exclude(name='')

    all_people = list(people_qs)
    questions = []

    for person in all_people:
        correct_answer = f"{person.name} ({person.get_relationship_display()})"
        options = [correct_answer]

        # Use other people from the same patient's album as distractors
        other_people = [
            f"{p.name} ({p.get_relationship_display()})"
            for p in all_people if p.id != person.id
        ]

        # Fallback to generic distractors if patient has fewer than 3 people in album
        pool = [x for x in other_people if x != correct_answer]
        for dist in NE_FAMILY_DISTRACTORS:
            if dist != correct_answer and dist not in pool:
                pool.append(dist)

        random.shuffle(pool)
        options.extend(pool[:2])  # 3 total options (1 correct + 2 distractors)
        random.shuffle(options)

        questions.append({
            'person_id': person.id,
            'name': person.name,
            'relationship': person.get_relationship_display(),
            'correct_answer': correct_answer,
            'photo_url': person.photograph.url,
            'voice_url': person.voice_note.url if person.voice_note else '',
            'description': person.short_description or '',
            'options': options,
        })

    random.shuffle(questions)

    return render(request, 'games/who_is_this.html', {
        'game': game,
        'patient': patient,
        'questions_json': json.dumps(questions),
        'total_questions': len(questions),
        'title': "Who Is This? - Picture Recall",
    })


def get_item_translation(item, language):
    """Safely retrieves translation for ContentItem with graceful fallback."""
    if language == 'Assamese':
        return item.assamese_translation or item.english_translation or item.name
    elif language == 'Hindi':
        return item.hindi_translation or item.english_translation or item.name
    else:  # English default
        return item.english_translation or item.name


@role_required(['PATIENT', 'ADMIN'])
def word_object_recall_view(request):
    """
    Word and Object Recognition Game:
    - Driven dynamically by ContentItem database models.
    - Multilingual: English, Assamese (অসমীয়া), and Hindi (हिन्दी).
    - 3 Difficulty levels: Easy (Everyday items), Medium (Cultural items), Hard (Heritage).
    - 3-4 randomized multiple-choice answers.
    - Gentle positive/corrective feedback.
    - Telemetry saved via existing GameSession API.
    """
    patient = get_current_patient(request.user)
    game, _ = Game.objects.get_or_create(
        slug='word-object-recall',
        defaults={
            'title': 'Word & Object Recognition',
            'description': 'Identify familiar everyday objects, local foods, rivers, and cultural items in Assamese, English, or Hindi.',
            'category': Game.Category.RECALL,
            'difficulty_level': Game.Difficulty.EASY,
            'instructions': 'Look at the picture and choose the matching name in your preferred language.',
            'is_active': True,
        }
    )

    # 1. Determine Selected Language
    selected_lang = request.GET.get('lang')
    if not selected_lang:
        patient_pref = getattr(patient, 'preferred_language', 'English')
        if 'Assamese' in patient_pref:
            selected_lang = 'Assamese'
        elif 'Hindi' in patient_pref:
            selected_lang = 'Hindi'
        else:
            selected_lang = 'English'

    if selected_lang not in ['English', 'Assamese', 'Hindi']:
        selected_lang = 'English'

    # 2. Determine Selected Difficulty
    selected_difficulty = request.GET.get('difficulty', 'EASY').upper()
    if selected_difficulty not in ['EASY', 'MEDIUM', 'HARD']:
        selected_difficulty = 'EASY'

    # 3. Query Database ContentItems
    items_qs = ContentItem.objects.filter(is_active=True, difficulty_level=selected_difficulty)
    all_active_qs = ContentItem.objects.filter(is_active=True)
    if items_qs.count() < 2:
        # Fallback to all active items if difficulty pool is too small
        items_list = list(all_active_qs)
    else:
        items_list = list(items_qs)

    all_active_items = list(all_active_qs)

    # Question Prompts per language
    PROMPT_TEXTS = {
        'English': "What is this object?",
        'Assamese': "এই বস্তুটো কি হয়?",
        'Hindi': "यह वस्तु क्या है?",
    }
    FEEDBACK_TEXTS = {
        'English': {'correct': "Wonderful! This is", 'try': "Good try! This is"},
        'Assamese': {'correct': "বৰ ভাল! এইটো হৈছে", 'try': "ভাল চেষ্টা! এইটো হৈছে"},
        'Hindi': {'correct': "बहुत बढ़िया! यह", 'try': "अच्छा प्रयास! यह"},
    }
    FALLBACK_DISTRACTORS = {
        'English': ["Assam Tea", "Fragrant Rice", "Majuli Mask", "Silk Saree", "Brahmaputra River", "Traditional Japi"],
        'Assamese': ["অসম চাহ", "সুগন্ধি চাউল", "মাজুলী মুখা", "পাট মুগা চাদৰ", "ব্ৰহ্মপুত্ৰ নদী", "জাপি"],
        'Hindi': ["असम की चाय", "चावल", "माजुली मुखौटा", "सिल्क साड़ी", "ब्रह्मपुत्र नदी", "जापी"],
    }

    # 4. Build Dynamic Questions
    questions = []
    for item in items_list:
        correct_answer = get_item_translation(item, selected_lang)

        # Distractor answers from other items in the same language
        other_items = [i for i in all_active_items if i.id != item.id]
        random.shuffle(other_items)

        # Pick 2 or 3 distractors
        distractors = []
        for o_item in other_items:
            translated = get_item_translation(o_item, selected_lang)
            if translated != correct_answer and translated not in distractors:
                distractors.append(translated)
            if len(distractors) >= 3:
                break

        # Fallback distractors if catalog is small
        if len(distractors) < 2:
            for fallback_word in FALLBACK_DISTRACTORS.get(selected_lang, []):
                if fallback_word != correct_answer and fallback_word not in distractors:
                    distractors.append(fallback_word)
                if len(distractors) >= 3:
                    break

        options = [correct_answer] + distractors
        random.shuffle(options)

        questions.append({
            'item_id': item.id,
            'name': item.name,
            'correct_answer': correct_answer,
            'options': options,
            'icon': ICON_MAP.get(item.name, '🌿'),
            'image_url': item.image.url if item.image else '',
            'category': item.get_category_display(),
        })

    random.shuffle(questions)

    return render(request, 'games/word_object_recall.html', {
        'game': game,
        'patient': patient,
        'selected_lang': selected_lang,
        'selected_difficulty': selected_difficulty,
        'prompt_text': PROMPT_TEXTS[selected_lang],
        'feedback_templates': json.dumps(FEEDBACK_TEXTS[selected_lang], ensure_ascii=False),
        'questions_json': json.dumps(questions, ensure_ascii=False),
        'total_questions': len(questions),
        'title': "Word & Object Recognition",
    })


@role_required(['PATIENT', 'ADMIN'])
def daily_orientation_view(request):
    """
    Activity 1: Daily Orientation
    - Grounding questions for day of week, day of month, month, year, and caregiver-configured location.
    - System date-aware with timezone handling.
    - Explicitly uses caregiver input/configured records for location without claiming GPS.
    """
    patient = get_current_patient(request.user)
    game, _ = Game.objects.get_or_create(
        slug='daily-orientation',
        defaults={
            'title': 'Daily Orientation & Time Awareness',
            'description': 'Gently orient your mind with today\'s day, date, month, year, and your caregiver-configured residence.',
            'category': Game.Category.ORIENTATION,
            'difficulty_level': Game.Difficulty.EASY,
            'instructions': 'Look at each gentle question and choose the option that matches today. Take all the time you need.',
            'is_active': True,
        }
    )

    selected_lang = request.GET.get('lang')
    if not selected_lang:
        patient_pref = getattr(patient, 'preferred_language', 'English')
        if 'Assamese' in patient_pref:
            selected_lang = 'Assamese'
        elif 'Hindi' in patient_pref:
            selected_lang = 'Hindi'
        else:
            selected_lang = 'English'

    if selected_lang not in ['English', 'Assamese', 'Hindi']:
        selected_lang = 'English'

    questions = get_daily_orientation_questions(patient=patient, language=selected_lang)

    return render(request, 'games/daily_orientation.html', {
        'game': game,
        'patient': patient,
        'selected_lang': selected_lang,
        'configured_location': get_patient_configured_location(patient),
        'questions_json': json.dumps(questions, ensure_ascii=False),
        'total_questions': len(questions),
        'title': "Daily Orientation & Time Awareness",
    })


@role_required(['PATIENT', 'ADMIN'])
def pattern_recognition_view(request):
    """
    Activity 2: Pattern and Sequence Recognition
    - Simple visual sequences using shapes, colors, and everyday objects.
    - Patient identifies missing next item with multiple-choice answers.
    - Gradual difficulty progression (EASY, MEDIUM, HARD).
    """
    patient = get_current_patient(request.user)
    game, _ = Game.objects.get_or_create(
        slug='pattern-recognition',
        defaults={
            'title': 'Pattern & Sequence Recognition',
            'description': 'Observe colorful shapes, symbols, and cultural objects to discover what comes next in the sequence.',
            'category': Game.Category.PATTERN,
            'difficulty_level': Game.Difficulty.EASY,
            'instructions': 'Look at the sequence of shapes or items and select what fills the missing question mark (❓).',
            'is_active': True,
        }
    )

    selected_difficulty = request.GET.get('difficulty', 'EASY').upper()
    if selected_difficulty not in ['EASY', 'MEDIUM', 'HARD']:
        selected_difficulty = 'EASY'

    questions = generate_pattern_questions(difficulty=selected_difficulty, count=5)

    return render(request, 'games/pattern_recognition.html', {
        'game': game,
        'patient': patient,
        'selected_difficulty': selected_difficulty,
        'questions_json': json.dumps(questions, ensure_ascii=False),
        'total_questions': len(questions),
        'title': "Pattern & Sequence Recognition",
    })


@role_required(['PATIENT', 'ADMIN'])
def memory_match_direct_view(request):
    """Direct shortcut route to Memory Match."""
    game = Game.objects.filter(slug='assam-cultural-match', is_active=True).first()
    if not game:
        game = Game.objects.filter(category=Game.Category.MEMORY, is_active=True).first()
    if not game:
        game = Game.objects.create(
            title='Assam Cultural Memory Match',
            slug='assam-cultural-match',
            description='Match pairs of familiar Assamese cultural objects.',
            category=Game.Category.MEMORY,
            difficulty_level=Game.Difficulty.EASY,
            instructions='Tap two cards at a time to find identical cultural pairs.',
            is_active=True
        )
    return redirect('games:play', slug=game.slug)


@role_required(['PATIENT', 'ADMIN'])
def session_summary_view(request, session_id):
    """Encouraging, celebratory summary of patient score and time taken."""
    patient = get_current_patient(request.user)
    if request.user.is_superuser or request.user.role == 'ADMIN':
        session = get_object_or_404(GameSession, id=session_id)
    else:
        session = get_object_or_404(GameSession, id=session_id, patient=patient)

    return render(request, 'games/session_summary.html', {
        'session': session,
        'patient': patient,
        'title': "Session Summary - Well Done!",
    })


@require_POST
def api_save_session_view(request):
    """
    Secure Result API:
    - Strictly enforces server-side patient identity from request.user.
    - Validates score, max_score, non-negative time, and non-negative mistakes.
    - Rejects invalid game IDs and client-side patient spoofing.
    """
    if not request.user.is_authenticated:
        return JsonResponse({'status': 'error', 'message': 'Authentication required.'}, status=401)

    patient = get_current_patient(request.user)
    if not patient:
        return JsonResponse({'status': 'error', 'message': 'Only registered patients can record game sessions.'}, status=403)

    try:
        data = json.loads(request.body)
    except (ValueError, TypeError):
        return JsonResponse({'status': 'error', 'message': 'Malformed JSON body.'}, status=400)

    # 1. Validate Game ID
    game_id = data.get('game_id')
    try:
        game = Game.objects.get(id=game_id, is_active=True)
    except (Game.DoesNotExist, ValueError, TypeError):
        return JsonResponse({'status': 'error', 'message': 'Invalid or inactive game ID.'}, status=400)

    # 2. Validate Scores
    try:
        score = int(data.get('score', 0))
        max_score = int(data.get('max_score', 100))
        time_taken = int(data.get('time_taken_seconds', 0))
        mistakes = int(data.get('mistakes_count', 0))
    except (ValueError, TypeError):
        return JsonResponse({'status': 'error', 'message': 'Numeric values must be valid integers.'}, status=400)

    if score < 0 or max_score <= 0 or score > max_score:
        return JsonResponse({'status': 'error', 'message': 'Score must be non-negative and not exceed maximum score.'}, status=400)

    if time_taken < 0:
        return JsonResponse({'status': 'error', 'message': 'Time taken cannot be negative.'}, status=400)

    if mistakes < 0:
        return JsonResponse({'status': 'error', 'message': 'Mistakes count cannot be negative.'}, status=400)

    difficulty = data.get('difficulty_level', game.difficulty_level)
    if difficulty not in dict(Game.Difficulty.choices):
        difficulty = game.difficulty_level

    # 3. Create Session bound strictly to authenticated patient
    session = GameSession.objects.create(
        patient=patient,
        game=game,
        score=score,
        max_score=max_score,
        time_taken_seconds=time_taken,
        mistakes_count=mistakes,
        difficulty_level=difficulty,
        completion_status=GameSession.CompletionStatus.COMPLETED
    )

    # 4. Process Adaptive Difficulty Evaluation
    try:
        from ai_engine.services.adaptive_difficulty import process_session_adaptive_difficulty
        adaptive_rec = process_session_adaptive_difficulty(session)
        rec_diff = adaptive_rec.recommended_difficulty
        rec_decision = adaptive_rec.decision
        rec_explanation = adaptive_rec.explanation
    except Exception:
        rec_diff = session.difficulty_level
        rec_decision = 'MAINTAIN'
        rec_explanation = 'Continuing at current comfort level.'

    # 5. Real-Time Telemetry: Update Daily Progress & Alerts Immediately
    try:
        from analytics.services import aggregate_daily_progress
        aggregate_daily_progress(patient, session.session_date.date())
    except Exception:
        pass

    try:
        from ai_engine.services.alerts import evaluate_and_generate_alerts
        evaluate_and_generate_alerts(patient)
    except Exception:
        pass

    return JsonResponse({
        'status': 'success',
        'session_id': session.id,
        'score': session.score,
        'summary_url': reverse('games:session_summary', kwargs={'session_id': session.id}),
        'recommended_difficulty': rec_diff,
        'adaptive_decision': rec_decision,
        'adaptive_explanation': rec_explanation,
    }, status=201)
