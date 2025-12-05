"""
Output Directory Configuration
Centralized path management for all generated files
"""

import os
from pathlib import Path
from datetime import datetime

# Main output directory
OUTPUT_BASE_DIR = Path(r"D:\Vanshita sharma\Output")

# Subdirectories
TAX_PACKAGE_DIR = OUTPUT_BASE_DIR / "Tax_Packages"
ENGAGEMENT_LETTERS_DIR = OUTPUT_BASE_DIR / "Engagement_Letters"
TEMP_PROCESSING_DIR = OUTPUT_BASE_DIR / "Temp_Processing"
LOGS_DIR = OUTPUT_BASE_DIR / "Logs"


def ensure_output_directories():
    """Create all necessary output directories"""
    directories = [
        OUTPUT_BASE_DIR,
        TAX_PACKAGE_DIR,
        ENGAGEMENT_LETTERS_DIR,
        TEMP_PROCESSING_DIR,
        LOGS_DIR
    ]

    for directory in directories:
        directory.mkdir(parents=True, exist_ok=True)
        print(f"✓ Ensured directory exists: {directory}")


def get_dated_subdirectory(base_dir: Path, prefix: str = "") -> Path:
    """
    Create a dated subdirectory for organizing outputs

    Args:
        base_dir: Base directory (e.g., TAX_PACKAGE_DIR)
        prefix: Optional prefix for the folder name

    Returns:
        Path to dated subdirectory
    """
    date_str = datetime.now().strftime("%Y%m%d_%H%M%S")
    if prefix:
        folder_name = f"{prefix}_{date_str}"
    else:
        folder_name = date_str

    dated_dir = base_dir / folder_name
    dated_dir.mkdir(parents=True, exist_ok=True)
    return dated_dir


def get_output_path(workflow_type: str, filename: str, client_name: str = None) -> Path:
    """
    Get full output path for a file

    Args:
        workflow_type: 'tax_package', 'engagement_letter', or 'temp'
        filename: Name of the file
        client_name: Optional client name for organization

    Returns:
        Full path where file should be saved
    """
    ensure_output_directories()

    if workflow_type == 'tax_package':
        base = TAX_PACKAGE_DIR
    elif workflow_type == 'engagement_letter':
        base = ENGAGEMENT_LETTERS_DIR
    elif workflow_type == 'temp':
        base = TEMP_PROCESSING_DIR
    else:
        base = OUTPUT_BASE_DIR

    if client_name:
        # Create client-specific subfolder
        client_folder = base / client_name.replace(" ", "_").replace(",", "")
        client_folder.mkdir(parents=True, exist_ok=True)
        return client_folder / filename
    else:
        return base / filename


# Initialize directories on import
ensure_output_directories()