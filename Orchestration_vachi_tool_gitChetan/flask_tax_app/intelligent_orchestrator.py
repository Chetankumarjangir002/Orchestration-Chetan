"""
Intelligent Orchestrator for Tax Processing System
Handles intelligent routing of requests to appropriate tools or crews
"""

import os
import json
import logging
from typing import Dict, Any, Optional, List
from datetime import datetime
from crewai import Agent, Task, Crew, LLM

logger = logging.getLogger(__name__)

class EnhancedIntelligentOrchestrator:
    """Enhanced orchestrator with intelligent routing"""
    
    def __init__(self, together_api_key: str = None):
        """Initialize the intelligent orchestrator"""
        self.api_key = together_api_key or os.getenv('TOGETHER_API_KEY')
        if not self.api_key:
            raise ValueError("TOGETHER_API_KEY required")
        
        # Initialize LLM
        self.llm = LLM(
            model="together_ai/meta-llama/Meta-Llama-3.1-70B-Instruct-Turbo",
            # model="together_ai/meta-llama/Llama-3.3-70B-Instruct-Turbo",
            api_key=self.api_key,
            temperature=0.2,
            max_tokens=2048
        )
        
        # Define available tools and their capabilities
        self.tools_registry = {
            'tax_package': {
                'description': 'Generate tax packages with cover letters',
                'required': ['client_name', 'tax_excel_path', 'draft_type', 'tax_year']
            },
            'engagement_letters': {
                'description': 'Generate engagement letters for clients',
                'required': ['excel_path', 'client_type', 'firm_type']
            },
            'accufund_formatter': {
                'description': 'Format Excel files for Accufund import',
                'required': ['file']
            },
            'tracker_1099': {
                'description': 'Track and manage 1099 vendors',
                'required': ['file', 'action']
            },
            'capital_outlay': {
                'description': 'Analyze capital expenditures',
                'required': ['gl_file']
            },
            'prepaid_expense_analysis': {
                'description': 'Analyze prepaid expenses',
                'required': ['gl_file', 'tb_file', 'invoice_file']
            }
        }
        
        logger.info("✅ Intelligent Orchestrator initialized")
    
    def process_prompt(self, prompt: str, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Process user prompt using intelligent orchestration"""
        try:
            logger.info("=" * 60)
            logger.info("INTELLIGENT ORCHESTRATOR - PROCESSING REQUEST")
            logger.info("=" * 60)
            logger.info(f"Prompt: {prompt[:200]}...")
            
            # Initialize context if None
            if context is None:
                context = {}
            
            # Log available files
            if context:
                logger.info("📁 Available files in context:")
                for key, value in context.items():
                    if 'file' in key.lower() or 'path' in key.lower():
                        logger.info(f"  - {key}: {value}")
            
            # Detect intent and route
            routing_result = self._detect_intent_and_route(prompt, context)
            
            if routing_result['type'] == 'tool':
                # Route to specific tool
                return self._execute_tool(routing_result['tool'], routing_result['parameters'])
            elif routing_result['type'] == 'workflow':
                # Route to workflow
                return self._execute_workflow(routing_result['workflow'], routing_result['parameters'])
            else:
                # Conversational response
                return {
                    'type': 'conversation',
                    'message': routing_result['message']
                }
        
        except Exception as e:
            logger.error(f"Error in intelligent orchestration: {e}", exc_info=True)
            return {
                'type': 'error',
                'message': f"Error processing request: {str(e)}"
            }
    
    def _detect_intent_and_route(self, prompt: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Detect user intent and determine routing"""
        
        # Create detection agent
        detector_agent = Agent(
            role='Intent Detector',
            goal='Analyze user request and determine the appropriate tool or workflow',
            backstory='Expert at understanding user needs for tax and accounting tasks',
            llm=self.llm,
            verbose=False
        )
        
        # Build tool information for context
        tools_info = json.dumps(self.tools_registry, indent=2)
        
        detection_prompt = f"""
        Analyze this user request and determine the appropriate action:
        
        USER REQUEST: {prompt}
        
        AVAILABLE FILES: {json.dumps(list(context.keys()))}
        
        AVAILABLE TOOLS:
        {tools_info}
        
        Determine:
        1. What tool or workflow is needed
        2. What parameters are available
        3. What parameters are missing
        
        Respond with JSON:
        {{
            "type": "tool" or "workflow" or "conversation",
            "tool": "tool_name" (if applicable),
            "workflow": "workflow_name" (if applicable),
            "parameters": {{extracted parameters}},
            "missing": [list of missing parameters],
            "message": "response message if conversation"
        }}
        """
        
        task = Task(
            description=detection_prompt,
            agent=detector_agent,
            expected_output="JSON response with routing decision"
        )
        
        crew = Crew(agents=[detector_agent], tasks=[task], verbose=False)
        result = crew.kickoff()
        
        # Parse result
        try:
            result_str = result.raw if hasattr(result, 'raw') else str(result)
            import re
            json_match = re.search(r'\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}', result_str)
            if json_match:
                routing_data = json.loads(json_match.group())
                
                # Add context parameters
                routing_data['parameters'] = self._merge_context_parameters(
                    routing_data.get('parameters', {}),
                    context
                )
                
                return routing_data
        except Exception as e:
            logger.error(f"Error parsing routing result: {e}")
        
        # Fallback
        return {
            'type': 'conversation',
            'message': "I understand you want help with tax processing. Could you provide more details about what you need?"
        }
    
    def _merge_context_parameters(self, detected_params: Dict, context: Dict) -> Dict:
        """Merge detected parameters with context"""
        merged = dict(detected_params)
        
        # Map context files to parameters
        if context.get('excel_path') or context.get('latest_excel'):
            merged['excel_path'] = context.get('excel_path') or context.get('latest_excel')
            merged['file'] = merged['excel_path']
            merged['tax_excel_path'] = merged['excel_path']
        
        if context.get('pdf_path') or context.get('latest_pdf'):
            merged['pdf_file'] = context.get('pdf_path') or context.get('latest_pdf')
        
        if context.get('word_path') or context.get('latest_word'):
            merged['word_file'] = context.get('word_path') or context.get('latest_word')
        
        # Handle upload history for multi-file tools
        if context.get('upload_history'):
            upload_history = context['upload_history']
            
            # For prepaid expense analysis (needs 3 files)
            if len(upload_history) >= 3:
                excel_files = [f for f in upload_history if f['type'] in ['.xlsx', '.xls', '.csv']]
                if len(excel_files) >= 3:
                    merged['gl_file'] = excel_files[0]['path']
                    merged['tb_file'] = excel_files[1]['path']
                    merged['invoice_file'] = excel_files[2]['path']
        
        return merged
    
    def _execute_tool(self, tool_name: str, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Execute a specific tool"""
        logger.info(f"🔧 Executing tool: {tool_name}")
        logger.info(f"📋 Parameters: {parameters}")
        
        # Import and execute the appropriate tool
        if tool_name == 'tax_package':
            from tax_orchestration_main import TaxProcessingOrchestrator
            orchestrator = TaxProcessingOrchestrator(together_api_key=self.api_key)
            return orchestrator.run_complete_workflow('tax_package', parameters)
        
        elif tool_name == 'engagement_letters':
            from autonomous_document_crew import AutonomousDocumentCrew
            crew = AutonomousDocumentCrew(together_api_key=self.api_key)
            return crew.generate_engagement_letters(
                excel_path=parameters.get('excel_path'),
                client_type=parameters.get('client_type', 'exempt_organization'),
                firm_type=parameters.get('firm_type', 'harshwal'),
                output_format=parameters.get('output_format', 'word')
            )
        
        else:
            # For other tools, call through API client
            from vachi_client import VachiAPIClient
            client = VachiAPIClient()
            return client.call_tool(tool_name, parameters)
    
    def _execute_workflow(self, workflow_name: str, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Execute a workflow"""
        logger.info(f"🔄 Executing workflow: {workflow_name}")
        
        # Workflows are combinations of tools
        if workflow_name == 'complete':
            # Execute both tax package and engagement letters
            results = []
            
            # Tax package
            if parameters.get('tax_excel_path'):
                tax_result = self._execute_tool('tax_package', parameters)
                results.append(tax_result)
            
            # Engagement letters
            if parameters.get('engagement_excel_path'):
                eng_params = dict(parameters)
                eng_params['excel_path'] = eng_params['engagement_excel_path']
                eng_result = self._execute_tool('engagement_letters', eng_params)
                results.append(eng_result)
            
            return {
                'type': 'workflow',
                'workflow': 'complete',
                'results': results,
                'success': all(r.get('success') for r in results)
            }
        
        return {
            'type': 'error',
            'message': f"Unknown workflow: {workflow_name}"
        }
    
    def _parse_parameters(self, prompt: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Parse parameters from prompt and context"""
        parameters = {}
        
        # Extract from context
        if context.get('excel_path'):
            parameters['excel_path'] = context['excel_path']
            parameters['file'] = context['excel_path']
        
        # Extract from prompt (example patterns)
        prompt_lower = prompt.lower()
        
        # Client name extraction
        import re
        quoted = re.search(r'"([^"]+)"', prompt)
        if quoted:
            parameters['client_name'] = quoted.group(1)
        
        # Draft type
        if 'preliminary' in prompt_lower:
            parameters['draft_type'] = 'Preliminary Draft'
        elif 'revised' in prompt_lower:
            parameters['draft_type'] = 'Revised Draft'
        elif 'final' in prompt_lower:
            parameters['draft_type'] = 'Final Package'
        
        # Tax year
        year_match = re.search(r'\b(20\d{2})\b', prompt)
        if year_match:
            parameters['tax_year'] = year_match.group(1)
        else:
            parameters['tax_year'] = str(datetime.now().year)
        
        # Client type
        if 'nonprofit' in prompt_lower or '501c3' in prompt_lower:
            parameters['client_type'] = 'exempt_organization'
        elif 'business' in prompt_lower or 'corporation' in prompt_lower:
            parameters['client_type'] = 'business'
        elif 'individual' in prompt_lower:
            parameters['client_type'] = 'individual'
        
        # Firm type
        if 'harshwal' in prompt_lower:
            parameters['firm_type'] = 'harshwal'
        elif 'blue arrow' in prompt_lower:
            parameters['firm_type'] = 'bluearrow'
        
        return parameters