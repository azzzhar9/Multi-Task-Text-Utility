"""
================================================================================
API CLIENT - CONNECTOR TO THE AI SERVICE
================================================================================

WHAT THIS FILE DOES:
This file handles all communication with the OpenRouter AI service.
Think of it as a "translator" and "messenger" that:
1. Connects to the OpenRouter API service
2. Sends questions to the AI
3. Receives answers from the AI
4. Formats everything correctly so the AI understands

IN SIMPLE TERMS:
Your question → This file → OpenRouter API → AI processes it → Response comes back → This file formats it

THE OPENROUTER SERVICE:
OpenRouter is like a "middleman" that lets us use various AI models (like GPT-3.5)
through a single interface. Instead of talking directly to OpenAI, we talk to
OpenRouter, which then talks to OpenAI for us.

================================================================================
"""

# These are tools we need
import os                          # For reading environment variables (like API keys)
from typing import Dict, Any, Optional  # For type hints (helps catch errors)
from openai import OpenAI          # The official OpenAI library (also works with OpenRouter)
from dotenv import load_dotenv     # For loading .env file with API keys

# Load environment variables from .env file
# This reads your API key from a secure file instead of hardcoding it
load_dotenv()


class OpenRouterClient:
    """
    WHAT THIS CLASS DOES:
    This is the main class that handles all communication with the OpenRouter AI service.
    Think of it as a "phone operator" that makes calls to the AI service.
    
    HOW IT WORKS:
    1. When you create a client, it sets up the connection with your API key
    2. When you ask it to send a question, it formats the request properly
    3. It sends the question to OpenRouter
    4. It waits for the AI's response
    5. It formats the response in a way that's easy to use
    
    IN SIMPLE TERMS:
    It's like having a dedicated assistant that knows exactly how to talk to the AI service.
    """
    
    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        model: str = "openai/gpt-3.5-turbo"
    ):
        """
        WHAT THIS FUNCTION DOES:
        Sets up the connection to the OpenRouter service when you create a new client.
        This is like "initializing" or "turning on" the client.
        
        HOW IT WORKS:
        1. Gets your API key (the password to use the service)
        2. Sets the website address (URL) where the service is located
        3. Chooses which AI model to use (like choosing which "brain" to talk to)
        4. Creates the connection object
        
        PARAMETERS EXPLAINED:
        - api_key: Your secret password to access OpenRouter (reads from .env file if not provided)
        - base_url: The web address of the service (defaults to OpenRouter's address)
        - model: Which AI to use - "openai/gpt-3.5-turbo" is fast and affordable
        
        THINK OF IT LIKE:
        Setting up a phone to make calls - you need the phone number (base_url),
        your account password (api_key), and to choose which service provider (model).
        """
        
        # STEP 1: Get the API key (your password to use the service)
        # Try different places to find it:
        # 1. First check if you passed it directly as a parameter
        # 2. Then check environment variable OPENROUTER_API_KEY
        # 3. Finally check OPENAI_API_KEY (as a fallback)
        self.api_key = api_key or os.getenv("OPENROUTER_API_KEY") or os.getenv("OPENAI_API_KEY")
        
        # If we still don't have an API key, we can't continue - show an error
        if not self.api_key:
            raise ValueError(
                "OpenRouter API key not provided. "
                "Set OPENROUTER_API_KEY (or OPENAI_API_KEY) environment variable or pass api_key parameter."
            )
        
        # STEP 2: Set the web address (URL) where OpenRouter is located
        # This is like the phone number for the service
        self.base_url = base_url or os.getenv(
            "OPENROUTER_BASE_URL",
            "https://openrouter.ai/api/v1"  # Default OpenRouter address
        )
        
        # STEP 3: Choose which AI model to use
        # "openai/gpt-3.5-turbo" is a good balance of speed, cost, and quality
        self.model = model
        
        # STEP 4: Create the actual connection object
        # This is like dialing the phone - we're setting up to make calls
        self.client = OpenAI(
            api_key=self.api_key,      # Use our API key to authenticate
            base_url=self.base_url     # Connect to OpenRouter's address
        )
    
    def chat_completion(
        self,
        messages: list[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        response_format: Optional[Dict[str, str]] = None
    ) -> Dict[str, Any]:
        """
        WHAT THIS FUNCTION DOES:
        Sends a question to the AI and gets back an answer.
        This is the main function that actually communicates with the AI service.
        
        HOW IT WORKS:
        1. Takes your question and instructions
        2. Formats them into the format the AI expects
        3. Sends them to OpenRouter
        4. Waits for the AI to process and respond
        5. Extracts the answer and statistics from the response
        6. Returns everything in a nice, organized format
        
        PARAMETERS EXPLAINED:
        - messages: Your question and instructions (formatted as a conversation)
        - temperature: How creative the AI should be (0.0 = very focused, 1.0 = more creative)
                      0.7 is a good balance - creative enough but still focused
        - max_tokens: Maximum length of the response (500 tokens ≈ 375 words)
        - response_format: We request JSON format so we get structured data
        
        RETURNS:
        A dictionary with:
        - "content": The AI's actual answer (as text)
        - "usage": Statistics about how many "tokens" (words/pieces) were used
        - "model": Which AI model responded
        - "finish_reason": Why the AI stopped (usually "stop" = finished normally)
        
        THINK OF IT LIKE:
        Sending a letter to someone smart and waiting for a reply.
        You format your question clearly, send it, wait, and get back a well-structured answer.
        """
        try:
            # Actually send the request to the AI service
            # This is like making a phone call - we're contacting the AI
            response = self.client.chat.completions.create(
                model=self.model,                  # Which AI to use
                messages=messages,                 # Your question and instructions
                temperature=temperature,            # How creative to be
                max_tokens=max_tokens,             # Maximum response length
                response_format=response_format    # Request JSON format
            )
            
            # Extract and organize the important parts of the response
            # The AI gives us a lot of information, but we only need certain parts
            return {
                # The actual answer text from the AI
                "content": response.choices[0].message.content,
                
                # Statistics about usage (helps track costs)
                "usage": {
                    "prompt_tokens": response.usage.prompt_tokens,        # Words in your question
                    "completion_tokens": response.usage.completion_tokens, # Words in the answer
                    "total_tokens": response.usage.total_tokens            # Total words used
                },
                
                # Which AI model gave this answer
                "model": response.model,
                
                # Why the AI stopped (usually "stop" = finished normally)
                "finish_reason": response.choices[0].finish_reason
            }
            
        except Exception as e:
            # If something goes wrong (network error, API error, etc.), show a helpful message
            raise RuntimeError(f"API request failed: {str(e)}") from e

