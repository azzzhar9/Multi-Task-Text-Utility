"""
================================================================================
METRICS TRACKER - KEEPS RECORDS OF USAGE AND COSTS
================================================================================

WHAT THIS FILE DOES:
This file keeps track of all the statistics about how the application is being used.
Think of it as a "bookkeeper" that records:
1. How many questions were asked
2. How many "tokens" (words/pieces of text) were used
3. How long each request took
4. How much each request cost
5. Saves all this information to a file for later analysis

IN SIMPLE TERMS:
Every time someone asks a question, this file writes down:
- What the question was
- When it was asked
- How long it took to answer
- How many tokens it used
- How much it cost

WHY THIS MATTERS:
- Helps track costs (AI services charge per token used)
- Shows performance (which requests are slow?)
- Provides usage statistics (how many questions per day?)
- Helps with budgeting and planning

================================================================================
"""

# These are tools we need
import json              # For reading/writing JSON files
import time             # For timing (not used here, but useful reference)
from datetime import datetime  # For creating timestamps (when things happened)
from pathlib import Path       # For working with file paths
from typing import Dict, Any, Optional  # For type hints


class MetricsLogger:
    """
    WHAT THIS CLASS DOES:
    This class is like a "record keeper" that saves information about every AI request.
    Every time someone asks the AI a question, this class records:
    - What was asked
    - How long it took
    - How many tokens (words) were used
    - How much it cost
    
    THINK OF IT LIKE:
    A cash register that prints a receipt - but instead of just the price,
    it records everything about the transaction for your records.
    """
    
    # These are the pricing rates for GPT-3.5-turbo
    # OpenRouter charges based on how many "tokens" (words/pieces of text) you use
    # We store these rates here so we can calculate costs
    COST_PER_1K_INPUT = 0.0015  # $0.0015 per 1,000 words in your question
    COST_PER_1K_OUTPUT = 0.002   # $0.002 per 1,000 words in the AI's answer
    
    def __init__(self, metrics_file: str = "metrics/metrics.json"):
        """
        WHAT THIS FUNCTION DOES:
        Sets up where to save the metrics (statistics) file.
        Creates the folder if it doesn't exist yet.
        
        PARAMETERS:
        - metrics_file: The path to the file where we'll save all the statistics
                       Default is "metrics/metrics.json"
        
        THINK OF IT LIKE:
        Setting up a filing cabinet - we create the folder and know where
        to put all our records.
        """
        # Store the file path
        self.metrics_file = Path(metrics_file)
        
        # Create the folder if it doesn't exist yet
        # This is like creating a new folder before putting files in it
        self.metrics_file.parent.mkdir(parents=True, exist_ok=True)
    
    def calculate_cost(
        self,
        prompt_tokens: int,
        completion_tokens: int
    ) -> float:
        """
        WHAT THIS FUNCTION DOES:
        Calculates how much money a request cost based on how many tokens were used.
        
        HOW IT WORKS:
        Tokens are like "words" or "pieces of text". The AI service charges based on:
        - Input tokens: Words in your question (cheaper)
        - Output tokens: Words in the AI's answer (more expensive)
        
        THE CALCULATION:
        1. Count input tokens (your question) → multiply by input rate
        2. Count output tokens (AI's answer) → multiply by output rate
        3. Add them together → that's the total cost
        
        EXAMPLE:
        If you used 1,000 input tokens and 500 output tokens:
        - Input cost: (1000 / 1000) * $0.0015 = $0.0015
        - Output cost: (500 / 1000) * $0.002 = $0.001
        - Total: $0.0025
        
        RETURNS:
        The estimated cost in US dollars (rounded to 6 decimal places for precision)
        """
        # Calculate cost for input tokens (the question you asked)
        # Divide by 1000 to convert to "per 1K tokens" then multiply by the rate
        input_cost = (prompt_tokens / 1000) * self.COST_PER_1K_INPUT
        
        # Calculate cost for output tokens (the AI's answer)
        output_cost = (completion_tokens / 1000) * self.COST_PER_1K_OUTPUT
        
        # Add them together and round to 6 decimal places
        return round(input_cost + output_cost, 6)
    
    def log_metrics(
        self,
        query: str,
        prompt_tokens: int,
        completion_tokens: int,
        total_tokens: int,
        latency_ms: float,
        moderation_applied: bool = False
    ) -> Dict[str, Any]:
        """
        WHAT THIS FUNCTION DOES:
        Saves all the statistics about a single request to a file.
        This is like writing an entry in a logbook or journal.
        
        PARAMETERS EXPLAINED:
        - query: The actual question that was asked (truncated to 200 characters if too long)
        - prompt_tokens: How many tokens (words) were in the question
        - completion_tokens: How many tokens (words) were in the AI's answer
        - total_tokens: Total tokens used (prompt + completion)
        - latency_ms: How long it took (in milliseconds, like milliseconds on a stopwatch)
        - moderation_applied: Was the safety filter used? (True/False)
        
        HOW IT WORKS:
        1. Calculate the cost for this request
        2. Create a record with all the information
        3. Read the existing log file (if it exists)
        4. Add this new record to the list
        5. Save everything back to the file
        
        THINK OF IT LIKE:
        Writing a diary entry - you record what happened, when it happened,
        and important details, then save it to your diary.
        
        RETURNS:
        The record that was saved (so you can see what was logged)
        """
        # First, calculate how much this request cost
        estimated_cost = self.calculate_cost(prompt_tokens, completion_tokens)
        
        # Create a record (like a diary entry) with all the information
        metrics_entry = {
            "timestamp": datetime.utcnow().isoformat() + "Z",  # When it happened (UTC time)
            "query": query[:200],                              # The question (max 200 chars)
            "tokens_prompt": prompt_tokens,                     # Tokens in question
            "tokens_completion": completion_tokens,              # Tokens in answer
            "total_tokens": total_tokens,                       # Total tokens
            "latency_ms": round(latency_ms, 2),                 # Time taken (rounded)
            "estimated_cost_usd": estimated_cost,                # Cost in dollars
            "moderation_applied": moderation_applied             # Was safety check used?
        }
        
        # Load the existing log file (if it exists)
        # This is like reading your diary to see previous entries
        metrics_list = []
        if self.metrics_file.exists():
            try:
                with open(self.metrics_file, 'r', encoding='utf-8') as f:
                    metrics_list = json.load(f)
            except (json.JSONDecodeError, FileNotFoundError):
                # If the file is corrupted or doesn't exist, start fresh
                metrics_list = []
        
        # Add this new entry to the list
        # Like adding a new page to your diary
        metrics_list.append(metrics_entry)
        
        # Save everything back to the file
        # This writes all entries (old + new) back to the file
        with open(self.metrics_file, 'w', encoding='utf-8') as f:
            json.dump(metrics_list, f, indent=2, ensure_ascii=False)
        
        # Return the entry we just saved (in case the caller wants to see it)
        return metrics_entry
    
    def get_all_metrics(self) -> list[Dict[str, Any]]:
        """
        Load all metrics from the log file.
        
        Returns:
            List of all metric entries
        """
        if not self.metrics_file.exists():
            return []
        
        try:
            with open(self.metrics_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (json.JSONDecodeError, FileNotFoundError):
            return []
    
    def get_summary_stats(self) -> Dict[str, Any]:
        """
        Calculate summary statistics from all metrics.
        
        Returns:
            Dictionary with aggregated statistics
        """
        metrics = self.get_all_metrics()
        
        if not metrics:
            return {
                "total_queries": 0,
                "total_tokens": 0,
                "total_cost_usd": 0.0,
                "avg_latency_ms": 0.0
            }
        
        total_queries = len(metrics)
        total_tokens = sum(m.get("total_tokens", 0) for m in metrics)
        total_cost = sum(m.get("estimated_cost_usd", 0.0) for m in metrics)
        avg_latency = sum(m.get("latency_ms", 0.0) for m in metrics) / total_queries
        
        return {
            "total_queries": total_queries,
            "total_tokens": total_tokens,
            "total_cost_usd": round(total_cost, 4),
            "avg_latency_ms": round(avg_latency, 2)
        }

