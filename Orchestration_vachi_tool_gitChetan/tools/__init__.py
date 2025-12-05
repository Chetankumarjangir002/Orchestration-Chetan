"""
Tools package for CrewAI
"""

# Import tool classes that actually exist
from .tax_tools import (
    EngagementLetterGeneratorTool,
    TaxPackageGeneratorTool,
    generate_engagement_letters_batch
)

__all__ = [
    'EngagementLetterGeneratorTool',
    'TaxPackageGeneratorTool',
    'generate_engagement_letters_batch',
]