"""
Pattern and Sequence Recognition Activity Service.
Generates calming, visual pattern reasoning challenges for dementia patients.

Progression:
- Easy: Alternating 2-item sequences (A B A B [?]) with shapes, bright colors, and everyday objects.
- Medium: Double-repeat (A A B A A [?] or A B B A B [?]) and 3-item sequences (A B C A B [?]).
- Hard: 3-item cyclic patterns and progressive step sequences (1, 2, 3, 4 [?] or 2, 4, 6 [?]).

Dementia-friendly principles:
- Clear visual representations using high-contrast emojis & symbols.
- Unambiguous multiple-choice options.
- Gentle, positive validation feedback.
"""

import random

# Color, Shape & Cultural Pattern Pools
PATTERN_POOLS = {
    'shapes': [
        {'a': '🔴', 'b': '🔵', 'a_name': 'Red Circle', 'b_name': 'Blue Circle', 'distractors': ['🟢', '🟡']},
        {'a': '🟩', 'b': '🔺', 'a_name': 'Green Square', 'b_name': 'Red Triangle', 'distractors': ['🟣', '⭐']},
        {'a': '⭐', 'b': '🌙', 'a_name': 'Golden Star', 'b_name': 'Crescent Moon', 'distractors': ['☀️', '☁️']},
        {'a': '🔷', 'b': '🔶', 'a_name': 'Blue Diamond', 'b_name': 'Orange Diamond', 'distractors': ['🟢', '🔺']},
        {'a': '🟣', 'b': '🟡', 'a_name': 'Purple Dot', 'b_name': 'Yellow Dot', 'distractors': ['🔴', '🟩']},
    ],
    'nature_culture': [
        {'a': '🍵', 'b': '🌾', 'a_name': 'Assam Tea', 'b_name': 'Paddy Rice', 'distractors': ['🌸', '🍎']},
        {'a': '🌺', 'b': '🌸', 'a_name': 'Red Hibiscus', 'b_name': 'Pink Lotus', 'distractors': ['🌻', '🍃']},
        {'a': '🦏', 'b': '🐘', 'a_name': 'Rhino', 'b_name': 'Elephant', 'distractors': ['🦌', '🦜']},
        {'a': '🌊', 'b': '⛵', 'a_name': 'River Waves', 'b_name': 'Country Boat', 'distractors': ['🐟', '🌿']},
        {'a': '🧣', 'b': '👒', 'a_name': 'Gamosa', 'b_name': 'Japi Hat', 'distractors': ['🥁', '🪈']},
        {'a': '🍎', 'b': '🍌', 'a_name': 'Fresh Apple', 'b_name': 'Sweet Banana', 'distractors': ['🥭', '🍇']},
    ],
    'three_items': [
        {
            'a': '🔴', 'b': '🟢', 'c': '🔵',
            'a_name': 'Red', 'b_name': 'Green', 'c_name': 'Blue',
            'distractors': ['🟡', '🟣']
        },
        {
            'a': '☀️', 'b': '⛅', 'c': '🌧️',
            'a_name': 'Sunny', 'b_name': 'Cloudy', 'c_name': 'Rainy',
            'distractors': ['❄️', '🌈']
        },
        {
            'a': '🌱', 'b': '🌿', 'c': '🌳',
            'a_name': 'Sprout', 'b_name': 'Herb', 'c_name': 'Tree',
            'distractors': ['🍂', '🌾']
        },
        {
            'a': '🥁', 'b': '🪈', 'c': '🔔',
            'a_name': 'Dhol', 'b_name': 'Flute', 'c_name': 'Bell',
            'distractors': ['🎻', '🎸']
        },
    ],
    'numbers': [
        {
            'sequence': ['1️⃣', '2️⃣', '3️⃣', '4️⃣'],
            'correct': '5️⃣',
            'correct_name': 'Number 5',
            'distractors': ['6️⃣', '3️⃣', '7️⃣'],
            'explanation': 'The numbers count upwards: 1, 2, 3, 4, so 5 comes next!'
        },
        {
            'sequence': ['2️⃣', '4️⃣', '6️⃣'],
            'correct': '8️⃣',
            'correct_name': 'Number 8',
            'distractors': ['7️⃣', '5️⃣', '9️⃣'],
            'explanation': 'Even numbers stepping by two: 2, 4, 6, so 8 comes next!'
        },
        {
            'sequence': ['1️⃣', '1️⃣', '2️⃣', '2️⃣', '3️⃣'],
            'correct': '3️⃣',
            'correct_name': 'Number 3',
            'distractors': ['4️⃣', '1️⃣', '2️⃣'],
            'explanation': 'Each number repeats twice in pairs: 1, 1, 2, 2, 3, so 3 comes next!'
        },
    ]
}


def generate_pattern_questions(difficulty='EASY', count=5):
    """
    Generates structured pattern sequence recognition questions based on difficulty level.
    """
    difficulty = difficulty.upper()
    if difficulty not in ['EASY', 'MEDIUM', 'HARD']:
        difficulty = 'EASY'

    questions = []

    if difficulty == 'EASY':
        # Simple alternating ABAB patterns with 3 options
        combined_pool = PATTERN_POOLS['shapes'] + PATTERN_POOLS['nature_culture']
        selected_pairs = random.sample(combined_pool, min(count, len(combined_pool)))

        for idx, pair in enumerate(selected_pairs):
            a, b = pair['a'], pair['b']
            a_name, b_name = pair['a_name'], pair['b_name']

            # Two variants: ends on A (A B A [?]->B) or ends on B (A B A B [?]->A)
            if idx % 2 == 0:
                sequence = [a, b, a, b]
                correct = a
                correct_name = a_name
                explanation = f"The pattern alternates between {a_name} and {b_name}. Next is {a_name}!"
            else:
                sequence = [a, b, a]
                correct = b
                correct_name = b_name
                explanation = f"The pattern alternates between {a_name} and {b_name}. Next is {b_name}!"

            distractors = [b if correct == a else a] + [pair['distractors'][0]]
            options = [correct] + [d for d in distractors if d != correct][:2]
            random.shuffle(options)

            questions.append({
                'id': f"pattern-easy-{idx+1}",
                'sequence': sequence,
                'display_sequence': sequence + ['❓'],
                'correct_answer': correct,
                'correct_name': correct_name,
                'options': options,
                'explanation': explanation,
                'difficulty': 'EASY',
                'pattern_type': 'Alternating AB Pair',
            })

    elif difficulty == 'MEDIUM':
        # Double repeat (A A B A A [?]->B or A B B A B [?]->B) & 3-item (A B C A B [?]->C)
        shapes_pool = PATTERN_POOLS['shapes']
        nature_pool = PATTERN_POOLS['nature_culture']
        three_pool = PATTERN_POOLS['three_items']

        # Mix double repeat and 3-item
        q_idx = 1

        # 1. Double repeat shapes
        for pair in random.sample(shapes_pool, 2):
            a, b = pair['a'], pair['b']
            a_name, b_name = pair['a_name'], pair['b_name']
            sequence = [a, a, b, a, a]
            correct = b
            correct_name = b_name
            explanation = f"Two {a_name}s followed by {b_name}. Next is {b_name}!"

            distractor_pool = [a] + pair['distractors']
            options = [correct] + [d for d in distractor_pool if d != correct][:2]
            random.shuffle(options)

            questions.append({
                'id': f"pattern-med-{q_idx}",
                'sequence': sequence,
                'display_sequence': sequence + ['❓'],
                'correct_answer': correct,
                'correct_name': correct_name,
                'options': options,
                'explanation': explanation,
                'difficulty': 'MEDIUM',
                'pattern_type': 'Double Repeat AABAAB',
            })
            q_idx += 1

        # 2. 3-item sequence
        for item3 in random.sample(three_pool, min(2, len(three_pool))):
            a, b, c = item3['a'], item3['b'], item3['c']
            a_name, b_name, c_name = item3['a_name'], item3['b_name'], item3['c_name']
            sequence = [a, b, c, a, b]
            correct = c
            correct_name = c_name
            explanation = f"The sequence cycles through {a_name}, {b_name}, and {c_name}. Next is {c_name}!"

            distractor_pool = [a, b] + item3['distractors']
            options = [correct] + [d for d in distractor_pool if d != correct][:3]
            random.shuffle(options)

            questions.append({
                'id': f"pattern-med-{q_idx}",
                'sequence': sequence,
                'display_sequence': sequence + ['❓'],
                'correct_answer': correct,
                'correct_name': correct_name,
                'options': options,
                'explanation': explanation,
                'difficulty': 'MEDIUM',
                'pattern_type': '3-Item Cycle ABC',
            })
            q_idx += 1

        # 3. Nature pair repeat
        pair = random.choice(nature_pool)
        a, b = pair['a'], pair['b']
        sequence = [a, b, b, a, b]
        correct = b
        correct_name = pair['b_name']
        distractor_pool = [a] + pair['distractors']
        options = [correct] + [d for d in distractor_pool if d != correct][:2]
        random.shuffle(options)
        questions.append({
            'id': f"pattern-med-{q_idx}",
            'sequence': sequence,
            'display_sequence': sequence + ['❓'],
            'correct_answer': correct,
            'correct_name': correct_name,
            'options': options,
            'explanation': f"Pattern repeats in pairs: {pair['a_name']} followed by two {pair['b_name']}s.",
            'difficulty': 'MEDIUM',
            'pattern_type': 'A-BB-A-BB Sequence',
        })

    else:  # HARD
        # 3-item cycles and progressive number sequences
        q_idx = 1
        # Numerical sequences
        for num_item in PATTERN_POOLS['numbers']:
            sequence = num_item['sequence']
            correct = num_item['correct']
            correct_name = num_item['correct_name']
            distractors = num_item['distractors']
            options = [correct] + distractors[:3]
            random.shuffle(options)

            questions.append({
                'id': f"pattern-hard-{q_idx}",
                'sequence': sequence,
                'display_sequence': sequence + ['❓'],
                'correct_answer': correct,
                'correct_name': correct_name,
                'options': options,
                'explanation': num_item['explanation'],
                'difficulty': 'HARD',
                'pattern_type': 'Progressive Order',
            })
            q_idx += 1

        # 3-item cycles with 4 options
        for item3 in random.sample(PATTERN_POOLS['three_items'], min(2, len(PATTERN_POOLS['three_items']))):
            a, b, c = item3['a'], item3['b'], item3['c']
            a_name, b_name, c_name = item3['a_name'], item3['b_name'], item3['c_name']
            sequence = [a, b, c, a, b, c, a]
            correct = b
            correct_name = b_name
            explanation = f"Cycle of 3 items: {a_name}, {b_name}, {c_name}. After {a_name} comes {b_name}!"

            distractor_pool = [a, c] + item3['distractors']
            options = [correct] + [d for d in distractor_pool if d != correct][:3]
            random.shuffle(options)

            questions.append({
                'id': f"pattern-hard-{q_idx}",
                'sequence': sequence,
                'display_sequence': sequence + ['❓'],
                'correct_answer': correct,
                'correct_name': correct_name,
                'options': options,
                'explanation': explanation,
                'difficulty': 'HARD',
                'pattern_type': 'Extended 3-Cycle',
            })
            q_idx += 1

    return questions[:count]
