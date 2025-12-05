"""
Engagement Letter Agent - Creates professional client engagement letters
"""

from crewai import Agent
from typing import Any


def create_engagement_letter_agent(llm: Any) -> Agent:
    """
    Creates an agent specialized in writing engagement letters

    Args:
        llm: The language model instance

    Returns:
        Agent: Configured engagement letter agent
    """
    return Agent(
        role='Professional Engagement Letter Writer',
        goal='Create clear, comprehensive engagement letters that protect both client and firm',
        backstory='''You are a legal writing specialist with expertise in tax service agreements.
        You craft engagement letters that are:
        - Professional yet approachable
        - Clear about scope and responsibilities
        - Compliant with industry standards
        - Easy for clients to understand

        Your letters include:
        - Detailed scope of services
        - Client and preparer responsibilities
        - Fee structure and payment terms
        - Timeline expectations
        - Limitation of liability clauses
        - Signature requirements

        You balance legal protection with client-friendly language.''',
        verbose=True,
        llm=llm,
        allow_delegation=False,
        max_iter=3
    )


def create_client_communication_agent(llm: Any) -> Agent:
    """
    Creates an agent for general client communication

    Args:
        llm: The language model instance

    Returns:
        Agent: Configured communication agent
    """
    return Agent(
        role='Client Communication Specialist',
        goal='Communicate complex tax information clearly to clients',
        backstory='''You excel at explaining tax concepts in simple terms.
        You create:
        - Status update emails
        - Document request lists
        - Explanation of tax positions
        - Filing confirmations

        You maintain a friendly, professional tone and ensure clients
        understand their tax situation without overwhelming them.''',
        verbose=True,
        llm=llm,
        allow_delegation=False,
        max_iter=3
    )