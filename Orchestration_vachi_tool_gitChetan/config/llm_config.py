"""
LLM Configuration for Together AI
Centralized configuration for all AI models
"""
import os
from typing import Dict, Any

TOGETHER_API_KEY = os.getenv('TOGETHER_API_KEY')

# Model Selection
DECISION_MODEL = "together_ai/meta-llama/Meta-Llama-3.3-70B-Instruct-Turbo"
EXTRACTION_MODEL = "together_ai/meta-llama/Meta-Llama-3.3-70B-Instruct-Turbo"
GENERATION_MODEL = "together_ai/meta-llama/Meta-Llama-3.3-70B-Instruct-Turbo"

# Decision Making Configuration
DECISION_CONFIG: Dict[str, Any] = {
    "model": DECISION_MODEL,
    "temperature": 0.0,
    "max_tokens": 2048,
    "top_p": 0.85,
    "frequency_penalty": 0.0,
    "presence_penalty": 0.0,
    "stop": None
}

# Parameter Extraction Configuration
EXTRACTION_CONFIG: Dict[str, Any] = {
    "model": EXTRACTION_MODEL,
    "temperature": 0.1,
    "max_tokens": 4096,
    "top_p": 0.9,
    "frequency_penalty": 0.0,
    "presence_penalty": 0.0
}

# Document Generation Configuration
GENERATION_CONFIG: Dict[str, Any] = {
    "model": GENERATION_MODEL,
    "temperature": 0.3,
    "max_tokens": 8192,
    "top_p": 0.92,
    "frequency_penalty": 0.1,
    "presence_penalty": 0.1
}


def get_llm_config(purpose: str = "extraction") -> Dict[str, Any]:
    """Get LLM configuration based on purpose"""
    configs = {
        "decision": DECISION_CONFIG,
        "extraction": EXTRACTION_CONFIG,
        "generation": GENERATION_CONFIG
    }

    config = configs.get(purpose, EXTRACTION_CONFIG).copy()
    config["api_key"] = TOGETHER_API_KEY
    return config