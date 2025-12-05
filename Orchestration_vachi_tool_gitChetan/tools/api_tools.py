"""
CrewAI Tool Wrappers for Vachi.ai APIs
These tools allow CrewAI agents to call Vachi.ai tool endpoints
"""

from crewai.tools import tool
import json
import logging
import os
from typing import Dict, Any
from api_clients.vachi_client import VachiAPIClient

logger = logging.getLogger(__name__)

# Initialize API client (singleton)
vachi_client = VachiAPIClient()


@tool("Execute Vachi.ai Tool")
def execute_vachi_tool(tool_id: str, parameters_json: str, files_json: str = "{}") -> str:
    """
    Execute any Vachi.ai tool via API.

    This is a universal tool executor that can call any Vachi.ai tool
    without needing to know its implementation details.

    Args:
        tool_id: The ID of the tool to execute from this list:
            - 'accufund_formatter': Format Excel files for Accufund
            - 'tracker_1099': Track vendors for 1099 tax reporting
            - 'directory_maker': Create formatted directories

        parameters_json: JSON string with tool parameters. Examples:
            - accufund_formatter: '{"format_type": "standard", "output_format": "excel"}'
            - tracker_1099: '{"action": "add", "tax_year": "2024"}'
            - directory_maker: '{"directory_type": "board", "output_format": "pdf"}'

        files_json: JSON string with file paths for upload. Format: '{"field_name": "/path/to/file"}'
            - accufund_formatter: '{"file": "/path/to/data.xlsx"}'
            - tracker_1099: '{"file": "/path/to/vendors.csv"}'
            - directory_maker: '{"file": "/path/to/contacts.xlsx"}'

    Returns:
        JSON string with execution result containing:
        - success: boolean
        - tool_id: tool identifier
        - result: tool-specific result data
        - error: error message (if failed)

    Examples:
        1. Format Accufund file:
           execute_vachi_tool(
               "accufund_formatter",
               '{"format_type": "standard"}',
               '{"file": "/tmp/gl_export.xlsx"}'
           )

        2. Track 1099 vendors (multi-step):
           # Step 1: Upload and add vendors
           execute_vachi_tool(
               "tracker_1099",
               '{"action": "add", "tax_year": "2024"}',
               '{"file": "/tmp/vendors.csv"}'
           )
           # Step 2: Classify vendors (use session_id from step 1)
           execute_vachi_tool(
               "tracker_1099",
               '{"action": "classify", "session_id": "abc123"}',
               '{}'
           )
           # Step 3: Generate report
           execute_vachi_tool(
               "tracker_1099",
               '{"action": "report", "session_id": "abc123"}',
               '{}'
           )

        3. Create directory:
           execute_vachi_tool(
               "directory_maker",
               '{"directory_type": "board", "output_format": "pdf"}',
               '{"file": "/tmp/board_members.xlsx"}'
           )
    """
    try:
        # Parse parameters
        params = json.loads(parameters_json)
        file_paths = json.loads(files_json)

        logger.info(f"🔧 Executing tool: {tool_id}")
        logger.info(f"📊 Parameters: {params}")
        logger.info(f"📁 Files: {list(file_paths.keys())}")

        # Validate tool exists
        tool_info = vachi_client.get_tool_info(tool_id)
        if not tool_info:
            return json.dumps({
                'success': False,
                'error': f'Unknown tool: {tool_id}',
                'available_tools': list(vachi_client.tools.keys())
            })

        # Call API
        result = vachi_client.execute_tool(
            tool_id=tool_id,
            params=params,
            files=file_paths if file_paths else None
        )

        return json.dumps(result, indent=2)

    except json.JSONDecodeError as e:
        logger.error(f"❌ JSON parse error: {e}")
        return json.dumps({
            'success': False,
            'tool_id': tool_id,
            'error': f'Invalid JSON format: {str(e)}',
            'error_type': 'json_error'
        })

    except Exception as e:
        logger.error(f"❌ Tool execution error: {e}", exc_info=True)
        return json.dumps({
            'success': False,
            'tool_id': tool_id,
            'error': str(e),
            'error_type': 'execution_error'
        })


@tool("Get Tool Information")
def get_tool_info(tool_id: str = "") -> str:
    """
    Get detailed information about Vachi.ai tools.

    Use this to understand what parameters a tool requires,
    what it returns, and see usage examples.

    Args:
        tool_id: The ID of the tool (leave empty to list all tools)
            Available tools:
            - 'accufund_formatter'
            - 'tracker_1099'
            - 'directory_maker'

    Returns:
        JSON string with tool information including:
        - description
        - required_params
        - optional_params
        - examples
        - workflow (for multi-step tools)

    Examples:
        # Get info about specific tool
        get_tool_info("tracker_1099")

        # List all available tools
        get_tool_info("")
    """
    try:
        if not tool_id:
            # List all tools
            all_tools = vachi_client.list_all_tools()

            summary = {
                'available_tools': len(all_tools),
                'tools': [
                    {
                        'id': t['id'],
                        'name': t['name'],
                        'description': t['description'],
                        'category': t['category']
                    }
                    for t in all_tools
                ]
            }

            return json.dumps(summary, indent=2)

        # Get specific tool info
        tool_info = vachi_client.get_tool_info(tool_id)

        if not tool_info:
            return json.dumps({
                'error': f'Tool not found: {tool_id}',
                'available_tools': list(vachi_client.tools.keys())
            })

        return json.dumps(tool_info, indent=2)

    except Exception as e:
        return json.dumps({'error': str(e)})


@tool("Check Tool Health")
def check_tool_health(tool_id: str = "") -> str:
    """
    Check if Vachi.ai tools are running and accessible.

    Args:
        tool_id: Specific tool to check (leave empty to check all)

    Returns:
        JSON string with health status

    Examples:
        # Check specific tool
        check_tool_health("accufund_formatter")

        # Check all tools
        check_tool_health("")
    """
    try:
        if not tool_id:
            # Check all tools
            health_status = vachi_client.health_check_all()

            return json.dumps({
                'timestamp': datetime.now().isoformat(),
                'tools': health_status,
                'all_healthy': all(health_status.values())
            }, indent=2)

        # Check specific tool
        is_healthy = vachi_client.health_check(tool_id)

        return json.dumps({
            'tool_id': tool_id,
            'status': 'healthy' if is_healthy else 'unhealthy',
            'timestamp': datetime.now().isoformat()
        }, indent=2)

    except Exception as e:
        return json.dumps({'error': str(e)})


# Helper function for datetime
from datetime import datetime