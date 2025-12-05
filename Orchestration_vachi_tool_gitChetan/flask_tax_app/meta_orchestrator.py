"""
META-ORCHESTRATOR - ENHANCED WITH GL COMPARISON + CAPITAL OUTLAY TOOLS
FIXED: Preserves raw tool output containing file data (base64, download URLs)
"""

import os
import json
import logging
import re
from typing import Dict, Any, Optional
from datetime import datetime
from pathlib import Path
import time

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)


class MetaOrchestrator:
    """
    Enhanced meta-orchestrator with API tool integration
    FIXED: Preserves raw tool results with file data (base64, downloads)
    """

    def __init__(self, together_api_key: Optional[str] = None):
        self.together_api_key = together_api_key or os.getenv('TOGETHER_API_KEY')

        if not self.together_api_key:
            raise ValueError("TOGETHER_API_KEY is required")

        # Initialize orchestrators (lazy loading)
        self._intelligent_orchestrator = None
        self._tax_orchestrator = None
        self._autonomous_crew = None
        self._api_client = None

        # ✅ NEW: Store raw tool results to prevent CrewAI summarization loss
        self._last_tool_result = None
        self._last_tool_id = None

        # Import LLM for decision-making crew
        from crewai import LLM
        self.llm = LLM(
            model="together_ai/meta-llama/Meta-Llama-3.1-70B-Instruct-Turbo",
            # model="together_ai/meta-llama/Llama-3.3-70B-Instruct-Turbo",
            api_key=self.together_api_key,
            temperature=0.1
        )

        logger.info("✅ Meta-Orchestrator initialized with Together AI")
        logger.info(f"🤖 Using Together AI model: together_ai/meta-llama/Meta-Llama-3.1-70B-Instruct-Turbo")

        # Check API tools availability
        self._check_api_tools()

    def _check_api_tools(self):
        """Check if API tools are available"""
        try:
            from api_clients.vachi_client import VachiAPIClient
            self._api_client = VachiAPIClient()
            health = self._api_client.health_check_all()

            healthy_count = sum(1 for h in health.values() if h)
            total_count = len(health)

            logger.info(f"🔧 API Tools: {healthy_count}/{total_count} healthy")
            for tool_id, is_healthy in health.items():
                status = "✅" if is_healthy else "❌"
                logger.info(f"  {status} {tool_id}")

        except Exception as e:
            logger.warning(f"⚠️ API tools check failed: {e}")
            logger.warning("⚠️ API tools will not be available!")
            self._api_client = None

    @property
    def intelligent_orchestrator(self):
        """Lazy load intelligent orchestrator"""
        if self._intelligent_orchestrator is None:
            from intelligent_orchestrator import IntelligentOrchestrator
            self._intelligent_orchestrator = IntelligentOrchestrator(self.together_api_key)
        return self._intelligent_orchestrator

    @property
    def tax_orchestrator(self):
        """Lazy load tax orchestrator"""
        if self._tax_orchestrator is None:
            from tax_orchestration_main import TaxProcessingOrchestrator
            self._tax_orchestrator = TaxProcessingOrchestrator(self.together_api_key)
        return self._tax_orchestrator

    @property
    def autonomous_crew(self):
        """Lazy load autonomous crew"""
        if self._autonomous_crew is None:
            from autonomous_document_crew import AutonomousDocumentCrew
            self._autonomous_crew = AutonomousDocumentCrew(self.together_api_key)
        return self._autonomous_crew

    def process_request(
        self,
        prompt: str,
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Main entry point - decides between conversation, template workflow, autonomous workflow, or API tools
        """
        logger.info("=" * 70)
        logger.info("META-ORCHESTRATOR: ANALYZING REQUEST")
        logger.info("=" * 70)
        logger.info(f"Prompt: {prompt}")
        logger.info(f"Context keys: {list(context.keys())}")

        # ✅ Reset stored tool result at start of each request
        self._last_tool_result = None
        self._last_tool_id = None

        # Extract context
        excel_path = context.get('excel_path')
        client_type = context.get('client_type', 'exempt_organization')
        firm_type = context.get('firm_type', 'harshwal')

        logger.info("")
        logger.info("📊 Extracted context:")
        logger.info(f"  Excel: {excel_path}")
        logger.info(f"  Client Type: {client_type}")
        logger.info(f"  Firm Type: {firm_type}")

        # Create decision-making crew
        logger.info("🚀 Starting decision-making process...")

        from crewai import Agent, Task, Crew, Process
        from crewai.tools import tool

        # Store excel_path for use in tool functions
        self.excel_path = excel_path

        # Reference to self for storing results in nested functions
        orchestrator_self = self

        # ========================================================================
        # TOOL 1: Template Workflow
        # ========================================================================
        @tool("Execute Template Workflow")
        def execute_template_workflow(prompt: str, context_json: str) -> str:
            """
            Execute template-based workflow for standard document generation.
            Supports: tax packages, engagement letters, all workflows.
            Fast, consistent, production-quality output.
            """
            try:
                context_dict = json.loads(context_json)
                merged_context = {**context, **context_dict}
                result = orchestrator_self._execute_template_workflow(prompt, merged_context)
                
                # ✅ Store raw result for later retrieval
                orchestrator_self._last_tool_result = result
                orchestrator_self._last_tool_id = 'template_workflow'
                logger.info("📦 Stored template workflow result for later retrieval")
                
                return json.dumps(result)
            except Exception as e:
                return json.dumps({'success': False, 'error': str(e)})

        # ========================================================================
        # TOOL 2: Autonomous Workflow
        # ========================================================================
        @tool("Execute Autonomous Workflow")
        def execute_autonomous_workflow(
            client_type: str,
            firm_type: str
        ) -> str:
            """
            Execute autonomous AI-powered workflow for personalized engagement letters.
            ONLY for engagement letters. Uses production tools with AI coordination.
            """
            try:
                excel_path = context.get('excel_path')
                if not excel_path:
                    return json.dumps({
                        'success': False,
                        'error': 'No Excel file uploaded. Please upload an Excel file first.',
                        'generated_files': [],
                        'errors': ['No Excel file uploaded']
                    })

                result = orchestrator_self._execute_autonomous_workflow(excel_path, client_type, firm_type)
                
                # ✅ Store raw result for later retrieval
                orchestrator_self._last_tool_result = result
                orchestrator_self._last_tool_id = 'autonomous_workflow'
                logger.info("📦 Stored autonomous workflow result for later retrieval")
                
                return json.dumps(result)
            except Exception as e:
                return json.dumps({
                    'success': False,
                    'error': str(e),
                    'generated_files': [],
                    'errors': [str(e)]
                })

        # ========================================================================
        # TOOL 3: Vachi.ai API Tools (FIXED - PRESERVES RAW OUTPUT)
        # ========================================================================
        @tool("Execute Vachi API Tool")
        def execute_vachi_api_tool(api_tool: str, **kwargs) -> str:
            """
            Execute Vachi.ai API tools for specialized accounting and audit tasks.

            REQUIRED PARAMETER:
            - api_tool: Tool identifier (accufund_formatter, tracker_1099, directory_maker, gl_comparison, capital_outlay)

            USAGE EXAMPLES:
            - Accufund: execute_vachi_api_tool(api_tool="accufund_formatter")
            - 1099 Add: execute_vachi_api_tool(api_tool="tracker_1099", action="add")
            - 1099 Classify: execute_vachi_api_tool(api_tool="tracker_1099", action="classify")
            - 1099 Report: execute_vachi_api_tool(api_tool="tracker_1099", action="report")
            - Directory: execute_vachi_api_tool(api_tool="directory_maker")
            - GL Comparison: execute_vachi_api_tool(api_tool="gl_comparison", ap_file="...", gl_file="...")
            - Capital Outlay: execute_vachi_api_tool(api_tool="capital_outlay")

            All optional parameters are handled automatically with smart defaults.
            The tool will auto-use uploaded Excel files when appropriate.
            """
            try:
                if orchestrator_self._api_client is None:
                    return json.dumps({
                        'success': False,
                        'error': 'API tools not available. Check if tool services are running on their ports.',
                        'error_type': 'api_unavailable'
                    })

                # Extract optional parameters from kwargs
                action = kwargs.get('action')
                vendor_name = kwargs.get('vendor_name')
                tax_year = kwargs.get('tax_year')
                classification = kwargs.get('classification')
                format_type = kwargs.get('format')
                directory_type = kwargs.get('directory_type')
                ap_file = kwargs.get('ap_file')
                gl_file = kwargs.get('gl_file')
                tb_file = kwargs.get('tb_file')
                policy_file = kwargs.get('policy_file')
                cap_threshold = kwargs.get('cap_threshold')
                isi_level = kwargs.get('isi_level')
                coverage_target = kwargs.get('coverage_target')
                materiality = kwargs.get('materiality')

                # Build parameters and files based on the specific tool
                params = {}
                files = {}

                # Tool-specific parameter handling
                if api_tool == 'accufund_formatter':
                    # Accufund only needs the Excel file
                    if gl_file:
                        files['file'] = gl_file
                    elif orchestrator_self.excel_path:
                        files['file'] = orchestrator_self.excel_path
                        logger.info(f"📁 Auto-using uploaded Excel for Accufund: {orchestrator_self.excel_path}")
                    else:
                        return json.dumps({
                            'success': False,
                            'error': 'No Excel file provided for Accufund formatter'
                        })

                elif api_tool == 'tracker_1099':
                    # 1099 Tracker requires action
                    if not action:
                        return json.dumps({
                            'success': False,
                            'error': '1099 Tracker requires action parameter (add/classify/report)'
                        })
                    params['action'] = action

                    if vendor_name:
                        params['vendor_name'] = vendor_name
                    if tax_year:
                        params['tax_year'] = tax_year
                    elif action in ['add', 'report']:  # Auto-add current year if needed
                        params['tax_year'] = str(datetime.now().year)
                    if classification:
                        params['classification'] = classification
                    if format_type and action == 'report':
                        params['format'] = format_type

                    # For 'add' action, need to provide the file
                    if action == 'add':
                        if orchestrator_self.excel_path:
                            files['file'] = orchestrator_self.excel_path
                            logger.info(f"📁 Auto-using uploaded Excel for 1099 Tracker: {orchestrator_self.excel_path}")
                        else:
                            return json.dumps({
                                'success': False,
                                'error': '1099 Tracker add action requires an Excel file'
                            })

                # elif api_tool == 'directory_maker':
                #     # Directory maker optionally takes directory_type
                #     if directory_type:
                #         params['directory_type'] = directory_type
                #     # Use uploaded Excel if available
                #     if orchestrator_self.excel_path:
                #         files['file'] = orchestrator_self.excel_path
                #         logger.info(f"📁 Auto-using uploaded Excel for Directory Maker: {orchestrator_self.excel_path}")
                #     else:
                #         return json.dumps({
                #             'success': False,
                #             'error': 'Directory Maker requires an Excel file. Please upload a file first.'
                #         })
                elif api_tool == 'directory_maker':
                    # Directory maker optionally takes directory_type
                    if directory_type:
                        params['directory_type'] = directory_type
                    
                    # Pass file_path directly (supports ZIP, Excel, CSV)
                    if orchestrator_self.excel_path:
                        params['file_path'] = orchestrator_self.excel_path
                        logger.info(f"📁 Auto-using uploaded file for Directory Maker: {orchestrator_self.excel_path}")
                        
                        if orchestrator_self.excel_path.lower().endswith('.zip'):
                            logger.info(f"📦 ZIP file detected - Directory Maker will extract and process")
                    else:
                        return json.dumps({
                            'success': False,
                            'error': 'Directory Maker requires a file. Please upload an Excel, CSV, or ZIP file first.'
                        })

                elif api_tool == 'gl_comparison':
                    # GL Comparison requires both AP and GL files
                    if not ap_file or not gl_file:
                        return json.dumps({
                            'success': False,
                            'error': 'GL Comparison requires both ap_file and gl_file'
                        })
                    files['ap_file'] = ap_file
                    files['gl_file'] = gl_file

                elif api_tool == 'capital_outlay':
                    # Capital Outlay requires GL file (auto-use uploaded Excel if not provided)
                    if gl_file:
                        files['gl_file'] = gl_file
                        logger.info(f"📁 Using provided GL file: {gl_file}")
                    elif orchestrator_self.excel_path:
                        files['gl_file'] = orchestrator_self.excel_path
                        logger.info(f"📁 Auto-using uploaded Excel as GL file: {orchestrator_self.excel_path}")
                    else:
                        return json.dumps({
                            'success': False,
                            'error': 'Capital Outlay requires a GL file (upload an Excel file first)'
                        })

                    # Optional files - ONLY add if provided
                    if tb_file and os.path.exists(str(tb_file)):
                        files['tb_file'] = tb_file
                        logger.info(f"📁 TB file provided: {tb_file}")

                    if policy_file and os.path.exists(str(policy_file)):
                        files['policy_file'] = policy_file
                        logger.info(f"📁 Policy file provided: {policy_file}")

                    # Optional parameters with defaults (always include these)
                    params['cap_threshold'] = str(cap_threshold if cap_threshold is not None else 500)
                    params['isi_level'] = str(isi_level if isi_level is not None else 10000)
                    params['coverage_target'] = str(coverage_target if coverage_target is not None else 0.75)
                    params['materiality'] = str(materiality if materiality is not None else 50000)

                    logger.info(f"📊 Capital Outlay params: threshold={params['cap_threshold']}, ISI={params['isi_level']}")

                else:
                    # Generic tool handling - pass file if available
                    if orchestrator_self.excel_path:
                        files['file'] = orchestrator_self.excel_path
                        logger.info(f"📁 Auto-using uploaded file for {api_tool}: {orchestrator_self.excel_path}")

                logger.info(f"🔧 Executing API tool: {api_tool}")
                logger.info(f"📊 Parameters: {params}")
                logger.info(f"📁 Files: {list(files.keys()) if files else 'None'}")

                # Execute tool
                result = orchestrator_self._api_client.execute_tool(
                    tool_id=api_tool,
                    params=params,
                    files=files if files else None,
                    timeout=300
                )

                # ✅ CRITICAL: Store raw result BEFORE returning to CrewAI
                # This preserves base64 data that CrewAI agent would summarize away
                orchestrator_self._last_tool_result = result
                orchestrator_self._last_tool_id = api_tool
                logger.info(f"📦 Stored raw API tool result for {api_tool}")
                
                # Check if result contains file data
                if orchestrator_self._result_contains_file_data(result):
                    logger.info(f"✅ Result contains file data (base64/download) - will be preserved")

                return json.dumps(result, indent=2)

            except Exception as e:
                logger.error(f"❌ API tool execution error: {str(e)}", exc_info=True)
                return json.dumps({
                    'success': False,
                    'tool_id': api_tool,
                    'error': str(e),
                    'error_type': 'execution_error'
                })

        # ========================================================================
        # TOOL 4: Get Tool Info
        # ========================================================================
        @tool("Get Vachi Tool Info")
        def get_vachi_tool_info(tool_id: str = "") -> str:
            """
            Get information about Vachi.ai API tools.
            Use this to understand parameters, workflow steps, and examples.
            """
            try:
                if orchestrator_self._api_client is None:
                    return json.dumps({'error': 'API tools not available'})

                if not tool_id:
                    all_tools = orchestrator_self._api_client.list_all_tools()
                    return json.dumps({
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
                    }, indent=2)

                tool_info = orchestrator_self._api_client.get_tool_info(tool_id)
                return json.dumps(tool_info, indent=2) if tool_info else json.dumps({'error': 'Tool not found'})

            except Exception as e:
                return json.dumps({'error': str(e)})

        # Build tools list
        all_tools = [execute_template_workflow, execute_autonomous_workflow]

        # Add API tools if available
        if self._api_client:
            all_tools.extend([execute_vachi_api_tool, get_vachi_tool_info])

        # Create agent with api_tools_info
        api_tools_info = self._build_api_tools_info()
        
        # Create agent
        agent = self._create_decision_agent(api_tools_info, all_tools)
        
        # Create and execute task (pass agent as parameter)
        task = self._create_decision_task(prompt, excel_path, client_type, firm_type, agent)
        
        crew = Crew(
            agents=[agent],
            tasks=[task],
            process=Process.sequential,
            verbose=True
        )

        result = crew.kickoff()

        logger.info("")
        logger.info("=" * 70)
        logger.info("META-ORCHESTRATOR: EXECUTION COMPLETE")
        logger.info("=" * 70)

        # Parse result - NOW CHECKS FOR STORED RAW RESULT FIRST
        return self._parse_result(result)

    def _result_contains_file_data(self, result: Any) -> bool:
        """Check if result contains file data (base64 or download URLs)"""
        if not isinstance(result, dict):
            return False
        
        result_str = json.dumps(result)
        
        # Check for indicators of file data
        indicators = [
            'file_base64',
            'base64',
            'download_url',
            'download_urls',
            'content_type',
            'application/vnd.ms-excel',
            'application/pdf',
            'UEsDB'  # ZIP/Excel file signature in base64
        ]
        
        return any(indicator in result_str for indicator in indicators)

    def _build_api_tools_info(self) -> str:
        """Build API tools information string"""
        if not self._api_client:
            return ""
            
        return '''
**VACHI.AI API TOOLS:**

1. ACCUFUND FORMATTER:
   - Format Excel for Accufund accounting import
   - Usage: execute_vachi_api_tool(api_tool="accufund_formatter")

2. 1099 TRACKER:
   - Track and manage 1099 vendors
   - Usage: execute_vachi_api_tool(api_tool="tracker_1099", action="add/classify/report")

3. DIRECTORY MAKER:
   - Create formatted directories
   - Usage: execute_vachi_api_tool(api_tool="directory_maker")

4. GL COMPARISON:
   - Compare AP Aging vs General Ledger
   - Usage: execute_vachi_api_tool(api_tool="gl_comparison", ap_file="...", gl_file="...")

5. CAPITAL OUTLAY:
   - Analyze capital expenditures
   - Usage: execute_vachi_api_tool(api_tool="capital_outlay")

(Additional tools available - use get_vachi_tool_info() for complete list)
'''

    def _create_decision_agent(self, api_tools_info: str, tools: list):
        """Create the decision-making agent"""
        from crewai import Agent

        return Agent(
            role='Tax & Accounting AI Assistant',
            goal='Execute tools when requested and answer questions when asked',
            backstory=f'''You are a knowledgeable tax and accounting assistant with access to specialized tools.

            {api_tools_info}

            CRITICAL RULES:
            1. When the user says "Execute [Tool Name]" or requests a specific tool action, you MUST call the execute_vachi_api_tool function. DO NOT make up fake responses.
            2. When users ask general QUESTIONS about tax/accounting: Answer directly with your knowledge.
            3. NEVER pretend to execute a tool - actually call the function.
            4. If a tool execution is requested, the ONLY valid response is the actual output from calling execute_vachi_api_tool.
            ''',
            llm=self.llm,
            verbose=True,
            tools=tools,
            allow_delegation=False,
            max_iter=15
        )

    def _create_decision_task(self, prompt: str, excel_path: str, client_type: str, firm_type: str, agent):
        """Create the decision task"""
        from crewai import Task

        # Detect if this is a tool execution request
        is_tool_request = any(keyword in prompt.lower() for keyword in [
            'execute', 'run', 'use', 'directory maker', 'directory_maker',
            'accufund', '1099 tracker', 'tracker_1099', 'gl comparison',
            'capital outlay', 'audit liability', 'generate', 'create directory'
        ])

        if is_tool_request:
            task_description = f'''
TOOL EXECUTION REQUEST - You MUST use a tool to complete this.

USER REQUEST: "{prompt}"

CONTEXT:
- Excel/File path: {excel_path or 'None'}
- Client type: {client_type}
- Firm type: {firm_type}

INSTRUCTIONS:
1. Identify which tool to use based on the request
2. Call execute_vachi_api_tool with the correct api_tool parameter
3. Return the ACTUAL result from the tool, not a made-up response
4. If no file is provided but required, return an error message

DO NOT make up fake results. You MUST actually call the tool function.
'''
            expected = "JSON result from actual tool execution via execute_vachi_api_tool"
        else:
            task_description = f'''
Respond to the user's request.

USER REQUEST: "{prompt}"

CONTEXT:
- Excel file: {excel_path or 'None'}
- Client type: {client_type}
- Firm type: {firm_type}

If this is a question, answer it directly. If this requires a tool, use execute_vachi_api_tool.
'''
            expected = "Either a conversational answer or JSON result from tool execution"

        return Task(
            description=task_description,
            agent=agent,
            expected_output=expected
        )

    def _execute_template_workflow(self, prompt: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Execute template-based workflow"""
        logger.info("🚀 EXECUTING TEMPLATE WORKFLOW")
        result = self.intelligent_orchestrator.process_prompt(prompt, context)
        logger.info("✅ Template workflow complete")
        return result

    def _execute_autonomous_workflow(
        self,
        excel_path: str,
        client_type: str,
        firm_type: str
    ) -> Dict[str, Any]:
        """Execute autonomous workflow"""
        logger.info("🤖 EXECUTING AUTONOMOUS WORKFLOW")
        
        # Validate Excel file
        if not excel_path or not os.path.exists(excel_path):
            error_msg = f"Excel file not found: {excel_path}"
            logger.error(f"❌ {error_msg}")
            return {
                'success': False,
                'error': error_msg,
                'generated_files': [],
                'errors': [error_msg]
            }

        # Call autonomous crew
        result = self.autonomous_crew.generate_engagement_letters(
            excel_path=excel_path,
            client_type=client_type,
            firm_type=firm_type,
            output_format='word'
        )

        logger.info("✅ Autonomous workflow complete")
        return result

    def _parse_result(self, result) -> Dict[str, Any]:
        """
        Parse crew result with proper error handling
        ✅ FIXED: Check for stored raw tool result FIRST to preserve file data
        """
        
        # ✅ CRITICAL FIX: If we have a stored raw tool result with file data, use it!
        if self._last_tool_result is not None:
            logger.info(f"📦 Using stored raw tool result from: {self._last_tool_id}")
            
            # Check if it contains file data
            if self._result_contains_file_data(self._last_tool_result):
                logger.info("✅ Stored result contains file data - using raw result instead of CrewAI summary")
                return self._format_stored_result(self._last_tool_result, self._last_tool_id)
        
        # Handle CrewOutput object
        if hasattr(result, 'raw'):
            result_str = result.raw
        elif hasattr(result, 'pydantic'):
            result_str = str(result.pydantic)
        else:
            result_str = str(result)

        # Try to parse as JSON (action result)
        try:
            parsed = json.loads(result_str)

            if isinstance(parsed, dict):
                # Handle different result types
                if 'generated_files' in parsed:
                    # Autonomous workflow
                    return {
                        'success': parsed.get('success', True),
                        'type': 'action',
                        'result': parsed,
                        'execution_method': 'autonomous',
                        'timestamp': datetime.now().isoformat()
                    }
                elif 'workflow_type' in parsed:
                    # Template workflow
                    return {
                        'success': parsed.get('success', True),
                        'type': 'action',
                        'result': parsed,
                        'execution_method': 'template_based',
                        'timestamp': datetime.now().isoformat()
                    }
                elif 'tool_id' in parsed:
                    # API tool result
                    return self._parse_api_tool_result(parsed)

            # Generic JSON
            return {
                'success': parsed.get('success', True),
                'type': 'action',
                'result': parsed,
                'execution_method': 'unknown',
                'timestamp': datetime.now().isoformat()
            }

        except (json.JSONDecodeError, ValueError):
            # Text response - check for download URLs
            download_urls = self._extract_download_urls(result_str)
            
            if download_urls:
                return self._create_action_response_with_downloads(result_str, download_urls)
            
            # Pure conversation
            return {
                'success': True,
                'type': 'conversation',
                'message': str(result_str),
                'execution_method': 'conversational',
                'timestamp': datetime.now().isoformat()
            }

    def _format_stored_result(self, raw_result: Dict[str, Any], tool_id: str) -> Dict[str, Any]:
        """
        Format stored raw tool result for return
        ✅ NEW: Properly formats results with file data
        """
        logger.info(f"📦 Formatting stored result for tool: {tool_id}")
        
        # Build the response
        response = {
            'success': raw_result.get('success', True),
            'type': 'action',
            'tool_id': tool_id,
            'result': raw_result,
            'execution_method': 'api_call',
            'timestamp': datetime.now().isoformat()
        }
        
        # Extract download URLs if present
        download_urls = []
        if 'result' in raw_result:
            result_data = raw_result['result']
            if isinstance(result_data, dict):
                # Check for download_url at various levels
                if 'download_url' in result_data:
                    download_urls.append(result_data['download_url'])
                elif 'result' in result_data and isinstance(result_data['result'], dict):
                    nested = result_data['result']
                    if 'download_url' in nested:
                        download_urls.append(nested['download_url'])
        
        if download_urls:
            response['download_urls'] = self._convert_to_absolute_urls(download_urls, tool_id)
        
        logger.info(f"✅ Formatted stored result with {len(download_urls)} download URLs")
        
        return response

    def _parse_api_tool_result(self, parsed: Dict[str, Any]) -> Dict[str, Any]:
        """Parse API tool result and extract download URLs"""
        tool_id = parsed.get('tool_id')
        is_success = parsed.get('success', True)

        logger.info(f"✅ ACTION MODE: API tool result - {tool_id}")

        # Extract download URLs
        download_urls = []
        
        if is_success and 'result' in parsed:
            result_data = parsed['result']
            
            # Handle nested result structure
            if isinstance(result_data, dict):
                nested_result = result_data.get('result', {})
                
                # Check deepest level first
                if isinstance(nested_result, dict) and 'download_url' in nested_result:
                    download_urls.append(nested_result['download_url'])
                elif 'download_url' in result_data:
                    download_urls.append(result_data['download_url'])
                elif isinstance(nested_result, dict) and 'download_urls' in nested_result:
                    download_urls = nested_result['download_urls']

        # Convert URLs to absolute
        if download_urls:
            download_urls = self._convert_to_absolute_urls(download_urls, tool_id)

        return {
            'success': is_success,
            'type': 'action',
            'result': parsed,
            'execution_method': 'api_call',
            'tool_id': tool_id,
            'download_urls': download_urls if download_urls else None,
            'timestamp': datetime.now().isoformat()
        }

    def _extract_download_urls(self, text: str) -> list:
        """Extract download URLs from text"""
        download_url_pattern = r'/api/v1/download/[\w\-]+/[\w\.\-\_]+'
        raw_urls = re.findall(download_url_pattern, str(text))
        
        # Clean URLs
        return [url.rstrip('.,;:!?') for url in raw_urls]

    def _create_action_response_with_downloads(self, result_str: str, download_urls: list) -> Dict[str, Any]:
        """Create action response with download URLs"""
        # Detect tool from URLs
        detected_tool = self._detect_tool_from_url(download_urls[0] if download_urls else '')
        tool_port = self._get_tool_port(detected_tool)
        
        # Format URLs
        formatted_urls = []
        for url in download_urls:
            filename = self._extract_filename_from_url(url)
            absolute_url = f"http://localhost:{tool_port}{url}"
            formatted_urls.append({
                'url': absolute_url,
                'filename': filename
            })
        
        # Clean message
        clean_message = str(result_str)
        for url in download_urls:
            clean_message = clean_message.replace(url, '').strip()
        
        return {
            'success': True,
            'type': 'action',
            'message': clean_message,
            'execution_method': 'tool_execution',
            'tool_id': detected_tool,
            'download_urls': formatted_urls,
            'timestamp': datetime.now().isoformat()
        }

    def _detect_tool_from_url(self, url: str) -> str:
        """Detect which tool generated the download URL"""
        url_lower = url.lower()
        
        # Check various patterns
        if 'je_' in url_lower:
            return 'je_testwork'
        elif 'session_' in url_lower:
            return 'soc1_process_control'
        elif 'prepaid' in url_lower:
            return 'prepaid_expense_analysis'
        elif 'budget' in url_lower:
            return 'budget_preparation'
        elif 'capital' in url_lower:
            return 'capital_outlay'
        elif '1099' in url_lower:
            return 'tracker_1099'
        elif 'directory' in url_lower:
            return 'directory_maker'
        
        return 'unknown'

    def _get_tool_port(self, tool_id: str) -> int:
        """Get port for a specific tool"""
        tool_port_map = {
            'accufund_formatter': 5000,
            'tracker_1099': 5001,
            'directory_maker': 3000,
            'gl_comparison': 5003,
            'capital_outlay': 5005,
            'audit_liability': 5006,
            'soc1_process_control': 5007,
            'securities_deposits': 5008,
            'rrf_generator': 5009,
            'cover_letter_crafter': 5010,
            'rm_testwork': 5011,
            'je_testwork': 5012,
            'prepaid_expense_analysis': 5013,
            'rrf_status_tracker': 5015,
            'budget_preparation': 5016,
            'py_mapper_990': 5017
        }
        return tool_port_map.get(tool_id, 5000)

    def _convert_to_absolute_urls(self, urls: list, tool_id: str) -> list:
        """Convert relative URLs to absolute with proper port"""
        tool_port = self._get_tool_port(tool_id)
        converted = []
        
        for url_item in urls:
            if isinstance(url_item, str):
                url = url_item
                filename = url.split('/')[-1]
                url_dict = {'url': url, 'filename': filename}
            elif isinstance(url_item, dict):
                url_dict = url_item.copy()
                url = url_dict.get('url', '')
            else:
                continue
            
            # Convert to absolute if relative
            if url.startswith('/api/v1/'):
                url_dict['url'] = f"http://localhost:{tool_port}{url}"
            
            converted.append(url_dict)
        
        return converted

    def _extract_filename_from_url(self, url: str) -> str:
        """Extract filename from URL"""
        if '/excel' in url:
            return 'results.xlsx'
        elif '/text' in url:
            return 'extracted_text.txt'
        elif '/pdf' in url:
            return 'document.pdf'
        else:
            parts = url.split('/')
            if parts:
                return parts[-1].rstrip('.,;:!?')
            return 'download'