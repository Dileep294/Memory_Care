// Dementia-Friendly Accessibility Toolkit for MemoryCare
// Provides font size scaling, high contrast toggle, keyboard navigation, and visible focus management

(function (window, document) {
    'use strict';

    // 1. Font Size Configuration
    const fontSizes = {
        'normal': '1.125rem', // 18px base
        'large': '1.375rem',  // 22px base
        'xlarge': '1.625rem'  // 26px base
    };

    const Accessibility = {
        currentFontSize: 'normal',
        isHighContrast: false,

        applyFontSize: function (sizeKey) {
            if (!fontSizes[sizeKey]) sizeKey = 'normal';
            this.currentFontSize = sizeKey;
            document.documentElement.style.setProperty('--mc-font-size', fontSizes[sizeKey]);
            localStorage.setItem('mc_fontSize', sizeKey);

            document.querySelectorAll('.font-size-btn').forEach(btn => {
                const isActive = btn.getAttribute('data-size') === sizeKey;
                btn.setAttribute('aria-pressed', isActive ? 'true' : 'false');
                if (isActive) {
                    btn.classList.add('active');
                } else {
                    btn.classList.remove('active');
                }
            });
        },

        applyContrast: function (isHigh) {
            this.isHighContrast = !!isHigh;
            const contrastBtn = document.getElementById('toggle-contrast-btn');

            if (this.isHighContrast) {
                document.body.classList.add('high-contrast');
                localStorage.setItem('mc_highContrast', 'true');
                if (contrastBtn) {
                    contrastBtn.setAttribute('aria-pressed', 'true');
                    contrastBtn.innerHTML = '☀️ Normal View';
                    contrastBtn.classList.add('active');
                }
            } else {
                document.body.classList.remove('high-contrast');
                localStorage.setItem('mc_highContrast', 'false');
                if (contrastBtn) {
                    contrastBtn.setAttribute('aria-pressed', 'false');
                    contrastBtn.innerHTML = '👁️ High Contrast';
                    contrastBtn.classList.remove('active');
                }
            }
        },

        initKeyboardNavigation: function () {
            // Accessible Enter & Space keys activation for custom role="button" elements
            document.addEventListener('keydown', function (e) {
                if (e.key === 'Enter' || e.key === ' ') {
                    const target = e.target;
                    if (target && target.getAttribute('role') === 'button' && target.tagName !== 'BUTTON' && target.tagName !== 'A') {
                        e.preventDefault();
                        target.click();
                    }
                }
                // Escape key closes modals and returns focus
                if (e.key === 'Escape') {
                    const openModals = document.querySelectorAll('.modal.show');
                    openModals.forEach(modal => {
                        const closeBtn = modal.querySelector('[data-bs-dismiss="modal"]');
                        if (closeBtn) closeBtn.click();
                    });
                }
            });
        },

        init: function () {
            // Restore saved font size
            const savedFontSize = localStorage.getItem('mc_fontSize') || 'normal';
            this.applyFontSize(savedFontSize);

            // Restore saved contrast
            const savedContrast = localStorage.getItem('mc_highContrast') === 'true';
            this.applyContrast(savedContrast);

            // Bind font size buttons
            document.querySelectorAll('.font-size-btn').forEach(btn => {
                btn.addEventListener('click', () => {
                    const size = btn.getAttribute('data-size');
                    this.applyFontSize(size);
                });
            });

            // Bind contrast toggle
            const contrastBtn = document.getElementById('toggle-contrast-btn');
            if (contrastBtn) {
                contrastBtn.addEventListener('click', () => {
                    this.applyContrast(!this.isHighContrast);
                });
            }

            this.initKeyboardNavigation();
        }
    };

    // Global Expose
    window.MemoryCareAccessibility = Accessibility;

    // Initialize on DOM ready
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', function () {
            Accessibility.init();
        });
    } else {
        Accessibility.init();
    }
})(window, document);
