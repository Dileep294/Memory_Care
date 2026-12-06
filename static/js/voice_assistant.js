/**
 * MemoryCare - Dementia-Friendly Voice Assistance Engine
 * 
 * Provides accessible text-to-speech for elderly patients:
 * - Game instructions spoken aloud
 * - Medication reminder announcements
 * - Encouraging game completion summaries
 * - Daily greeting and orientation
 * - Multilingual support (English, Assamese fallback, Hindi)
 * - Calming speech rate (0.8 - 1.0)
 * - Strict client-side speech synthesis (zero audio recordings, zero microphone usage)
 * - Fully optional with immediate toggle OFF
 */

(function (window, document) {
    'use strict';

    const VoiceAssistant = {
        // State
        enabled: true,
        speed: 0.9,
        language: 'en', // 'en', 'as', 'hi'
        isPlaying: false,
        isPaused: false,
        currentUtterance: null,
        lastSpokenText: '',
        apiEndpoint: '/patients/api/voice-settings/',
        csrfToken: '',
        patientId: null,

        // Supported Speech Check
        isSupported: function () {
            return ('speechSynthesis' in window) && ('SpeechSynthesisUtterance' in window);
        },

        // Initialization
        init: function (config) {
            config = config || {};
            
            // Read from server data attributes or config
            const root = document.getElementById('voice-assistant-config');
            if (root) {
                if (root.dataset.voiceEnabled !== undefined) {
                    this.enabled = root.dataset.voiceEnabled === 'true';
                }
                if (root.dataset.voiceSpeed !== undefined) {
                    this.speed = parseFloat(root.dataset.voiceSpeed) || 0.9;
                }
                if (root.dataset.voiceLang !== undefined) {
                    this.language = root.dataset.voiceLang || 'en';
                }
                if (root.dataset.patientId) {
                    this.patientId = root.dataset.patientId;
                }
                if (root.dataset.csrfToken) {
                    this.csrfToken = root.dataset.csrfToken;
                }
            }

            // Fallback to localStorage
            const localEnabled = localStorage.getItem('mc_voice_enabled');
            if (localEnabled !== null && !root) {
                this.enabled = localEnabled === 'true';
            }
            const localSpeed = localStorage.getItem('mc_voice_speed');
            if (localSpeed !== null && !root) {
                this.speed = parseFloat(localSpeed) || 0.9;
            }
            const localLang = localStorage.getItem('mc_voice_lang');
            if (localLang !== null && !root) {
                this.language = localLang;
            }

            // Pre-load voices if supported
            if (this.isSupported()) {
                window.speechSynthesis.onvoiceschanged = () => {
                    // Voices loaded in background
                };
            }

            // Bind UI elements
            this.bindUI();
            this.updateUI();
        },

        // Pick Best Available System Voice with Graceful Fallbacks
        findBestVoice: function (targetLang) {
            if (!this.isSupported()) return null;

            const voices = window.speechSynthesis.getVoices() || [];
            if (voices.length === 0) return null;

            const lang = (targetLang || this.language).toLowerCase();

            // 1. Assamese (as / as-IN)
            if (lang === 'as' || lang.startsWith('as')) {
                // Check direct Assamese voice
                let voice = voices.find(v => v.lang.toLowerCase().startsWith('as') || v.name.toLowerCase().includes('assamese') || v.name.toLowerCase().includes('asamiya'));
                if (voice) return voice;

                // Fallback 1: Hindi voice (Eastern Indo-Aryan phonetic alignment)
                voice = voices.find(v => v.lang.toLowerCase().startsWith('hi') || v.name.toLowerCase().includes('hindi'));
                if (voice) return voice;

                // Fallback 2: Indian English voice
                voice = voices.find(v => v.lang.toLowerCase() === 'en-in');
                if (voice) return voice;

                // Fallback 3: System default voice
                return voices[0];
            }

            // 2. Hindi (hi / hi-IN)
            if (lang === 'hi' || lang.startsWith('hi')) {
                let voice = voices.find(v => v.lang.toLowerCase().startsWith('hi') || v.name.toLowerCase().includes('hindi'));
                if (voice) return voice;

                voice = voices.find(v => v.lang.toLowerCase() === 'en-in');
                if (voice) return voice;

                return voices[0];
            }

            // 3. English (en / en-IN)
            let voice = voices.find(v => v.lang.toLowerCase() === 'en-in');
            if (!voice) {
                voice = voices.find(v => v.lang.toLowerCase().startsWith('en'));
            }
            return voice || voices[0];
        },

        // Speak Text
        speak: function (text, options) {
            options = options || {};

            if (!this.enabled && !options.force) {
                console.log('MemoryCare Voice Assistant: Speech is disabled by user.');
                return;
            }

            if (!this.isSupported()) {
                console.warn('MemoryCare Voice Assistant: Speech synthesis is not supported on this device/browser.');
                this.showNotice('Spoken audio is not supported by your current browser.');
                return;
            }

            if (!text || typeof text !== 'string' || text.trim() === '') {
                return;
            }

            // Cancel any ongoing speech
            window.speechSynthesis.cancel();

            const cleanText = text.trim();
            this.lastSpokenText = cleanText;

            const utterance = new SpeechSynthesisUtterance(cleanText);
            const targetLang = options.lang || this.language;
            const targetVoice = this.findBestVoice(targetLang);

            if (targetVoice) {
                utterance.voice = targetVoice;
            }

            // Match BCP 47 code
            if (targetLang === 'as') {
                utterance.lang = targetVoice && targetVoice.lang ? targetVoice.lang : 'hi-IN';
            } else if (targetLang === 'hi') {
                utterance.lang = 'hi-IN';
            } else {
                utterance.lang = 'en-IN';
            }

            utterance.rate = options.speed || this.speed || 0.9;
            utterance.pitch = options.pitch || 1.0;

            utterance.onstart = () => {
                this.isPlaying = true;
                this.isPaused = false;
                this.currentUtterance = utterance;
                this.updateUI();
                if (typeof options.onStart === 'function') options.onStart();
            };

            utterance.onend = () => {
                this.isPlaying = false;
                this.isPaused = false;
                this.currentUtterance = null;
                this.updateUI();
                if (typeof options.onEnd === 'function') options.onEnd();
            };

            utterance.onerror = (e) => {
                console.warn('MemoryCare Voice Assistant error:', e);
                this.isPlaying = false;
                this.isPaused = false;
                this.currentUtterance = null;
                this.updateUI();
                if (typeof options.onError === 'function') options.onError(e);
            };

            utterance.onpause = () => {
                this.isPaused = true;
                this.updateUI();
            };

            utterance.onresume = () => {
                this.isPaused = false;
                this.updateUI();
            };

            window.speechSynthesis.speak(utterance);
        },

        // Play/Pause/Resume/Stop Controls
        pause: function () {
            if (!this.isSupported()) return;
            if (this.isPlaying && !this.isPaused) {
                window.speechSynthesis.pause();
                this.isPaused = true;
                this.updateUI();
            }
        },

        resume: function () {
            if (!this.isSupported()) return;
            if (this.isPlaying && this.isPaused) {
                window.speechSynthesis.resume();
                this.isPaused = false;
                this.updateUI();
            } else if (!this.isPlaying && this.lastSpokenText) {
                this.speak(this.lastSpokenText);
            }
        },

        togglePlayPause: function () {
            if (!this.isSupported()) return;
            if (this.isPlaying && !this.isPaused) {
                this.pause();
            } else if (this.isPlaying && this.isPaused) {
                this.resume();
            } else if (this.lastSpokenText) {
                this.speak(this.lastSpokenText);
            }
        },

        stop: function () {
            if (!this.isSupported()) return;
            window.speechSynthesis.cancel();
            this.isPlaying = false;
            this.isPaused = false;
            this.currentUtterance = null;
            this.updateUI();
        },

        // Preference Setters
        setEnabled: function (isEnabled) {
            this.enabled = !!isEnabled;
            localStorage.setItem('mc_voice_enabled', this.enabled ? 'true' : 'false');
            if (!this.enabled) {
                this.stop();
            }
            this.updateUI();
            this.syncPreferences();
        },

        setLanguage: function (lang) {
            if (['en', 'as', 'hi'].includes(lang)) {
                this.language = lang;
                localStorage.setItem('mc_voice_lang', lang);
                this.updateUI();
                this.syncPreferences();
            }
        },

        setSpeed: function (speed) {
            const num = parseFloat(speed);
            if (!isNaN(num) && num >= 0.5 && num <= 1.5) {
                this.speed = num;
                localStorage.setItem('mc_voice_speed', num.toString());
                this.updateUI();
                this.syncPreferences();
            }
        },

        // Sync with backend API
        syncPreferences: function () {
            const payload = {
                enabled: this.enabled,
                speed: this.speed,
                language: this.language
            };
            if (this.patientId) {
                payload.patient_id = this.patientId;
            }

            const headers = {
                'Content-Type': 'application/json'
            };
            if (this.csrfToken) {
                headers['X-CSRFToken'] = this.csrfToken;
            }

            fetch(this.apiEndpoint, {
                method: 'POST',
                headers: headers,
                body: JSON.stringify(payload)
            }).catch(err => {
                // Graceful non-blocking network failure
                console.debug('MemoryCare voice settings sync notice:', err);
            });
        },

        // Multilingual Text Helper
        resolveText: function (btn) {
            const lang = this.language;
            if (lang === 'as' && btn.dataset.voiceAs) {
                return btn.dataset.voiceAs;
            }
            if (lang === 'hi' && btn.dataset.voiceHi) {
                return btn.dataset.voiceHi;
            }
            if (btn.dataset.voiceEn) {
                return btn.dataset.voiceEn;
            }
            if (btn.dataset.voiceSpeak) {
                return btn.dataset.voiceSpeak;
            }
            if (btn.dataset.voiceTarget) {
                const target = document.querySelector(btn.dataset.voiceTarget);
                if (target) {
                    return target.innerText || target.textContent;
                }
            }
            return '';
        },

        // Bind DOM Elements
        bindUI: function () {
            // 1. Accessibility Bar Voice Toggle
            const toggleBtn = document.getElementById('voice-toggle-btn');
            if (toggleBtn) {
                toggleBtn.addEventListener('click', () => {
                    this.setEnabled(!this.enabled);
                });
            }

            // 2. Language Dropdown
            const langSelect = document.getElementById('voice-lang-select');
            if (langSelect) {
                langSelect.value = this.language;
                langSelect.addEventListener('change', (e) => {
                    this.setLanguage(e.target.value);
                });
            }

            // 3. Speed Dropdown / Buttons
            const speedSelect = document.getElementById('voice-speed-select');
            if (speedSelect) {
                speedSelect.value = this.speed.toString();
                speedSelect.addEventListener('change', (e) => {
                    this.setSpeed(e.target.value);
                });
            }

            // 4. Play/Pause/Stop Global Controls
            const playPauseBtn = document.getElementById('voice-playpause-btn');
            if (playPauseBtn) {
                playPauseBtn.addEventListener('click', () => {
                    this.togglePlayPause();
                });
            }

            const stopBtn = document.getElementById('voice-stop-btn');
            if (stopBtn) {
                stopBtn.addEventListener('click', () => {
                    this.stop();
                });
            }

            // 5. Contextual Speak Buttons across the page
            document.querySelectorAll('[data-voice-speak], [data-voice-target], [data-voice-en]').forEach(btn => {
                btn.addEventListener('click', (e) => {
                    // If button is a form submit or link, avoid preventing unless it's purely a speech button
                    if (btn.dataset.voiceButtonOnly === 'true' || btn.getAttribute('type') === 'button') {
                        e.preventDefault();
                    }

                    if (this.isPlaying && this.currentUtterance) {
                        // If clicking same button that is currently playing, toggle pause
                        this.togglePlayPause();
                        return;
                    }

                    const text = this.resolveText(btn);
                    if (text) {
                        this.speak(text);
                    }
                });
            });
        },

        // Update UI Visual Indicators
        updateUI: function () {
            // Toggle Button Text and State
            const toggleBtn = document.getElementById('voice-toggle-btn');
            if (toggleBtn) {
                toggleBtn.setAttribute('aria-pressed', this.enabled ? 'true' : 'false');
                toggleBtn.innerHTML = this.enabled ? '🔊 Voice: ON' : '🔇 Voice: OFF';
                if (this.enabled) {
                    toggleBtn.classList.remove('btn-outline-secondary');
                    toggleBtn.classList.add('btn-success', 'text-white');
                } else {
                    toggleBtn.classList.remove('btn-success', 'text-white');
                    toggleBtn.classList.add('btn-outline-secondary');
                }
            }

            // Language Selector
            const langSelect = document.getElementById('voice-lang-select');
            if (langSelect && langSelect.value !== this.language) {
                langSelect.value = this.language;
            }

            // Speed Selector
            const speedSelect = document.getElementById('voice-speed-select');
            if (speedSelect && speedSelect.value !== this.speed.toString()) {
                speedSelect.value = this.speed.toString();
            }

            // Playback Pill / Controls
            const playbackContainer = document.getElementById('voice-playback-pill');
            const playPauseBtn = document.getElementById('voice-playpause-btn');

            if (playbackContainer) {
                if (this.isPlaying) {
                    playbackContainer.classList.remove('d-none');
                } else {
                    playbackContainer.classList.add('d-none');
                }
            }

            if (playPauseBtn) {
                if (this.isPlaying && this.isPaused) {
                    playPauseBtn.innerHTML = '▶️ Resume';
                    playPauseBtn.setAttribute('aria-label', 'Resume voice playback');
                } else if (this.isPlaying) {
                    playPauseBtn.innerHTML = '⏸️ Pause';
                    playPauseBtn.setAttribute('aria-label', 'Pause voice playback');
                } else {
                    playPauseBtn.innerHTML = '🔊 Play';
                    playPauseBtn.setAttribute('aria-label', 'Play voice announcement');
                }
            }

            // Contextual speak buttons visual status
            document.querySelectorAll('[data-voice-speak], [data-voice-target], [data-voice-en]').forEach(btn => {
                if (!this.enabled) {
                    btn.classList.add('opacity-75');
                    btn.title = 'Voice assistance is currently turned OFF in the top bar';
                } else {
                    btn.classList.remove('opacity-75');
                    btn.title = 'Click to listen';
                }
            });
        },

        // Toast / Accessible Notification
        showNotice: function (msg) {
            const noticeArea = document.getElementById('voice-notice-area');
            if (noticeArea) {
                noticeArea.textContent = msg;
                noticeArea.classList.remove('d-none');
                setTimeout(() => {
                    noticeArea.classList.add('d-none');
                }, 4000);
            }
        }
    };

    // Global Expose
    window.MemoryCareVoiceAssistant = VoiceAssistant;
    window.VoiceAssistant = VoiceAssistant;

    // DOM Ready Auto-Init
    document.addEventListener('DOMContentLoaded', function () {
        VoiceAssistant.init();
    });

})(window, document);
