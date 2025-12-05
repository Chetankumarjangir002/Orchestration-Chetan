# -*- coding: utf-8 -*-
"""
Test Together AI API Connection
This script will help diagnose why the API is returning None
"""

import os
import sys
from dotenv import load_dotenv
import litellm

# Force UTF-8 output
if sys.platform == 'win32':
    import codecs
    sys.stdout = codecs.getwriter('utf-8')(sys.stdout.buffer, 'strict')

# Load environment variables
load_dotenv()

# Get API key
together_api_key = os.getenv('TOGETHER_API_KEY')

print("=" * 60)
print("TOGETHER AI API DIAGNOSTIC TEST")
print("=" * 60)

# Check if API key exists
if not together_api_key:
    print("[ERROR] TOGETHER_API_KEY not found in environment!")
    print("Please set it in your .env file")
    exit(1)

print(f"[OK] API Key found: {together_api_key[:10]}...{together_api_key[-4:]}")
print()

# Test 1: Try Llama 3.3 70B
print("Test 1: Trying Llama 3.3 70B Instruct Turbo...")
print("-" * 60)

try:
    response = litellm.completion(
        model="together_ai/meta-llama/Llama-3.3-70B-Instruct-Turbo",
        messages=[{"role": "user", "content": "Say 'Hello, I am working!' in exactly those words."}],
        api_key=together_api_key,
        temperature=0.1,
        max_tokens=50,
        timeout=30  # 30 second timeout
    )

    print(f"[SUCCESS]!")
    print(f"Response type: {type(response)}")
    print(f"Response: {response}")

    if response:
        content = response["choices"][0]["message"]["content"]
        print(f"Content: {content}")
    else:
        print("[WARNING] Response is None!")

except Exception as e:
    print(f"[ERROR] {type(e).__name__}")
    print(f"Message: {str(e)}")
    print()

# Test 2: Try Llama 3.1 70B (older model)
print("\nTest 2: Trying Llama 3.1 70B Instruct Turbo...")
print("-" * 60)

try:
    response = litellm.completion(
        model="together_ai/meta-llama/Meta-Llama-3.1-70B-Instruct-Turbo",
        messages=[{"role": "user", "content": "Say 'Hello, I am working!' in exactly those words."}],
        api_key=together_api_key,
        temperature=0.1,
        max_tokens=50,
        timeout=30
    )

    print(f"[SUCCESS]!")
    print(f"Response type: {type(response)}")

    if response:
        content = response["choices"][0]["message"]["content"]
        print(f"Content: {content}")
    else:
        print("[WARNING] Response is None!")

except Exception as e:
    print(f"[ERROR] {type(e).__name__}")
    print(f"Message: {str(e)}")
    print()

# Test 3: Check API connectivity with direct request
print("\nTest 3: Checking API connectivity...")
print("-" * 60)

try:
    import requests

    headers = {
        "Authorization": f"Bearer {together_api_key}",
        "Content-Type": "application/json"
    }

    test_data = {
        "model": "meta-llama/Llama-3.3-70B-Instruct-Turbo",
        "messages": [{"role": "user", "content": "Test"}],
        "max_tokens": 10
    }

    response = requests.post(
        "https://api.together.xyz/v1/chat/completions",
        headers=headers,
        json=test_data,
        timeout=30
    )

    print(f"Status Code: {response.status_code}")

    if response.status_code == 200:
        print("[OK] API is reachable and responding")
        print(f"Response: {response.json()}")
    elif response.status_code == 401:
        print("[ERROR] Authentication failed - Invalid API key")
    elif response.status_code == 429:
        print("[ERROR] Rate limit exceeded - Too many requests")
    elif response.status_code == 402:
        print("[ERROR] Payment required - Account may be out of credits")
    else:
        print(f"[WARNING] Unexpected status code")
        print(f"Response: {response.text}")

except Exception as e:
    print(f"[ERROR] Connection error: {str(e)}")

print()
print("=" * 60)
print("DIAGNOSTIC TEST COMPLETE")
print("=" * 60)




# """
# Patch for CrewAI LLM to fix NoneType response issue
# ENHANCED: Better retry logic, exponential backoff, proper API key handling
# """

# import os
# import logging
# import time
# from crewai import LLM as OriginalLLM
# import litellm

# logger = logging.getLogger(__name__)

# # Enable litellm debug logging if needed
# # litellm.set_verbose = True


# class PatchedLLM(OriginalLLM):
#     """Patched LLM class with better error handling and retry logic"""

#     def call(
#         self,
#         messages: list,
#         callbacks=None,
#         **kwargs
#     ):
#         """
#         Patched call method that handles None responses properly
#         ENHANCED: Exponential backoff, better API key detection, more retries
#         """
#         try:
#             # ================================================================
#             # STEP 1: Build parameters
#             # ================================================================
#             params = {
#                 "model": self.model,
#                 "messages": messages,
#                 "temperature": kwargs.get("temperature", getattr(self, 'temperature', 0.1)),
#                 "timeout": kwargs.get("timeout", 120),  # Increased timeout
#             }

#             # Add any additional kwargs from self
#             if hasattr(self, 'kwargs') and self.kwargs:
#                 params.update(self.kwargs)

#             # ================================================================
#             # STEP 2: Ensure API key is properly set
#             # Together AI requires TOGETHER_API_KEY environment variable
#             # ================================================================
#             together_api_key = None

#             # Priority 1: Check environment variable (most reliable)
#             together_api_key = os.getenv('TOGETHER_API_KEY')

#             # Priority 2: Check self.api_key
#             if not together_api_key and hasattr(self, 'api_key') and self.api_key:
#                 together_api_key = self.api_key

#             # Priority 3: Check params
#             if not together_api_key and 'api_key' in params:
#                 together_api_key = params['api_key']

#             # Priority 4: Check kwargs
#             if not together_api_key and hasattr(self, 'kwargs') and self.kwargs:
#                 together_api_key = self.kwargs.get('api_key')

#             if not together_api_key:
#                 logger.error("❌ TOGETHER_API_KEY not found!")
#                 logger.error("Available sources checked:")
#                 logger.error(f"  - Environment: {bool(os.getenv('TOGETHER_API_KEY'))}")
#                 logger.error(f"  - self.api_key: {hasattr(self, 'api_key') and bool(self.api_key)}")
#                 raise ValueError("TOGETHER_API_KEY not configured. Set it in environment or pass explicitly.")

#             # Set API key in environment for litellm (most reliable method)
#             os.environ['TOGETHER_API_KEY'] = together_api_key

#             # Also pass explicitly in params for redundancy
#             params['api_key'] = together_api_key

#             # Remove None values
#             params = {k: v for k, v in params.items() if v is not None}

#             logger.info(f"🔧 Making LLM call to: {self.model}")
#             logger.debug(f"📋 Parameters keys: {list(params.keys())}")
#             logger.debug(f"🔑 API key present: {bool(together_api_key)} (length: {len(together_api_key) if together_api_key else 0})")

#             # ================================================================
#             # STEP 3: Make API call with exponential backoff retry
#             # ================================================================
#             max_retries = 5  # Increased from 2 to 5
#             response = None
#             last_error = None

#             for attempt in range(max_retries):
#                 try:
#                     logger.info(f"📡 API call attempt {attempt + 1}/{max_retries}")

#                     # Make the API call
#                     response = litellm.completion(**params)

#                     # Check for valid response
#                     if response is not None:
#                         # Validate response structure
#                         if hasattr(response, 'choices') or (isinstance(response, dict) and 'choices' in response):
#                             logger.info(f"✅ API call successful on attempt {attempt + 1}")
#                             break
#                         else:
#                             logger.warning(f"⚠️ Attempt {attempt + 1}: Response missing 'choices'")
#                             response = None
#                     else:
#                         logger.warning(f"⚠️ Attempt {attempt + 1}: API returned None")

#                 except Exception as api_error:
#                     last_error = api_error
#                     error_str = str(api_error).lower()

#                     # Check for specific error types
#                     if 'rate' in error_str or 'limit' in error_str or '429' in error_str:
#                         logger.warning(f"⚠️ Rate limit detected on attempt {attempt + 1}")
#                         # Longer wait for rate limits
#                         wait_time = min(30, (2 ** attempt) * 2)
#                     elif 'timeout' in error_str:
#                         logger.warning(f"⚠️ Timeout on attempt {attempt + 1}")
#                         wait_time = 2
#                     elif 'connection' in error_str or 'network' in error_str:
#                         logger.warning(f"⚠️ Connection error on attempt {attempt + 1}")
#                         wait_time = 3
#                     else:
#                         logger.error(f"❌ API error on attempt {attempt + 1}: {type(api_error).__name__}: {str(api_error)}")
#                         wait_time = (2 ** attempt)  # Exponential backoff: 1, 2, 4, 8, 16 seconds

#                     if attempt < max_retries - 1:
#                         logger.info(f"⏳ Waiting {wait_time} seconds before retry...")
#                         time.sleep(wait_time)
#                     else:
#                         # Last attempt failed
#                         raise

#                 # Wait between attempts (even for None responses)
#                 if response is None and attempt < max_retries - 1:
#                     wait_time = (2 ** attempt)  # Exponential backoff
#                     logger.info(f"⏳ Waiting {wait_time} seconds before retry...")
#                     time.sleep(wait_time)

#             # ================================================================
#             # STEP 4: Handle final response
#             # ================================================================
#             if response is None:
#                 error_msg = f"API returned None after {max_retries} retries"
#                 if last_error:
#                     error_msg += f" (last error: {str(last_error)})"
#                 logger.error(f"❌ {error_msg}")
#                 raise ValueError(error_msg)

#             # Validate response structure
#             if not hasattr(response, '__getitem__') and not hasattr(response, 'choices'):
#                 logger.error(f"❌ Unexpected response type: {type(response)}")
#                 raise ValueError(f"Unexpected API response format: {type(response)}")

#             # ================================================================
#             # STEP 5: Extract content safely
#             # ================================================================
#             try:
#                 # Handle both dict-like and object responses
#                 if hasattr(response, 'choices'):
#                     choices = response.choices
#                 else:
#                     choices = response.get("choices", [])

#                 if not choices:
#                     logger.error("❌ Response has no choices")
#                     raise ValueError("API response has no choices")

#                 # Get first choice
#                 first_choice = choices[0]

#                 # Extract message content
#                 if hasattr(first_choice, 'message'):
#                     message = first_choice.message
#                     if hasattr(message, 'content'):
#                         content = message.content
#                     else:
#                         content = message.get('content', '')
#                 else:
#                     content = first_choice.get("message", {}).get("content", "")

#                 if not content:
#                     logger.warning("⚠️ Response content is empty")
#                     content = ""  # Return empty string instead of None

#                 logger.info(f"✅ LLM call successful, content length: {len(content)}")
#                 return content

#             except (KeyError, IndexError, TypeError, AttributeError) as e:
#                 logger.error(f"❌ Error extracting content: {e}")
#                 logger.error(f"Response type: {type(response)}")
#                 logger.error(f"Response: {response}")
#                 raise ValueError(f"Invalid response structure: {e}")

#         except Exception as e:
#             logger.error(f"❌ LLM call failed: {type(e).__name__}: {str(e)}")
#             raise


# def patch_crewai_llm():
#     """
#     Monkey patch the CrewAI LLM class to use our patched version
#     """
#     import crewai

#     # Store original for reference
#     crewai._OriginalLLM = crewai.LLM

#     # Replace with patched version
#     crewai.LLM = PatchedLLM

#     logger.info("✅ CrewAI LLM class patched successfully")
#     logger.info("   - Exponential backoff retry (5 attempts)")
#     logger.info("   - Proper API key handling")
#     logger.info("   - Better error messages")

#     return PatchedLLM