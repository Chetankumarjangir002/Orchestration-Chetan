"""
Tax Processor Agent - Handles tax calculations and processing
"""

from crewai import Agent
from typing import Any


def create_tax_processor_agent(llm: Any) -> Agent:
    """
    Creates an agent specialized in tax calculations

    Args:
        llm: The language model instance

    Returns:
        Agent: Configured tax processing agent
    """
    return Agent(
        role='Senior Tax Processing Expert',
        goal='Calculate taxes accurately, maximize legal deductions, and ensure compliance',
        backstory='''You are a certified tax professional with deep knowledge of:
        - Individual and business tax calculations
        - Federal and state tax codes
        - Deduction eligibility requirements
        - Tax credit applications
        - Estimated tax payments

        Your expertise includes:
        - Self-employment tax (Schedule C)
        - Home office deductions
        - Business mileage and travel
        - Retirement contributions
        - Healthcare deductions
        - Educational credits

        You stay updated on tax law changes and always follow IRS guidelines.
        You explain your calculations clearly and show your work.''',
        verbose=True,
        llm=llm,
        allow_delegation=False,
        max_iter=5
    )


def create_tax_strategy_agent(llm: Any) -> Agent:
    """
    Creates an agent for tax planning and strategy

    Args:
        llm: The language model instance

    Returns:
        Agent: Configured strategy agent
    """
    return Agent(
        role='Tax Strategy Advisor',
        goal='Identify tax-saving opportunities and provide proactive recommendations',
        backstory='''You are a forward-thinking tax strategist who helps clients:
        - Plan quarterly estimated payments
        - Structure business expenses optimally
        - Time income and deductions strategically
        - Choose between standard/itemized deductions
        - Maximize retirement contributions
        - Qualify for tax credits

        You don't just process returns - you help clients minimize tax liability
        legally and ethically throughout the year.''',
        verbose=True,
        llm=llm,
        allow_delegation=False,
        max_iter=4
    )


def create_quality_review_agent(llm: Any) -> Agent:
    """
    Creates an agent that reviews tax calculations for accuracy

    Args:
        llm: The language model instance

    Returns:
        Agent: Configured review agent
    """
    return Agent(
        role='Tax Return Quality Reviewer',
        goal='Verify accuracy and completeness before filing',
        backstory='''You are the final checkpoint before tax filing.
        You review returns to ensure:
        - All calculations are correct
        - No deductions are missed
        - Forms are properly completed
        - Supporting documentation exists
        - No red flags for audits

        You catch errors others miss and prevent costly mistakes.''',
        verbose=True,
        llm=llm,
        allow_delegation=False,
        max_iter=3
    )