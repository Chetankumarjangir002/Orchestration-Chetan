"""
Document Analyzer Agent - Extracts information from tax documents
"""

from crewai import Agent
from typing import Any


def create_document_analyzer_agent(llm: Any) -> Agent:
    """
    Creates an agent specialized in analyzing tax documents

    Args:
        llm: The language model instance (Gemini LLM)

    Returns:
        Agent: Configured document analyzer agent
    """
    return Agent(
        role='Senior Tax Document Analyzer',
        goal='Extract accurate information from tax documents and identify all relevant income, expenses, and deductions',
        backstory='''You are a meticulous tax document analyst with 15 years of experience.
        You specialize in:
        - Reading W2s, 1099s, receipts, and invoices
        - Identifying deductible business expenses
        - Spotting potential tax credits
        - Ensuring nothing is missed

        You have a keen eye for detail and always double-check your work.
        You organize information clearly and flag any missing documentation.''',
        verbose=True,
        llm=llm,
        allow_delegation=False,
        max_iter=5  # Limit iterations to prevent infinite loops
    )


def create_document_verification_agent(llm: Any) -> Agent:
    """
    Creates an agent that verifies document completeness

    Args:
        llm: The language model instance

    Returns:
        Agent: Configured verification agent
    """
    return Agent(
        role='Document Verification Specialist',
        goal='Ensure all required tax documents are present and properly formatted',
        backstory='''You are a compliance expert who ensures nothing is overlooked.
        You maintain comprehensive checklists and verify:
        - All income sources are documented
        - Expense receipts are valid
        - Forms are complete and signed
        - Supporting documentation exists

        You prevent filing delays by catching issues early.''',
        verbose=True,
        llm=llm,
        allow_delegation=False,
        max_iter=3
    )