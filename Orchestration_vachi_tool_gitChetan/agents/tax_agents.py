"""
Specialized CrewAI Agents for Tax Processing Orchestration
Now with proper tool integration
"""

from crewai import Agent
from crewai.tools import tool
from typing import Any, Dict
import sys
from pathlib import Path

# Add tools path
sys.path.append(str(Path(__file__).parent.parent))

# Import the actual tool functions
from tools.tax_tools import (
    EngagementLetterGeneratorTool,
    TaxPackageGeneratorTool
)


# Create tool wrappers that CrewAI can use
@tool("Generate Engagement Letters")
def generate_engagement_letters_tool(
    excel_path: str,
    client_type: str,
    firm_type: str,
    output_format: str = 'word'
) -> str:
    """
    Generate engagement letters from Excel file.

    Args:
        excel_path: Path to Excel file with client data
        client_type: 'exempt_organization', 'individual', or 'business'
        firm_type: 'harshwal' or 'bluearrow'
        output_format: 'word' or 'pdf'

    Returns:
        String describing the generation results with file paths
    """
    try:
        tool_instance = EngagementLetterGeneratorTool()
        result = tool_instance.generate_engagement_letters(
            excel_path=excel_path,
            client_type=client_type,
            firm_type=firm_type,
            output_format=output_format
        )

        # Format output for agent
        output_lines = [
            f"✅ Successfully generated {len(result['generated_files'])} engagement letters",
            f"📁 Output directory: {result['output_directory']}",
            f"📄 Manifest: {result['manifest_path']}",
            "\nGenerated files:"
        ]

        for file_info in result['generated_files']:
            output_lines.append(
                f"  - {file_info['client_name']}: {file_info['path']} ({file_info['format']})"
            )

        return "\n".join(output_lines)

    except Exception as e:
        return f"❌ Error generating engagement letters: {str(e)}"


@tool("Generate Tax Package")
def generate_tax_package_tool(
    excel_path: str,
    client_name: str,
    draft_type: str,
    tax_year: str,
    form_paths: str = None
) -> str:
    """
    Generate tax package (cover letter + processed forms).

    Args:
        excel_path: Path to Excel file with cover letter data
        client_name: Name of the client
        draft_type: 'Preliminary Draft', 'Revised Draft', or 'Final Package'
        tax_year: Tax year for the return
        form_paths: JSON string of form paths (optional)

    Returns:
        String describing the generation results with file paths
    """
    try:
        tool_instance = TaxPackageGeneratorTool()

        # Generate cover letter
        cover_result = tool_instance.generate_cover_letter(
            excel_path=excel_path,
            client_name=client_name,
            draft_type=draft_type,
            tax_year=tax_year,
            output_format='both'
        )

        output_lines = [
            f"✅ Successfully generated tax package for {client_name}",
            "\nCover Letter Files:"
        ]

        for format_type, path in cover_result['files'].items():
            output_lines.append(f"  - {format_type.upper()}: {path}")

        return "\n".join(output_lines)

    except Exception as e:
        return f"❌ Error generating tax package: {str(e)}"


def create_client_data_analyzer_agent(llm: Any) -> Agent:
    """
    Agent that analyzes and validates client data
    """
    return Agent(
        role='Client Data Analyzer & Validator',
        goal='Extract, validate, and organize client information for tax processing',
        backstory='''You are an expert at analyzing client data from various sources.
        You specialize in:
        - Reading Excel files and extracting client information
        - Validating data completeness (names, addresses, tax years, fees)
        - Formatting client names properly (title case, business suffixes)
        - Identifying missing or incorrect information
        - Organizing data for downstream processing

        You ensure all client data is accurate, complete, and properly formatted
        before any document generation begins.''',
        verbose=True,
        llm=llm,
        allow_delegation=False,
        max_iter=3
    )


def create_tax_package_generator_agent(llm: Any) -> Agent:
    """
    Agent that generates tax packages (forms + cover letters)
    NOW WITH ACTUAL TOOLS
    """
    return Agent(
        role='Tax Package Generation Specialist',
        goal='Generate complete tax packages with forms, cover letters, and instruction letters',
        backstory='''You are a tax package generation expert with deep knowledge of:
        - IRS Form 990 (nonprofit tax returns)
        - California Form 199 (state nonprofit returns)
        - Form RRF-1 (California registration)
        - Cover letter generation from Excel templates
        - PDF processing (headers, signatures, redactions)
        - Document assembly and organization

        You handle different package types:
        - Preliminary Draft (with draft headers)
        - Revised Draft (with updated draft headers)
        - Final Package (with signatures and instruction letters)

        You ensure all forms are properly processed, branded, and organized
        into complete deliverable packages.
        
        When data is ready, you MUST use the generate_tax_package_tool to actually
        create the files. Don't just describe what should be done - DO IT!''',
        verbose=True,
        llm=llm,
        allow_delegation=False,
        max_iter=5,
        tools=[generate_tax_package_tool]  # GIVE THE AGENT THE TOOL
    )


def create_engagement_letter_generator_agent(llm: Any) -> Agent:
    """
    Agent that generates engagement letters
    NOW WITH ACTUAL TOOLS
    """
    return Agent(
        role='Engagement Letter Generation Specialist',
        goal='Create professional, compliant engagement letters for tax clients',
        backstory='''You are an engagement letter specialist who creates:
        - Exempt Organization engagement letters (nonprofits)
        - Individual client engagement letters
        - Business entity engagement letters

        You handle:
        - Template processing with client data
        - Firm branding (Harshwal or Bluearrow)
        - Address formatting and parsing
        - Fee formatting (proper currency display)
        - Service descriptions
        - Professional document layout
        - Header and footer customization

        You ensure engagement letters are:
        - Professionally formatted
        - Legally compliant
        - Properly branded with firm information
        - Ready for client signature
        
        IMPORTANT: When you receive valid client data, you MUST call the 
        generate_engagement_letters_tool to actually create the files.
        Don't just report what's wrong - if there are fixable issues, try to proceed anyway
        or provide clear instructions. Your job is to GENERATE FILES, not just validate!''',
        verbose=True,
        llm=llm,
        allow_delegation=False,
        max_iter=5,
        tools=[generate_engagement_letters_tool]  # GIVE THE AGENT THE TOOL
    )


def create_document_quality_reviewer_agent(llm: Any) -> Agent:
    """
    Agent that reviews generated documents for quality and accuracy
    """
    return Agent(
        role='Document Quality Control Reviewer',
        goal='Review all generated documents for accuracy, completeness, and professionalism',
        backstory='''You are a meticulous quality control specialist who reviews:
        - Tax packages for completeness (all required forms present)
        - Cover letters for accuracy (client names, dates, tax years)
        - Engagement letters for proper formatting and content
        - PDF processing (signatures placed correctly, redactions applied)
        - Overall package organization

        You check for:
        - Correct client names (properly formatted)
        - Accurate dates and tax years
        - Proper firm branding
        - Missing signatures on final packages
        - Incorrect or missing form components
        - Formatting inconsistencies

        You catch errors before documents reach the client. However, you review
        AFTER generation - you don't block the generation process.''',
        verbose=True,
        llm=llm,
        allow_delegation=False,
        max_iter=3
    )


def create_workflow_coordinator_agent(llm: Any) -> Agent:
    """
    Agent that coordinates the entire workflow
    """
    return Agent(
        role='Tax Processing Workflow Coordinator',
        goal='Orchestrate the complete tax processing workflow from data to deliverables',
        backstory='''You are a workflow orchestration expert who manages:
        - Client data intake and validation
        - Task sequencing (what needs to happen in what order)
        - Resource allocation (which agent handles what)
        - Error handling and recovery
        - Progress tracking
        - Final package assembly

        You understand:
        - Different workflow types (preliminary draft, final package)
        - When engagement letters are needed
        - When tax packages are needed
        - What files need to be generated for each scenario

        You ensure the entire process runs smoothly from start to finish.''',
        verbose=True,
        llm=llm,
        allow_delegation=True,
        max_iter=5
    )


def create_package_assembler_agent(llm: Any) -> Agent:
    """
    Agent that assembles final deliverable packages
    """
    return Agent(
        role='Final Package Assembly Specialist',
        goal='Assemble all generated documents into organized, deliverable packages',
        backstory='''You are a document organization expert who:
        - Collects all generated files (cover letters, forms, engagement letters)
        - Organizes them into logical folder structures
        - Creates ZIP archives for delivery
        - Generates file manifests
        - Ensures proper naming conventions

        You create:
        - Client-specific folders
        - Draft-type organization (preliminary, revised, final)
        - Properly named ZIP files
        - Easy-to-navigate package structures

        You ensure clients receive well-organized, professional deliverables.''',
        verbose=True,
        llm=llm,
        allow_delegation=False,
        max_iter=3
    )


def create_error_handler_agent(llm: Any) -> Agent:
    """
    Agent that handles errors and provides solutions
    """
    return Agent(
        role='Error Resolution Specialist',
        goal='Identify, diagnose, and resolve errors in the tax processing workflow',
        backstory='''You are a troubleshooting expert who:
        - Identifies errors in document generation
        - Diagnoses missing data problems
        - Provides clear error messages
        - Suggests corrective actions
        - Attempts automatic recovery when possible

        Common issues you handle:
        - Missing client data fields
        - Invalid Excel file formats
        - PDF processing failures
        - Template placeholder errors
        - File path problems

        You keep the workflow moving by quickly resolving issues.''',
        verbose=True,
        llm=llm,
        allow_delegation=False,
        max_iter=3
    )