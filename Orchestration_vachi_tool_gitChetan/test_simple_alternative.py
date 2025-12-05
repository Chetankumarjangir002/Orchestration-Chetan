"""
Alternative test using direct LiteLLM configuration
"""

import os
import sys
from dotenv import load_dotenv

load_dotenv()

print("=" * 60)
print("🧪 CREWAI ALTERNATIVE TEST")
print("=" * 60)

api_key = os.getenv('GEMINI_API_KEY')
if not api_key:
    print("❌ GEMINI_API_KEY not found")
    sys.exit(1)

print(f"✅ API Key found: {api_key[:20]}...")

# Configure LiteLLM for Google AI Studio
os.environ["GEMINI_API_KEY"] = api_key

# Test direct LiteLLM call first
print("\n🧪 Testing direct LiteLLM call...")
try:
    import litellm

    # Try direct call to verify API key works
    response = litellm.completion(
        model="gemini/gemini-1.5-flash",
        messages=[{"role": "user", "content": "Say 'Hello'"}],
        api_key=api_key
    )

    print(f"✅ Direct LiteLLM call successful!")
    print(f"📄 Response: {response.choices[0].message.content}")

except Exception as e:
    print(f"❌ Direct LiteLLM call failed: {e}")
    print("\n⚠️ Trying alternative model name...")

    try:
        # Try without gemini/ prefix
        response = litellm.completion(
            model="gemini-1.5-flash",
            messages=[{"role": "user", "content": "Say 'Hello'"}],
            api_key=api_key
        )

        print(f"✅ Alternative model name worked!")
        print(f"📄 Response: {response.choices[0].message.content}")
        print("\n💡 Use model name: 'gemini-1.5-flash' (without prefix)")

    except Exception as e2:
        print(f"❌ Alternative also failed: {e2}")
        sys.exit(1)

# Now test with CrewAI
print("\n🤖 Testing with CrewAI...")
try:
    from crewai import Agent, Task, Crew, LLM

    # Use the model name that worked
    llm = LLM(
        model="gemini-1.5-flash",  # No gemini/ prefix
        api_key=api_key
    )

    agent = Agent(
        role='Test Agent',
        goal='Test CrewAI',
        backstory='Testing agent',
        verbose=True,
        llm=llm
    )

    task = Task(
        description='Say "CrewAI works!"',
        expected_output='Confirmation message',
        agent=agent
    )

    crew = Crew(
        agents=[agent],
        tasks=[task],
        verbose=True
    )

    result = crew.kickoff()

    print("\n✅ CrewAI test successful!")
    print(f"📄 Result: {result}")

except Exception as e:
    print(f"❌ CrewAI test failed: {e}")
    import traceback

    traceback.print_exc()

print("\n" + "=" * 60)
print("🎉 TESTING COMPLETE")
print("=" * 60)