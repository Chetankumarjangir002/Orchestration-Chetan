"""
Utils package initialization
Import all utility classes for easy access
"""

# Core document processing (from TAXELGENERATOR)
from .document_processor import FinalDocumentProcessor

# Excel processing
from .excel_processor import ExcelProcessor

# PDF generation
from .pdf_generator import PDFGenerator

# Firm branding (if you have this file)
try:
    from .firm_branding import FirmBrandingProcessor
except ImportError:
    FirmBrandingProcessor = None

# Make commonly used classes available at package level
__all__ = [
    'FinalDocumentProcessor',
    'ExcelProcessor',
    'PDFGenerator',
    'FirmBrandingProcessor',
]