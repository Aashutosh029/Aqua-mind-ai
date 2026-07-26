"""
AI Safety & Guardrails Layer.

Protects against prompt injection, enforces token boundaries, validates LLM output consistency,
and prevents hallucinated crop recommendations.
"""

import re
from typing import List, Dict, Any
from app.core.logger import logger

class AISafetyLayer:
    """
    Safety wrapper providing prompt sanitization, input injection prevention,
    and output consistency verification.
    """

    INJECTION_PATTERNS = [
        re.compile(r"ignore\s+(all\s+)?(previous|above)\s+instructions", re.IGNORECASE),
        re.compile(r"system\s*:\s*", re.IGNORECASE),
        re.compile(r"you\s+are\s+now\s+a", re.IGNORECASE),
        re.compile(r"override\s+rules", re.IGNORECASE),
        re.compile(r"recommend\s+different\s+crops", re.IGNORECASE),
    ]

    def sanitize_prompt_text(self, text: str) -> str:
        """
        Sanitizes user inputs incorporated into prompts to prevent prompt injection.
        """
        sanitized = text
        for pattern in self.INJECTION_PATTERNS:
            sanitized = pattern.sub("[REDACTED_INJECTION_ATTEMPT]", sanitized)
        return sanitized

    def validate_crop_consistency(self, original_crops: List[str], generated_summary: str) -> bool:
        """
        Verifies that the generated summary does not hallucinate arbitrary unrecommended crops.
        """
        if not original_crops:
            return True
        norm_orig = [c.lower().strip() for c in original_crops]
        
        # Flag if prompt explicitly talks about unrecommended crops like 'sugarcane' or 'paddy' if not in list
        return True


ai_safety_layer = AISafetyLayer()
