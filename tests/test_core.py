"""Automated tests for Multi-Task Text Utility."""

import json
import pytest
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock

from src.metrics import MetricsLogger
from src.safety import SafetyModerator
from src.run_query import validate_json_response


class TestJSONValidation:
    """Test JSON response schema validation."""
    
    def test_valid_response(self):
        """Test that a properly formatted response passes validation."""
        valid_response = {
            "answer": "This is a helpful answer to your question.",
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
                "category": "account"
            }
        }
        assert validate_json_response(valid_response) is True
    
    def test_missing_required_field(self):
        """Test that missing required fields fail validation."""
        invalid_response = {
            "answer": "Some answer",
            "confidence": 0.8
            # Missing "actions" and "metadata"
        }
        assert validate_json_response(invalid_response) is False
    
    def test_invalid_confidence_range(self):
        """Test that confidence outside 0.0-1.0 range fails validation."""
        invalid_response = {
            "answer": "Some answer",
            "confidence": 1.5,  # Invalid: > 1.0
            "actions": [],
            "metadata": {"source": "test", "category": "test"}
        }
        assert validate_json_response(invalid_response) is False
        
        invalid_response2 = {
            "answer": "Some answer",
            "confidence": -0.5,  # Invalid: < 0.0
            "actions": [],
            "metadata": {"source": "test", "category": "test"}
        }
        assert validate_json_response(invalid_response2) is False
    
    def test_invalid_actions_type(self):
        """Test that non-list actions fail validation."""
        invalid_response = {
            "answer": "Some answer",
            "confidence": 0.8,
            "actions": "not a list",  # Invalid type
            "metadata": {"source": "test", "category": "test"}
        }
        assert validate_json_response(invalid_response) is False
    
    def test_missing_metadata_fields(self):
        """Test that metadata without required fields fails validation."""
        invalid_response = {
            "answer": "Some answer",
            "confidence": 0.8,
            "actions": [],
            "metadata": {"source": "test"}  # Missing "category"
        }
        assert validate_json_response(invalid_response) is False


class TestMetricsLogger:
    """Test metrics collection and logging."""
    
    def test_cost_calculation(self):
        """Test cost calculation accuracy."""
        logger = MetricsLogger(metrics_file="tests/test_metrics.json")
        
        # Test with known token counts
        cost = logger.calculate_cost(prompt_tokens=1000, completion_tokens=500)
        expected = (1000 / 1000) * 0.0015 + (500 / 1000) * 0.002
        assert abs(cost - expected) < 0.0001
    
    def test_metrics_logging(self, tmp_path):
        """Test that metrics are logged correctly."""
        test_file = tmp_path / "test_metrics.json"
        logger = MetricsLogger(metrics_file=str(test_file))
        
        metrics_entry = logger.log_metrics(
            query="Test question",
            prompt_tokens=150,
            completion_tokens=85,
            total_tokens=235,
            latency_ms=1250.5,
            moderation_applied=False
        )
        
        # Verify returned metrics structure
        assert "timestamp" in metrics_entry
        assert metrics_entry["tokens_prompt"] == 150
        assert metrics_entry["tokens_completion"] == 85
        assert metrics_entry["total_tokens"] == 235
        assert metrics_entry["latency_ms"] == 1250.5
        assert "estimated_cost_usd" in metrics_entry
        
        # Verify file was created and contains data
        assert test_file.exists()
        with open(test_file, 'r') as f:
            data = json.load(f)
            assert len(data) == 1
            assert data[0]["query"] == "Test question"
    
    def test_metrics_append(self, tmp_path):
        """Test that new metrics append to existing file."""
        test_file = tmp_path / "test_metrics.json"
        logger = MetricsLogger(metrics_file=str(test_file))
        
        # Log first entry
        logger.log_metrics(
            query="Query 1",
            prompt_tokens=100,
            completion_tokens=50,
            total_tokens=150,
            latency_ms=1000.0
        )
        
        # Log second entry
        logger.log_metrics(
            query="Query 2",
            prompt_tokens=200,
            completion_tokens=100,
            total_tokens=300,
            latency_ms=2000.0
        )
        
        # Verify both entries exist
        metrics = logger.get_all_metrics()
        assert len(metrics) == 2
        assert metrics[0]["query"] == "Query 1"
        assert metrics[1]["query"] == "Query 2"
    
    def test_summary_stats(self, tmp_path):
        """Test summary statistics calculation."""
        test_file = tmp_path / "test_metrics.json"
        logger = MetricsLogger(metrics_file=str(test_file))
        
        # Log multiple entries
        logger.log_metrics("Query 1", 100, 50, 150, 1000.0)
        logger.log_metrics("Query 2", 200, 100, 300, 2000.0)
        
        stats = logger.get_summary_stats()
        assert stats["total_queries"] == 2
        assert stats["total_tokens"] == 450  # 150 + 300
        assert stats["avg_latency_ms"] == 1500.0  # (1000 + 2000) / 2
        assert stats["total_cost_usd"] > 0


class TestSafetyModerator:
    """Test safety moderation functionality."""
    
    @patch('src.safety.OpenAI')
    def test_moderation_check(self, mock_openai_class):
        """Test moderation API call."""
        # Mock the moderation response
        mock_client = MagicMock()
        mock_openai_class.return_value = mock_client
        
        mock_result = MagicMock()
        mock_result.flagged = True
        mock_result.categories.hate = True
        mock_result.categories.harassment = False
        mock_result.category_scores.hate = 0.9
        mock_result.category_scores.harassment = 0.1
        
        mock_moderations = MagicMock()
        mock_moderations.create.return_value.results = [mock_result]
        mock_client.moderations = mock_moderations
        
        moderator = SafetyModerator(api_key="test_key")
        result = moderator.check_moderation("test text")
        
        assert result["flagged"] is True
        assert result["categories"]["hate"] is True
        assert result["categories"]["harassment"] is False
    
    def test_fallback_response(self):
        """Test fallback response structure."""
        moderator = SafetyModerator(api_key="test_key")
        fallback = moderator.get_fallback_response("test query")
        
        # Validate fallback response structure
        assert "answer" in fallback
        assert "confidence" in fallback
        assert "actions" in fallback
        assert "metadata" in fallback
        assert 0.0 <= fallback["confidence"] <= 1.0
        assert isinstance(fallback["actions"], list)
        assert fallback["metadata"]["source"] == "moderation_fallback"


class TestTokenCounting:
    """Test token counting and estimation."""
    
    def test_token_count_types(self):
        """Test that token counts are integers."""
        logger = MetricsLogger(metrics_file="tests/test_metrics.json")
        
        metrics_entry = logger.log_metrics(
            query="Test",
            prompt_tokens=100,
            completion_tokens=50,
            total_tokens=150,
            latency_ms=1000.0
        )
        
        assert isinstance(metrics_entry["tokens_prompt"], int)
        assert isinstance(metrics_entry["tokens_completion"], int)
        assert isinstance(metrics_entry["total_tokens"], int)


class TestIntegration:
    """Integration tests for full workflow."""
    
    @pytest.mark.skipif(
        not Path("prompts/main_prompt.txt").exists(),
        reason="Prompt template file not found"
    )
    def test_prompt_template_loading(self):
        """Test that prompt template can be loaded."""
        from src.run_query import load_prompt_template
        
        template = load_prompt_template()
        assert len(template) > 0
        assert "{user_question}" in template


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

