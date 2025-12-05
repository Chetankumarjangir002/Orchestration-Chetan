"""
AUTONOMOUS DOCUMENT GENERATION CREW - INTEGRATED WITH EXISTING TOOLS
====================================================================
This version properly integrates with your existing FinalDocumentProcessor
and uses the established workflow patterns.
"""

import os
import sys
import json
import logging
from typing import Dict, Any, Optional
from pathlib import Path
from datetime import datetime
from crewai import Agent, Task, Crew, Process, LLM
from crewai.tools import tool

# Add project root to path
PROJECT_ROOT = Path(__file__).resolve().parent
if (PROJECT_ROOT / 'flask_tax_app').exists():
    PROJECT_ROOT = PROJECT_ROOT  # Already at project root
sys.path.insert(0, str(PROJECT_ROOT))

# Import the REAL tool
from tools.tax_tools import EngagementLetterGeneratorTool

logger = logging.getLogger(__name__)


# =============================================================================
# TOOLS - Wrappers for CrewAI
# =============================================================================

@tool("Generate Engagement Letters from Excel")
def generate_engagement_letters_from_excel(
    excel_path: str,
    client_type: str,
    firm_type: str,
    output_format: str = 'word'
) -> str:
    """
    Generate engagement letters using the REAL production tool.

    This tool uses FinalDocumentProcessor with all sophisticated features:
    - {{placeholder}} replacement
    - Firm branding
    - Logo insertion
    - Footer with hyperlinks
    - Header with client name
    - Professional formatting

    Args:
        excel_path: Path to Excel file with client data
        client_type: 'exempt_organization', 'individual', or 'business'
        firm_type: 'harshwal' or 'bluearrow'
        output_format: 'word' or 'pdf'

    Returns:
        JSON string with generation results
    """
    try:
        logger.info("=" * 70)
        logger.info("🤖 AUTONOMOUS AGENT CALLING PRODUCTION TOOL")
        logger.info("=" * 70)
        logger.info(f"Excel: {excel_path}")
        logger.info(f"Client Type: {client_type}")
        logger.info(f"Firm: {firm_type}")
        logger.info(f"Format: {output_format}")

        # Call the REAL tool
        tool_instance = EngagementLetterGeneratorTool()
        result = tool_instance.generate_engagement_letters(
            excel_path=excel_path,
            client_type=client_type,
            firm_type=firm_type,
            output_format=output_format
        )

        # CRITICAL: Ensure success field is present
        # Success = has generated files AND no errors
        has_files = bool(result.get('generated_files', []))
        has_errors = bool(result.get('errors', []))

        if 'success' not in result:
            result['success'] = has_files and not has_errors

        logger.info("=" * 70)
        logger.info("✅ PRODUCTION TOOL COMPLETED")
        logger.info(f"Success: {result['success']}")
        logger.info(f"Files: {len(result.get('generated_files', []))}")
        logger.info("=" * 70)

        # Return as JSON string for agent
        return json.dumps(result, indent=2)

    except Exception as e:
        error_result = {
            'success': False,
            'error': str(e),
            'generated_files': [],
            'errors': [str(e)]
        }
        logger.error(f"❌ Error: {e}", exc_info=True)
        return json.dumps(error_result, indent=2)


# =============================================================================
# AGENTS
# =============================================================================

class AutonomousDocumentCrew:
    """
    Autonomous crew that delegates to REAL production tools
    """

    def __init__(self, together_api_key: Optional[str] = None):
        api_key = together_api_key or os.getenv('TOGETHER_API_KEY')
        if not api_key:
            raise ValueError("TOGETHER_API_KEY not found")

        self.llm = LLM(
            model="together_ai/meta-llama/Meta-Llama-3.1-70B-Instruct-Turbo",
            # model="together_ai/meta-llama/Llama-3.3-70B-Instruct-Turbo"

            api_key=api_key,
            temperature=0.1,
            max_tokens=4096
        )

        logger.info("✅ Autonomous Document Crew initialized (PRODUCTION TOOL MODE)")

    def _create_document_generator_agent(self) -> Agent:
        """
        Agent that calls the production engagement letter tool
        """
        return Agent(
            role='Document Generation Coordinator',
            goal='Generate engagement letters by calling the production document generation tool',
            backstory="""You are a document generation coordinator who delegates work to 
            the production document generation system.
            
            CRITICAL INSTRUCTIONS:
            1. You have access to generate_engagement_letters_from_excel tool
            2. This tool uses FinalDocumentProcessor - the REAL production system
            3. When asked to generate engagement letters, you MUST:
               - Call generate_engagement_letters_from_excel with correct parameters
               - Wait for the tool to complete
               - Parse the JSON result
               - Report back the success/failure
            
            DO NOT attempt to generate documents yourself.
            DO NOT create your own content.
            ALWAYS delegate to the production tool.
            
            The tool handles:
            - Excel reading and validation
            - Template processing with {{placeholders}}
            - Firm branding (logos, footers, signatures)
            - Professional formatting
            - PDF conversion (if requested)
            - File organization
            
            Your job is COORDINATION, not generation.""",
            llm=self.llm,
            verbose=True,
            allow_delegation=False,
            tools=[generate_engagement_letters_from_excel]
        )

    def generate_engagement_letters(
        self,
        excel_path: str,
        client_type: str = 'exempt_organization',
        firm_type: str = 'harshwal',
        output_format: str = 'word'
    ) -> Dict[str, Any]:
        """
        Generate engagement letters using autonomous crew + production tools
        """
        try:
            logger.info("=" * 70)
            logger.info("🚀 AUTONOMOUS CREW - ENGAGEMENT LETTER GENERATION")
            logger.info("=" * 70)
            logger.info(f"📁 Excel: {excel_path}")
            logger.info(f"📋 Client Type: {client_type}")
            logger.info(f"🏢 Firm: {firm_type}")
            logger.info(f"📄 Format: {output_format}")
            logger.info("=" * 70)

            # Verify Excel file exists
            if not os.path.exists(excel_path):
                error_msg = f"Excel file not found: {excel_path}"
                logger.error(f"❌ {error_msg}")
                return {
                    'success': False,
                    'error': error_msg,
                    'generated_files': [],
                    'errors': [error_msg]
                }

            # Create agent
            generator_agent = self._create_document_generator_agent()

            # Create task
            task = Task(
                description=f"""Generate engagement letters using the production tool.

PARAMETERS:
- Excel file: {excel_path}
- Client type: {client_type}
- Firm: {firm_type}
- Output format: {output_format}

INSTRUCTIONS:
1. Call generate_engagement_letters_from_excel with these exact parameters
2. Wait for the tool to complete
3. Parse the JSON result
4. Return the result

DO NOT generate content yourself.
ONLY coordinate with the production tool.""",
                agent=generator_agent,
                expected_output="JSON result from production tool with generated files"
            )

            # Run crew
            crew = Crew(
                agents=[generator_agent],
                tasks=[task],
                process=Process.sequential,
                verbose=True
            )

            logger.info("\n🤖 Starting autonomous crew execution...")
            result = crew.kickoff()

            logger.info("\n✅ Crew execution complete")
            logger.info("=" * 70)

            # Parse result from CrewOutput
            try:
                # CrewAI returns a CrewOutput object, get the raw string
                if hasattr(result, 'raw'):
                    result_str = result.raw
                elif hasattr(result, 'pydantic'):
                    result_str = str(result.pydantic)
                else:
                    result_str = str(result)

                # Parse JSON
                result_dict = json.loads(result_str)

                # CRITICAL: Ensure success field is present
                has_files = bool(result_dict.get('generated_files', []))
                has_errors = bool(result_dict.get('errors', []))

                if 'success' not in result_dict:
                    result_dict['success'] = has_files and not has_errors

                # Add metadata
                final_result = {
                    **result_dict,
                    'workflow_type': 'autonomous_engagement_letters',
                    'execution_method': 'production_tool',
                    'timestamp': datetime.now().isoformat()
                }

                logger.info(f"Final success: {final_result.get('success')}")
                logger.info(f"Files generated: {len(final_result.get('generated_files', []))}")

                return final_result

            except (json.JSONDecodeError, AttributeError) as e:
                logger.warning(f"Could not parse result: {e}, returning error")
                return {
                    'success': False,
                    'error': f'Could not parse crew result: {str(e)}',
                    'raw_result': str(result),
                    'generated_files': [],
                    'errors': [f'Parse error: {str(e)}']
                }

        except Exception as e:
            logger.error(f"❌ Error in autonomous crew: {e}", exc_info=True)
            return {
                'success': False,
                'error': str(e),
                'generated_files': [],
                'errors': [str(e)]
            }