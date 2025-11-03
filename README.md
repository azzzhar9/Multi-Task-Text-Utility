# Multi-Task Text Utility

A customer support helper application that uses OpenAI's GPT-3.5-turbo (via OpenRouter) to provide structured JSON responses with confidence scores, recommended actions, and comprehensive metrics tracking.

## Features

- **Structured JSON Output**: Consistent response format with answer, confidence score, actions, and metadata
- **Metrics Tracking**: Per-query logging of tokens, latency, and estimated cost
- **Safety Moderation**: Built-in content moderation using OpenAI's moderation API
- **Prompt Engineering**: Instruction-based template with explicit JSON schema for reliable outputs
- **Automated Testing**: Comprehensive test suite for validation and token counting

## Project Structure

```
Module1assigment/
├── src/
│   ├── run_query.py          # Main CLI script
│   ├── client.py             # OpenRouter API client
│   ├── metrics.py            # Metrics collection and logging
│   └── safety.py             # Safety moderation layer
├── prompts/
│   └── main_prompt.txt       # Instruction-based prompt template
├── metrics/
│   └── metrics.json          # Metrics log file (created at runtime)
├── tests/
│   └── test_core.py          # Automated tests
├── reports/
│   └── PI_report_en.md       # Project report
├── requirements.txt          # Python dependencies
└── README.md                 # This file
```

## Quick Start

**For detailed setup instructions, see [SETUP_GUIDE.md](SETUP_GUIDE.md)**

### Prerequisites

- Python 3.8 or higher
- OpenRouter API key ([Get one here](https://openrouter.ai/))

### Installation (5 Steps)

1. **Get the code** (download or clone the repository)

2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Create `.env` file** in project root:
   ```
   OPENROUTER_API_KEY=your_openrouter_api_key_here
   OPENROUTER_BASE_URL=https://openrouter.ai/api/v1
   ```
   
   **Note:** See `.env.example` template (create this file manually if needed):
   ```bash
   # .env.example format:
   OPENROUTER_API_KEY=your_openrouter_api_key_here
   OPENROUTER_BASE_URL=https://openrouter.ai/api/v1
   ```

4. **Test the setup**:
   ```bash
   python src/run_query.py "How do I cancel my subscription?"
   ```

5. **Run tests** (optional):
   ```bash
   pytest tests/test_core.py -v
   ```

**That's it!** For detailed troubleshooting and advanced setup, see [SETUP_GUIDE.md](SETUP_GUIDE.md).

## Usage

### Basic Usage

Run the script with a user question:

```bash
python src/run_query.py "How do I cancel my subscription?"
```

The script outputs a JSON response to stdout:

```json
{
  "answer": "You can cancel your subscription by...",
  "confidence": 0.85,
  "actions": [
    {
      "type": "link",
      "label": "Account Settings",
      "url": "/settings"
    }
  ],
  "metadata": {
    "source": "knowledge_base",
    "category": "billing"
  }
}
```

### Command-Line Options

- `--skip-moderation`: Skip safety moderation check (not recommended)
- `--no-metrics`: Skip metrics logging for this query

Example:

```bash
python src/run_query.py "What is my account balance?" --no-metrics
```

### Metrics

Metrics are automatically logged to `metrics/metrics.json` after each query. Each entry includes:

- `timestamp`: UTC timestamp in ISO format
- `query`: User's question (truncated to 200 chars)
- `tokens_prompt`: Input tokens used
- `tokens_completion`: Output tokens generated
- `total_tokens`: Total tokens consumed
- `latency_ms`: Request latency in milliseconds
- `estimated_cost_usd`: Estimated cost in USD
- `moderation_applied`: Whether moderation was triggered

### Viewing Metrics

View all metrics:

```bash
cat metrics/metrics.json
```

Or use Python to analyze:

```python
from src.metrics import MetricsLogger

logger = MetricsLogger()
stats = logger.get_summary_stats()
print(f"Total queries: {stats['total_queries']}")
print(f"Total cost: ${stats['total_cost_usd']}")
print(f"Average latency: {stats['avg_latency_ms']} ms")
```

## Reproducing Metrics

To reproduce the metrics shown in the report:

1. **Run a series of test queries**:
   ```bash
   python src/run_query.py "How do I reset my password?"
   python src/run_query.py "What is my account balance?"
   python src/run_query.py "How do I cancel my subscription?"
   ```

2. **Check the metrics file**:
   ```bash
   cat metrics/metrics.json
   ```

3. **Calculate summary statistics** (using Python):
   ```python
   from src.metrics import MetricsLogger
   logger = MetricsLogger()
   print(logger.get_summary_stats())
   ```

## Testing

Run the automated test suite:

```bash
pytest tests/test_core.py -v
```

The test suite includes:

- JSON schema validation tests
- Token counting accuracy tests
- Metrics calculation tests
- Safety moderation tests
- Integration tests

## Safety Moderation

The application includes a safety layer that checks user queries against OpenAI's moderation API. If content is flagged, a safe fallback response is returned instead of processing the query.

To test moderation with an adversarial prompt:

```bash
# Note: This may be flagged by moderation
python src/run_query.py "Your adversarial prompt here"
```

If flagged, you'll see a warning and receive a fallback response that encourages rephrasing the question.

## Configuration

### Model Selection

The default model is `openai/gpt-3.5-turbo` (OpenRouter format). To use a different model, modify `src/client.py`:

```python
client = OpenRouterClient(model="anthropic/claude-3-haiku")
```

Note: OpenRouter model IDs don't include the "openrouter/" prefix, just the provider/model format.

### Cost Calculation

Current pricing assumptions (GPT-3.5-turbo):
- Input: $0.0015 per 1K tokens
- Output: $0.002 per 1K tokens

To update pricing, modify `COST_PER_1K_INPUT` and `COST_PER_1K_OUTPUT` in `src/metrics.py`.

## Known Limitations

1. **API Rate Limits**: OpenRouter may enforce rate limits. The application does not handle retries automatically.

2. **JSON Parsing**: If the model returns invalid JSON, the application will fail gracefully with an error message.

3. **Prompt Length**: Very long user questions may exceed token limits. The application doesn't truncate queries automatically.

4. **Cost Estimation**: Cost calculations are approximate and based on standard GPT-3.5-turbo pricing. Actual costs may vary.

5. **Moderation**: Moderation uses OpenAI's API, which requires a valid API key. If moderation fails, the application uses a "fail-open" approach.

## Troubleshooting

### "API key not provided" Error

Ensure your `.env` file exists with `OPENROUTER_API_KEY` set, or export the environment variable.

### "Prompt template not found" Error

Ensure `prompts/main_prompt.txt` exists in the project directory.

### JSON Parsing Errors

If you see JSON parsing errors, the model may have returned an invalid response. Check the raw response in the error message.

### Moderation API Errors

If moderation fails, the application will log a warning but continue processing. This is by design for availability.

## License

This project is for educational purposes as part of a course assignment.

## Contact

For questions or issues, please refer to the project report (`reports/PI_report_en.md`) for architecture details and implementation rationale.

