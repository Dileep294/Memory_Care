from django.core.management.base import BaseCommand
from games.models import Game, ContentItem


class Command(BaseCommand):
    help = "Seeds North Eastern cultural memory games and diverse content items."

    def handle(self, *args, **options):
        # 1. Seed Games
        games_data = [
            {
                'title': 'Assam Cultural Memory Match',
                'slug': 'assam-cultural-match',
                'description': 'A gentle card-matching game featuring familiar cultural treasures of Assam like the Gamosa, Japi, and Bihu Dhol.',
                'category': Game.Category.MEMORY,
                'difficulty_level': Game.Difficulty.EASY,
                'instructions': '1. Look at the cards on your screen.\n2. Tap a card to turn it over.\n3. Find its matching cultural friend.\n4. Take as much time as you like; there is no rush.',
                'is_active': True,
            },
            {
                'title': 'Who Is This? (Picture Recall)',
                'slug': 'who-is-this',
                'description': 'Recognize beloved family members, children, and close friends from your personal photo album.',
                'category': Game.Category.RECALL,
                'difficulty_level': Game.Difficulty.EASY,
                'instructions': '1. Look at the photograph of the familiar person.\n2. Tap the name that matches.\n3. Enjoy the warm memories and take your time.',
                'is_active': True,
            },
            {
                'title': 'Word & Object Recognition',
                'slug': 'word-object-recall',
                'description': 'Identify familiar everyday objects, local foods, rivers, and cultural items in Assamese, English, or Hindi.',
                'category': Game.Category.RECALL,
                'difficulty_level': Game.Difficulty.EASY,
                'instructions': '1. Look at the familiar picture.\n2. Tap the correct name in your preferred language.\n3. Enjoy remembering everyday treasures of home.',
                'is_active': True,
            },
            {
                'title': 'Festive Pattern Recognition',
                'slug': 'pattern-recognition',
                'description': 'Gentle patterns, shapes, and colors inspired by everyday symbols and North East festival textiles.',
                'category': Game.Category.PATTERN,
                'difficulty_level': Game.Difficulty.EASY,
                'instructions': '1. Observe the sequence of shapes or items.\n2. Pick the shape or item that comes next.\n3. Keep your mind calm and engaged.',
                'is_active': True,
            },
            {
                'title': 'Daily Orientation & Time Awareness',
                'slug': 'daily-orientation',
                'description': 'Gently orient your mind with today\'s day, date, month, year, and your caregiver-configured residence.',
                'category': Game.Category.ORIENTATION,
                'difficulty_level': Game.Difficulty.EASY,
                'instructions': '1. Look at each gentle question.\n2. Choose the option that matches today.\n3. Take all the time you need.',
                'is_active': True,
            },
        ]

        created_games = 0
        for g_data in games_data:
            _, created = Game.objects.get_or_create(
                slug=g_data['slug'],
                defaults=g_data
            )
            if created:
                created_games += 1

        # 2. Seed Diverse Culturally Familiar Content Items
        items_data = [
            # EASY: Everyday Familiar Items
            {
                'name': 'Steamed Rice',
                'category': ContentItem.Category.FOOD,
                'english_translation': 'Steamed Rice',
                'assamese_translation': 'ভাত (Bhaat)',
                'hindi_translation': 'चावल (Bhaat)',
                'manipuri_translation': 'চাক (Chak)',
                'bengali_translation': 'ভাত',
                'difficulty_level': ContentItem.Difficulty.EASY,
            },
            {
                'name': 'Assam Tea',
                'category': ContentItem.Category.FOOD,
                'english_translation': 'Morning Tea',
                'assamese_translation': 'চাহ (Chah)',
                'hindi_translation': 'चाय (Chai)',
                'manipuri_translation': 'চা (Cha)',
                'bengali_translation': 'চা',
                'difficulty_level': ContentItem.Difficulty.EASY,
            },
            {
                'name': 'Traditional Home',
                'category': ContentItem.Category.HOUSEHOLD,
                'english_translation': 'Home / House',
                'assamese_translation': 'ঘৰ (Ghor)',
                'hindi_translation': 'घर (Ghar)',
                'manipuri_translation': 'য়ুম (Yum)',
                'bengali_translation': 'বাড়ি',
                'difficulty_level': ContentItem.Difficulty.EASY,
            },
            {
                'name': 'Flower',
                'category': ContentItem.Category.NATURE_ANIMAL,
                'english_translation': 'Kopou Flower (Orchid)',
                'assamese_translation': 'কপৌ ফুল (Kopou Phool)',
                'hindi_translation': 'फूल (Kopou Phool)',
                'manipuri_translation': 'লৈ (Lei)',
                'bengali_translation': 'ফুল',
                'difficulty_level': ContentItem.Difficulty.EASY,
            },
            {
                'name': 'Gamosa',
                'category': ContentItem.Category.TRADITIONAL_OBJECT,
                'english_translation': 'Traditional Woven Scarf',
                'assamese_translation': 'গামোচা (Gamosa)',
                'hindi_translation': 'गमोसा',
                'manipuri_translation': 'খুদেক',
                'bengali_translation': 'গামোছা',
                'difficulty_level': ContentItem.Difficulty.EASY,
            },
            {
                'name': 'Water Pitcher',
                'category': ContentItem.Category.HOUSEHOLD,
                'english_translation': 'Clay Water Pitcher',
                'assamese_translation': 'কলসী (Kolosi)',
                'hindi_translation': 'घड़ा / कलश (Kalash)',
                'manipuri_translation': 'পুংচৈ',
                'bengali_translation': 'কলসী',
                'difficulty_level': ContentItem.Difficulty.EASY,
            },

            # MEDIUM: Cultural Common
            {
                'name': 'Brahmaputra River',
                'category': ContentItem.Category.NATURE_ANIMAL,
                'english_translation': 'Mighty Brahmaputra River',
                'assamese_translation': 'ব্ৰহ্মপুত্ৰ নদী (Luit)',
                'hindi_translation': 'ब्रह्मपुत्र नदी',
                'manipuri_translation': 'ব্রহ্মপুত্র তুরেল',
                'bengali_translation': 'ব্রহ্মপুত্র নদ',
                'difficulty_level': ContentItem.Difficulty.MEDIUM,
            },
            {
                'name': 'Japi',
                'category': ContentItem.Category.TRADITIONAL_OBJECT,
                'english_translation': 'Conical Bamboo Hat',
                'assamese_translation': 'জাপি (Jaapi)',
                'hindi_translation': 'जापी (बांस टोपी)',
                'manipuri_translation': 'য়োকপোৎ',
                'bengali_translation': 'জাপি',
                'difficulty_level': ContentItem.Difficulty.MEDIUM,
            },
            {
                'name': 'Bihu Dhol',
                'category': ContentItem.Category.FESTIVAL,
                'english_translation': 'Two-faced Folk Drum',
                'assamese_translation': 'ঢোল (Dhol)',
                'hindi_translation': 'ढोल (बिहू)',
                'manipuri_translation': 'পুং (Pung)',
                'bengali_translation': 'ঢোল',
                'difficulty_level': ContentItem.Difficulty.MEDIUM,
            },
            {
                'name': 'Til Pitha',
                'category': ContentItem.Category.FOOD,
                'english_translation': 'Sesame & Jaggery Rice Roll',
                'assamese_translation': 'তিল পিঠা (Til Pitha)',
                'hindi_translation': 'तिल पीठा',
                'manipuri_translation': 'পিঠা (Pitha)',
                'bengali_translation': 'তিল পিঠে',
                'difficulty_level': ContentItem.Difficulty.MEDIUM,
            },
            {
                'name': 'Pepa',
                'category': ContentItem.Category.TRADITIONAL_OBJECT,
                'english_translation': 'Buffalo Horn Flute',
                'assamese_translation': 'পেঁপা (Pepa)',
                'hindi_translation': 'पेपा (सींग वाद्य)',
                'manipuri_translation': 'পেপা',
                'bengali_translation': 'পেঁপা',
                'difficulty_level': ContentItem.Difficulty.MEDIUM,
            },

            # HARD: Detailed Heritage
            {
                'name': 'Xorai',
                'category': ContentItem.Category.TRADITIONAL_OBJECT,
                'english_translation': 'Bell-metal Offering Tray with Stand',
                'assamese_translation': 'শৰাই (Xorai)',
                'hindi_translation': 'सराई (पारंपरिक कांसा थाल)',
                'manipuri_translation': 'খোংচৈ',
                'bengali_translation': 'শরাই',
                'difficulty_level': ContentItem.Difficulty.HARD,
            },
            {
                'name': 'Kaziranga Rhino',
                'category': ContentItem.Category.NATURE_ANIMAL,
                'english_translation': 'Great Indian Rhinoceros',
                'assamese_translation': 'এশিঙীয়া গঁড়',
                'hindi_translation': 'एक सींग वाला गैंडा',
                'manipuri_translation': 'সমু মচীন',
                'bengali_translation': 'একশৃঙ্গ গণ্ডার',
                'difficulty_level': ContentItem.Difficulty.HARD,
            },
            {
                'name': 'Great Hornbill',
                'category': ContentItem.Category.NATURE_ANIMAL,
                'english_translation': 'Great Hornbill Bird',
                'assamese_translation': 'ধনেশ পক্ষী (হৰ্ণবিল)',
                'hindi_translation': 'हॉर्नबिल पक्षी',
                'manipuri_translation': 'উচেক (Uchek)',
                'bengali_translation': 'ধনেশ পাখি',
                'difficulty_level': ContentItem.Difficulty.HARD,
            },
        ]

        created_items = 0
        for item in items_data:
            _, created = ContentItem.objects.get_or_create(
                name=item['name'],
                defaults=item
            )
            if created:
                created_items += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Successfully seeded {created_games} cognitive games and {created_items} cultural items!"
            )
        )
