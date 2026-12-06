"""
Daily Orientation Activity Service.
Generates calming, reality-grounding questions for dementia patients:
1. Current Day of Week
2. Current Day of Month (Date)
3. Current Month of Year
4. Current Year
5. Current Caregiver-Configured Location / Residence

Design Notes:
- Never claims that a patient's physical location is automatically known or tracked.
- Explicitly clarifies that location questions reference caregiver-configured profile records.
- Timezone-safe using django.utils.timezone.localtime.
- Gentle, positive validation feedback.
"""

import calendar
import random
from django.utils import timezone


# Prompts and vocabulary across supported North Eastern languages
ORIENTATION_LANG_DATA = {
    'English': {
        'days': ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'],
        'months': [
            'January', 'February', 'March', 'April', 'May', 'June',
            'July', 'August', 'September', 'October', 'November', 'December'
        ],
        'prompts': {
            'day': "Which day of the week is it today?",
            'date': "What is today's date of the month?",
            'month': "Which month of the year are we in right now?",
            'year': "What year is it right now?",
            'location': "According to your family caregiver records, what city or place are you residing in?",
        },
        'clarifications': {
            'day': "Look outside or check your morning tea routine 🌅",
            'date': "Think about your calendar today 📅",
            'month': "Think of the present season of the year 🍁",
            'year': "Think of the present calendar year 🕰️",
            'location': "Caregiver Profile Record: Configured by your loved ones 🏡",
        },
        'feedback': {
            'correct_day': "Wonderful! Today is indeed",
            'correct_date': "Splendid! Today's date is",
            'correct_month': "Very good! We are currently in",
            'correct_year': "Excellent! The current year is",
            'correct_location': "Lovely! As noted by your family, your residence is",
            'try': "Good try! The answer is",
        }
    },
    'Assamese': {
        'days': ['সোমবাৰ (Monday)', 'মঙলবাৰ (Tuesday)', 'বুধবাৰ (Wednesday)', 'বৃহস্পতিবাৰ (Thursday)', 'শুকুৰবাৰ (Friday)', 'শনিবাৰ (Saturday)', 'দেওবাৰ (Sunday)'],
        'months': [
            'জানুৱাৰী', 'ফেব্ৰুৱাৰী', 'মাৰ্চ', 'এপ্ৰিল', 'মে\'', 'জুন',
            'জুলাই', 'আগষ্ট', 'ছেপ্টেম্বৰ', 'অক্টোবৰ', 'নৱেম্বৰ', 'ডিচেম্বৰ'
        ],
        'prompts': {
            'day': "আজি সপ্তাহৰ কি বাৰ হয়?",
            'date': "আজি মাহটোৰ কি তাৰিখ?",
            'month': "আমি বৰ্তমান বছৰটোৰ কোনটো মাহত আছোঁ?",
            'year': "বৰ্তমান কোনটো চন বা বছৰ চলি আছে?",
            'location': "পৰিয়ালৰ যত্নদাতাই দিয়া তথ্য মতে আপুনি কোনখন ঠাইত আছে?",
        },
        'clarifications': {
            'day': "ৰাতিপুৱাৰ চাহ আৰু দিনটোৰ কথা মনত পেলাওক 🌅",
            'date': "কেলেণ্ডাৰৰ কথা চিন্তা কৰক 📅",
            'month': "বৰ্তমানৰ ঋতুৰ কথা ভাবক 🍁",
            'year': "বৰ্তমানৰ কেলেণ্ডাৰ বছৰ 🕰️",
            'location': "যত্নদাতাই পঞ্জীয়ন কৰা তথ্য মতে 🏡",
        },
        'feedback': {
            'correct_day': "বৰ ভাল! আজি সঁচাকৈয়ে",
            'correct_date': "অতি সুন্দৰ! আজিৰ তাৰিখ হৈছে",
            'correct_month': "বৰ ভাল কথা! আমি বৰ্তমান",
            'correct_year': "চমৎকাৰ! বৰ্তমান বছৰটো হৈছে",
            'correct_location': "সুন্দৰ! আপোনাৰ পৰিয়ালে জনোৱা মতে আপোনাৰ স্থান হৈছে",
            'try': "ভাল চেষ্টা! প্ৰকৃত উত্তৰ হৈছে",
        }
    },
    'Hindi': {
        'days': ['सोमवार (Monday)', 'मंगलवार (Tuesday)', 'बुधवार (Wednesday)', 'गुरुवार (Thursday)', 'शुक्रवार (Friday)', 'शनिवार (Saturday)', 'रविवार (Sunday)'],
        'months': [
            'जनवरी', 'फरवरी', 'मार्च', 'अप्रैल', 'मई', 'जून',
            'जुलाई', 'अगस्त', 'सितंबर', 'अक्टूबर', 'नवंबर', 'दिसंबर'
        ],
        'prompts': {
            'day': "आज सप्ताह का कौन सा दिन है?",
            'date': "आज महीने की कौन सी तारीख है?",
            'month': "हम साल के किस महीने में हैं?",
            'year': "वर्तमान में कौन सा वर्ष चल रहा है?",
            'location': "देखभालकर्ता (केयरगिवर) के रिकॉर्ड के अनुसार आप किस शहर या स्थान में हैं?",
        },
        'clarifications': {
            'day': "सुबह की चाय और दिनचर्या याद करें 🌅",
            'date': "कैलेंडर की तारीख याद करें 📅",
            'month': "वर्तमान मौसम के बारे में सोचें 🍁",
            'year': "वर्तमान कैलेंडर वर्ष 🕰️",
            'location': "परिवार द्वारा दर्ज की गई जानकारी के आधार पर 🏡",
        },
        'feedback': {
            'correct_day': "बहुत बढ़िया! आज वास्तव में",
            'correct_date': "शानदार! आज की तारीख है",
            'correct_month': "बहुत अच्छा! अभी चल रहा है",
            'correct_year': "अति उत्तम! वर्तमान वर्ष है",
            'correct_location': "सुंदर! परिवार के रिकॉर्ड के अनुसार आपका निवास है",
            'try': "अच्छा प्रयास! सही उत्तर है",
        }
    }
}

# Prominent North Eastern Indian Locations for distractors and defaults
NE_LOCATIONS = [
    "Guwahati, Assam",
    "Shillong, Meghalaya",
    "Dibrugarh, Assam",
    "Jorhat, Assam",
    "Tezpur, Assam",
    "Silchar, Assam",
    "Imphal, Manipur",
    "Kohima, Nagaland",
    "Aizawl, Mizoram",
    "Agartala, Tripura",
    "Itanagar, Arunachal Pradesh",
    "Gangtok, Sikkim",
]


def get_patient_configured_location(patient):
    """
    Extracts caregiver-configured residence/location without claiming GPS tracking.
    """
    if patient and getattr(patient, 'address', None):
        raw_address = patient.address.strip()
        if raw_address:
            # Pick first line or main city clause
            first_line = raw_address.split('\n')[0].strip()
            return first_line if len(first_line) > 3 else raw_address

    return "Guwahati, Assam"


def get_daily_orientation_questions(patient=None, reference_datetime=None, language='English'):
    """
    Builds the 5 foundational orientation questions using system date & caregiver configuration.
    
    Parameters:
    - patient: Optional PatientProfile instance.
    - reference_datetime: Optional datetime (aware or naive); defaults to current local time.
    - language: 'English', 'Assamese', or 'Hindi'.
    """
    if language not in ORIENTATION_LANG_DATA:
        language = 'English'

    lang_dict = ORIENTATION_LANG_DATA[language]
    days_list = lang_dict['days']
    months_list = lang_dict['months']
    prompts = lang_dict['prompts']
    clarifications = lang_dict['clarifications']
    feedback = lang_dict['feedback']

    # 1. Resolve Timezone-Aware Datetime
    if reference_datetime is None:
        local_now = timezone.localtime(timezone.now())
    else:
        if timezone.is_aware(reference_datetime):
            local_now = timezone.localtime(reference_datetime)
        else:
            local_now = reference_datetime

    # Day of week index: 0 = Monday, 6 = Sunday
    day_idx = local_now.weekday()
    current_day = days_list[day_idx]

    # Current Day of month (1..31)
    current_date_num = local_now.day
    current_date_str = f"{current_date_num}th" if 11 <= current_date_num <= 13 else {
        1: f"{current_date_num}st",
        2: f"{current_date_num}nd",
        3: f"{current_date_num}rd"
    }.get(current_date_num % 10, f"{current_date_num}th")

    # Current Month index: 1..12
    month_idx = local_now.month - 1
    current_month = months_list[month_idx]

    # Current Year
    current_year = str(local_now.year)

    # Configured Location
    configured_location = get_patient_configured_location(patient)

    questions = []

    # -------------------------------------------------------------
    # Question 1: Current Day of the Week
    # -------------------------------------------------------------
    other_days = [d for d in days_list if d != current_day]
    day_distractors = random.sample(other_days, 3)
    day_options = [current_day] + day_distractors
    random.shuffle(day_options)

    questions.append({
        'id': 'orientation-day',
        'type': 'day',
        'icon': '🌅',
        'title': 'Day of the Week',
        'prompt': prompts['day'],
        'clarification': clarifications['day'],
        'correct_answer': current_day,
        'options': day_options,
        'positive_msg': f"{feedback['correct_day']} {current_day}!",
        'corrective_msg': f"{feedback['try']} {current_day}.",
    })

    # -------------------------------------------------------------
    # Question 2: Current Date (Day of the Month)
    # -------------------------------------------------------------
    _, num_days_in_month = calendar.monthrange(local_now.year, local_now.month)
    candidate_offsets = [-7, -4, -2, -1, 1, 2, 4, 7, 10]
    date_distractors = []
    for offset in candidate_offsets:
        cand = current_date_num + offset
        if 1 <= cand <= num_days_in_month and cand != current_date_num:
            cand_str = f"{cand}th" if 11 <= cand <= 13 else {
                1: f"{cand}st", 2: f"{cand}nd", 3: f"{cand}rd"
            }.get(cand % 10, f"{cand}th")
            if cand_str not in date_distractors:
                date_distractors.append(cand_str)
        if len(date_distractors) >= 3:
            break

    # Fallback if range was small
    while len(date_distractors) < 3:
        cand = (current_date_num + len(date_distractors) + 3) % num_days_in_month + 1
        cand_str = f"{cand}th"
        if cand_str != current_date_str and cand_str not in date_distractors:
            date_distractors.append(cand_str)

    date_options = [current_date_str] + date_distractors[:3]
    random.shuffle(date_options)

    questions.append({
        'id': 'orientation-date',
        'type': 'date',
        'icon': '📅',
        'title': 'Date of the Month',
        'prompt': prompts['date'],
        'clarification': clarifications['date'],
        'correct_answer': current_date_str,
        'options': date_options,
        'positive_msg': f"{feedback['correct_date']} {current_date_str}!",
        'corrective_msg': f"{feedback['try']} {current_date_str}.",
    })

    # -------------------------------------------------------------
    # Question 3: Current Month
    # -------------------------------------------------------------
    other_months = [m for m in months_list if m != current_month]
    month_distractors = random.sample(other_months, 3)
    month_options = [current_month] + month_distractors
    random.shuffle(month_options)

    questions.append({
        'id': 'orientation-month',
        'type': 'month',
        'icon': '🍁',
        'title': 'Current Month',
        'prompt': prompts['month'],
        'clarification': clarifications['month'],
        'correct_answer': current_month,
        'options': month_options,
        'positive_msg': f"{feedback['correct_month']} {current_month}!",
        'corrective_msg': f"{feedback['try']} {current_month}.",
    })

    # -------------------------------------------------------------
    # Question 4: Current Year
    # -------------------------------------------------------------
    year_int = local_now.year
    year_candidates = [str(year_int - 2), str(year_int - 1), str(year_int + 1), str(year_int + 2)]
    year_distractors = random.sample(year_candidates, 3)
    year_options = [current_year] + year_distractors
    random.shuffle(year_options)

    questions.append({
        'id': 'orientation-year',
        'type': 'year',
        'icon': '🕰️',
        'title': 'Current Year',
        'prompt': prompts['year'],
        'clarification': clarifications['year'],
        'correct_answer': current_year,
        'options': year_options,
        'positive_msg': f"{feedback['correct_year']} {current_year}!",
        'corrective_msg': f"{feedback['try']} {current_year}.",
    })

    # -------------------------------------------------------------
    # Question 5: Configured Caregiver Location
    # -------------------------------------------------------------
    loc_distractors = [loc for loc in NE_LOCATIONS if loc.lower() not in configured_location.lower()]
    picked_loc_distractors = random.sample(loc_distractors, 3)
    location_options = [configured_location] + picked_loc_distractors
    random.shuffle(location_options)

    questions.append({
        'id': 'orientation-location',
        'type': 'location',
        'icon': '🏡',
        'title': 'Residence & Location',
        'prompt': prompts['location'],
        'clarification': clarifications['location'],
        'correct_answer': configured_location,
        'options': location_options,
        'positive_msg': f"{feedback['correct_location']} {configured_location}!",
        'corrective_msg': f"{feedback['try']} {configured_location}.",
    })

    return questions
