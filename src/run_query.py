"""
================================================================================
MAIN SCRIPT - CUSTOMER SUPPORT HELPER APPLICATION
================================================================================

WHAT THIS FILE DOES:
This is the main script that runs when you execute the application.
Think of it as the "conductor" that orchestrates everything:
1. Takes your question from the command line
2. Checks if the question is safe (optional safety check)
3. Sends your question to the AI service (OpenRouter)
4. Gets back a structured answer
5. Records metrics (how long it took, how much it cost, etc.)
6. Shows you the answer in a nice JSON format

IN SIMPLE TERMS:
You ask a question → We check if it's safe → We ask the AI → We format the answer → You get a response

================================================================================
"""

# These are tools/libraries we need to make the script work
import argparse      # Reads what you type in the command line
import json          # Formats data as JSON (like a structured format)
import sys           # Handles system-level stuff (like printing errors)
import time          # Measures how long things take
from pathlib import Path  # Works with file paths
from typing import Dict    # Helps with data type hints

# This line helps Python find our other code files (client.py, metrics.py, etc.)
sys.path.insert(0, str(Path(__file__).parent.parent))

# Import our custom modules - these are like "workers" that do specific jobs
from src.client import OpenRouterClient      # Handles talking to the AI service
from src.metrics import MetricsLogger        # Keeps track of usage statistics
from src.safety import SafetyModerator       # Checks if questions are appropriate


def load_prompt_template() -> str:
    """
    WHAT THIS FUNCTION DOES:
    Reads the prompt template file that tells the AI how to format its response.
    
    THINK OF IT LIKE:
    This is like reading a recipe card that tells the AI chef exactly what format
    to use when preparing the answer.
    
    THE TEMPLATE CONTAINS:
    - Instructions on how to be a customer support helper
    - The exact format the answer should be in (JSON with specific fields)
    - Examples of what a good response looks like
    
    RETURNS:
    The entire text of the prompt template as a string
    """
    # Look for the prompt template file in the prompts folder
    prompt_path = Path("prompts/main_prompt.txt")
    
    # Make sure the file actually exists - if not, stop and show an error
    if not prompt_path.exists():
        raise FileNotFoundError(f"Prompt template not found: {prompt_path}")
    
    # Read the entire file and return its contents
    with open(prompt_path, 'r', encoding='utf-8') as f:
        return f.read()


def validate_json_response(response_dict: Dict) -> bool:
    """
    WHAT THIS FUNCTION DOES:
    Checks if the AI's response has all the required pieces and they're in the right format.
    This is like quality control - making sure the answer is complete before we show it to you.
    
    THINK OF IT LIKE:
    A checklist inspector making sure a package has:
    - The main item (answer)
    - A confidence rating (how sure we are)
    - Action items (what the customer can do)
    - Metadata (category and source)
    
    STEPS:
    1. Check if all required fields are present (answer, confidence, actions, metadata)
    2. Make sure confidence is a number between 0.0 and 1.0 (0% to 100% confidence)
    3. Make sure "actions" is a list (array) of items
    4. Make sure "metadata" has both "source" and "category" fields
    
    RETURNS:
    True if everything is valid, False if something is missing or wrong
    """
    # First, check if all required fields are present in the response
    # Think of this as checking if all required boxes are filled in a form
    required_fields = ["answer", "confidence", "actions", "metadata"]
    if not all(field in response_dict for field in required_fields):
        return False
    
    # Check that confidence is a number between 0.0 and 1.0
    # Confidence of 0.0 means "not sure at all", 1.0 means "very sure"
    confidence = response_dict.get("confidence", 0)
    if not isinstance(confidence, (int, float)) or not 0.0 <= confidence <= 1.0:
        return False
    
    # Make sure "actions" is a list (array), not a string or something else
    # Actions should be an array like: [action1, action2, action3]
    if not isinstance(response_dict.get("actions"), list):
        return False
    
    # Make sure "metadata" is an object/dictionary with required fields
    # Metadata should have "source" (where the answer came from) and "category" (type of question)
    metadata = response_dict.get("metadata", {})
    if not isinstance(metadata, dict):
        return False
    if "source" not in metadata or "category" not in metadata:
        return False
    
    # If we get here, everything is valid!
    return True


def main():
    """
    ================================================================================
    MAIN FUNCTION - THIS IS WHERE EVERYTHING HAPPENS
    ================================================================================
    
    WHAT THIS FUNCTION DOES:
    This is the "main" function - it's the starting point when you run the script.
    It handles the entire flow from receiving your question to giving you an answer.
    
    STEP-BY-STEP PROCESS:
    1. Read what you typed in the command line
    2. Set up all the tools we need (AI client, metrics tracker, safety checker)
    3. Check if your question is safe (optional)
    4. Load the instructions for the AI
    5. Send your question to the AI service
    6. Wait for the response
    7. Check if the response is valid
    8. Save statistics about this request
    9. Show you the answer
    
    THINK OF IT LIKE:
    A restaurant waiter who:
    - Takes your order (your question)
    - Checks if it's appropriate (safety check)
    - Sends it to the kitchen (AI service)
    - Waits for the food (AI response)
    - Checks quality (validation)
    - Records the order (metrics)
    - Brings you your food (shows answer)
    """
    
    # STEP 1: Set up to read command line arguments
    # This reads what you type when you run: python src/run_query.py "your question"
    parser = argparse.ArgumentParser(
        description="Multi-Task Text Utility - Customer Support Helper"
    )
    
    # The main thing we need: your question
    parser.add_argument(
        "question",
        type=str,
        help="User question to process"
    )
    
    # Optional: skip the safety check (not recommended - defaults to checking)
    parser.add_argument(
        "--skip-moderation",
        action="store_true",
        help="Skip safety moderation check (not recommended)"
    )
    
    # Optional: don't save metrics (defaults to saving)
    parser.add_argument(
        "--no-metrics",
        action="store_true",
        help="Skip metrics logging"
    )
    
    # Parse everything you typed in the command line
    args = parser.parse_args()
    
    # Get your question from the arguments
    query = args.question
    
    try:
        # STEP 2: Initialize all the tools we need
        # Think of these as getting our workers ready:
        
        # Worker 1: The AI service communicator - handles talking to OpenRouter
        client = OpenRouterClient()
        
        # Worker 2: The statistics keeper - tracks usage, costs, and timing
        metrics_logger = MetricsLogger()
        
        # Worker 3: The safety checker - makes sure questions are appropriate
        # Only create this if user didn't ask to skip it
        safety_moderator = SafetyModerator() if not args.skip_moderation else None
        
        # STEP 3: Safety check - Check if the question is appropriate
        # This is like a content filter that makes sure questions are suitable
        moderation_applied = False
        
        if safety_moderator:
            # Ask the safety checker: "Is this question appropriate?"
            moderation_result = safety_moderator.check_moderation(query)
            
            # If the question was flagged as inappropriate
            if moderation_result.get("flagged", False):
                # Show a warning message
                print(
                    "Warning: Query flagged by moderation system. "
                    "Providing fallback response.",
                    file=sys.stderr
                )
                
                # Get a safe, generic response instead of processing the question
                # This prevents the AI from answering inappropriate questions
                fallback_response = safety_moderator.get_fallback_response(query)
                response_json = json.dumps(fallback_response, indent=2, ensure_ascii=False)
                print(response_json)
                
                # Still log that this happened (for tracking purposes)
                if not args.no_metrics:
                    metrics_logger.log_metrics(
                        query=query,
                        prompt_tokens=0,           # No tokens used (we didn't call AI)
                        completion_tokens=0,       # No tokens used
                        total_tokens=0,            # No tokens used
                        latency_ms=0.0,            # Instant response
                        moderation_applied=True    # Mark that moderation was used
                    )
                
                # Exit successfully (we handled it, just with a fallback response)
                sys.exit(0)
        
        # STEP 4: Load the instructions for the AI
        # The prompt template is like a recipe card that tells the AI:
        # - How to act (as a customer support helper)
        # - What format to use (JSON with specific fields)
        # - How to score confidence levels
        prompt_template = load_prompt_template()
        
        # Insert the user's actual question into the template
        # Think of this like filling in a form: "User Question: [YOUR QUESTION HERE]"
        formatted_prompt = prompt_template.format(user_question=query)
        
        # STEP 5: Prepare the messages to send to the AI
        # The AI expects a conversation format with two messages:
        messages = [
            {"role": "system", "content": formatted_prompt},  # The instructions/context
            {"role": "user", "content": query}                 # Your actual question
        ]
        
        # STEP 6: Call the AI service and measure how long it takes
        # Start the timer - we want to know how long the AI takes to respond
        start_time = time.time()
        
        # Send the question to the AI and get a response
        # This is like sending a letter and waiting for a reply
        response = client.chat_completion(
            messages=messages,                      # The question and instructions
            temperature=0.7,                        # How creative/responsive (0.0-1.0, 0.7 is balanced)
            max_tokens=500,                         # Maximum length of response
            response_format={"type": "json_object"} # Request JSON format (structured data)
        )
        
        # Stop the timer and calculate how long it took (in milliseconds)
        # This helps us track performance
        latency_ms = (time.time() - start_time) * 1000  # Convert seconds to milliseconds
        
        # STEP 7: Parse the JSON response from the AI
        # The AI returns text that should be JSON (structured data format)
        # We need to extract and clean it up before we can use it
        content = response["content"]
        
        try:
            # Remove markdown code blocks if present
            if "```json" in content:
                start_idx = content.find("```json") + 7
                end_idx = content.rfind("```")
                if end_idx > start_idx:
                    content = content[start_idx:end_idx]
            elif content.strip().startswith("```"):
                # Remove opening code fence
                lines = content.split('\n')
                if lines[0].strip().startswith("```"):
                    content = '\n'.join(lines[1:])
            
            # Remove trailing code fence
            if content.rstrip().endswith("```"):
                lines = content.rstrip().split('\n')
                if lines[-1].strip() == "```":
                    content = '\n'.join(lines[:-1])
            
            # Clean up whitespace - find first { and last }
            start_brace = content.find('{')
            end_brace = content.rfind('}')
            if start_brace != -1 and end_brace != -1 and end_brace > start_brace:
                content = content[start_brace:end_brace+1]
            else:
                # Fallback: just strip
                content = content.strip()
            
            response_dict = json.loads(content)
        except json.JSONDecodeError as e:
            print(
                f"Error: Failed to parse JSON response: {str(e)}",
                file=sys.stderr
            )
            print(f"Cleaned content (first 500 chars): {repr(content[:500])}", file=sys.stderr)
            print(f"Raw response (first 500 chars): {repr(response['content'][:500])}", file=sys.stderr)
            # Try to find where the JSON actually starts
            brace_pos = content.find('{')
            if brace_pos != -1:
                print(f"Found opening brace at position {brace_pos}", file=sys.stderr)
                print(f"Content from brace: {repr(content[brace_pos:brace_pos+200])}", file=sys.stderr)
            sys.exit(1)
        
        # STEP 8: Validate that the response has everything we need
        # Check if the AI's response has all required fields and they're correct
        # This is like checking a package to make sure it has all the items
        if not validate_json_response(response_dict):
            # If something is missing or wrong, show an error
            print(
                "Error: Response does not match required schema.",
                file=sys.stderr
            )
            # Show what we got (for debugging)
            print(f"Response: {json.dumps(response_dict, indent=2)}", file=sys.stderr)
            sys.exit(1)
        
        # STEP 9: Save statistics about this request
        # Track how many tokens were used, how long it took, and estimated cost
        # This helps us monitor usage and costs
        if not args.no_metrics:
            # Get the usage information from the AI's response
            # The AI tells us how many "tokens" (pieces of text) it used
            usage = response["usage"]
            
            # Save all the metrics to a file
            metrics_logger.log_metrics(
                query=query,                    # What the user asked
                prompt_tokens=usage["prompt_tokens"],        # Tokens in the question
                completion_tokens=usage["completion_tokens"], # Tokens in the answer
                total_tokens=usage["total_tokens"],          # Total tokens used
                latency_ms=latency_ms,                       # How long it took (milliseconds)
                moderation_applied=moderation_applied        # Was safety check used?
            )
        
        # STEP 10: Show the final answer to the user
        # Format the response as pretty JSON (with nice indentation) and print it
        # This is what the user sees as the output
        output_json = json.dumps(response_dict, indent=2, ensure_ascii=False)
        print(output_json)
        
    # ERROR HANDLING: What to do if something goes wrong
    
    except KeyboardInterrupt:
        # If the user presses Ctrl+C to stop the program, exit gracefully
        print("\nInterrupted by user.", file=sys.stderr)
        sys.exit(130)
        
    except Exception as e:
        # If any other error happens, show detailed information
        # This helps with debugging if something breaks
        import traceback
        print(f"Error: {type(e).__name__}: {str(e)}", file=sys.stderr)
        print("Full traceback:", file=sys.stderr)
        traceback.print_exc(file=sys.stderr)
        sys.exit(1)


# This line runs the main function when you execute this script directly
# If you run: python src/run_query.py "your question"
# Python will call the main() function above
if __name__ == "__main__":
    main()

