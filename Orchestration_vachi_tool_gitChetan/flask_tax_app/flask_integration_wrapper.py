"""
Flask Integration Wrapper for Conversational Orchestrator
PRESERVES ALL EXISTING BEHAVIOR - Adds conversational mode as opt-in feature
"""

import os
import sys
import logging
from typing import Dict, Any, Optional
from pathlib import Path

# Add parent directory to path
PARENT_DIR = Path(__file__).parent.parent
sys.path.insert(0, str(PARENT_DIR))

from conversational_orchestrator import ConversationalOrchestrator
from conversation_state import conversation_manager

logger = logging.getLogger(__name__)


class FlaskOrchestratorWrapper:
    """
    Wrapper that decides between:
    - EXISTING: Direct MetaOrchestrator (preserved, unchanged)
    - NEW: ConversationalOrchestrator (opt-in conversational mode)
    
    KEY PRINCIPLE: All existing code paths work exactly as before
    """
    
    def __init__(self, meta_orchestrator, api_client=None, together_api_key=None):
        """
        Initialize wrapper with existing orchestrator
        
        Args:
            meta_orchestrator: Your existing MetaOrchestrator (unchanged)
            api_client: VachiAPIClient instance (optional)
            together_api_key: Together AI key (optional)
        """
        self.meta_orchestrator = meta_orchestrator
        self.api_client = api_client
        
        # Try to initialize conversational orchestrator
        self.conversational_enabled = False
        try:
            api_key = together_api_key or os.getenv('TOGETHER_API_KEY')
            if api_key:
                self.conversational_orchestrator = ConversationalOrchestrator(
                    meta_orchestrator=meta_orchestrator,
                    api_client=api_client,
                    together_api_key=api_key
                )
                self.conversational_enabled = True
                logger.info("✅ Conversational mode ENABLED")
            else:
                logger.warning("⚠️ TOGETHER_API_KEY not found - conversational mode disabled")
        except Exception as e:
            logger.warning(f"⚠️ Could not initialize conversational mode: {e}")
            self.conversational_enabled = False
        
        logger.info("=" * 70)
        logger.info("FLASK ORCHESTRATOR WRAPPER INITIALIZED")
        logger.info(f"Conversational Mode: {'ENABLED' if self.conversational_enabled else 'DISABLED'}")
        logger.info(f"Existing Behavior: PRESERVED")
        logger.info("=" * 70)
    
    def process_request(
        self,
        prompt: str,
        context: Optional[Dict[str, Any]] = None,
        conversation_id: Optional[str] = None,
        enable_conversation: bool = True
    ) -> Dict[str, Any]:
        """
        Main entry point - routes to appropriate orchestrator
        
        Args:
            prompt: User prompt/message
            context: Context dict with files, parameters
            conversation_id: Conversation ID for conversational mode
            enable_conversation: Whether to use conversational mode
        
        Returns:
            Result dict from orchestrator
        """
        context = context or {}
        
        logger.info("=" * 70)
        logger.info("FLASK WRAPPER: ROUTING REQUEST")
        logger.info("=" * 70)
        logger.info(f"Prompt: {prompt[:100]}...")
        logger.info(f"Context keys: {list(context.keys())}")
        logger.info(f"Conversation ID: {conversation_id}")
        logger.info(f"Conversational mode enabled: {enable_conversation and self.conversational_enabled}")
        
        # DECISION LOGIC: When to use conversational mode?
        use_conversational = (
            enable_conversation and  # User hasn't disabled it
            self.conversational_enabled and  # System supports it
            conversation_id  # We have a conversation ID
        )
        
        if use_conversational:
            logger.info("🤝 ROUTING TO: Conversational Orchestrator")
            return self._use_conversational_mode(prompt, context, conversation_id)
        else:
            logger.info("⚡ ROUTING TO: Existing MetaOrchestrator (Direct)")
            return self._use_existing_mode(prompt, context)
    
    def _use_existing_mode(
        self,
        prompt: str,
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Use EXISTING MetaOrchestrator - unchanged behavior
        This is the default and preserves all existing functionality
        """
        logger.info("=" * 70)
        logger.info("USING EXISTING MODE (UNCHANGED)")
        logger.info("=" * 70)
        
        try:
            # Call EXISTING MetaOrchestrator exactly as before
            result = self.meta_orchestrator.process_request(prompt, context)
            
            logger.info("✅ Existing mode completed")
            return result
        
        except Exception as e:
            logger.error(f"❌ Error in existing mode: {e}", exc_info=True)
            return {
                'success': False,
                'type': 'error',
                'error': str(e),
                'message': f"Error: {str(e)}"
            }
    
    def _use_conversational_mode(
        self,
        prompt: str,
        context: Dict[str, Any],
        conversation_id: str
    ) -> Dict[str, Any]:
        """
        Use NEW ConversationalOrchestrator
        Provides guided assistance with parameter collection
        """
        logger.info("=" * 70)
        logger.info("USING CONVERSATIONAL MODE (NEW)")
        logger.info("=" * 70)
        
        try:
            # Extract uploaded files from context
            uploaded_files = {}
            file_keys = ['excel_path', 'tax_excel_path', 'engagement_excel_path', 
                        'file', 'gl_file', 'ap_file', 'document_file',
                        'check_register_file', 'subsequent_gl_file']
            
            for key in file_keys:
                if key in context and context[key]:
                    uploaded_files[key] = context[key]
            
            # Call conversational orchestrator
            result = self.conversational_orchestrator.process_message(
                conversation_id=conversation_id,
                user_message=prompt,
                uploaded_files=uploaded_files if uploaded_files else None
            )
            
            logger.info("✅ Conversational mode completed")
            logger.info(f"Result type: {result.get('type')}")
            
            return result
        
        except Exception as e:
            logger.error(f"❌ Error in conversational mode: {e}", exc_info=True)
            
            # FALLBACK: Use existing mode if conversational fails
            logger.warning("⚠️ Falling back to existing mode")
            return self._use_existing_mode(prompt, context)
    
    def reset_conversation(self, conversation_id: str) -> bool:
        """Reset a conversation (for conversational mode)"""
        if self.conversational_enabled:
            return self.conversational_orchestrator.reset_conversation(conversation_id)
        return False
    
    def get_conversation_status(self, conversation_id: str) -> Optional[Dict[str, Any]]:
        """Get conversation status (for conversational mode)"""
        if self.conversational_enabled:
            return self.conversational_orchestrator.get_conversation_status(conversation_id)
        return None
    
    def is_conversational_enabled(self) -> bool:
        """Check if conversational mode is available"""
        return self.conversational_enabled


# ============================================================================
# HELPER FUNCTIONS FOR FLASK INTEGRATION
# ============================================================================

def should_enable_conversation_for_request(request_data: Dict[str, Any]) -> bool:
    """
    Determine if a request should use conversational mode
    
    This function can be used in Flask routes to decide mode.
    Current implementation: Always enable if available (safe default)
    
    Future: Could check user preferences, request headers, etc.
    """
    # Check if user explicitly disabled conversation
    if request_data.get('disable_conversation'):
        return False
    
    # Check if this is an API call (API calls should use direct mode)
    if request_data.get('api_mode'):
        return False
    
    # Default: Enable conversational mode
    return True


def get_or_create_conversation_id_from_session(flask_session) -> str:
    """
    Get conversation ID from Flask session or create new one
    
    Args:
        flask_session: Flask session object
    
    Returns:
        Conversation ID string
    """
    if 'conversation_id' not in flask_session:
        import secrets
        flask_session['conversation_id'] = secrets.token_hex(16)
    
    return flask_session['conversation_id']


def clear_conversation_from_session(flask_session) -> None:
    """
    Clear conversation ID from Flask session
    Use when starting new conversation
    """
    if 'conversation_id' in flask_session:
        old_id = flask_session['conversation_id']
        
        # Clean up conversation state
        conversation_manager.delete_conversation(old_id)
        
        # Remove from session
        del flask_session['conversation_id']
        
        logger.info(f"Cleared conversation: {old_id}")


# ============================================================================
# BACKWARD COMPATIBILITY
# ============================================================================

def create_backward_compatible_wrapper(meta_orchestrator, api_client=None):
    """
    Create wrapper that is 100% backward compatible
    
    If conversational mode fails to initialize, falls back to direct mode only.
    Existing code continues to work exactly as before.
    """
    try:
        wrapper = FlaskOrchestratorWrapper(
            meta_orchestrator=meta_orchestrator,
            api_client=api_client
        )
        return wrapper
    except Exception as e:
        logger.error(f"Failed to create wrapper: {e}")
        
        # Return simple wrapper that just calls meta_orchestrator
        class SimpleWrapper:
            def __init__(self, meta_orch):
                self.meta_orchestrator = meta_orch
                self.conversational_enabled = False
            
            def process_request(self, prompt, context, **kwargs):
                return self.meta_orchestrator.process_request(prompt, context)
            
            def is_conversational_enabled(self):
                return False
        
        return SimpleWrapper(meta_orchestrator)