"""
Conversation State Manager
Tracks dialogue history and parameter collection for conversational workflows
ISOLATED MODULE - Does not modify existing functionality
"""

import json
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime
from dataclasses import dataclass, field, asdict

logger = logging.getLogger(__name__)


@dataclass
class ConversationMessage:
    """Single message in conversation"""
    role: str  # 'user' or 'assistant'
    content: str
    timestamp: str
    files: Optional[Dict[str, Any]] = None
    metadata: Optional[Dict[str, Any]] = None

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class ConversationState:
    """
    Tracks complete conversation state for a user session
    
    This is the core state management for conversational workflows.
    It knows nothing about specific tools - that's handled by orchestrator.
    """
    conversation_id: str
    user_id: str = "default_user"
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    updated_at: str = field(default_factory=lambda: datetime.now().isoformat())
    
    # Conversation history
    messages: List[ConversationMessage] = field(default_factory=list)
    
    # Workflow detection
    detected_workflow: Optional[str] = None  # 'tax_package', 'engagement_letters', etc.
    detected_tool: Optional[str] = None      # Specific tool ID from catalog
    confidence: float = 0.0                   # Confidence in detection
    
    # Parameter collection
    collected_parameters: Dict[str, Any] = field(default_factory=dict)
    required_parameters: List[str] = field(default_factory=list)
    optional_parameters: List[str] = field(default_factory=list)
    
    # Uploaded files tracking
    uploaded_files: Dict[str, str] = field(default_factory=dict)  # {file_type: path}
    
    # Execution state
    is_ready_to_execute: bool = False
    execution_count: int = 0
    last_execution_result: Optional[Dict[str, Any]] = None
    
    # Conversation mode
    mode: str = "discovery"  # discovery, parameter_collection, validation, execution, complete
    
    def add_message(self, role: str, content: str, files: Optional[Dict[str, Any]] = None) -> None:
        """Add message to conversation history"""
        message = ConversationMessage(
            role=role,
            content=content,
            timestamp=datetime.now().isoformat(),
            files=files
        )
        self.messages.append(message)
        self.updated_at = datetime.now().isoformat()
        
        logger.info(f"[{self.conversation_id}] {role}: {content[:100]}...")
    
    def add_user_message(self, content: str, files: Optional[Dict[str, Any]] = None) -> None:
        """Convenience method for user messages"""
        self.add_message('user', content, files)
    
    def add_assistant_message(self, content: str) -> None:
        """Convenience method for assistant messages"""
        self.add_message('assistant', content)
    
    def set_workflow(self, workflow_type: str, confidence: float = 1.0) -> None:
        """Set detected workflow"""
        self.detected_workflow = workflow_type
        self.confidence = confidence
        self.updated_at = datetime.now().isoformat()
        
        logger.info(f"[{self.conversation_id}] Workflow detected: {workflow_type} (confidence: {confidence})")
    
    def set_tool(self, tool_id: str, confidence: float = 1.0) -> None:
        """Set detected tool"""
        self.detected_tool = tool_id
        self.confidence = confidence
        self.updated_at = datetime.now().isoformat()
        
        logger.info(f"[{self.conversation_id}] Tool detected: {tool_id} (confidence: {confidence})")
    
    def add_parameter(self, param_name: str, param_value: Any, source: str = "user") -> None:
        """Add collected parameter"""
        self.collected_parameters[param_name] = param_value
        self.updated_at = datetime.now().isoformat()
        
        logger.info(f"[{self.conversation_id}] Parameter collected: {param_name} = {param_value} (from {source})")
    
    def add_file(self, file_key: str, file_path: str) -> None:
        """Track uploaded file"""
        self.uploaded_files[file_key] = file_path
        self.collected_parameters[file_key] = file_path
        self.updated_at = datetime.now().isoformat()
        
        logger.info(f"[{self.conversation_id}] File uploaded: {file_key} -> {file_path}")
    
    def set_required_parameters(self, params: List[str]) -> None:
        """Set required parameters for current workflow/tool"""
        self.required_parameters = params
        self.updated_at = datetime.now().isoformat()
        
        logger.info(f"[{self.conversation_id}] Required parameters: {params}")
    
    def get_missing_required_parameters(self) -> List[str]:
        """Get list of missing required parameters"""
        missing = []
        for param in self.required_parameters:
            if param not in self.collected_parameters or not self.collected_parameters[param]:
                missing.append(param)
        return missing
    
    def has_all_required_parameters(self) -> bool:
        """Check if all required parameters are collected"""
        missing = self.get_missing_required_parameters()
        return len(missing) == 0
    
    def set_mode(self, mode: str) -> None:
        """Update conversation mode"""
        old_mode = self.mode
        self.mode = mode
        self.updated_at = datetime.now().isoformat()
        
        logger.info(f"[{self.conversation_id}] Mode changed: {old_mode} -> {mode}")
    
    def mark_ready_for_execution(self) -> None:
        """Mark state as ready to execute"""
        self.is_ready_to_execute = True
        self.set_mode('validation')
        
        logger.info(f"[{self.conversation_id}] Ready for execution!")
    
    def record_execution(self, result: Dict[str, Any]) -> None:
        """Record execution result"""
        self.execution_count += 1
        self.last_execution_result = result
        self.is_ready_to_execute = False
        self.set_mode('complete')
        
        success = result.get('success', False)
        logger.info(f"[{self.conversation_id}] Execution #{self.execution_count} {'succeeded' if success else 'failed'}")
    
    def get_conversation_history_text(self, max_messages: int = 10) -> str:
        """Get conversation history as formatted text"""
        recent_messages = self.messages[-max_messages:] if len(self.messages) > max_messages else self.messages
        
        history = []
        for msg in recent_messages:
            prefix = "User" if msg.role == 'user' else "Assistant"
            history.append(f"{prefix}: {msg.content}")
        
        return "\n".join(history)
    
    def get_context_summary(self) -> str:
        """Get concise summary of current context"""
        parts = []
        
        if self.detected_workflow:
            parts.append(f"Workflow: {self.detected_workflow}")
        
        if self.detected_tool:
            parts.append(f"Tool: {self.detected_tool}")
        
        if self.collected_parameters:
            parts.append(f"Parameters: {list(self.collected_parameters.keys())}")
        
        missing = self.get_missing_required_parameters()
        if missing:
            parts.append(f"Missing: {missing}")
        
        return " | ".join(parts) if parts else "No context yet"
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization"""
        return {
            'conversation_id': self.conversation_id,
            'user_id': self.user_id,
            'created_at': self.created_at,
            'updated_at': self.updated_at,
            'messages': [msg.to_dict() for msg in self.messages],
            'detected_workflow': self.detected_workflow,
            'detected_tool': self.detected_tool,
            'confidence': self.confidence,
            'collected_parameters': self.collected_parameters,
            'required_parameters': self.required_parameters,
            'optional_parameters': self.optional_parameters,
            'uploaded_files': self.uploaded_files,
            'is_ready_to_execute': self.is_ready_to_execute,
            'execution_count': self.execution_count,
            'mode': self.mode
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'ConversationState':
        """Create from dictionary"""
        # Reconstruct messages
        messages = [
            ConversationMessage(**msg_data) 
            for msg_data in data.get('messages', [])
        ]
        
        return cls(
            conversation_id=data['conversation_id'],
            user_id=data.get('user_id', 'default_user'),
            created_at=data.get('created_at'),
            updated_at=data.get('updated_at'),
            messages=messages,
            detected_workflow=data.get('detected_workflow'),
            detected_tool=data.get('detected_tool'),
            confidence=data.get('confidence', 0.0),
            collected_parameters=data.get('collected_parameters', {}),
            required_parameters=data.get('required_parameters', []),
            optional_parameters=data.get('optional_parameters', []),
            uploaded_files=data.get('uploaded_files', {}),
            is_ready_to_execute=data.get('is_ready_to_execute', False),
            execution_count=data.get('execution_count', 0),
            last_execution_result=data.get('last_execution_result'),
            mode=data.get('mode', 'discovery')
        )
    
    def reset_for_new_workflow(self) -> None:
        """Reset state for starting new workflow (keeps history)"""
        logger.info(f"[{self.conversation_id}] Resetting for new workflow")
        
        self.detected_workflow = None
        self.detected_tool = None
        self.confidence = 0.0
        self.collected_parameters = {}
        self.required_parameters = []
        self.optional_parameters = []
        self.is_ready_to_execute = False
        self.mode = 'discovery'
        self.updated_at = datetime.now().isoformat()


class ConversationStateManager:
    """
    Manages conversation states across multiple users/sessions
    Handles state persistence and cleanup
    """
    
    def __init__(self):
        self.states: Dict[str, ConversationState] = {}
        logger.info("ConversationStateManager initialized")
    
    def create_conversation(self, conversation_id: str, user_id: str = "default_user") -> ConversationState:
        """Create new conversation state"""
        state = ConversationState(
            conversation_id=conversation_id,
            user_id=user_id
        )
        self.states[conversation_id] = state
        
        logger.info(f"Created new conversation: {conversation_id}")
        return state
    
    def get_conversation(self, conversation_id: str) -> Optional[ConversationState]:
        """Get conversation by ID"""
        return self.states.get(conversation_id)
    
    def get_or_create_conversation(self, conversation_id: str, user_id: str = "default_user") -> ConversationState:
        """Get existing or create new conversation"""
        if conversation_id in self.states:
            return self.states[conversation_id]
        return self.create_conversation(conversation_id, user_id)
    
    def delete_conversation(self, conversation_id: str) -> bool:
        """Delete conversation state"""
        if conversation_id in self.states:
            del self.states[conversation_id]
            logger.info(f"Deleted conversation: {conversation_id}")
            return True
        return False
    
    def cleanup_old_conversations(self, max_age_hours: int = 24) -> int:
        """Clean up conversations older than max_age_hours"""
        from datetime import timedelta
        
        cutoff_time = datetime.now() - timedelta(hours=max_age_hours)
        to_delete = []
        
        for conv_id, state in self.states.items():
            updated_time = datetime.fromisoformat(state.updated_at)
            if updated_time < cutoff_time:
                to_delete.append(conv_id)
        
        for conv_id in to_delete:
            self.delete_conversation(conv_id)
        
        if to_delete:
            logger.info(f"Cleaned up {len(to_delete)} old conversations")
        
        return len(to_delete)
    
    def get_active_conversation_count(self) -> int:
        """Get count of active conversations"""
        return len(self.states)
    
    def add_failed_tool(self, conversation_id: str, tool_id: str, error: str, missing_params: list = None):
        """Track a failed tool attempt"""
        conversation = self.get_conversation(conversation_id)
        if not conversation:
            return
        
        if 'failed_tools' not in conversation:
            conversation['failed_tools'] = []
        
        conversation['failed_tools'].append({
            'tool_id': tool_id,
            'error': error,
            'missing_params': missing_params or [],
            'timestamp': datetime.now().isoformat()
        })
        
        self.conversations[conversation_id] = conversation
        logger.info(f"[{conversation_id}] Tracked failed tool: {tool_id}")

    def get_last_failed_tool(self, conversation_id: str) -> dict:
        """Get the most recent failed tool attempt"""
        conversation = self.get_conversation(conversation_id)
        if not conversation or 'failed_tools' not in conversation:
            return None
        
        failed_tools = conversation.get('failed_tools', [])
        if not failed_tools:
            return None
        
        return failed_tools[-1]
    
    def clear_failed_tools(self, conversation_id: str):
        """Clear failed tool history after successful retry"""
        conversation = self.get_conversation(conversation_id)
        if conversation and 'failed_tools' in conversation:
            conversation['failed_tools'] = []
            self.conversations[conversation_id] = conversation
            logger.info(f"[{conversation_id}] Cleared failed tool history")


# Global instance (can be replaced with database later)
conversation_manager = ConversationStateManager()