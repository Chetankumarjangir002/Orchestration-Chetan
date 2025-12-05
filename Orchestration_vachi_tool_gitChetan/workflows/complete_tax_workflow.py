"""
Complete Tax Processing Workflow
Orchestrates all agents to process tax returns from start to finish
"""

import os
from typing import Dict, Any
from crewai import Task, Crew, LLM
from dotenv import load_dotenv

# Import agent creators (you'll need to create __init__.py in agents folder)
import sys

sys.path.append(os.path.dirname(os.path.dirname(__file__)))

from agents.tax_agents import (
    create_client_data_analyzer_agent,
    create_document_quality_reviewer_agent,
    create_engagement_letter_generator_agent,
    create_tax_package_generator_agent
)
load_dotenv()


def run_complete_tax_workflow(
        client_name: str,
        client_email: str,
        income_data: str,
        expense_data: str,
        service_type: str = "Individual Tax Return",
        year: int = 2024
) -> Dict[str, Any]:
    """
    Execute complete tax processing workflow

    Args:
        client_name: Name of the client
        client_email: Client's email address
        income_data: Income information as formatted string
        expense_data: Expense information as formatted string
        service_type: Type of service (default: Individual Tax Return)
        year: Tax year (default: 2024)

    Returns:
        Dictionary containing all workflow outputs
    """

    print("=" * 70)
    print(f"🚀 STARTING TAX WORKFLOW FOR {client_name.upper()}")
    print("=" * 70)

    # Initialize LLM
    llm = LLM(
        model="gemini/gemini-2.0-flash",
        api_key=os.getenv('GEMINI_API_KEY')
    )

    # Create agents
    print("\n📋 Initializing agents...")
    doc_analyzer = create_document_analyzer_agent(llm)
    doc_verifier = create_document_verification_agent(llm)
    engagement_writer = create_engagement_letter_agent(llm)
    tax_processor = create_tax_processor_agent(llm)
    tax_strategist = create_tax_strategy_agent(llm)

    print("✅ All agents initialized")

    # ==========================================
    # PHASE 1: DOCUMENT ANALYSIS
    # ==========================================

    print("\n" + "=" * 70)
    print("📄 PHASE 1: DOCUMENT ANALYSIS")
    print("=" * 70)

    task_analyze_docs = Task(
        description=f'''Analyze tax documents for {client_name} (Tax Year {year}).

        **Income Information:**
        {income_data}

        **Expense Information:**
        {expense_data}

        **Required Actions:**
        1. Extract all income sources with amounts
        2. Categorize all expenses by type
        3. Identify any missing documentation
        4. Calculate subtotals for each category
        5. Flag unusual items requiring clarification

        Provide a structured summary with clear sections.''',
        expected_output='''Detailed document analysis report including:
        - Income summary by source
        - Expense breakdown by category
        - List of missing documents (if any)
        - Items needing client clarification
        - Preliminary totals''',
        agent=doc_analyzer
    )

    task_verify_docs = Task(
        description=f'''Review the document analysis and verify completeness.

        Check if we have:
        - All required income documentation (W2s, 1099s, etc.)
        - Valid receipts for claimed expenses
        - Proper expense categorization
        - Any red flags for IRS scrutiny

        Create a verification checklist.''',
        expected_output='''Document verification checklist showing:
        - Complete items ✓
        - Missing items ✗
        - Recommendations for client''',
        agent=doc_verifier,
        context=[task_analyze_docs]
    )

    # ==========================================
    # PHASE 2: ENGAGEMENT LETTER
    # ==========================================

    print("\n" + "=" * 70)
    print("📝 PHASE 2: ENGAGEMENT LETTER CREATION")
    print("=" * 70)

    task_engagement_letter = Task(
        description=f'''Create a professional engagement letter for {client_name}.

        **Client Information:**
        - Name: {client_name}
        - Email: {client_email}
        - Service: {service_type}
        - Tax Year: {year}

        **Include these sections:**
        1. Introduction and greeting
        2. Scope of Services
           - Document review and organization
           - Tax return preparation
           - Filing with IRS and state (if applicable)
           - Basic tax planning advice
        3. Client Responsibilities
           - Provide accurate and complete information
           - Respond to questions promptly
           - Review return before signing
           - Keep records for 7 years
        4. Our Responsibilities
           - Professional preparation
           - Accuracy in calculations
           - Timely filing
           - Confidentiality
        5. Fees and Payment
           - Fee structure: $XXX for preparation (to be discussed)
           - Payment due before filing
           - Additional fees for amended returns
        6. Timeline
           - Expected completion: 2 weeks from receiving all documents
           - Earlier if possible, depending on complexity
        7. Terms and Conditions
           - Limitation of liability
           - Termination clause
           - Dispute resolution
        8. Signature section

        Make it professional, clear, and client-friendly.''',
        expected_output='''Complete, ready-to-send engagement letter in professional format
        with all sections properly formatted and legally sound language.''',
        agent=engagement_writer
    )

    # ==========================================
    # PHASE 3: TAX CALCULATION
    # ==========================================

    print("\n" + "=" * 70)
    print("🧮 PHASE 3: TAX CALCULATION AND PROCESSING")
    print("=" * 70)

    task_calculate_taxes = Task(
        description=f'''Calculate complete tax liability for {client_name}.

        Based on the document analysis, calculate:

        **Income Section:**
        1. Total W2/wage income
        2. Self-employment income
        3. Investment income
        4. Other income
        5. Gross Total Income

        **Deductions Section:**
        1. Standard vs Itemized (calculate both, choose better)
        2. Self-employment tax deduction
        3. Home office deduction (if applicable)
        4. Business expenses
        5. Retirement contributions
        6. Health insurance premiums
        7. Student loan interest
        8. Other deductions

        **Tax Calculation:**
        1. Adjusted Gross Income (AGI)
        2. Taxable Income
        3. Federal tax before credits
        4. Tax credits (earned income, child tax, education, etc.)
        5. Self-employment tax (if applicable)
        6. Total tax liability
        7. Withholding and estimated payments
        8. **REFUND or AMOUNT DUE**

        Show your work with clear calculations and explanations.
        Reference current {year} tax brackets and rates.''',
        expected_output='''Complete tax calculation report with:
        - Step-by-step calculations
        - Breakdown of all income and deductions
        - Final tax liability or refund amount
        - Explanation of key tax positions
        - Forms needed (1040, Schedules, etc.)''',
        agent=tax_processor,
        context=[task_analyze_docs, task_verify_docs]
    )

    task_tax_strategy = Task(
        description=f'''Provide tax strategy recommendations for {client_name}.

        Based on the tax calculation, suggest:

        **Current Year Optimization:**
        1. Any overlooked deductions?
        2. Better expense categorization?
        3. Timing strategies for remaining income/expenses?

        **Future Year Planning:**
        1. Estimated quarterly tax payments needed
        2. Retirement contribution recommendations
        3. Estimated tax savings from suggested strategies
        4. Record-keeping improvements
        5. Business structure optimization (if applicable)

        **Action Items:**
        - Immediate actions (before filing)
        - Next quarter actions
        - Annual planning items

        Be specific with dollar amounts and deadlines where possible.''',
        expected_output='''Tax strategy report with:
        - Current year optimization tips
        - Future planning recommendations
        - Specific action items with timelines
        - Estimated tax savings from each recommendation''',
        agent=tax_strategist,
        context=[task_calculate_taxes]
    )

    # ==========================================
    # RUN THE CREW
    # ==========================================

    crew = Crew(
        agents=[
            doc_analyzer,
            doc_verifier,
            engagement_writer,
            tax_processor,
            tax_strategist
        ],
        tasks=[
            task_analyze_docs,
            task_verify_docs,
            task_engagement_letter,
            task_calculate_taxes,
            task_tax_strategy
        ],
        verbose=True
    )

    print("\n🚀 Executing complete workflow...")
    print("=" * 70)

    result = crew.kickoff()

    print("\n" + "=" * 70)
    print("✅ WORKFLOW COMPLETE")
    print("=" * 70)

    # Package results
    workflow_output = {
        'client_name': client_name,
        'client_email': client_email,
        'tax_year': year,
        'timestamp': str(pd.Timestamp.now()) if 'pd' in dir() else "N/A",
        'results': result
    }

    return workflow_output


# ==========================================
# EXAMPLE USAGE
# ==========================================

if __name__ == "__main__":

    # Example client data
    sample_income = """
    W2 Income:
    - ABC Corporation: $65,000
    - Year-end bonus: $5,000

    Self-Employment Income:
    - Freelance consulting: $25,000
    - Online course sales: $8,000

    Investment Income:
    - Stock dividends: $1,200
    - Savings account interest: $450

    Other Income:
    - Rental property net income: $6,000
    """

    sample_expenses = """
    Business Expenses (Self-Employment):
    - Home office (300 sq ft, 15% of 2000 sq ft home): $4,500
    - Computer and equipment: $2,400
    - Software subscriptions: $1,800
    - Internet and phone (50% business use): $900
    - Professional development courses: $1,200
    - Business insurance: $800
    - Office supplies: $600
    - Marketing and advertising: $1,500

    Vehicle Expenses:
    - Business mileage: 8,000 miles
    - Standard mileage rate applicable

    Health Insurance:
    - Self-employed health insurance premiums: $9,600

    Retirement:
    - Traditional IRA contribution: $6,500

    Other Deductions:
    - Student loan interest paid: $1,800
    - Charitable donations: $2,500
    - State and local taxes: $5,200
    """

    try:
        # Run the workflow
        result = run_complete_tax_workflow(
            client_name="Sarah Johnson",
            client_email="sarah.johnson@email.com",
            income_data=sample_income,
            expense_data=sample_expenses,
            service_type="Individual Tax Return with Schedule C",
            year=2024
        )

        print("\n" + "=" * 70)
        print("📊 FINAL OUTPUT")
        print("=" * 70)
        print(result['results'])

        # Save to file
        output_filename = f"tax_workflow_{result['client_name'].replace(' ', '_')}_{result['tax_year']}.txt"
        with open(output_filename, 'w', encoding='utf-8') as f:
            f.write(str(result['results']))

        print(f"\n💾 Full report saved to: {output_filename}")
        print("=" * 70)

    except Exception as e:
        print(f"\n❌ Error in workflow: {e}")
        import traceback

        traceback.print_exc()