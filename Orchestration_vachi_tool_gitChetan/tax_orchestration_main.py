"""
Complete Tax Processing Orchestration with CrewAI
Unified workflow for both Tax Package and Engagement Letter generation
"""

import os
import sys
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any, Optional
from crewai import Task, Crew, LLM
from dotenv import load_dotenv

# Setup paths
CURRENT_DIR = Path(__file__).parent
sys.path.append(str(CURRENT_DIR))

from agents.tax_agents import (
    create_client_data_analyzer_agent,
    create_tax_package_generator_agent,
    create_engagement_letter_generator_agent,
    create_document_quality_reviewer_agent,
    create_workflow_coordinator_agent,
    create_package_assembler_agent
)

load_dotenv()
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class TaxProcessingOrchestrator:
    """
    Main orchestrator for tax processing workflows
    """

    def __init__(self, together_api_key: Optional[str] = None):
        api_key = together_api_key or os.getenv('TOGETHER_API_KEY')
        if not api_key:
            raise ValueError("TOGETHER_API_KEY not found")

        # Together AI configuration for production
        self.llm = LLM(
            model="together_ai/meta-llama/Meta-Llama-3.1-70B-Instruct-Turbo",
            api_key=api_key,
            temperature=0.1,
            max_tokens=4096,
            top_p=0.9
        )
        # if not api_key:
        #     raise ValueError("GEMINI_API_KEY not found")

        # self.llm = LLM(
        #     model="gemini/gemini-2.0-flash",
        #     api_key=api_key
        # )

        logger.info("Tax Processing Orchestrator initialized")

    def run_complete_workflow(
            self,
            workflow_type: str,
            client_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Run complete orchestrated workflow

        Args:
            workflow_type: 'tax_package', 'engagement_letters', or 'complete'
            client_data: Dict with all necessary client information

        Returns:
            Dict with workflow results and generated files
        """
        logger.info(f"=" * 70)
        logger.info(f"STARTING {workflow_type.upper()} WORKFLOW")
        logger.info(f"=" * 70)

        if workflow_type == 'tax_package':
            return self._run_tax_package_workflow(client_data)
        elif workflow_type == 'engagement_letters':
            return self._run_engagement_letter_workflow(client_data)
        elif workflow_type == 'complete':
            return self._run_complete_workflow(client_data)
        else:
            raise ValueError(f"Unknown workflow type: {workflow_type}")

    def _run_tax_package_workflow(self, client_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Run tax package generation workflow
        Now with DIRECT tool calling to ensure files are generated

        Required client_data fields:
        - client_name: str
        - excel_path: str (path to cover letter Excel)
        - draft_type: str ('Preliminary Draft', 'Revised Draft', 'Final Package')
        - tax_year: str
        - completion_date: str (YYYY-MM-DD)
        - form_paths: dict {'form_990': path, 'form_199': path, 'form_rrf1': path}
        - signature_path: str (optional, for final package)
        """
        logger.info("Initializing Tax Package workflow...")

        try:
            # Import the tool directly
            from tools.tax_tools import TaxPackageGeneratorTool

            # Create tool instance
            tool = TaxPackageGeneratorTool()

            logger.info("=" * 70)
            logger.info("STEP 1: VALIDATING INPUT DATA")
            logger.info("=" * 70)

            # Validate inputs
            client_name = client_data.get('client_name')
            excel_path = client_data.get('excel_path')
            draft_type = client_data.get('draft_type')
            tax_year = client_data.get('tax_year')
            completion_date = client_data.get('completion_date')
            form_paths = client_data.get('form_paths', {})
            signature_path = client_data.get('signature_path')

            if not client_name:
                raise ValueError("Client name is required")
            if not excel_path or not os.path.exists(excel_path):
                raise FileNotFoundError(f"Excel file not found: {excel_path}")

            logger.info(f"✓ Client: {client_name}")
            logger.info(f"✓ Excel file: {excel_path}")
            logger.info(f"✓ Draft type: {draft_type}")
            logger.info(f"✓ Tax year: {tax_year}")
            logger.info(f"✓ Completion date: {completion_date}")
            logger.info(f"✓ Forms to process: {len(form_paths)}")

            logger.info("\n" + "=" * 70)
            logger.info("STEP 2: GENERATING COVER LETTER")
            logger.info("=" * 70)

            # Generate cover letter
            cover_result = tool.generate_cover_letter(
                excel_path=excel_path,
                client_name=client_name,
                draft_type=draft_type,
                tax_year=tax_year,
                output_format='word'
            )

            logger.info("✓ Cover letter generated:")
            for format_type, path in cover_result['files'].items():
                logger.info(f"  • {format_type.upper()}: {path}")

            result = {
                'client_name': client_name,
                'files': {
                    'cover_letter': cover_result['files']
                }
            }

            # Process tax forms if provided
            if form_paths:
                logger.info("\n" + "=" * 70)
                logger.info("STEP 3: PROCESSING TAX FORMS")
                logger.info("=" * 70)

                forms_result = tool.process_tax_forms(
                    form_paths=form_paths,
                    client_name=client_name,
                    draft_type=draft_type,
                    completion_date=completion_date,
                    signature_path=signature_path
                )

                result['files']['tax_forms'] = forms_result['processed_forms']

                logger.info("✓ Tax forms processed:")
                for form_type, path in forms_result['processed_forms'].items():
                    logger.info(f"  • {form_type}: {path}")

            # Get the output directory from one of the files
            if cover_result['files']:
                first_file = list(cover_result['files'].values())[0]
                output_dir = os.path.dirname(first_file)

                # Open the folder
                import subprocess
                import platform

                if platform.system() == 'Windows':
                    os.startfile(output_dir)
                elif platform.system() == 'Darwin':
                    subprocess.run(['open', output_dir])
                else:
                    subprocess.run(['xdg-open', output_dir])

                logger.info(f"\n📁 Opened output folder: {output_dir}")

            logger.info("\n" + "=" * 70)
            logger.info("TAX PACKAGE WORKFLOW COMPLETE")
            logger.info("=" * 70)

            return {
                'workflow_type': 'tax_package',
                'client_name': client_name,
                'draft_type': draft_type,
                'result': result,
                'timestamp': datetime.now().isoformat(),
                'success': True
            }

        except Exception as e:
            logger.error(f"Error in tax package workflow: {e}", exc_info=True)

            logger.info("\n" + "=" * 70)
            logger.info("TAX PACKAGE WORKFLOW FAILED")
            logger.info("=" * 70)
            logger.error(f"Error: {str(e)}")

            return {
                'workflow_type': 'tax_package',
                'client_name': client_data.get('client_name'),
                'draft_type': client_data.get('draft_type'),
                'result': {'error': str(e)},
                'timestamp': datetime.now().isoformat(),
                'success': False
            }

    def _run_engagement_letter_workflow(self, client_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Run engagement letter generation workflow
        Now with DIRECT tool calling to ensure files are generated

        Required client_data fields:
        - excel_path: str (path to client data Excel)
        - client_type: str ('exempt_organization', 'individual', 'business')
        - firm_type: str ('harshwal' or 'bluearrow')
        - output_format: str ('word' or 'pdf')
        """
        logger.info("Initializing Engagement Letter workflow...")

        try:
            # Import the tool directly
            from tools.tax_tools import EngagementLetterGeneratorTool

            # Create tool instance
            tool = EngagementLetterGeneratorTool()

            logger.info("=" * 70)
            logger.info("STEP 1: VALIDATING INPUT DATA")
            logger.info("=" * 70)

            # Validate inputs
            excel_path = client_data.get('excel_path')
            client_type = client_data.get('client_type')
            firm_type = client_data.get('firm_type')
            output_format = client_data.get('output_format', 'word')

            if not excel_path or not os.path.exists(excel_path):
                raise FileNotFoundError(f"Excel file not found: {excel_path}")

            logger.info(f"✓ Excel file: {excel_path}")
            logger.info(f"✓ Client type: {client_type}")
            logger.info(f"✓ Firm: {firm_type}")
            logger.info(f"✓ Output format: {output_format}")

            logger.info("\n" + "=" * 70)
            logger.info("STEP 2: GENERATING ENGAGEMENT LETTERS")
            logger.info("=" * 70)

            # DIRECTLY call the tool - no agent decision making
            result = tool.generate_engagement_letters(
                excel_path=excel_path,
                client_type=client_type,
                firm_type=firm_type,
                output_format=output_format
            )

            logger.info("\n" + "=" * 70)
            logger.info("STEP 3: GENERATION COMPLETE")
            logger.info("=" * 70)

            # Log results
            logger.info(f"✓ Generated {len(result['generated_files'])} engagement letters")
            logger.info(f"✓ Output directory: {result['output_directory']}")
            logger.info(f"✓ Manifest: {result['manifest_path']}")

            logger.info("\nGenerated files:")
            for file_info in result['generated_files']:
                logger.info(f"  • {file_info['client_name']}: {file_info['path']}")

            # Open the output folder automatically
            import subprocess
            import platform
            output_dir = result['output_directory']

            if platform.system() == 'Windows':
                os.startfile(output_dir)
            elif platform.system() == 'Darwin':  # macOS
                subprocess.run(['open', output_dir])
            else:  # Linux
                subprocess.run(['xdg-open', output_dir])

            logger.info(f"\n📁 Opened output folder: {output_dir}")

            logger.info("\n" + "=" * 70)
            logger.info("ENGAGEMENT LETTER WORKFLOW COMPLETE")
            logger.info("=" * 70)

            return {
                'workflow_type': 'engagement_letters',
                'client_type': client_type,
                'firm_type': firm_type,
                'result': result,
                'output_directory': output_dir,
                'timestamp': datetime.now().isoformat(),
                'success': True
            }

        except Exception as e:
            logger.error(f"Error in engagement letter workflow: {e}", exc_info=True)

            logger.info("\n" + "=" * 70)
            logger.info("ENGAGEMENT LETTER WORKFLOW FAILED")
            logger.info("=" * 70)
            logger.error(f"Error: {str(e)}")

            return {
                'workflow_type': 'engagement_letters',
                'client_type': client_data.get('client_type'),
                'firm_type': client_data.get('firm_type'),
                'result': {'error': str(e)},
                'timestamp': datetime.now().isoformat(),
                'success': False
            }

    def _run_complete_workflow(self, client_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Run complete workflow with DIRECT tool calls
        No agents, no tasks, no orchestration - just sequential tool execution

        NOW SUPPORTS SEPARATE EXCEL FILES for tax package and engagement letters

        This generates everything needed for a client:
        - Tax package (forms + cover letter)
        - Engagement letter

        Required client_data fields:
        - client_name: str
        - tax_excel_path: str (for tax package) OR excel_path (fallback)
        - engagement_excel_path: str (for engagement letters) OR excel_path (fallback)
        - draft_type: str
        - tax_year: str
        - completion_date: str
        - form_paths: dict (optional)
        - signature_path: str (optional)
        - client_type: str
        - firm_type: str
        - output_format: str
        """
        logger.info("Initializing COMPLETE workflow (Direct Tool Calls)...")

        try:
            # Import both tools directly
            from tools.tax_tools import TaxPackageGeneratorTool, EngagementLetterGeneratorTool

            tax_tool = TaxPackageGeneratorTool()
            engagement_tool = EngagementLetterGeneratorTool()

            logger.info("=" * 70)
            logger.info("STEP 1: VALIDATING INPUT DATA")
            logger.info("=" * 70)

            # Validate inputs
            client_name = client_data.get('client_name')

            # UPDATED: Support separate Excel files
            # Try tax_excel_path first, fallback to excel_path
            tax_excel_path = client_data.get('tax_excel_path') or client_data.get('excel_path')
            # Try engagement_excel_path first, fallback to excel_path
            engagement_excel_path = client_data.get('engagement_excel_path') or client_data.get('excel_path')

            draft_type = client_data.get('draft_type')
            tax_year = client_data.get('tax_year')
            completion_date = client_data.get('completion_date')
            form_paths = client_data.get('form_paths', {})
            signature_path = client_data.get('signature_path')

            client_type = client_data.get('client_type')
            firm_type = client_data.get('firm_type')
            output_format = client_data.get('output_format', 'word')

            if not client_name:
                raise ValueError("Client name is required")
            if not tax_excel_path or not os.path.exists(tax_excel_path):
                raise FileNotFoundError(f"Tax package Excel file not found: {tax_excel_path}")
            if not engagement_excel_path or not os.path.exists(engagement_excel_path):
                raise FileNotFoundError(f"Engagement letter Excel file not found: {engagement_excel_path}")

            logger.info(f"✓ Client: {client_name}")
            logger.info(f"✓ Tax Package Excel: {tax_excel_path}")
            logger.info(f"✓ Engagement Letter Excel: {engagement_excel_path}")
            logger.info(f"✓ Draft type: {draft_type}")
            logger.info(f"✓ Tax year: {tax_year}")
            logger.info(f"✓ Client type: {client_type}")
            logger.info(f"✓ Firm: {firm_type}")

            # =================================================================
            # STEP 2: Generate Tax Package
            # =================================================================
            logger.info("\n" + "=" * 70)
            logger.info("STEP 2: GENERATING TAX PACKAGE")
            logger.info("=" * 70)

            # Generate cover letter - USES TAX EXCEL
            cover_result = tax_tool.generate_cover_letter(
                excel_path=tax_excel_path,  # UPDATED: Use tax-specific Excel
                client_name=client_name,
                draft_type=draft_type,
                tax_year=tax_year,
                output_format='word'
            )

            logger.info("✓ Tax package cover letter generated:")
            for format_type, path in cover_result['files'].items():
                logger.info(f"  • {format_type.upper()}: {path}")

            result = {
                'client_name': client_name,
                'files': {
                    'tax_package': {
                        'cover_letter': cover_result['files']
                    }
                }
            }

            # Process tax forms if provided
            if form_paths:
                logger.info("\n" + "=" * 70)
                logger.info("STEP 3: PROCESSING TAX FORMS")
                logger.info("=" * 70)

                forms_result = tax_tool.process_tax_forms(
                    form_paths=form_paths,
                    client_name=client_name,
                    draft_type=draft_type,
                    completion_date=completion_date,
                    signature_path=signature_path
                )

                result['files']['tax_package']['tax_forms'] = forms_result['processed_forms']

                logger.info("✓ Tax forms processed:")
                for form_type, path in forms_result['processed_forms'].items():
                    logger.info(f"  • {form_type}: {path}")

            # =================================================================
            # STEP 4: Generate Engagement Letter
            # =================================================================
            logger.info("\n" + "=" * 70)
            logger.info("STEP 4: GENERATING ENGAGEMENT LETTER")
            logger.info("=" * 70)

            # ACTUALLY CALLS THE TOOL - USES ENGAGEMENT EXCEL
            engagement_result = engagement_tool.generate_engagement_letters(
                excel_path=engagement_excel_path,  # UPDATED: Use engagement-specific Excel
                client_type=client_type,
                firm_type=firm_type,
                output_format=output_format
            )

            logger.info(f"✓ Generated {len(engagement_result['generated_files'])} engagement letter(s)")
            logger.info(f"✓ Output directory: {engagement_result['output_directory']}")

            for file_info in engagement_result['generated_files']:
                logger.info(f"  • {file_info['client_name']}: {file_info['path']}")

            result['files']['engagement_letters'] = {
                'output_directory': engagement_result['output_directory'],
                'files': engagement_result['generated_files'],
                'manifest': engagement_result['manifest_path']
            }

            # =================================================================
            # STEP 5: Open Output Folders
            # =================================================================
            logger.info("\n" + "=" * 70)
            logger.info("STEP 5: OPENING OUTPUT FOLDERS")
            logger.info("=" * 70)

            import subprocess
            import platform

            # Open tax package folder
            if cover_result['files']:
                first_file = list(cover_result['files'].values())[0]
                tax_package_dir = os.path.dirname(first_file)

                if platform.system() == 'Windows':
                    os.startfile(tax_package_dir)
                elif platform.system() == 'Darwin':
                    subprocess.run(['open', tax_package_dir])
                else:
                    subprocess.run(['xdg-open', tax_package_dir])

                logger.info(f"✓ Opened tax package folder: {tax_package_dir}")

            # Open engagement letter folder
            engagement_dir = engagement_result['output_directory']
            if platform.system() == 'Windows':
                os.startfile(engagement_dir)
            elif platform.system() == 'Darwin':
                subprocess.run(['open', engagement_dir])
            else:
                subprocess.run(['xdg-open', engagement_dir])

            logger.info(f"✓ Opened engagement letter folder: {engagement_dir}")

            # =================================================================
            # FINAL SUMMARY
            # =================================================================
            logger.info("\n" + "=" * 70)
            logger.info("COMPLETE WORKFLOW FINISHED SUCCESSFULLY")
            logger.info("=" * 70)

            tax_files_count = len(cover_result['files']) + len(form_paths)
            engagement_files_count = len(engagement_result['generated_files'])
            total_files = tax_files_count + engagement_files_count

            logger.info(f"✓ Tax Package Files: {tax_files_count}")
            logger.info(f"✓ Engagement Letters: {engagement_files_count}")
            logger.info(f"✓ Total Files Generated: {total_files}")
            logger.info("=" * 70)

            return {
                'workflow_type': 'complete',
                'client_name': client_name,
                'draft_type': draft_type,
                'result': result,
                'summary': {
                    'tax_package_files': tax_files_count,
                    'engagement_letters': engagement_files_count,
                    'total_files': total_files
                },
                'timestamp': datetime.now().isoformat(),
                'success': True
            }

        except Exception as e:
            logger.error(f"Error in complete workflow: {e}", exc_info=True)

            logger.info("\n" + "=" * 70)
            logger.info("COMPLETE WORKFLOW FAILED")
            logger.info("=" * 70)
            logger.error(f"Error: {str(e)}")

            return {
                'workflow_type': 'complete',
                'client_name': client_data.get('client_name'),
                'draft_type': client_data.get('draft_type'),
                'result': {'error': str(e)},
                'timestamp': datetime.now().isoformat(),
                'success': False
            }


# =============================================================================
# Example Usage Functions
# =============================================================================

def example_tax_package():
    """Example: Generate tax package only"""
    orchestrator = TaxProcessingOrchestrator()

    client_data = {
        'client_name': 'Sample Nonprofit Organization, Inc.',
        'excel_path': '/path/to/cover_letter_data.xlsx',
        'draft_type': 'Preliminary Draft',
        'tax_year': '2024',
        'completion_date': '2025-01-15',
        'form_paths': {
            'form_990': '/path/to/form_990.pdf',
            'form_199': '/path/to/form_199.pdf',
            'form_rrf1': '/path/to/form_rrf1.pdf'
        }
    }

    result = orchestrator.run_complete_workflow('tax_package', client_data)
    return result


def example_engagement_letters():
    """Example: Generate engagement letters only"""
    orchestrator = TaxProcessingOrchestrator()

    client_data = {
        'excel_path': '/path/to/clients.xlsx',
        'client_type': 'exempt_organization',
        'firm_type': 'harshwal',
        'output_format': 'word'
    }

    result = orchestrator.run_complete_workflow('engagement_letters', client_data)
    return result


def example_complete_workflow():
    """Example: Generate everything for a client - NOW WITH SEPARATE EXCEL FILES"""
    orchestrator = TaxProcessingOrchestrator()

    client_data = {
        'client_name': 'Sample Nonprofit Organization, Inc.',

        # UPDATED: Separate Excel files for different purposes
        'tax_excel_path': '/path/to/cover_letter_data.xlsx',  # Tax package data
        'engagement_excel_path': '/path/to/client_data.xlsx',  # Client data for engagement letters

        # Tax package data
        'draft_type': 'Final Package',
        'tax_year': '2024',
        'completion_date': '2025-01-15',
        'form_paths': {
            'form_990': '/path/to/form_990.pdf',
            'form_199': '/path/to/form_199.pdf',
            'form_rrf1': '/path/to/form_rrf1.pdf'
        },
        'signature_path': '/path/to/signature.png',

        # Engagement letter data
        'client_type': 'exempt_organization',
        'firm_type': 'harshwal',
        'output_format': 'pdf'
    }

    result = orchestrator.run_complete_workflow('complete', client_data)
    return result


if __name__ == "__main__":
    # Test with simple example
    print("\n" + "=" * 70)
    print("TAX PROCESSING ORCHESTRATION SYSTEM")
    print("=" * 70)
    print("\nAvailable workflows:")
    print("1. Tax Package Only")
    print("2. Engagement Letters Only")
    print("3. Complete Workflow (Both)")
    print("\nModify the example functions above with your actual file paths")
    print("=" * 70)