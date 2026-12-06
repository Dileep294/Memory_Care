from django.utils import translation
from django.conf import settings


class PatientLanguagePreferenceMiddleware:
    """
    Ensures language preference synchronizes gracefully:
    - If user is authenticated as a patient and no explicit language cookie exists,
      activates patient profile's preferred language / voice_language.
    - Synchronizes interface language with voice assistance settings.
    - Gracefully falls back to default language for unsupported codes.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if hasattr(request, 'user') and request.user.is_authenticated and hasattr(request.user, 'patient_profile'):
            profile = request.user.patient_profile
            cookie_lang = request.COOKIES.get(settings.LANGUAGE_COOKIE_NAME)

            if not cookie_lang:
                # Map patient profile voice_language or preferred_language
                target_lang = profile.voice_language or 'en'
                if not target_lang and profile.preferred_language:
                    pref_lower = profile.preferred_language.lower()
                    if 'assam' in pref_lower or 'as' in pref_lower:
                        target_lang = 'as'
                    elif 'hindi' in pref_lower or 'hi' in pref_lower:
                        target_lang = 'hi'
                    else:
                        target_lang = 'en'

                supported = dict(settings.LANGUAGES)
                if target_lang in supported:
                    translation.activate(target_lang)
                    request.LANGUAGE_CODE = target_lang

        response = self.get_response(request)
        return response
