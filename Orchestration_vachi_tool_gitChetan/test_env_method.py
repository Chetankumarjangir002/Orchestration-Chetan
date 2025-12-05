"""
Test using environment variable configuration
"""

import os
from dotenv import load_dotenv

load_dotenv()

# CRITICAL: Set the provider type
os.environ["GEMINI_API_KEY"] = os.getenv('GEMINI_API_KEY')

print("🧪 Testing with environment configuration...")

try:
    from crewai import Agent, Task, Crew, LLM

    # Method 1: Explicit provider in model name
    llm = LLM(
        model="google_ai_studio/gemini-1.5-flash",
        api_key=os.getenv('GEMINI_API_KEY')
    )

    agent = Agent(
        role='Test Agent',
        goal='Test with environment config',
        backstory='Testing agent',
        verbose=True,
        llm=llm
    )

    task = Task(
        description='Say "Environment config works!"',
        expected_output='Success message',
        agent=agent
    )

    crew = Crew(agents=[agent], tasks=[task], verbose=True)
    result = crew.kickoff()

    print(f"\n✅ Success! Result: {result}")

except Exception as e:
    print(f"❌ Failed: {e}")

    # Try Method 2: Using gemini/ with custom params
    print("\n🔄 Trying alternative configuration...")
    try:
        import litellm

        # Force Google AI Studio routing
        litellm.vertex_project = None
        litellm.vertex_location = None

        llm = LLM(
            model="gemini/gemini-1.5-flash",
            api_key=os.getenv('GEMINI_API_KEY'),
            api_base="https://generativelanguage.googleapis.com/v1"
        )

        agent = Agent(
            role='Test Agent',
            goal='Test alternative config',
            backstory='Testing',
            verbose=True,
            llm=llm
        )

        task = Task(
            description='Say "Alternative works!"',
            expected_output='Success',
            agent=agent
        )

        crew = Crew(agents=[agent], tasks=[task], verbose=True)
        result = crew.kickoff()

        print(f"\n✅ Alternative Success! Result: {result}")

    except Exception as e2:
        print(f"❌ Alternative also failed: {e2}")