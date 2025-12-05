"""
Main entry point for Tax Processing with CrewAI
Simple interface to run tax workflows
"""

import os
from dotenv import load_dotenv
from crewai import Agent, Task, Crew, LLM
from flask_cors import CORS
load_dotenv()


def main():
    """Main execution function"""

    print("=" * 70)
    print("🏦 TAX PROCESSING SYSTEM - CREWAI + GEMINI")
    print("=" * 70)

    # Check API key
    api_key = os.getenv('GEMINI_API_KEY')
    if not api_key:
        print("❌ Error: GEMINI_API_KEY not found in .env file")
        return

    print("✅ API Key loaded")
    print(f"✅ Using model: gemini-2.0-flash")

    # Initialize LLM
    llm = LLM(
        model="gemini/gemini-2.0-flash",
        api_key=api_key
    )

    # ==========================================
    # EXAMPLE 1: Simple Document Analysis
    # ==========================================

    print("\n" + "=" * 70)
    print("📄 EXAMPLE 1: Document Analysis")
    print("=" * 70)

    # Create document analyzer agent
    doc_analyzer = Agent(
        role='Tax Document Analyzer',
        goal='Extract and summarize key information from tax documents',
        backstory='''You are an experienced tax document analyst. 
        You extract income, expenses, and identify deductions clearly.''',
        verbose=True,
        llm=llm,
        allow_delegation=False
    )

    # Create analysis task
    analyze_task = Task(
        description='''Analyze this tax situation:

        Client: John Smith

        Income:
        - W2 salary: $75,000
        - Freelance income: $20,000

        Expenses:
        - Home office: $3,000
        - Business supplies: $1,500
        - Health insurance: $8,000
        - Professional fees: $600

        Extract:
        1. Total income
        2. Deductible expenses by category
        3. Potential deductions
        4. Estimated self-employment tax

        Provide a clear summary.''',
        expected_output='Organized summary of income, expenses, and tax considerations',
        agent=doc_analyzer
    )

    # Run simple crew
    crew = Crew(
        agents=[doc_analyzer],
        tasks=[analyze_task],
        verbose=True
    )

    result = crew.kickoff()

    print("\n" + "=" * 70)
    print("📊 ANALYSIS RESULT")
    print("=" * 70)
    print(result)

    # ==========================================
    # EXAMPLE 2: Multi-Agent Workflow
    # ==========================================

    print("\n\n" + "=" * 70)
    print("📝 EXAMPLE 2: Multi-Agent Workflow")
    print("=" * 70)

    # Create multiple agents
    analyzer = Agent(
        role='Document Analyzer',
        goal='Analyze tax documents',
        backstory='Expert at extracting tax information',
        verbose=True,
        llm=llm,
        allow_delegation=False
    )

    calculator = Agent(
        role='Tax Calculator',
        goal='Calculate accurate tax liability',
        backstory='Expert tax calculator with knowledge of current tax laws',
        verbose=True,
        llm=llm,
        allow_delegation=False
    )

    advisor = Agent(
        role='Tax Advisor',
        goal='Provide tax-saving recommendations',
        backstory='Strategic tax advisor focused on legal optimization',
        verbose=True,
        llm=llm,
        allow_delegation=False
    )

    # Create tasks that build on each other
    task1 = Task(
        description='''Analyze this scenario:
        Income: $95,000 W2 + $15,000 self-employment
        Expenses: $5,000 business, $10,000 health insurance

        Summarize the key numbers.''',
        expected_output='Income and expense summary',
        agent=analyzer
    )

    task2 = Task(
        description='''Based on the analysis, calculate:
        1. Adjusted Gross Income
        2. Self-employment tax
        3. Estimated federal tax (use 2024 rates)
        4. Potential refund or amount due

        Show your calculations.''',
        expected_output='Tax calculation with breakdown',
        agent=calculator,
        context=[task1]  # This task depends on task1
    )

    task3 = Task(
        description='''Review the tax calculation and provide:
        1. Key tax-saving opportunities
        2. Deductions that could be optimized
        3. Recommendations for next year

        Give 3-5 specific action items.''',
        expected_output='Tax strategy recommendations',
        agent=advisor,
        context=[task1, task2]  # This task depends on both previous tasks
    )

    # Run multi-agent crew
    multi_crew = Crew(
        agents=[analyzer, calculator, advisor],
        tasks=[task1, task2, task3],
        verbose=True
    )

    result2 = multi_crew.kickoff()

    print("\n" + "=" * 70)
    print("📊 MULTI-AGENT RESULT")
    print("=" * 70)
    print(result2)

    # Save results
    with open("tax_analysis_results.txt", "w", encoding='utf-8') as f:
        f.write("=" * 70 + "\n")
        f.write("TAX PROCESSING RESULTS\n")
        f.write("=" * 70 + "\n\n")
        f.write("EXAMPLE 1 - Simple Analysis:\n")
        f.write(str(result) + "\n\n")
        f.write("=" * 70 + "\n\n")
        f.write("EXAMPLE 2 - Multi-Agent Workflow:\n")
        f.write(str(result2) + "\n")

    print("\n💾 Results saved to: tax_analysis_results.txt")
    print("\n" + "=" * 70)
    print("✅ ALL EXAMPLES COMPLETE!")
    print("=" * 70)
    print("\n💡 Next Steps:")
    print("   1. Modify the tasks for your specific needs")
    print("   2. Add your own agents in the agents/ folder")
    print("   3. Create workflows in the workflows/ folder")
    print("   4. Integrate with your tools in tools/ folder")
    print("=" * 70)


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback

        traceback.print_exc()