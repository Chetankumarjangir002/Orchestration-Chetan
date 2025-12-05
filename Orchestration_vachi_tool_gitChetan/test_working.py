"""
FIXED VERSION - Correct API URL construction
"""

import os
import sys
from dotenv import load_dotenv
import requests
import json

load_dotenv()

print("="*60)
print("🔍 GEMINI API DEBUGGING & FIXING")
print("="*60)

api_key = os.getenv('GEMINI_API_KEY')
if not api_key:
    print("❌ GEMINI_API_KEY not found")
    sys.exit(1)

print(f"✅ API Key found: {api_key[:20]}...")

# Step 1: Discover available models
print("\n📋 Step 1: Discovering available models...")
try:
    list_url = f"https://generativelanguage.googleapis.com/v1beta/models?key={api_key}"
    response = requests.get(list_url)

    if response.status_code == 200:
        models_data = response.json()
        available_models = [m['name'] for m in models_data.get('models', [])]

        print(f"✅ Found {len(available_models)} available models:")

        # Filter for Gemini models that support generateContent
        gemini_models = []
        for model in available_models:
            model_full = model  # Keep full name with 'models/' prefix
            model_short = model.replace('models/', '')

            # Check if it's a generation model (not embedding)
            if 'gemini' in model_short.lower() and 'embedding' not in model_short.lower():
                # Prefer stable models over preview
                gemini_models.append((model_full, model_short))

        # Sort to prefer stable versions
        gemini_models.sort(key=lambda x: ('preview' in x[1], x[1]))

        if not gemini_models:
            print("❌ No suitable Gemini models found")
            sys.exit(1)

        # Display available models
        print("\n🎯 Available Gemini models (sorted by preference):")
        for i, (full_name, short_name) in enumerate(gemini_models[:10], 1):
            marker = "⭐" if i == 1 else "  "
            print(f"{marker} {i}. {short_name}")

        # Use the best model
        working_model_full, working_model_short = gemini_models[0]
        print(f"\n💡 Selected model: {working_model_short}")

    else:
        print(f"❌ Failed to list models: {response.status_code}")
        print(response.text)
        sys.exit(1)

except Exception as e:
    print(f"❌ Error listing models: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# Step 2: Test direct API call with CORRECT URL format
print(f"\n🧪 Step 2: Testing direct API call with {working_model_short}...")
try:
    # ✅ FIXED: Include 'models/' prefix in URL
    test_url = f"https://generativelanguage.googleapis.com/v1beta/{working_model_full}:generateContent?key={api_key}"

    print(f"📡 API URL: {test_url.split('?')[0]}...")  # Don't print API key

    payload = {
        "contents": [{
            "parts": [{
                "text": "Say 'Hello from working model!' in one short sentence."
            }]
        }]
    }

    response = requests.post(test_url, json=payload)

    if response.status_code == 200:
        result = response.json()
        text = result['candidates'][0]['content']['parts'][0]['text']
        print(f"✅ Direct API call successful!")
        print(f"📄 Response: {text}")
    else:
        print(f"❌ API call failed: {response.status_code}")
        print(f"📄 Response: {response.text}")
        sys.exit(1)

except Exception as e:
    print(f"❌ Direct API test failed: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# Step 3: Test with CrewAI
print(f"\n🤖 Step 3: Testing with CrewAI...")
try:
    from crewai import Agent, Task, Crew, LLM

    # Try the proper model format for CrewAI
    # CrewAI + LiteLLM expects: gemini/model-name (without models/ prefix)
    crewai_model = f"gemini/{working_model_short}"

    print(f"🔧 Using model string: {crewai_model}")

    llm = LLM(
        model=crewai_model,
        api_key=api_key
    )

    agent = Agent(
        role='Test Agent',
        goal='Verify CrewAI integration works',
        backstory='A test agent to confirm proper setup',
        verbose=True,
        llm=llm
    )

    task = Task(
        description='Say "CrewAI with Gemini works!" in one sentence.',
        expected_output='A short confirmation message',
        agent=agent
    )

    crew = Crew(
        agents=[agent],
        tasks=[task],
        verbose=True
    )

    print("\n🚀 Running CrewAI test...")
    result = crew.kickoff()

    print("\n✅ CrewAI test successful!")
    print(f"📄 Result: {result}")

except Exception as e:
    print(f"❌ CrewAI test failed: {e}")
    print("\n⚠️  CrewAI with Google AI Studio keys can be tricky.")
    print("💡 This is a known issue - CrewAI/LiteLLM may route to VertexAI incorrectly.")
    import traceback
    traceback.print_exc()

print("\n" + "="*60)
print("📊 DIAGNOSIS COMPLETE")
print("="*60)
print("\n✅ Direct API calls work!")
print("\n💡 FOR YOUR PROJECT:")
print("\n🎯 Option 1: Use OpenAI (Recommended for beginners)")
print("   • Easier integration with CrewAI")
print("   • Model: gpt-4o-mini (cheap & fast)")
print("   • Sign up: https://platform.openai.com/")
print("\n🎯 Option 2: Use Gemini with workaround")
print("   • Create custom LLM wrapper")
print("   • Bypass CrewAI's LiteLLM routing")
print("   • More complex but free")
print("\n🎯 Option 3: Use Ollama (Free, local)")
print("   • Install: https://ollama.ai/")
print("   • Run: ollama run llama3.2")
print("   • No API keys needed")
print("="*60)