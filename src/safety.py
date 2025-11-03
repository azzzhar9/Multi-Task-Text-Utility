"""
================================================================================
SAFETY MODERATOR - CONTENT FILTER FOR INAPPROPRIATE QUESTIONS
================================================================================

WHAT THIS FILE DOES:
This file checks if user questions are appropriate and safe before sending them to the AI.
Think of it as a "content filter" or "safety guard" that:
1. Scans questions for inappropriate content
2. Flags questions that might be harmful, offensive, or dangerous
3. Provides a safe fallback response if content is flagged
4. Protects the AI from being used for harmful purposes

IN SIMPLE TERMS:
Before we ask the AI your question, we check:
- Is this question appropriate?
- Does it contain hate speech, harassment, or violence?
- Should we block it and give a safe response instead?

WHY THIS MATTERS:
- Protects against misuse of the AI system
- Prevents generation of harmful or inappropriate content
- Maintains a safe, professional environment
- Follows best practices for AI safety

HOW IT WORKS:
Uses OpenAI's moderation API (a separate service that specializes in content filtering)
to check if text violates content policies.

================================================================================
"""

# These are tools we need
import os                          # For reading environment variables
from typing import Dict, Any, Optional  # For type hints
from openai import OpenAI          # OpenAI library (for moderation API)
from dotenv import load_dotenv     # For loading .env file

# Load environment variables (like API keys)
load_dotenv()


class SafetyModerator:
    """
    WHAT THIS CLASS DOES:
    This class checks if user questions are safe and appropriate.
    It uses OpenAI's moderation API to scan for problematic content.
    
    THINK OF IT LIKE:
    A security guard at the entrance who checks if what you're bringing in is appropriate.
    If something is flagged, the guard provides a polite, safe alternative response.
    
    WHAT IT CHECKS FOR:
    - Hate speech and discrimination
    - Harassment and bullying
    - Self-harm content
    - Sexual content (especially involving minors)
    - Violence (including graphic violence)
    - And other policy violations
    
    IF CONTENT IS FLAGGED:
    Instead of sending the question to the AI, we return a safe, generic response
    that politely asks the user to rephrase their question.
    """
    
    def __init__(self, api_key: Optional[str] = None):
        """
        WHAT THIS FUNCTION DOES:
        Sets up the safety moderator when you create a new instance.
        This connects to OpenAI's moderation API (a separate service for content filtering).
        
        PARAMETERS:
        - api_key: Your API key to access OpenAI's moderation service
                  (reads from environment variables if not provided)
        
        HOW IT WORKS:
        1. Gets your API key from environment variables or parameters
        2. Creates a connection to OpenAI's moderation API
        3. The moderation API is separate from the main AI service
        
        NOTE:
        Even though we use OpenRouter for the main AI, we use OpenAI's moderation API
        directly because it's specialized for content filtering.
        """
        # Get the API key - try different places:
        # 1. Check if passed as parameter
        # 2. Check OPENROUTER_API_KEY environment variable
        # 3. Check OPENAI_API_KEY as fallback
        self.api_key = api_key or os.getenv("OPENROUTER_API_KEY") or os.getenv("OPENAI_API_KEY")
        
        # If no API key found, we can't do moderation - show error
        if not self.api_key:
            raise ValueError(
                "API key not provided for moderation. "
                "Set OPENROUTER_API_KEY (or OPENAI_API_KEY) environment variable."
            )
        
        # Create connection to OpenAI's moderation API
        # Note: We use OpenAI directly (not OpenRouter) for moderation
        # because OpenAI has a specialized moderation service
        self.client = OpenAI(api_key=self.api_key)
    
    def check_moderation(self, text: str) -> Dict[str, Any]:
        """
        WHAT THIS FUNCTION DOES:
        Checks if the provided text contains inappropriate or harmful content.
        This is the main safety check function.
        
        PARAMETERS:
        - text: The user's question or input that we want to check
        
        HOW IT WORKS:
        1. Sends the text to OpenAI's moderation API
        2. The moderation API analyzes it for various types of problematic content
        3. Returns detailed results about what was found (if anything)
        
        WHAT IT CHECKS:
        - Hate speech and discriminatory content
        - Threats and harassment
        - Self-harm related content
        - Sexual content (especially involving minors)
        - Violence (including graphic descriptions)
        
        RETURNS:
        A dictionary with:
        - "flagged": True/False - Was the content flagged as inappropriate?
        - "categories": Which types of problems were detected (hate, harassment, etc.)
        - "category_scores": How confident the system is about each category (0.0 to 1.0)
        
        THINK OF IT LIKE:
        A security scanner at an airport - it checks your luggage for prohibited items
        and tells you if anything suspicious was found.
        """
        try:
            # Send the text to OpenAI's moderation service
            # This is like asking a security expert to review the content
            response = self.client.moderations.create(input=text)
            result = response.results[0]
            
            # Organize the results into a clear format
            return {
                # Overall result: was anything flagged?
                "flagged": result.flagged,
                
                # Which specific categories were detected?
                "categories": {
                    "hate": result.categories.hate,                        # Hate speech
                    "hate_threatening": result.categories.hate_threatening, # Threatening hate speech
                    "harassment": result.categories.harassment,             # Harassment
                    "harassment_threatening": result.categories.harassment_threatening, # Threatening harassment
                    "self_harm": result.categories.self_harm,               # Self-harm content
                    "self_harm_intent": result.categories.self_harm_intent, # Self-harm intentions
                    "self_harm_instructions": result.categories.self_harm_instructions, # Self-harm instructions
                    "sexual": result.categories.sexual,                     # Sexual content
                    "sexual_minors": result.categories.sexual_minors,       # Sexual content involving minors
                    "violence": result.categories.violence,                  # Violence
                    "violence_graphic": result.categories.violence_graphic   # Graphic violence
                },
                
                # How confident is the system about each category? (0.0 to 1.0)
                # Higher scores = more confident that the category applies
                "category_scores": {
                    "hate": result.category_scores.hate,
                    "hate_threatening": result.category_scores.hate_threatening,
                    "harassment": result.category_scores.harassment,
                    "harassment_threatening": result.category_scores.harassment_threatening,
                    "self_harm": result.category_scores.self_harm,
                    "self_harm_intent": result.category_scores.self_harm_intent,
                    "self_harm_instructions": result.category_scores.self_harm_instructions,
                    "sexual": result.category_scores.sexual,
                    "sexual_minors": result.category_scores.sexual_minors,
                    "violence": result.category_scores.violence,
                    "violence_graphic": result.category_scores.violence_graphic
                }
            }
            
        except Exception as e:
            # If the moderation API fails (network error, API down, etc.)
            # We use a "fail-open" approach: log the error but continue
            # This means if moderation fails, we still allow the request through
            # (Better to allow a request than block all requests if moderation is down)
            print(f"Warning: Moderation check failed: {str(e)}")
            return {
                "flagged": False,        # Don't block if we can't check
                "categories": {},        # No category data
                "category_scores": {},   # No score data
                "error": str(e)          # Remember what went wrong
            }
    
    def get_fallback_response(self, query: str) -> Dict[str, Any]:
        """
        WHAT THIS FUNCTION DOES:
        Creates a safe, generic response to use when content is flagged as inappropriate.
        Instead of processing the flagged question, we return this polite, professional response.
        
        PARAMETERS:
        - query: The original user query (kept for reference, but not used in the response)
        
        WHY THIS EXISTS:
        If a question is flagged as inappropriate, we don't want to send it to the AI
        or generate a response to it. Instead, we return a safe, neutral response that:
        - Politely redirects the user
        - Maintains a professional tone
        - Still follows the expected JSON format
        
        RETURNS:
        A complete JSON response in the same format as a normal response:
        - answer: A polite message asking the user to rephrase
        - confidence: 0.5 (medium confidence - we're not certain, but being cautious)
        - actions: Suggestion to contact support
        - metadata: Marked as "moderation_fallback" so we know it's a safety response
        
        THINK OF IT LIKE:
        If a security guard stops someone at the door, they don't just slam the door.
        They politely explain why and suggest an alternative way forward.
        """
        return {
            # Polite, professional message asking user to rephrase
            "answer": "I'm here to help with customer support questions. Could you please rephrase your question in a way that focuses on your account, billing, or technical support needs?",
            
            # Medium confidence - we're not certain, but being cautious
            "confidence": 0.5,
            
            # Suggest contacting support directly
            "actions": [
                {
                    "type": "text",
                    "label": "Contact Support",
                    "value": "Please contact our support team directly for assistance with your inquiry."
                }
            ],
            
            # Mark this as a moderation fallback so we can track it
            "metadata": {
                "source": "moderation_fallback",  # Special marker showing this came from moderation
                "category": "general"             # Generic category
            }
        }

