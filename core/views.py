from django.shortcuts import render


def home(request):
    """Welcoming landing page optimized for elderly users and caregivers."""
    return render(request, 'core/index.html', {
        'title': 'Welcome to MemoryCare',
    })
