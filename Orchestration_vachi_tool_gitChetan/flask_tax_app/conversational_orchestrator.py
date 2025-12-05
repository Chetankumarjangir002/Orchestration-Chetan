"""
Conversational Orchestrator
Adds conversational intelligence layer ON TOP of existing MetaOrchestrator
DOES NOT MODIFY EXISTING FUNCTIONALITY - Purely additive
"""

import os
import json
import logging
from typing import Dict, Any, Optional, List, Tuple
from datetime import datetime
# from crewai import Agent, Task, Crew, LLM
from crewai import Agent, Task, Crew

from conversation_state import ConversationState, conversation_manager

logger = logging.getLogger(__name__)


class ConversationalOrchestrator:
    """
    Conversational layer that sits ABOVE MetaOrchestrator
    
    ARCHITECTURE:
    User Message → ConversationalOrchestrator → [Decide Mode] 
                   ↓
        EXPRESS MODE (Complete request)
                   ↓
        MetaOrchestrator (existing, unchanged)
                   ↓git init
        OR
                   ↓
        ASSISTED MODE (Incomplete request)
                   ↓
        Generate Questions → Collect Parameters → Eventually call MetaOrchestrator
    
    KEY PRINCIPLE: Never modifies MetaOrchestrator behavior
    """
    
    def __init__(self, meta_orchestrator, api_client, together_api_key: Optional[str] = None):
        """
        Initialize conversational orchestrator
        
        Args:
            meta_orchestrator: Existing MetaOrchestrator instance (unchanged)
            api_client: VachiAPIClient for tool information
            together_api_key: Together AI API key
        """
        self.meta_orchestrator = meta_orchestrator
        self.api_client = api_client
        
        api_key = together_api_key or os.getenv('TOGETHER_API_KEY')
        if not api_key:
            raise ValueError("TOGETHER_API_KEY required for conversational mode")
    
        self.llm = "together_ai/meta-llama/Meta-Llama-3.1-70B-Instruct-Turbo"
        # self.llm="together_ai/meta-llama/Llama-3.3-70B-Instruct-Turbo"

        # Get all available tools from catalog
        self.available_tools = self.api_client.list_all_tools() if self.api_client else []
        
        # Define template workflows (not in tool catalog)
        self.template_workflows = {
            'engagement_letters': {
                'keywords': ['engagement letter', 'el', 'engagement', 'generate engagement'],
                'required_params': ['excel_path', 'client_type', 'firm_type'],
                'optional_params': ['output_format'],
                'handler': 'autonomous_document_crew',
                'description': 'Generate engagement letters for clients'
            },
            'tax_package': {
                'keywords': ['tax package', 'tax pkg', '990 package', 'cover letter', 'tax forms'],
                'required_params': ['client_name', 'tax_excel_path', 'draft_type', 'tax_year'],
                'optional_params': ['completion_date', 'form_paths', 'signature_path'],
                'handler': 'tax_orchestration',
                'description': 'Generate complete tax package with cover letter and forms'
            },
            'complete_workflow': {
                'keywords': ['complete workflow', 'everything', 'full package', 'both'],
                'required_params': ['client_name', 'tax_excel_path', 'engagement_excel_path', 'draft_type', 'tax_year', 'client_type', 'firm_type'],
                'optional_params': ['completion_date', 'form_paths', 'signature_path', 'output_format'],
                'handler': 'tax_orchestration',
                'description': 'Generate complete client package: tax package + engagement letters'
            }
        }
        
        logger.info("=" * 70)
        logger.info("CONVERSATIONAL ORCHESTRATOR INITIALIZED")
        logger.info(f"Available API tools: {len(self.available_tools)}")
        logger.info(f"Template workflows: {len(self.template_workflows)}")
        logger.info("Modes: EXPRESS (existing) + ASSISTED (conversational)")
        logger.info("=" * 70)

    def sanitize_files_for_llm(self, uploaded_files: Dict[str, Any]) -> tuple:
        """
        Extract only file METADATA for LLM (no content).
        Prevents large file content from being passed to LLM prompt.

        Args:
            uploaded_files: Dictionary with file paths and potentially file content

        Returns:
            tuple: (file_metadata list, file_paths list)
        """
        if not uploaded_files:
            return [], []

        file_metadata = []
        file_paths = []

        # Handle dict format (uploaded_files is usually a dict with file keys)
        for file_key, file_value in uploaded_files.items():
            # Skip special keys like upload_history, conversation_id
            if file_key in ['upload_history', 'conversation_id']:
                continue

            # Extract file path (could be string path or dict with path)
            if isinstance(file_value, str):
                file_path = file_value
                original_name = os.path.basename(file_path)
                file_type = os.path.splitext(file_path)[1]
            elif isinstance(file_value, dict):
                file_path = file_value.get('path', '')
                original_name = file_value.get('original_name') or file_value.get('safe_name') or os.path.basename(file_path)
                file_type = file_value.get('type', os.path.splitext(file_path)[1])
            else:
                continue

            try:
                size_kb = round(os.path.getsize(file_path) / 1024, 2) if file_path and os.path.exists(file_path) else 0
            except:
                size_kb = 0

            # ONLY metadata - NO content/base64
            file_metadata.append({
                'name': original_name,
                'path': file_path,
                'type': file_type,
                'size_kb': size_kb,
            })

            if file_path:
                file_paths.append(file_path)

        return file_metadata, file_paths

    def _should_clear_file_context(self, conv_state: ConversationState, new_prompt: str) -> bool:
        """
        Determine if file context should be cleared for new request
        Prevents wrong file type from being used for different tools
        """
        # ✨ IMPORTANT: Never clear files for RRF Generator (needs both PDF + Word)
        rrf_keywords = ['rrf', 'rrf-1', 'rrf1', 'request for reimbursement', 'letter of instruction']
        if any(keyword in new_prompt.lower() for keyword in rrf_keywords):
            logger.info("🔒 RRF Generator detected - keeping all uploaded files")
            return False

        # If last workflow was engagement_letters and new request is for audit tool
        if conv_state.detected_workflow == 'engagement_letters':
            audit_keywords = ['capital', 'liability', 'audit', 'soc', 'expenditure', 'outlay', 'unrecorded']
            if any(kw in new_prompt.lower() for kw in audit_keywords):
                logger.info("🔄 Task switch detected: engagement_letters → audit tool")
                return True
        
        # If switching between different tool categories
        if conv_state.detected_tool:
            tool_categories = {
                'engagement': ['engagement_letters'],
                'audit': ['capital_outlay', 'audit_liability', 'soc1_process_control'],
                'format': ['accufund_formatter'],
                'track': ['tracker_1099']
            }
            
            # Find old category
            old_category = None
            for cat, tools in tool_categories.items():
                if conv_state.detected_tool in tools or conv_state.detected_workflow in tools:
                    old_category = cat
                    break
            
            # Check if new prompt suggests different category
            if old_category == 'engagement' and any(kw in new_prompt.lower() for kw in ['audit', 'capital', 'liability', 'expenditure']):
                logger.info(f"🔄 Category switch detected: {old_category} → audit")
                return True
            
            if old_category == 'audit' and 'engagement' in new_prompt.lower():
                logger.info(f"🔄 Category switch detected: {old_category} → engagement")
                return True
        
        return False
    
    def _clear_file_context(self, uploaded_files: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
        """
        Clear uploaded files when switching tasks
        Returns None to force user to upload correct file
        """
        if uploaded_files:
            logger.info(f"🗑️ Cleared file context: {list(uploaded_files.keys())}")
        return None
    
    def process_message(
        self,
        conversation_id: str,
        user_message: str,
        uploaded_files: Optional[Dict[str, Any]] = None,
        force_mode: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Main entry point for processing user messages
        
        Args:
            conversation_id: Unique conversation identifier
            user_message: User's message text
            uploaded_files: Any files uploaded with message
            force_mode: Force 'express' or 'assisted' mode (optional)
        
        Returns:
            Response dict with type 'question', 'executing', or 'result'
        """
        logger.info("=" * 70)
        logger.info("CONVERSATIONAL ORCHESTRATOR: PROCESSING MESSAGE")
        logger.info("=" * 70)
        logger.info(f"Conversation ID: {conversation_id}")
        logger.info(f"Message: {user_message[:100]}...")
        logger.info(f"Files: {list(uploaded_files.keys()) if uploaded_files else 'None'}")
        
        try:
            # Get or create conversation state
            conv_state = conversation_manager.get_or_create_conversation(conversation_id)
            
            # ✅ NEW: Check if file context should be cleared (task switch detection)
            if self._should_clear_file_context(conv_state, user_message):
                uploaded_files = self._clear_file_context(uploaded_files)
                logger.info("📁 File context cleared due to task category switch")
            
            # Add user message to history
            conv_state.add_user_message(user_message, uploaded_files)
            
            # Track uploaded files
            if uploaded_files:
                for file_key, file_path in uploaded_files.items():
                    conv_state.add_file(file_key, file_path)
            
            # Decide mode (unless forced)
            if force_mode:
                mode = force_mode
                logger.info(f"🎯 FORCED MODE: {mode.upper()}")
            else:
                mode = self._determine_mode(conv_state, user_message, uploaded_files)
                logger.info(f"🎯 DETECTED MODE: {mode.upper()}")
            
            # Route based on mode
            if mode == 'express':
                return self._handle_express_mode(conv_state, user_message, uploaded_files)
            else:  # assisted
                return self._handle_assisted_mode(conv_state, user_message, uploaded_files)
        
        except Exception as e:
            logger.error(f"❌ Error in conversational orchestrator: {e}", exc_info=True)
            return {
                'type': 'error',
                'message': f"I encountered an error: {str(e)}. Could you please try again?",
                'error': str(e)
            }
    
    def _determine_mode(
        self,
        conv_state: ConversationState,
        user_message: str,
        uploaded_files: Optional[Dict[str, Any]]
    ) -> str:
        """
        Determine if request is complete (express) or needs assistance
        
        EXPRESS MODE indicators:
        - Message contains specific tool name + all required params
        - Generic questions (what is, who is, explain, etc.)
        - Example: "Format this Excel for Accufund" + file uploaded
        - Example: "What is a chatbot?"
        
        ASSISTED MODE indicators:
        - Vague request: "I need help with audit work"
        - Missing information: "Create engagement letters" (no file)
        - Exploratory about OUR tools: "What can you do?"
        """
        message_lower = user_message.lower()
        
        # PRIORITY 1: Detect GENERIC QUESTIONS (not about our tools)
        # These should go to EXPRESS mode for MetaOrchestrator to answer directly
        generic_question_indicators = [
            'what is', 'what are', 'who is', 'who are', 'where is', 'when is',
            'why is', 'how does', 'explain', 'tell me about', 'define', 'describe',
            'can you explain', 'what does'
        ]
        
        # Check if this is a generic question
        is_generic_question = any(indicator in message_lower for indicator in generic_question_indicators)
        
        if is_generic_question:
            # Check if it's about our tools/workflows
            our_tool_keywords = [
                'engagement letter', 'tax package', 'capital', 'audit', '1099', 
                'soc-1', 'soc1', 'gl', 'accufund', 'directory', 'liability',
                'vachi', 'this tool', 'your tool', 'this system'
            ]
            is_about_our_tools = any(keyword in message_lower for keyword in our_tool_keywords)
            
            if not is_about_our_tools:
                # Generic question not about our tools → Let MetaOrchestrator answer
                logger.info("📍 Generic question (not about tools) → EXPRESS mode for conversational response")
                return 'express'
        
        # PRIORITY 2: Check for exploratory questions ABOUT OUR TOOLS
        exploratory_keywords = [
            'what can you', 'what do you', 'help me', 'i need help',
            'what tools', 'how do i', 'can you help',
            'not sure', 'don\'t know', 'show me'
        ]
        if any(keyword in message_lower for keyword in exploratory_keywords):
            logger.info("📍 Exploratory question detected → ASSISTED mode")
            return 'assisted'
        
        # PRIORITY 3: Check if this is a follow-up in existing conversation
        if len(conv_state.messages) > 1 and conv_state.mode in ['discovery', 'parameter_collection']:
            logger.info("📍 Follow-up in conversation → ASSISTED mode")
            return 'assisted'
        
        # PRIORITY 4: Check for specific tool mentions + file uploads
        tool_keywords = {
            'accufund': 'accufund_formatter',
            '1099': 'tracker_1099',
            'directory': 'directory_maker',
            'gl comparison': 'gl_comparison',
            'capital': 'capital_outlay',
            'liability': 'audit_liability',
            'soc1': 'soc1_process_control',
            'soc-1': 'soc1_process_control'
        }
        
        detected_tool = None
        for keyword, tool_id in tool_keywords.items():
            if keyword in message_lower:
                detected_tool = tool_id
                break
        
        if detected_tool:
            # Tool mentioned - check if we have required files
            if uploaded_files and len(uploaded_files) > 0:
                logger.info(f"📍 Tool '{detected_tool}' + files detected → EXPRESS mode")
                return 'express'
            else:
                logger.info(f"📍 Tool '{detected_tool}' but no files → ASSISTED mode")
                return 'assisted'
        
        # PRIORITY 5: Check for template workflow keywords
        template_keywords = ['tax package', 'engagement letter', 'complete workflow']
        if any(keyword in message_lower for keyword in template_keywords):
            # Check if we have necessary context
            has_client_name = any(word in message_lower for word in ['client', 'organization', 'company'])
            has_files = uploaded_files and len(uploaded_files) > 0
            
            if has_client_name and has_files:
                logger.info("📍 Template workflow + complete info → EXPRESS mode")
                return 'express'
            else:
                logger.info("📍 Template workflow + incomplete info → ASSISTED mode")
                return 'assisted'
        
        # PRIORITY 6: Default routing
        # If message is very short or vague, use assisted
        if len(user_message.split()) < 5:
            logger.info("📍 Short/vague message → ASSISTED mode")
            return 'assisted'
        
        # Default: Try express mode first
        logger.info("📍 Default: Attempting EXPRESS mode")
        return 'express'
    
    def _handle_express_mode(
        self,
        conv_state: ConversationState,
        user_message: str,
        uploaded_files: Optional[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        EXPRESS MODE: Pass directly to existing MetaOrchestrator
        This is the EXISTING BEHAVIOR - no changes
        """
        logger.info("🚀 EXPRESS MODE: Using existing MetaOrchestrator logic")
        
        try:
            # Build context from uploaded files and conversation
            context = {}

            # ✅ FIX: Sanitize uploaded files to pass only metadata (not content) to LLM
            if uploaded_files:
                file_metadata, file_paths = self.sanitize_files_for_llm(uploaded_files)

                # Add file paths to context (for tool execution)
                for file_key, file_value in uploaded_files.items():
                    if file_key not in ['upload_history', 'conversation_id']:
                        if isinstance(file_value, str):
                            context[file_key] = file_value
                        elif isinstance(file_value, dict) and 'path' in file_value:
                            context[file_key] = file_value['path']

                logger.info(f"📁 Files sanitized: {len(file_metadata)} files (metadata only for LLM)")

                # Build file summary for user message enhancement (optional)
                if file_metadata:
                    file_summary = "\n\n[Uploaded files: "
                    file_summary += ", ".join([f"{fm['name']} ({fm['type']}, {fm['size_kb']}KB)" for fm in file_metadata])
                    file_summary += "]"

                    # Append file summary to user message if not too long
                    if len(user_message) + len(file_summary) < 5000:
                        user_message = user_message + file_summary

            # Add any previously collected parameters
            if conv_state.collected_parameters:
                context.update(conv_state.collected_parameters)

            # ✅ CRITICAL FIX: Set conversation_id so meta_orchestrator can access conversation history
            self.meta_orchestrator.conversation_id = conv_state.conversation_id

            # Safety check: Ensure user_message is not too long
            if len(user_message) > 6000:
                logger.warning(f"⚠️ User message too long ({len(user_message)} chars), truncating to 6000")
                user_message = user_message[:6000] + "...[truncated]"

            logger.info(f"📤 Prompt length for LLM: {len(user_message)} chars")

            # Call EXISTING MetaOrchestrator (unchanged)
            result = self.meta_orchestrator.process_request(user_message, context)
            
            # Record execution in conversation state (for history tracking)
            conv_state.record_execution(result)
            
            # Add assistant response to history
            if result.get('type') == 'conversation':
                conv_state.add_assistant_message(result.get('message', 'Response generated'))
            elif result.get('type') == 'action':
                conv_state.add_assistant_message('Task executed successfully')
            
            logger.info("✅ EXPRESS MODE: Execution complete")
            
            return result
        
        except Exception as e:
            logger.error(f"❌ EXPRESS MODE error: {e}", exc_info=True)
            
            # If express mode fails, try assisted mode
            logger.info("⚠️ EXPRESS MODE failed, falling back to ASSISTED mode")
            return self._handle_assisted_mode(conv_state, user_message, uploaded_files)
    
    def _handle_assisted_mode(
        self,
        conv_state: ConversationState,
        user_message: str,
        uploaded_files: Optional[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        ASSISTED MODE: Conversational workflow with step-by-step guidance
        """
        logger.info("🤝 ASSISTED MODE: Starting conversational workflow")
        
        # ✅ FIX: Sanitize uploaded files EARLY to prevent large content in LLM prompts
        file_metadata = []
        file_paths = []
        sanitized_file_context = {}  # Only paths, no content
        
        if uploaded_files:
            file_metadata, file_paths = self.sanitize_files_for_llm(uploaded_files)
            logger.info(f"📁 Files sanitized for assisted mode: {len(file_metadata)} files (metadata only)")
            
            # Build sanitized context with ONLY file paths (no content/base64)
            for file_key, file_value in uploaded_files.items():
                if file_key in ['upload_history', 'conversation_id']:
                    continue
                if isinstance(file_value, str):
                    sanitized_file_context[file_key] = file_value
                elif isinstance(file_value, dict) and 'path' in file_value:
                    sanitized_file_context[file_key] = file_value['path']
        
        # Step 1: Detect workflow/tool if not already detected
        if not conv_state.detected_workflow and not conv_state.detected_tool:
            logger.info("STEP 1: Detecting workflow/tool...")
            detection_result = self._detect_workflow_or_tool(conv_state, user_message)
            
            # if not detection_result['detected']:
            if not detection_result.get('detected', False):
                # Need clarification
                question = detection_result['question']
                conv_state.add_assistant_message(question)
                conv_state.set_mode('discovery')
                
                return {
                    'type': 'question',
                    'message': question,
                    'conversation_id': conv_state.conversation_id,
                    'context': conv_state.get_context_summary()
                }
            
            # Detected - set in state
            if detection_result.get('tool_id'):
                conv_state.set_tool(detection_result['tool_id'], detection_result.get('confidence', 1.0))
            elif detection_result.get('workflow_type'):
                conv_state.set_workflow(detection_result['workflow_type'], detection_result.get('confidence', 1.0))
        
        # Step 2: Determine required parameters for detected workflow/tool
        if not conv_state.required_parameters:
            logger.info("STEP 2: Determining required parameters...")
            required_params = self._get_required_parameters(conv_state)
            conv_state.set_required_parameters(required_params)
        
        # Step 3: Extract parameters from current message and files
        # ✅ FIX: Build context with SANITIZED file info (paths only, no content)
        extraction_context = dict(conv_state.collected_parameters)
        extraction_context.update(sanitized_file_context)  # Only paths, not raw uploaded_files

        extracted_params = self._extract_parameters_from_message(
            conv_state,
            user_message,
            uploaded_files,
            extraction_context
        )
        
        for param_name, param_value in extracted_params.items():
            conv_state.add_parameter(param_name, param_value, source="extraction")
        
        # Step 4: Check if we have all required parameters
        missing_params = conv_state.get_missing_required_parameters()
        
        if missing_params:
            # Need more information
            logger.info(f"STEP 4: Missing parameters: {missing_params}")
            conv_state.set_mode('parameter_collection')
            
            question = self._generate_parameter_question(conv_state, missing_params)
            conv_state.add_assistant_message(question)
            
            return {
                'type': 'question',
                'message': question,
                'conversation_id': conv_state.conversation_id,
                'context': conv_state.get_context_summary(),
                'missing_parameters': missing_params,
                'progress': f"{len(conv_state.collected_parameters)}/{len(conv_state.required_parameters)} parameters collected"
            }
        
        # Step 5: All parameters collected - ready to execute!
        logger.info("STEP 5: All parameters collected, ready to execute")
        conv_state.mark_ready_for_execution()
        
        # Build context (only collected parameters - file paths, not content)
        context = dict(conv_state.collected_parameters)
        
        # CHECK: Is this a template workflow or API tool?
        if conv_state.detected_workflow and conv_state.detected_workflow in self.template_workflows:
            # TEMPLATE WORKFLOW - Call appropriate handler
            workflow_info = self.template_workflows[conv_state.detected_workflow]
            handler_type = workflow_info['handler']
            
            logger.info(f"🎯 Template workflow detected: {conv_state.detected_workflow}")
            logger.info(f"📞 Calling handler: {handler_type}")
            
            try:
                if handler_type == 'autonomous_document_crew':
                    # Call engagement letter generator
                    from autonomous_document_crew import AutonomousDocumentCrew
                    
                    crew = AutonomousDocumentCrew(together_api_key=os.getenv('TOGETHER_API_KEY'))
                    result = crew.generate_engagement_letters(
                        excel_path=context.get('excel_path'),
                        client_type=context.get('client_type', 'exempt_organization'),
                        firm_type=context.get('firm_type', 'harshwal'),
                        output_format=context.get('output_format', 'word')
                    )
                    
                elif handler_type == 'tax_orchestration':
                    # Call tax orchestration
                    from tax_orchestration_main import TaxProcessingOrchestrator
                    
                    orchestrator = TaxProcessingOrchestrator(together_api_key=os.getenv('TOGETHER_API_KEY'))
                    result = orchestrator.run_complete_workflow(
                        workflow_type=conv_state.detected_workflow,
                        client_data=context
                    )
                    
                else:
                    raise ValueError(f"Unknown handler type: {handler_type}")
                
                # Convert result to standard format
                if result.get('success'):
                    # Extract download URLs from result
                    download_urls = []
                    
                    if 'generated_files' in result:
                        # Engagement letters format
                        for file_info in result['generated_files']:
                            # Get filename from path (file_info has 'path', not 'filename')
                            file_path = file_info.get('path', '')
                            filename = os.path.basename(file_path) if file_path else 'document.docx'
                            download_urls.append({
                                'url': f"/download/{filename}",
                                'filename': filename,
                                'full_path': file_path  # Include full path for reference
                            })
                    
                    elif 'result' in result and 'files' in result['result']:
                        # Tax package format
                        files_dict = result['result']['files']
                        for section, section_files in files_dict.items():
                            if isinstance(section_files, dict):
                                for file_type, file_path in section_files.items():
                                    download_urls.append({
                                        'url': f"/download/{os.path.basename(file_path)}",
                                        'filename': os.path.basename(file_path)
                                    })
                    
                    final_result = {
                        'success': True,
                        'type': 'action',
                        'message': f"{conv_state.detected_workflow.replace('_', ' ').title()} completed successfully!",
                        'workflow_type': conv_state.detected_workflow,
                        'download_urls': download_urls,
                        'output_directory': result.get('output_directory', ''),  # Add output directory
                        'timestamp': datetime.now().isoformat()
                    }
                else:
                    final_result = {
                        'success': False,
                        'type': 'error',
                        'message': f"Error: {result.get('error', 'Unknown error')}",
                        'timestamp': datetime.now().isoformat()
                    }
                
                # Record execution
                conv_state.record_execution(final_result)
                
                if final_result.get('type') == 'action':
                    conv_state.add_assistant_message('Task completed successfully!')
                
                logger.info("✅ ASSISTED MODE: Template workflow complete")
                return final_result
                
            except Exception as e:
                logger.error(f"❌ Template workflow execution error: {e}", exc_info=True)
                error_result = {
                    'success': False,
                    'type': 'error',
                    'message': f"Error executing workflow: {str(e)}",
                    'timestamp': datetime.now().isoformat()
                }
                conv_state.record_execution(error_result)
                return error_result
        
        else:
            # API TOOL - Call MetaOrchestrator (existing behavior)
            final_prompt = self._build_final_prompt(conv_state)
            
            # ✅ FIX: Add file summary to prompt (metadata only, not content)
            if file_metadata:
                file_summary = "\n\nUploaded files:\n"
                for fm in file_metadata:
                    file_summary += f"- {fm['name']} ({fm['type']}, {fm['size_kb']}KB) at path: {fm['path']}\n"
                final_prompt = final_prompt + file_summary
            
            # ✅ FIX: Safety check - truncate if too long
            if len(final_prompt) > 6000:
                logger.warning(f"⚠️ Final prompt too long ({len(final_prompt)} chars), truncating to 6000")
                final_prompt = final_prompt[:6000] + "...[truncated]"
            
            logger.info(f"📤 Prompt length for LLM: {len(final_prompt)} chars")
            logger.info("🚀 Calling MetaOrchestrator with complete parameters...")
            
            # Call EXISTING MetaOrchestrator
            result = self.meta_orchestrator.process_request(final_prompt, context)
            
            # Record execution
            conv_state.record_execution(result)
            
            # Add assistant response
            if result.get('type') == 'conversation':
                conv_state.add_assistant_message(result.get('message', 'Response generated'))
            elif result.get('type') == 'action':
                conv_state.add_assistant_message('Task completed successfully!')
            
            logger.info("✅ ASSISTED MODE: Workflow complete")
            
            return result
    
    def _detect_workflow_or_tool(
        self,
        conv_state: ConversationState,
        user_message: str
    ) -> Dict[str, Any]:
        """
        Use AI to detect what the user wants to do
        Now checks BOTH template workflows AND API tools
        Returns: {'detected': bool, 'tool_id': str, 'workflow_type': str, 'question': str}
        """
        message_lower = user_message.lower()
        
        # STEP 1: Check for template workflow keywords first (higher priority)
        for workflow_key, workflow_info in self.template_workflows.items():
            for keyword in workflow_info['keywords']:
                if keyword in message_lower:
                    logger.info(f"✅ Template workflow detected: {workflow_key}")
                    return {
                        'detected': True,
                        'workflow_type': workflow_key,
                        'confidence': 0.95,
                        'reasoning': f"Keyword '{keyword}' matched template workflow '{workflow_key}'"
                    }
        
        # STEP 2: Use AI to detect from tool catalog
        # Build context with available tools
        tools_info = []
        for tool in self.available_tools:
            tools_info.append({
                'id': tool['id'],
                'name': tool['name'],
                'description': tool['description'],
                'category': tool['category']
            })
        
        # Add template workflows to context
        for workflow_key, workflow_info in self.template_workflows.items():
            tools_info.append({
                'id': workflow_key,
                'name': workflow_key.replace('_', ' ').title(),
                'description': workflow_info['description'],
                'category': 'template_workflow'
            })
        
        prompt = f"""You are helping a user with accounting and tax work. Analyze their request and determine what they want to do.

AVAILABLE TOOLS ({len(tools_info)}):
{json.dumps(tools_info, indent=2)}

CONVERSATION HISTORY:
{conv_state.get_conversation_history_text()}

CURRENT MESSAGE:
{user_message}

TASK: Determine what the user wants to do.

If you can identify a SPECIFIC TOOL, respond with:
{{"detected": true, "tool_id": "tool_id_here", "confidence": 0.9, "reasoning": "..."}}

If you detect a TEMPLATE WORKFLOW (engagement_letters, tax_package, complete_workflow), respond with:
{{"detected": true, "workflow_type": "workflow_here", "confidence": 0.9, "reasoning": "..."}}

If you're NOT SURE, respond with:
{{"detected": false, "question": "Clarifying question to ask user", "suggestions": ["option1", "option2"]}}

Be conversational and helpful in questions."""
        
        try:
            # Create simple agent for detection
            detector_agent = Agent(
                role='Intent Detector',
                goal='Understand what the user wants to accomplish',
                backstory='You are an expert at understanding user needs for accounting and audit tasks.',
                llm=self.llm,
                verbose=False
            )
            
            task = Task(
                description=prompt,
                agent=detector_agent,
                expected_output="JSON response with detection result"
            )
            
            crew = Crew(agents=[detector_agent], tasks=[task], verbose=False)
            result = crew.kickoff()
            
            # Parse result
            result_str = result.raw if hasattr(result, 'raw') else str(result)
            
            # Extract JSON
            import re
            json_match = re.search(r'\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}', result_str)
            if json_match:
                detection_data = json.loads(json_match.group())
                logger.info(f"Detection result: {detection_data}")
                return detection_data
            else:
                # Fallback
                return {
                    'detected': False,
                    'question': "What would you like me to help you with? I can assist with tax packages, engagement letters, or various audit tools."
                }
        
        except Exception as e:
            logger.error(f"Detection error: {e}", exc_info=True)
            return {
                'detected': False,
                'question': "I'd like to help! Could you tell me more about what you're trying to accomplish?"
            }
    
    def _get_required_parameters(self, conv_state: ConversationState) -> List[str]:
        """
        Get required parameters for detected workflow/tool
        Now handles both API tools AND template workflows
        """
        # Check if it's a template workflow first
        if conv_state.detected_workflow and conv_state.detected_workflow in self.template_workflows:
            workflow_info = self.template_workflows[conv_state.detected_workflow]
            return workflow_info['required_params']
        
        # Otherwise check API tools
        if conv_state.detected_tool:
            # Get from tool catalog
            tool_info = self.api_client.get_tool_info(conv_state.detected_tool) if self.api_client else None
            if tool_info and 'required_params' in tool_info:
                return [param['name'] for param in tool_info['required_params']]
            
            # Fallback: Common parameters per tool
            tool_params = {
                'accufund_formatter': ['file'],
                'tracker_1099': ['file', 'action'],
                'directory_maker': ['file'],
                'gl_comparison': ['ap_file', 'gl_file'],
                'capital_outlay': ['gl_file'],
                'audit_liability': ['check_register_file', 'fiscal_year_end'],
                'soc1_process_control': ['document_file']
            }
            return tool_params.get(conv_state.detected_tool, ['file'])
        
        # Legacy workflow handling
        elif conv_state.detected_workflow:
            # Workflow parameters
            workflow_params = {
                'tax_package': ['client_name', 'excel_path', 'draft_type', 'tax_year'],
                'engagement_letters': ['excel_path', 'client_type', 'firm_type'],
                'complete': ['client_name', 'tax_excel_path', 'engagement_excel_path', 'client_type', 'firm_type', 'draft_type', 'tax_year']
            }
            return workflow_params.get(conv_state.detected_workflow, [])
        
        return []
    
    def _extract_parameters_from_message(
        self,
        conv_state: ConversationState,
        user_message: str,
        uploaded_files: Optional[Dict[str, Any]],
        context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Extract parameters from user message using NLP
        Now handles MENU SELECTIONS for template workflows
        """
        extracted = {}

        # ========================================================================
        # RRF Status Tracker - Single Excel file with EIN column
        # ========================================================================
        if conv_state.detected_tool == 'rrf_status_tracker':
            logger.info("🔍 RRF Status Tracker: Checking for Excel file")
            
            # Check for uploaded Excel file
            if uploaded_files:
                excel_path = uploaded_files.get('excel_path') or uploaded_files.get('file')
                if excel_path:
                    extracted['file'] = excel_path
                    logger.info(f"✅ Excel file found: {os.path.basename(excel_path)}")
                    
                    # Check for update_monday parameter
                    if 'monday' in user_message.lower():
                        if 'no' in user_message.lower() or 'don\'t' in user_message.lower():
                            extracted['update_monday'] = False
                        else:
                            extracted['update_monday'] = True
                    
                    return extracted
            
            logger.warning("⚠️ No Excel file found for RRF Status Tracker")
            return extracted

        # ========================================================================
        # ✨ ENHANCED: Multi-file detection for prepaid_expense_analysis
        # ========================================================================
        if conv_state.detected_tool == 'prepaid_expense_analysis':
            logger.info("🔍 Prepaid Expense Analysis: Smart file detection")
            
            # ✅ FIXED: Get all uploaded files from conversation state
            # ConversationState tracks files via uploaded_files dict (not .files attribute)
            all_uploaded_files = []
            
            # Priority 1: Check uploaded_files parameter (current request)
            if uploaded_files:
                for file_key, file_path in uploaded_files.items():
                    if file_key != 'upload_history' and isinstance(file_path, str):
                        from pathlib import Path
                        file_path_obj = Path(file_path)
                        all_uploaded_files.append({
                            'path': file_path,
                            'original_name': file_path_obj.name,
                            'type': file_path_obj.suffix.lower(),
                            'upload_order': len(all_uploaded_files) + 1
                        })
            
            # Priority 2: Check upload_history if available
            if uploaded_files and 'upload_history' in uploaded_files:
                upload_history = uploaded_files['upload_history']
                logger.info(f"📂 Found {len(upload_history)} files in upload_history")
                
                # Merge with all_uploaded_files (avoid duplicates)
                existing_paths = {f['path'] for f in all_uploaded_files}
                for hist_file in upload_history:
                    if hist_file['path'] not in existing_paths:
                        all_uploaded_files.append(hist_file)
            
            # If we still don't have files, check context for previously uploaded files
            if len(all_uploaded_files) < 3 and context:
                for key in ['excel_path', 'latest_excel', 'latest_pdf', 'pdf_file', 'word_file']:
                    if key in context and context[key]:
                        file_path = context[key]
                        # Check if not already added
                        if not any(f['path'] == file_path for f in all_uploaded_files):
                            from pathlib import Path
                            file_path_obj = Path(file_path)
                            all_uploaded_files.append({
                                'path': file_path,
                                'original_name': file_path_obj.name,
                                'type': file_path_obj.suffix.lower(),
                                'upload_order': len(all_uploaded_files) + 1
                            })
            
            upload_history = all_uploaded_files
            logger.info(f"📂 Total files detected: {len(upload_history)}")
            
            # ✅ CRITICAL: Check if we have enough files
            if not upload_history or len(upload_history) < 3:
                logger.warning(f"⚠️ Prepaid analysis needs 3 files, found: {len(upload_history)}")
                if upload_history:
                    for i, f in enumerate(upload_history, 1):
                        logger.warning(f"   [{i}] {f['original_name']} ({f['type']})")
                # Don't extract anything - let the system ask for file uploads
                return extracted
            # ✅ Process upload_history (we have 3+ files)
            logger.info(f"📂 Found {len(upload_history)} files in upload history")
            
            # Separate files by type
            excel_files = [f for f in upload_history if f['type'] in ['.xlsx', '.xls', '.csv']]
            pdf_files = [f for f in upload_history if f['type'] == '.pdf']
            
            logger.info(f"   Excel files: {len(excel_files)}")
            logger.info(f"   PDF files: {len(pdf_files)}")
            
            # STRATEGY: First 2 Excel = GL and TB, 3rd file (Excel or PDF) = Invoice
            if len(excel_files) >= 2:
                # First Excel = GL
                extracted['gl_file'] = excel_files[0]['path']
                logger.info(f"✅ GL file: {excel_files[0]['original_name']}")
                
                # Second Excel = TB
                extracted['tb_file'] = excel_files[1]['path']
                logger.info(f"✅ TB file: {excel_files[1]['original_name']}")
                
                # Third file = Invoice (prefer Excel, fallback to PDF)
                if len(excel_files) >= 3:
                    extracted['invoice_file'] = excel_files[2]['path']
                    logger.info(f"✅ Invoice file (Excel): {excel_files[2]['original_name']}")
                elif pdf_files:
                    extracted['invoice_file'] = pdf_files[0]['path']
                    logger.info(f"✅ Invoice file (PDF): {pdf_files[0]['original_name']}")
                else:
                    logger.warning("⚠️ No invoice file found")
                
                # Return early if we extracted all 3 prepaid files
                if 'gl_file' in extracted and 'tb_file' in extracted and 'invoice_file' in extracted:
                    logger.info("✅ All 3 prepaid files extracted successfully")
                    return extracted
            else:
                logger.warning(f"⚠️ Only found {len(excel_files)} Excel files, need at least 2")
                # Don't extract - let system ask for proper files
                return extracted
                # Extract from uploaded files (highest priority)
        if uploaded_files:
            for file_key, file_path in uploaded_files.items():
                # Skip upload_history (not a file path)
                if file_key == 'upload_history':
                    continue
                # Map generic keys to specific parameter names
                if 'excel' in file_key.lower() or 'file' in file_key.lower() or 'pdf' in file_key.lower():
                    required = conv_state.required_parameters
                    
                    # Check for specific Excel path parameters
                    if 'tax_excel_path' in required and 'tax' not in extracted:
                        extracted['tax_excel_path'] = file_path
                    elif 'engagement_excel_path' in required and 'engagement' not in extracted:
                        extracted['engagement_excel_path'] = file_path
                    elif 'excel_path' in required:
                        extracted['excel_path'] = file_path
                    elif 'gl_file' in required and 'gl' not in extracted:
                        extracted['gl_file'] = file_path
                    elif 'file' in required:
                        extracted['file'] = file_path
                    elif 'document_file' in required:
                        extracted['document_file'] = file_path
                else:
                    extracted[file_key] = file_path
        
        # Extract from message text - SEQUENTIAL EXTRACTION
        message_lower = user_message.lower().strip()
        
        # Get the NEXT missing parameter (in order)
        next_missing_param = None
        for param in conv_state.required_parameters:
            if param not in conv_state.collected_parameters:
                next_missing_param = param
                break
        
        # Only extract the NEXT missing parameter to prevent over-extraction
        # Example: User says "2" → only extract client_type, NOT firm_type
        
        # MENU SELECTION: Client type (only if it's the next parameter to collect)
        if next_missing_param == 'client_type':
            if message_lower in ['1', '1️⃣', 'nonprofit', '501c3', 'tax-exempt', 'exempt organization']:
                extracted['client_type'] = 'exempt_organization'
            elif message_lower in ['2', '2️⃣', 'business', 'corporation', 'llc', 'company']:
                extracted['client_type'] = 'business'
            elif message_lower in ['3', '3️⃣', 'individual', 'personal']:
                extracted['client_type'] = 'individual'
            # Check for keywords in longer messages
            elif any(word in message_lower for word in ['nonprofit', '501c3', 'charity', 'exempt']):
                extracted['client_type'] = 'exempt_organization'
            elif any(word in message_lower for word in ['business', 'corporation', 'llc', 'company']):
                extracted['client_type'] = 'business'
            elif any(word in message_lower for word in ['individual', 'person', 'personal']):
                extracted['client_type'] = 'individual'
        
        # MENU SELECTION: Firm type (only if it's the next parameter to collect)
        elif next_missing_param == 'firm_type':
            if message_lower in ['1', '1️⃣', 'harshwal', 'harshwal & company', 'harshwal and company']:
                extracted['firm_type'] = 'harshwal'
            elif message_lower in ['2', '2️⃣', 'blue arrow', 'bluearrow', 'blue arrow group']:
                extracted['firm_type'] = 'bluearrow'
            # Check for keywords in longer messages
            elif 'harshwal' in message_lower:
                extracted['firm_type'] = 'harshwal'
            elif 'blue arrow' in message_lower or 'bluearrow' in message_lower:
                extracted['firm_type'] = 'bluearrow'
        
        # MENU SELECTION: Draft type (only if it's the next parameter to collect)
        elif next_missing_param == 'draft_type':
            if message_lower in ['1', '1️⃣', 'preliminary', 'preliminary draft']:
                extracted['draft_type'] = 'Preliminary Draft'
            elif message_lower in ['2', '2️⃣', 'revised', 'revised draft']:
                extracted['draft_type'] = 'Revised Draft'
            elif message_lower in ['3', '3️⃣', 'final', 'final package', 'final draft']:
                extracted['draft_type'] = 'Final Package'
            # Check for keywords in longer messages
            elif 'preliminary' in message_lower:
                extracted['draft_type'] = 'Preliminary Draft'
            elif 'revised' in message_lower:
                extracted['draft_type'] = 'Revised Draft'
            elif 'final' in message_lower:
                extracted['draft_type'] = 'Final Package'
        
        # 1099 action (only if it's the next parameter to collect)
        elif next_missing_param == 'action' and conv_state.detected_tool == 'tracker_1099':
            if 'add' in message_lower:
                extracted['action'] = 'add'
            elif 'classify' in message_lower:
                extracted['action'] = 'classify'
            elif 'report' in message_lower:
                extracted['action'] = 'report'
        
        # Tax year (only if it's the next parameter to collect) - extract 4-digit year
        elif next_missing_param == 'tax_year':
            import re
            year_match = re.search(r'\b(20\d{2})\b', user_message)
            if year_match:
                extracted['tax_year'] = year_match.group(1)
            elif message_lower in ['default', 'current', 'this year']:
                extracted['tax_year'] = str(datetime.now().year)
        
        # Completion date (only if it's the next parameter to collect)
        elif next_missing_param == 'completion_date':
            import re
            date_match = re.search(r'\b(\d{4}-\d{2}-\d{2})\b', user_message)
            if date_match:
                extracted['completion_date'] = date_match.group(1)
            elif message_lower in ['default', 'today']:
                extracted['completion_date'] = datetime.now().strftime('%Y-%m-%d')
        
        # Client name (only if it's the next parameter to collect) - look for quoted text or capitalized words
        elif next_missing_param == 'client_name':
            import re
            # Look for quoted text
            quoted = re.search(r'"([^"]+)"', user_message)
            if quoted:
                extracted['client_name'] = quoted.group(1)
            else:
                # If message doesn't look like a menu selection, treat whole message as client name
                if not any(indicator in message_lower for indicator in ['1', '2', '3', 'nonprofit', 'business', 'harshwal', 'preliminary']):
                    # Look for capitalized phrases
                    words = user_message.split()
                    capitalized = []
                    for word in words:
                        if word and word[0].isupper() and word not in ['I', 'The', 'A', 'An']:
                            capitalized.append(word)
                    if capitalized and len(capitalized) <= 6:
                        extracted['client_name'] = ' '.join(capitalized)
        
        logger.info(f"Extracted parameters: {extracted}")
        return extracted
    
    def _generate_parameter_question(
        self,
        conv_state: ConversationState,
        missing_params: List[str]
    ) -> str:
        """
        Generate natural question to collect missing parameters
        Now includes BEAUTIFUL MENUS for template workflow parameters
        """
        # Get first missing parameter
        param = missing_params[0]
        
        # MENU: Client Type (for engagement letters)
        if param == 'client_type':
            return """📋 **Select Client Type:**

1️⃣ Nonprofit (501c3) - Tax-exempt organizations
2️⃣ Business - Corporations, LLCs, Partnerships  
3️⃣ Individual - Personal tax clients

Please respond with the number (1, 2, or 3) or the type name."""
        
        # MENU: Firm Type (for engagement letters)
        if param == 'firm_type':
            return """🏢 **Select Your Firm:**

1️⃣ Harshwal & Company
2️⃣ Blue Arrow Group

Please respond with the number (1 or 2) or the firm name."""
        
        # MENU: Draft Type (for tax packages)
        if param == 'draft_type':
            return """📄 **Select Draft Type:**

1️⃣ Preliminary Draft - Initial review version
2️⃣ Revised Draft - Updated after client feedback
3️⃣ Final Package - Ready for submission

Please respond with the number (1, 2, or 3) or the draft type."""
        
        # File upload prompts
        if param == 'file' or 'file' in param:
            return f"📎 Please upload the required file to continue."
        
        if param == 'excel_path' or param == 'tax_excel_path' or param == 'engagement_excel_path':
            file_type_map = {
                'excel_path': 'Excel file',
                'tax_excel_path': 'Excel file for tax package (cover letter data)',
                'engagement_excel_path': 'Excel file for engagement letters (client data)'
            }
            file_desc = file_type_map.get(param, 'Excel file')
            return f"📎 Please upload the {file_desc}."
        
        # Text input prompts
        if param == 'client_name':
            return "What's the name of the client/organization?"
        
        if param == 'action':
            return """What would you like to do?
• Add vendors
• Classify vendors
• Generate report"""
        
        if param == 'tax_year':
            current_year = datetime.now().year
            return f"Which tax year? (Default: {current_year})"
        
        if param == 'completion_date':
            today = datetime.now().strftime('%Y-%m-%d')
            return f"What's the completion date? (Format: YYYY-MM-DD, Default: {today})"
        
        if param == 'ap_file':
            return "📎 Please upload the AP Aging file."
        
        if param == 'gl_file':
            return "📎 Please upload the General Ledger file."
        
        # Generic fallback
        return f"I need the following information: {param.replace('_', ' ')}"
    
    def _build_final_prompt(self, conv_state: ConversationState) -> str:
        """
        Build final prompt for execution based on collected parameters
        Handles both API tools and template workflows
        """
        if conv_state.detected_workflow:
            workflow_name = conv_state.detected_workflow.replace('_', ' ').title()
            return f"Execute {workflow_name} workflow with the provided parameters"
        
        elif conv_state.detected_tool:
            tool_name = conv_state.detected_tool.replace('_', ' ').title()
            return f"Execute {tool_name} with the provided parameters"
        
        return "Execute the requested workflow"
    
    def reset_conversation(self, conversation_id: str) -> bool:
        """Reset conversation to start fresh"""
        return conversation_manager.delete_conversation(conversation_id)
    
    def get_conversation_status(self, conversation_id: str) -> Optional[Dict[str, Any]]:
        """Get current conversation status"""
        conv_state = conversation_manager.get_conversation(conversation_id)
        if not conv_state:
            return None
        
        return {
            'conversation_id': conversation_id,
            'mode': conv_state.mode,
            'detected_workflow': conv_state.detected_workflow,
            'detected_tool': conv_state.detected_tool,
            'collected_parameters': list(conv_state.collected_parameters.keys()),
            'missing_parameters': conv_state.get_missing_required_parameters(),
            'is_ready_to_execute': conv_state.is_ready_to_execute,
            'message_count': len(conv_state.messages)
        }






























