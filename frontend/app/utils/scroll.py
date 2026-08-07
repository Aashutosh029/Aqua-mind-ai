"""
Global Viewport Scroll Reset Manager for AquaMind AI Frontend.
Ensures every page transition resets the viewport scroll position to the top (0, 0)
without altering session state, authentication, or application data.
Eliminates race conditions caused by delayed Streamlit DOM layout mounts.
"""

import streamlit as st
import streamlit.components.v1 as components


def reset_scroll_position() -> None:
    """
    Globally resets the viewport scroll position to top (0, 0) on route change.
    Targeted for both Light and Dark themes, all major browsers, and Streamlit SPA layout containers.
    Preserves 100% of active session state, workflow inputs, and telemetry models.
    """
    js_code = """
    <script>
    (function() {
        function resetViewport() {
            try {
                var doc = window.parent ? window.parent.document : document;
                if (!doc) return;

                var containers = [
                    doc.querySelector('section.main'),
                    doc.querySelector('[data-testid="stAppViewContainer"]'),
                    doc.querySelector('[data-testid="stMain"]'),
                    doc.querySelector('.stApp'),
                    doc.documentElement,
                    doc.body
                ];

                containers.forEach(function(el) {
                    if (el) {
                        el.scrollTop = 0;
                        el.scrollLeft = 0;
                        if (typeof el.scrollTo === 'function') {
                            el.scrollTo({top: 0, left: 0, behavior: 'instant'});
                        }
                    }
                });

                if (window.parent && typeof window.parent.scrollTo === 'function') {
                    window.parent.scrollTo({top: 0, left: 0, behavior: 'instant'});
                }
            } catch (e) {
                // Fail-safe catch for browser security policies
            }
        }

        // Execute immediately
        resetViewport();

        // Multi-stage timers to kill race conditions during async DOM rendering
        [0, 20, 50, 100, 200, 350].forEach(function(delay) {
            setTimeout(resetViewport, delay);
        });

        if (window.requestAnimationFrame) {
            window.requestAnimationFrame(resetViewport);
        }
    })();
    </script>
    """
    components.html(js_code, height=0, width=0)
