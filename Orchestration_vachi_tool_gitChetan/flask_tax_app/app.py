"""
Flask Web Interface for Tax Processing Orchestration System
Real-time processing with Server-Sent Events (SSE)

TOGETHER AI VERSION WITH DUAL-MODE SUPPORT:
- Conversational Mode: Answer questions directly
- Action Mode: Generate documents using tools
- Uses Together AI API (Meta-Llama-3.1-70B-Instruct-Turbo)

FIXED: Proper handling of 1099 Tracker download URLs with purple gradient buttons
ENHANCED: Base64 file download support for Directory Maker and similar tools
FIXED: Recursive base64 extraction for deeply nested response structures
"""

import os
import sys
import json
import logging
import traceback
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, Generator
from flask import Flask, render_template, request, jsonify, send_file, session, Response
from werkzeug.utils import secure_filename
import secrets
import zipfile
import tempfile
from dotenv import load_dotenv
load_dotenv()

# Add api_clients to path for imports
API_CLIENTS_DIR = Path(__file__).parent.parent / 'api_clients'
sys.path.insert(0, str(API_CLIENTS_DIR))

# Add the parent directory to path to import existing modules
PARENT_DIR = Path(__file__).parent.parent
sys.path.insert(0, str(PARENT_DIR))

# Configure logging FIRST (before everything else)
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# CRITICAL FIX: Patch CrewAI LLM before importing orchestrators
from crewai_llm_patch import patch_crewai_llm
patch_crewai_llm()
logger.info("Applied CrewAI LLM patch for None response handling")

from intelligent_orchestrator import EnhancedIntelligentOrchestrator as IntelligentOrchestrator
from meta_orchestrator import MetaOrchestrator

# ✨ NEW: Conversational wrapper (backward compatible)
from flask_integration_wrapper import (
    FlaskOrchestratorWrapper,
    get_or_create_conversation_id_from_session,
    clear_conversation_from_session
)

# ✨ NEW: File chunking for large files (>25MB)
from file_chunker import FileChunker, needs_chunking, get_file_size_mb, merge_chunk_results

# Initialize Flask app
app = Flask(__name__)
app.config['SECRET_KEY'] = secrets.token_hex(32)
app.config['MAX_CONTENT_LENGTH'] = 1 * 1024 * 1024 * 1024  # 1GB max upload
app.config['UPLOAD_FOLDER'] = Path(__file__).parent / 'uploads'
app.config['UPLOAD_FOLDER'].mkdir(exist_ok=True)

# ✨ Chunking configuration
CHUNK_SIZE_MB = 10  # Files larger than 10MB will be chunked into 10MB parts
CHUNK_ROWS = 25000  # Rows per chunk for Excel/CSV (reduced for smaller chunks)
CHUNK_PAGES = 25    # Pages per chunk for PDF (reduced for smaller chunks)

# Allowed file extensions - Expanded for all tools
ALLOWED_EXTENSIONS = {
    # Excel files
    'xlsx', 'xls',
    # CSV files
    'csv', 'tsv',
    # Word documents
    'docx', 'doc',
    # PDF files
    'pdf',
    # Images
    'png', 'jpg', 'jpeg', 'gif', 'bmp', 'tiff',
    # Text files
    'txt', 'md',
    # Zip file
    'zip'
}

# Store workflow results temporarily (keyed by task_id)
workflow_results = {}


def cleanup_old_results():
    """Clean up workflow results older than 1 hour"""
    current_time = datetime.now()
    to_delete = []

    for task_id, result in workflow_results.items():
        if 'timestamp' in result:
            try:
                result_time = datetime.fromisoformat(result['timestamp'])
                if (current_time - result_time).total_seconds() > 3600:  # 1 hour
                    to_delete.append(task_id)
            except:
                pass

    for task_id in to_delete:
        del workflow_results[task_id]
        logger.info(f"Cleaned up old result for task {task_id}")


# ============================================================================
# JINJA2 FILTERS
# ============================================================================

@app.template_filter('basename')
def basename_filter(path):
    """Get basename of file path"""
    if not path:
        return ''
    return Path(path).name


def allowed_file(filename: str) -> bool:
    """Check if file extension is allowed"""
    if not filename or '.' not in filename:
        return False

    extension = filename.rsplit('.', 1)[1].lower()
    return extension in ALLOWED_EXTENSIONS


def get_supported_tools(file_extension: str) -> list:
    """
    Return which tools support this file type
    Helps guide users on what they can do with their uploaded file
    """
    if not file_extension:
        return []

    ext = file_extension.lower()
    tools = []

    # Excel/CSV - supported by most tools
    if ext in ['.xlsx', '.xls', '.csv']:
        tools.extend([
            'accufund_formatter',
            'tracker_1099',
            'capital_outlay',
            'audit_liability',
            'directory_maker',
            'soc1_process_control'
        ])

    # PDF - SOC-1 only
    if ext in ['.pdf']:
        tools.append('soc1_process_control')

    # Word documents - SOC-1 only
    if ext in ['.docx', '.doc']:
        tools.append('soc1_process_control')

    # Images - SOC-1 OCR
    if ext in ['.png', '.jpg', '.jpeg', '.gif', '.bmp', '.tiff']:
        tools.append('soc1_process_control')

    # Text files - SOC-1
    if ext in ['.txt', '.md']:
        tools.append('soc1_process_control')

    return tools


def get_tool_description(tool_id: str) -> str:
    """Get friendly name for tool"""
    tool_names = {
        'accufund_formatter': 'Accufund Formatter',
        'tracker_1099': '1099 Tracker',
        'capital_outlay': 'Capital Outlay Analysis',
        'audit_liability': 'Audit Liability Testing',
        'directory_maker': 'Directory Maker',
        'soc1_process_control': 'SOC-1 Process Control'
    }
    return tool_names.get(tool_id, tool_id)


def log_to_session(message: str, level: str = 'info'):
    """Store log messages in session for SSE streaming"""
    if 'logs' not in session:
        session['logs'] = []

    log_entry = {
        'timestamp': datetime.now().isoformat(),
        'level': level,
        'message': message
    }
    session['logs'].append(log_entry)
    session.modified = True


# ============================================================================
# API RESULT FORMATTING
# ============================================================================

def format_api_result_message(api_result: dict) -> str:
    """Format API result into user-friendly message for SSE streaming"""
    tool_id = api_result.get('tool_id', 'unknown')
    tool_name = api_result.get('tool_name', tool_id)

    if not api_result.get('success'):
        error = api_result.get('error', 'Unknown error')
        return f"❌ Error executing {tool_name}: {error}"

    # Get nested result if exists
    nested_result = api_result.get('result', {})

    # Format success message based on tool
    if tool_id == 'accufund_formatter':
        summary = api_result.get('summary', {})
        rows = summary.get('rows_processed', 0)
        output_file = summary.get('original_filename', 'file')
        return f"✅ Accufund formatting complete!\n📊 Processed {rows} rows\n📁 Output: formatted_{output_file}"

    elif tool_id == 'tracker_1099':
        action = nested_result.get('action', 'unknown')

        if action == 'add':
            vendors = nested_result.get('vendors_processed', 0)
            session_id = nested_result.get('session_id', '')[:8]
            return f"✅ Step 1/3: Added {vendors} vendors\n📋 Session: {session_id}..."

        elif action == 'classify':
            classified = nested_result.get('classified_count', 0)
            categories = nested_result.get('categories', {})
            msg = f"✅ Step 2/3: Classified {classified} vendors:\n"
            msg += f"  • 1099-Eligible: {categories.get('1099-Eligible', 0)}\n"
            msg += f"  • Non-Reportable: {categories.get('Non-Reportable', 0)}\n"
            msg += f"  • W-9 Required: {categories.get('W-9 Required', 0)}"
            return msg

        elif action == 'report':
            vendors = nested_result.get('vendors_count', 0)
            return f"✅ Step 3/3: Generated 1099 report\n📊 Total vendors: {vendors}"

        else:
            return f"✅ 1099 tracker: {action} completed"

    elif tool_id == 'directory_maker':
        summary = api_result.get('summary', {})
        entries = summary.get('entries_processed', 0)
        dir_type = summary.get('directory_type', 'directory')
        return f"✅ {dir_type.title()} directory created!\n📊 Entries: {entries}"

    else:
        return f"✅ {tool_name} completed successfully!"


def extract_api_download_urls(api_result: dict) -> list:
    """Extract download URLs from API result"""
    download_urls = []

    # Direct download_url
    if 'download_url' in api_result:
        url = api_result['download_url']
        filename = api_result.get('summary', {}).get('original_filename', 'file')
        download_urls.append({
            'url': url,
            'filename': f"formatted_{filename}",
            'type': 'api'
        })

    # Nested result with download_url
    nested = api_result.get('result', {})
    if 'download_url' in nested:
        url = nested['download_url']
        filename = nested.get('report_file', 'report.xlsx')
        if isinstance(filename, str):
            filename = Path(filename).name
        download_urls.append({
            'url': url,
            'filename': filename,
            'type': 'api'
        })

    return download_urls


def extract_base64_file_data(result: dict, action_result: dict) -> dict:
    """
    Extract base64 file data from API result.
    Handles Directory Maker and other tools that return base64 encoded files.
    Recursively searches through ALL nested structures.
    
    FIXED: Now properly searches result.result.data.file_base64 structure
    FIXED: Also parses JSON strings in 'message' field (conversational orchestrator wraps results as strings)
    """
    logger.info(f"🔍 Searching for base64 file data...")
    
    # Helper function to recursively search ANY dict for file_base64 or similar keys
    def recursive_search(obj, path="root", depth=0):
        if depth > 10:  # Prevent infinite recursion
            return None
        if not isinstance(obj, dict):
            return None

        # Log keys at each level for debugging
        logger.info(f"🔍 Checking {path} (depth={depth}), keys: {list(obj.keys())}")

        # Direct file_base64 at this level
        if 'file_base64' in obj and obj['file_base64']:
            logger.info(f"✅ Found file_base64 at {path} (depth={depth})")
            return {
                'filename': obj.get('filename', 'output.xlsx'),
                'content_type': obj.get('content_type', 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'),
                'data': obj.get('file_base64')
            }

        # ✨ NEW: Check for 'content' key with base64 data (Directory Maker format)
        # Directory Maker returns: { "content": "base64...", "filename": "...", "extension": "..." }
        if 'content' in obj and obj.get('filename'):
            content = obj['content']
            # Check if content looks like base64 (long string, no spaces)
            if isinstance(content, str) and len(content) > 100 and ' ' not in content[:100]:
                logger.info(f"✅ Found content+filename at {path} (depth={depth}) - likely base64 file")
                return {
                    'filename': obj.get('filename', 'output.xlsx'),
                    'content_type': obj.get('content_type', 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'),
                    'data': content
                }

        # ✨ NEW: Check for 'file' key with base64 data
        if 'file' in obj and isinstance(obj['file'], str) and len(obj.get('file', '')) > 100:
            logger.info(f"✅ Found 'file' key at {path} (depth={depth}) - likely base64 file")
            return {
                'filename': obj.get('filename', 'output.xlsx'),
                'content_type': obj.get('content_type', 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'),
                'data': obj['file']
            }

        # ✨ NEW: Check for 'base64' key directly
        if 'base64' in obj and obj['base64']:
            logger.info(f"✅ Found 'base64' key at {path} (depth={depth})")
            return {
                'filename': obj.get('filename', 'output.xlsx'),
                'content_type': obj.get('content_type', 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'),
                'data': obj['base64']
            }
        
        # ✨ NEW: Check for 'file_data' key (vachi_client format)
        if 'file_data' in obj and isinstance(obj['file_data'], dict):
            file_data = obj['file_data']
            if 'content' in file_data:
                logger.info(f"✅ Found file_data.content at {path} (depth={depth})")
                return {
                    'filename': file_data.get('filename', 'output.xlsx'),
                    'content_type': file_data.get('content_type', 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'),
                    'data': file_data['content']
                }

        # Search in common nested keys first (most likely locations)
        search_keys = ['data', 'result', 'response', 'output', 'file', 'content', 'file_data']
        for key in search_keys:
            if key in obj and isinstance(obj[key], dict):
                found = recursive_search(obj[key], f"{path}.{key}", depth + 1)
                if found:
                    return found
        
        # Also search ALL dict values (catch-all for unusual structures)
        for key, value in obj.items():
            if isinstance(value, dict) and key not in search_keys:
                found = recursive_search(value, f"{path}.{key}", depth + 1)
                if found:
                    return found
        
        return None
    
    # ✨ NEW: Check if 'message' field contains a JSON string with file data
    # The conversational orchestrator sometimes wraps the entire result as a JSON string in 'message'
    if result and 'message' in result:
        message = result.get('message', '')
        if isinstance(message, str) and message.strip().startswith('{'):
            try:
                logger.info(f"🔍 Detected JSON string in 'message' field, attempting to parse...")
                parsed_message = json.loads(message)
                if isinstance(parsed_message, dict):
                    logger.info(f"✅ Successfully parsed message JSON (keys: {list(parsed_message.keys())})")
                    # Search the parsed message for base64 data
                    found = recursive_search(parsed_message, "parsed_message")
                    if found:
                        return found
            except json.JSONDecodeError as e:
                logger.warning(f"⚠️ Failed to parse message as JSON: {e}")
    
    # Search in action_result first (most specific)
    if action_result:
        keys_info = list(action_result.keys()) if isinstance(action_result, dict) else 'N/A'
        logger.info(f"🔍 Searching action_result (keys: {keys_info})...")
        found = recursive_search(action_result, "action_result")
        if found:
            return found
    
    # Search in result
    if result:
        keys_info = list(result.keys()) if isinstance(result, dict) else 'N/A'
        logger.info(f"🔍 Searching result (keys: {keys_info})...")
        found = recursive_search(result, "result")
        if found:
            return found
    
    logger.info(f"⚠️ No base64 file data found in any nested structure")
    return None


def extract_tool_id(result: dict) -> str:
    """
    Extract tool_id from result, searching nested structures.
    Directory Maker and other tools may nest tool_id differently.
    
    FIXED: Also parses JSON strings in 'message' field
    """
    if not isinstance(result, dict):
        return 'unknown'
    
    # Direct tool_id at top level
    if result.get('tool_id'):
        return result['tool_id']
    
    # ✨ NEW: Check if 'message' field contains JSON with tool_id
    if 'message' in result:
        message = result.get('message', '')
        if isinstance(message, str) and message.strip().startswith('{'):
            try:
                parsed_message = json.loads(message)
                if isinstance(parsed_message, dict) and parsed_message.get('tool_id'):
                    logger.info(f"✅ Found tool_id in parsed message: {parsed_message['tool_id']}")
                    return parsed_message['tool_id']
            except json.JSONDecodeError:
                pass
    
    # Check nested result
    nested = result.get('result', {})
    if isinstance(nested, dict):
        if nested.get('tool_id'):
            return nested['tool_id']
        
        # Check deeper nesting (result.result.tool_id)
        deeper = nested.get('result', {})
        if isinstance(deeper, dict) and deeper.get('tool_id'):
            return deeper['tool_id']
    
    return 'unknown'


# ============================================================================
# ROUTES - Landing Page
# ============================================================================

@app.route('/')
def index():
    """Landing page with prompt input and file upload"""
    return render_template('index.html')


# ============================================================================
# ROUTES - File Upload
# ============================================================================

@app.route('/upload', methods=['POST'])
def upload_files():
    """
    Handle file uploads and store in session
    FIXED: Maintains history of ALL uploaded files
    """
    try:
        cleanup_old_results()

        # Get or create uploaded_files dict
        uploaded_files = session.get('uploaded_files', {})
        
        # Initialize upload history
        if 'upload_history' not in uploaded_files:
            uploaded_files['upload_history'] = []

        # Handle tax package Excel (backward compatibility)
        if 'tax_excel' in request.files:
            file = request.files['tax_excel']
            if file and file.filename and allowed_file(file.filename):
                filename = secure_filename(file.filename)
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                safe_filename = f"{timestamp}_{filename}"
                filepath = app.config['UPLOAD_FOLDER'] / safe_filename
                file.save(str(filepath))
                uploaded_files['tax_excel_path'] = str(filepath)
                logger.info(f"Tax Excel uploaded: {safe_filename}")

        # Handle engagement Excel (backward compatibility)
        if 'engagement_excel' in request.files:
            file = request.files['engagement_excel']
            if file and file.filename and allowed_file(file.filename):
                filename = secure_filename(file.filename)
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                safe_filename = f"{timestamp}_{filename}"
                filepath = app.config['UPLOAD_FOLDER'] / safe_filename
                file.save(str(filepath))
                uploaded_files['engagement_excel_path'] = str(filepath)
                logger.info(f"Engagement Excel uploaded: {safe_filename}")

        # Track ALL files without overwriting
        if 'excel_file' in request.files:
            file = request.files['excel_file']
            if file and file.filename and allowed_file(file.filename):
                filename = secure_filename(file.filename)
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                safe_filename = f"{timestamp}_{filename}"
                filepath = app.config['UPLOAD_FOLDER'] / safe_filename
                file.save(str(filepath))

                # Get file extension
                file_extension = Path(filename).suffix.lower()
                
                # Add to upload history
                upload_entry = {
                    'path': str(filepath),
                    'original_name': filename,
                    'safe_name': safe_filename,
                    'type': file_extension,
                    'timestamp': timestamp,
                    'upload_order': len(uploaded_files['upload_history']) + 1
                }
                uploaded_files['upload_history'].append(upload_entry)
                
                # Smart storage based on file type
                if file_extension == '.pdf':
                    uploaded_files['pdf_file'] = str(filepath)
                    uploaded_files['latest_pdf'] = str(filepath)
                    logger.info(f"📄 PDF uploaded: {safe_filename}")
                    
                elif file_extension in ['.docx', '.doc']:
                    uploaded_files['word_file'] = str(filepath)
                    uploaded_files['latest_word'] = str(filepath)
                    logger.info(f"📝 Word uploaded: {safe_filename}")
                    
                elif file_extension in ['.xlsx', '.xls']:
                    uploaded_files['latest_excel'] = str(filepath)
                    logger.info(f"📊 Excel uploaded: {safe_filename}")
                
                # Always set excel_path to most recent file (backward compatibility)
                uploaded_files['excel_path'] = str(filepath)
                uploaded_files['file_type'] = file_extension
                uploaded_files['original_filename'] = filename

                # ✨ NEW: Check if file needs chunking
                file_size_mb = get_file_size_mb(str(filepath))
                if file_size_mb > CHUNK_SIZE_MB:
                    logger.info(f"📦 Large file detected: {file_size_mb:.2f}MB > {CHUNK_SIZE_MB}MB threshold")

                    # Pre-chunk the file
                    chunker = FileChunker(
                        chunk_size_mb=CHUNK_SIZE_MB,
                        chunk_rows=CHUNK_ROWS,
                        chunk_pages=CHUNK_PAGES
                    )
                    chunk_result = chunker.chunk_file(str(filepath))

                    if chunk_result.chunks and not chunk_result.error:
                        uploaded_files['is_chunked'] = True
                        uploaded_files['chunk_info'] = {
                            'chunks': chunk_result.chunks,
                            'chunk_count': chunk_result.chunk_count,
                            'temp_dir': chunk_result.temp_dir,
                            'metadata': chunk_result.chunk_metadata,
                            'file_type': chunk_result.file_type,
                            'original_size_mb': chunk_result.original_size_mb
                        }
                        logger.info(f"✅ File chunked into {chunk_result.chunk_count} parts")
                    else:
                        logger.warning(f"⚠️ Chunking failed: {chunk_result.error}")
                        uploaded_files['is_chunked'] = False
                        uploaded_files['chunking_error'] = chunk_result.error
                else:
                    uploaded_files['is_chunked'] = False
                    logger.info(f"📁 File size: {file_size_mb:.2f}MB (no chunking needed)")

                logger.info(f"📁 Total files in session: {len(uploaded_files['upload_history'])}")

        if not uploaded_files or not uploaded_files.get('upload_history'):
            return jsonify({'success': False, 'error': 'No valid files uploaded'}), 400

        # Store in session
        session['uploaded_files'] = uploaded_files

        # Intelligent file analysis
        history = uploaded_files.get('upload_history', [])
        
        # Count by type
        pdf_count = sum(1 for f in history if f['type'] == '.pdf')
        word_count = sum(1 for f in history if f['type'] in ['.docx', '.doc'])
        excel_count = sum(1 for f in history if f['type'] in ['.xlsx', '.xls'])
        
        # Determine ready tools
        supported_tools = []
        rrf_ready = False
        
        # RRF Generator needs PDF + Word
        if pdf_count >= 1 and word_count >= 1:
            supported_tools.append('rrf_generator')
            rrf_ready = True
            logger.info("🎯 RRF GENERATOR READY (PDF + Word detected)")
        
        # Other tools based on file type
        if excel_count > 0:
            latest_excel = [f for f in history if f['type'] in ['.xlsx', '.xls']][-1]
            tools = get_supported_tools(latest_excel['type'])
            supported_tools.extend(tools)
        
        tool_names = [get_tool_description(t) for t in set(supported_tools)]

        # ✨ Include chunking info in response
        chunk_response = {}
        if uploaded_files.get('is_chunked'):
            chunk_info = uploaded_files.get('chunk_info', {})
            chunk_response = {
                'is_chunked': True,
                'chunk_count': chunk_info.get('chunk_count', 0),
                'original_size_mb': chunk_info.get('original_size_mb', 0),
                'file_type': chunk_info.get('file_type', 'unknown')
            }
        else:
            chunk_response = {
                'is_chunked': False,
                'file_size_mb': get_file_size_mb(uploaded_files.get('excel_path', ''))
            }

        return jsonify({
            'success': True,
            'files': {
                'total': len(history),
                'pdf': pdf_count,
                'word': word_count,
                'excel': excel_count,
                'latest': Path(uploaded_files['excel_path']).name
            },
            'file_info': {
                'supported_tools': tool_names,
                'tool_count': len(tool_names),
                'rrf_ready': rrf_ready
            },
            'chunking': chunk_response
        })

    except Exception as e:
        logger.error(f"Upload error: {e}", exc_info=True)
        return jsonify({'success': False, 'error': str(e)}), 500


# ============================================================================
# ROUTES - Processing with SSE
# ============================================================================

@app.route('/process', methods=['POST'])
def process_workflow():
    """Start workflow processing and return task ID for SSE tracking"""
    try:
        data = request.get_json()
        
        # Get prompt and additional parameters
        prompt = data.get('prompt', '').strip()
        if not prompt:
            return jsonify({'success': False, 'error': 'Prompt is required'}), 400

        # Verify Together AI API key
        together_api_key = os.getenv('TOGETHER_API_KEY')
        if not together_api_key:
            return jsonify({
                'success': False,
                'error': 'TOGETHER_API_KEY not configured. Please set it in your environment.'
            }), 500

        # Build context with all_files support
        context = {}

        # Get uploaded file paths from session
        uploaded_files = session.get('uploaded_files', {})
        upload_history = uploaded_files.get('upload_history', [])
        context.update(uploaded_files)
        context['upload_history'] = upload_history
        
        # Log what we're sending
        logger.info(f"📦 Context contains {len(upload_history)} file(s)")
        for i, entry in enumerate(upload_history, 1):
            logger.info(f"  [{i}] {entry['original_name']} ({entry['type']})")

        if 'all_files' in uploaded_files:
            context['all_files'] = uploaded_files['all_files']
            logger.info(f"📂 Passing {len(uploaded_files['all_files'])} files to orchestrator")

        # ✨ NEW: Pass chunking info to context
        if uploaded_files.get('is_chunked'):
            context['is_chunked'] = True
            context['chunk_info'] = uploaded_files['chunk_info']
            logger.info(f"📦 File is chunked: {uploaded_files['chunk_info']['chunk_count']} chunks")

        # Add user-provided parameters
        if data.get('client_name'):
            context['client_name'] = data['client_name']
        if data.get('client_type'):
            context['client_type'] = data['client_type']
        if data.get('firm_type'):
            context['firm_type'] = data['firm_type']
        if data.get('tax_year'):
            context['tax_year'] = data['tax_year']
        if data.get('draft_type'):
            context['draft_type'] = data['draft_type']

        # Get or create conversation ID for conversational mode
        conversation_id = get_or_create_conversation_id_from_session(session)

        # Store in session for processing
        task_id = secrets.token_hex(16)
        session['task_id'] = task_id
        session['prompt'] = prompt
        session['context'] = context
        session['conversation_id'] = conversation_id
        session['logs'] = []
        session.modified = True

        logger.info(f"Task {task_id} created - Prompt: {prompt}")
        logger.info(f"Context keys: {list(context.keys())}")
        logger.info(f"Using Together AI with API key: {together_api_key[:10]}...")

        return jsonify({
            'success': True,
            'task_id': task_id,
            'conversation_id': conversation_id
        })

    except Exception as e:
        logger.error(f"Process error: {e}", exc_info=True)
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/stream/<task_id>')
def stream_progress(task_id: str):
    """Server-Sent Events endpoint for real-time progress updates"""

    # Get session data BEFORE entering the generator (outside request context)
    session_task_id = session.get('task_id')
    prompt = session.get('prompt')
    context = session.get('context', {})
    conversation_id = session.get('conversation_id')

    def generate() -> Generator[str, None, None]:
        """Generate SSE messages"""
        try:
            # Verify task ID
            if session_task_id != task_id:
                yield f"data: {json.dumps({'status': 'error', 'message': 'Invalid task ID'})}\n\n"
                return

            # Verify Together AI API key
            together_api_key = os.getenv('TOGETHER_API_KEY')
            if not together_api_key:
                error_msg = 'TOGETHER_API_KEY not configured in environment'
                yield f"data: {json.dumps({'status': 'error', 'message': error_msg})}\n\n"
                return

            # Send initial status
            yield f"data: {json.dumps({'status': 'starting', 'message': '🤖 Initializing Together AI (Meta-Llama-3.1-70B)...'})}\n\n"

            # Initialize META-ORCHESTRATOR with Together AI
            logger.info(f"[SSE {task_id}] Initializing Meta-Orchestrator with Together AI")
            meta_orchestrator = MetaOrchestrator(together_api_key=together_api_key)

            # Wrap with conversational layer (backward compatible)
            from api_clients.vachi_client import VachiAPIClient
            try:
                api_client = VachiAPIClient()
                logger.info(f"[SSE {task_id}] API client initialized")
            except Exception as api_error:
                api_client = None
                logger.warning(f"[SSE {task_id}] Could not initialize API client: {api_error}")

            # Create wrapper that handles both modes
            orchestrator = FlaskOrchestratorWrapper(
                meta_orchestrator=meta_orchestrator,
                api_client=api_client,
                together_api_key=together_api_key
            )

            yield f"data: {json.dumps({'status': 'analyzing', 'message': f'🧠 AI analyzing your request: {prompt}'})}\n\n"

            # Send context info
            if context:
                context_msg = f"📁 Using context: {', '.join(context.keys())}"
                yield f"data: {json.dumps({'status': 'info', 'message': context_msg})}\n\n"
                logger.info(f"[SSE {task_id}] Context: {list(context.keys())}")

            yield f"data: {json.dumps({'status': 'deciding', 'message': '⚡ AI deciding how to respond...'})}\n\n"

            # ✨ NEW: Check if file is chunked and process accordingly
            is_chunked = context.get('is_chunked', False)
            chunk_info = context.get('chunk_info', {})

            if is_chunked and chunk_info.get('chunks'):
                # ============================================================
                # CHUNKED FILE PROCESSING
                # Process each chunk separately and merge results
                # ============================================================
                chunks = chunk_info['chunks']
                total_chunks = chunk_info['chunk_count']

                logger.info(f"[SSE {task_id}] 📦 Processing {total_chunks} chunks")
                yield f"data: {json.dumps({'status': 'chunking', 'message': f'📦 Large file detected - processing {total_chunks} chunks...', 'chunk_count': total_chunks})}\n\n"

                all_chunk_results = []

                for chunk_idx, chunk_path in enumerate(chunks):
                    chunk_num = chunk_idx + 1

                    # Send chunk progress
                    yield f"data: {json.dumps({'status': 'chunk_progress', 'message': f'🔄 Processing chunk {chunk_num}/{total_chunks}...', 'chunk_index': chunk_idx, 'chunk_total': total_chunks})}\n\n"

                    logger.info(f"[SSE {task_id}] Processing chunk {chunk_num}/{total_chunks}: {Path(chunk_path).name}")

                    # Create context for this chunk
                    chunk_context = context.copy()
                    chunk_context['excel_path'] = chunk_path
                    chunk_context['is_chunk'] = True
                    chunk_context['chunk_index'] = chunk_idx
                    chunk_context['chunk_total'] = total_chunks

                    # Remove chunk_info from chunk context to avoid recursion
                    if 'chunk_info' in chunk_context:
                        del chunk_context['chunk_info']
                    chunk_context['is_chunked'] = False

                    # Process this chunk
                    try:
                        chunk_result = orchestrator.process_request(
                            prompt=prompt,
                            context=chunk_context,
                            conversation_id=conversation_id,
                            enable_conversation=True
                        )
                        chunk_result['chunk_index'] = chunk_idx
                        chunk_result['chunk_success'] = chunk_result.get('success', True)
                        all_chunk_results.append(chunk_result)

                        # Send chunk completion
                        status_msg = '✅' if chunk_result.get('success', True) else '⚠️'
                        yield f"data: {json.dumps({'status': 'chunk_complete', 'message': f'{status_msg} Chunk {chunk_num}/{total_chunks} processed', 'chunk_index': chunk_idx, 'success': chunk_result.get('success', True)})}\n\n"

                    except Exception as chunk_error:
                        logger.error(f"[SSE {task_id}] Chunk {chunk_num} error: {chunk_error}")
                        all_chunk_results.append({
                            'chunk_index': chunk_idx,
                            'chunk_success': False,
                            'error': str(chunk_error)
                        })
                        yield f"data: {json.dumps({'status': 'chunk_error', 'message': f'⚠️ Chunk {chunk_num}/{total_chunks} failed: {str(chunk_error)}', 'chunk_index': chunk_idx})}\n\n"

                # Merge all chunk results
                logger.info(f"[SSE {task_id}] Merging {len(all_chunk_results)} chunk results")
                yield f"data: {json.dumps({'status': 'merging', 'message': '📊 Merging chunk results...'})}\n\n"

                result = merge_chunk_results(all_chunk_results, chunk_info.get('file_type', 'unknown'))
                result['type'] = 'action'
                result['chunked'] = True
                result['chunk_count'] = total_chunks
                result['original_size_mb'] = chunk_info.get('original_size_mb', 0)

                # Cleanup temp chunk files
                temp_dir = chunk_info.get('temp_dir')
                if temp_dir and os.path.exists(temp_dir):
                    try:
                        import shutil
                        shutil.rmtree(temp_dir)
                        logger.info(f"[SSE {task_id}] 🧹 Cleaned up temp chunks at {temp_dir}")
                    except Exception as cleanup_error:
                        logger.warning(f"[SSE {task_id}] Cleanup error: {cleanup_error}")

            else:
                # ============================================================
                # NORMAL (NON-CHUNKED) PROCESSING
                # ============================================================
                logger.info(f"[SSE {task_id}] Calling orchestrator.process_request()")
                logger.info(f"[SSE {task_id}] Prompt: {prompt}")
                logger.info(f"[SSE {task_id}] Context keys: {list(context.keys())}")

                result = orchestrator.process_request(
                    prompt=prompt,
                    context=context,
                    conversation_id=conversation_id,
                    enable_conversation=True
                )

            # Handle conversational question response
            if result.get('type') == 'question':
                logger.info(f"[SSE {task_id}] Conversational question generated")

                question_msg = result.get('message', 'Please provide more information.')
                yield f"data: {json.dumps({'status': 'question', 'message': question_msg})}\n\n"

                progress = result.get('progress', '')
                if progress:
                    yield f"data: {json.dumps({'status': 'info', 'message': f'📊 {progress}'})}\n\n"

                yield f"data: {json.dumps({'status': 'waiting_for_input', 'conversation_id': conversation_id, 'missing_parameters': result.get('missing_parameters', [])})}\n\n"
                return

            # LOG THE FULL RESULT for debugging
            logger.info(f"[SSE {task_id}] Result received: {json.dumps(result, indent=2, default=str)}")

            response_type = result.get('type', 'unknown')
            logger.info(f"[SSE {task_id}] Response type: {response_type}")

            if response_type == 'conversation':
                # ============================================================
                # CONVERSATIONAL RESPONSE - AI answered a question
                # BUT also check if there's file data (Directory Maker returns this way)
                # ============================================================
                logger.info(f"[SSE {task_id}] Handling conversational response")
                logger.info(f"[SSE {task_id}] Full result keys: {list(result.keys())}")

                # ✨ EXTRACT TOOL_ID FROM NESTED STRUCTURES
                tool_id = extract_tool_id(result)
                logger.info(f"[SSE {task_id}] Extracted tool_id: {tool_id}")

                # ✨ CHECK FOR BASE64 FILE DATA EVEN IN CONVERSATION MODE
                action_result = result.get('result', {})
                
                # Debug logging - show what we're searching through
                if isinstance(action_result, dict):
                    logger.info(f"[SSE {task_id}] action_result keys: {list(action_result.keys())}")
                    if 'result' in action_result:
                        nested = action_result.get('result', {})
                        if isinstance(nested, dict):
                            logger.info(f"[SSE {task_id}] action_result.result keys: {list(nested.keys())}")
                            if 'data' in nested:
                                data = nested.get('data', {})
                                if isinstance(data, dict):
                                    logger.info(f"[SSE {task_id}] action_result.result.data keys: {list(data.keys())}")
                                    if 'file_base64' in data:
                                        logger.info(f"[SSE {task_id}] 🎯 file_base64 EXISTS at action_result.result.data!")
                
                base64_file_data = extract_base64_file_data(result, action_result)
                
                if base64_file_data:
                    # File was generated - treat as action, not conversation
                    logger.info(f"[SSE {task_id}] ✅ Base64 file found in conversation response!")
                    logger.info(f"[SSE {task_id}] Filename: {base64_file_data['filename']}")
                    logger.info(f"[SSE {task_id}] Content-Type: {base64_file_data['content_type']}")
                    logger.info(f"[SSE {task_id}] Data length: {len(base64_file_data['data'])} chars")
                    
                    yield f"data: {json.dumps({'status': 'success', 'message': '✅ File generated successfully!'})}\n\n"
                    
                    # Store result with base64 data
                    workflow_results[task_id] = {
                        **result,
                        'base64_file': base64_file_data,
                        'tool_id': tool_id,
                        'is_api_result': True
                    }
                    
                    # ✅ Send completion with base64 file - FRONTEND LOOKS FOR THIS
                    completion_data = {
                        'status': 'complete',
                        'result': result,
                        'type': 'action',  # Override to action since we have a file
                        'execution_method': 'api_call',
                        'tool_id': tool_id,
                        'base64_file': base64_file_data  # ← This is what frontend needs!
                    }
                    
                    logger.info(f"[SSE {task_id}] Sending completion with base64_file key")
                    yield f"data: {json.dumps(completion_data)}\n\n"
                
                else:
                    # Pure conversation - no file
                    logger.info(f"[SSE {task_id}] No base64 file found - pure conversation response")
                    yield f"data: {json.dumps({'status': 'answer', 'message': '💬 AI Response:'})}\n\n"

                    # Send the answer
                    answer = result.get('message', 'No response provided')
                    yield f"data: {json.dumps({'status': 'conversation', 'message': answer})}\n\n"

                    # Store result
                    workflow_results[task_id] = result
                    logger.info(f"[SSE {task_id}] Stored conversational result")

                    # Send completion
                    yield f"data: {json.dumps({'status': 'complete', 'result': result, 'type': 'conversation'})}\n\n"

            elif response_type == 'action':
                # ACTION RESPONSE - Documents or API tools
                logger.info(f"[SSE {task_id}] Handling action response")

                action_result = result.get('result', {})
                execution_method = result.get('execution_method', 'unknown')

                logger.info(f"[SSE {task_id}] Execution method: {execution_method}")

                # Detect API tool results
                has_download_urls = bool(result.get('download_urls'))
                is_tool_execution = execution_method in ['api_call', 'tool_execution']

                if is_tool_execution or has_download_urls:
                    logger.info(f"[SSE {task_id}] Handling API/tool result")
                    tool_id = extract_tool_id(result)

                    # Determine success
                    if has_download_urls and not action_result:
                        api_success = result.get('success', True)
                        logger.info(f"[SSE {task_id}] Converted response with download URLs")
                    elif action_result:
                        api_success = action_result.get('success', False)
                        logger.info(f"[SSE {task_id}] Direct API response")
                    else:
                        api_success = result.get('success', False)
                        logger.info(f"[SSE {task_id}] Top-level success check")

                    logger.info(f"[SSE {task_id}] Tool: {tool_id}")
                    logger.info(f"[SSE {task_id}] Success: {api_success}")

                    if api_success:
                        yield f"data: {json.dumps({'status': 'success', 'message': '✅ Process completed successfully!'})}\n\n"

                        clean_message = result.get('message', '')
                        if clean_message:
                            yield f"data: {json.dumps({'status': 'info', 'message': clean_message})}\n\n"

                        # Get download URLs
                        download_urls_array = result.get('download_urls', [])

                        if not download_urls_array and action_result:
                            download_urls_array = extract_api_download_urls(action_result)

                        logger.info(f"[SSE {task_id}] Download URLs: {len(download_urls_array)}")

                        # Extract base64 file data (Directory Maker, etc.)
                        base64_file_data = extract_base64_file_data(result, action_result)

                        if base64_file_data:
                            logger.info(f"[SSE {task_id}] ✅ Base64 file detected: {base64_file_data['filename']} ({len(base64_file_data['data'])} chars)")
                        else:
                            logger.info(f"[SSE {task_id}] ⚠️ No base64 file found in response")

                        # Convert relative URLs to absolute
                        if download_urls_array:
                            converted_urls = []
                            for url_item in download_urls_array:
                                if isinstance(url_item, str):
                                    url = url_item
                                    filename = url.split('/')[-1]
                                    url_dict = {'url': url, 'filename': filename}
                                elif isinstance(url_item, dict):
                                    url_dict = url_item.copy()
                                    url = url_dict.get('url', '')
                                else:
                                    continue

                                if url.startswith('/api/v1/'):
                                    tool_port = 5000  # default
                                    if tool_id == 'tracker_1099':
                                        tool_port = 5001
                                    elif tool_id == 'directory_maker':
                                        tool_port = 3000
                                    elif tool_id == 'gl_comparison':
                                        tool_port = 5003
                                    elif tool_id == 'capital_outlay':
                                        tool_port = 5005
                                    elif tool_id == 'audit_liability':
                                        tool_port = 5006
                                    elif tool_id == 'soc1_process_control':
                                        tool_port = 5007
                                    elif tool_id == 'securities_deposits':
                                        tool_port = 5008
                                    elif tool_id == 'rrf_generator':
                                        tool_port = 5009
                                    elif tool_id == 'cover_letter_crafter':
                                        tool_port = 5010
                                    elif tool_id == 'rm_testwork':
                                        tool_port = 5011
                                    elif tool_id == 'je_testwork':
                                        tool_port = 5012
                                    elif tool_id == 'prepaid_expense_analysis':
                                        tool_port = 5013
                                    elif tool_id == 'rrf_status_tracker':
                                        tool_port = 5015
                                    elif tool_id == 'budget_preparation':
                                        tool_port = 5016
                                    elif tool_id == 'py_mapper_990':
                                        tool_port = 5017
                                    elif tool_id == 'unknown':
                                        # Smart detection for unknown tools
                                        if 'session_' in url and ('/excel' in url or '/text' in url):
                                            tool_port = 5007
                                        elif 'je_' in url or 'journal' in url or 'proposed_' in url:
                                            tool_port = 5012
                                        elif 'liability' in url or 'subsequent' in url:
                                            tool_port = 5006
                                        elif 'capex' in url or 'capital' in url:
                                            tool_port = 5005
                                        elif '1099' in url:
                                            tool_port = 5001
                                        elif 'rrf' in url or 'letter_of_instruction' in url:
                                            tool_port = 5009
                                        elif 'cover' in url and 'letter' in url:
                                            tool_port = 5010
                                        elif 'prepaid' in url or 'expense_analysis' in url:
                                            tool_port = 5013
                                        elif 'rrf' in url and 'status' in url:
                                            tool_port = 5015
                                        elif 'budget' in url or 'preparation' in url:
                                            tool_port = 5016

                                    url_dict['url'] = f"http://localhost:{tool_port}{url}"
                                    logger.info(f"[SSE {task_id}] Converted: {url} → {url_dict['url']}")

                                converted_urls.append(url_dict)

                            download_urls_array = converted_urls

                        # Store result
                        workflow_results[task_id] = {
                            **result,
                            'download_urls': download_urls_array,
                            'base64_file': base64_file_data,
                            'is_api_result': True
                        }

                        # Send completion with base64 file data
                        completion_data = {
                            'status': 'complete',
                            'result': result,
                            'type': 'action',
                            'execution_method': execution_method,
                            'tool_id': tool_id,
                            'download_urls': download_urls_array,
                            'base64_file': base64_file_data
                        }

                        logger.info(f"[SSE {task_id}] Sending completion with {len(download_urls_array)} URLs, base64_file: {base64_file_data is not None}")
                        yield f"data: {json.dumps(completion_data)}\n\n"

                    else:
                        # Tool failed
                        error_msg = result.get('error') or (action_result.get('error') if action_result else 'Unknown error')
                        logger.error(f"[SSE {task_id}] Tool failed: {error_msg}")
                        yield f"data: {json.dumps({'status': 'error', 'message': f'❌ {error_msg}'})}\n\n"

                # TEMPLATE/AUTONOMOUS WORKFLOW
                else:
                    top_level_success = result.get('success', False)
                    nested_success = action_result.get('success', False)
                    has_generated_files = bool(action_result.get('generated_files', []))
                    has_errors = bool(action_result.get('errors', []))
                    is_success = top_level_success or (has_generated_files and not has_errors)

                    logger.info(f"[SSE {task_id}] Success indicators:")
                    logger.info(f"  - Top level success: {top_level_success}")
                    logger.info(f"  - Nested success: {nested_success}")
                    logger.info(f"  - Has generated files: {has_generated_files}")
                    logger.info(f"  - Has errors: {has_errors}")
                    logger.info(f"  - Final is_success: {is_success}")

                    if is_success:
                        yield f"data: {json.dumps({'status': 'success', 'message': '✅ Documents generated successfully!'})}\n\n"

                        generated_files = action_result.get('generated_files', [])
                        file_count = len(generated_files)

                        if file_count > 0:
                            summary_msg = f"📊 Generated {file_count} file{'s' if file_count != 1 else ''}"
                            yield f"data: {json.dumps({'status': 'info', 'message': summary_msg})}\n\n"
                            logger.info(f"[SSE {task_id}] File count: {file_count}")

                        if 'output_directory' in action_result:
                            output_dir = Path(action_result['output_directory']).name
                            dir_msg = f"📁 Output: {output_dir}"
                            yield f"data: {json.dumps({'status': 'info', 'message': dir_msg})}\n\n"

                        method_msg = f"🔧 Method: {execution_method.replace('_', ' ').title()}"
                        yield f"data: {json.dumps({'status': 'info', 'message': method_msg})}\n\n"

                        workflow_results[task_id] = result
                        logger.info(f"[SSE {task_id}] Stored action result with {file_count} files")

                        completion_data = {
                            'status': 'complete',
                            'result': result,
                            'type': 'action',
                            'file_count': file_count,
                            'files': generated_files
                        }

                        yield f"data: {json.dumps(completion_data)}\n\n"

                    else:
                        error_msg = action_result.get('error', result.get('error', 'Unknown error'))
                        if action_result.get('error') == 'missing_parameters':
                            missing = action_result.get('missing_parameters', [])
                            error_msg = f"❌ Missing required information: {', '.join(missing)}"
                            if 'message' in action_result and '\n' in action_result['message']:
                                error_msg = action_result['message']

                        logger.error(f"[SSE {task_id}] Action failed: {error_msg}")
                        yield f"data: {json.dumps({'status': 'error', 'message': error_msg, 'result': result})}\n\n"

            else:
                # FALLBACK for unknown response type
                logger.warning(f"[SSE {task_id}] Unknown response type: {response_type}")

                if result.get('success'):
                    yield f"data: {json.dumps({'status': 'success', 'message': '✅ Request completed!'})}\n\n"

                    if 'message' in result:
                        yield f"data: {json.dumps({'status': 'info', 'message': result['message']})}\n\n"
                else:
                    error_msg = result.get('error', 'Unknown error')
                    yield f"data: {json.dumps({'status': 'error', 'message': error_msg})}\n\n"

                workflow_results[task_id] = result
                yield f"data: {json.dumps({'status': 'complete', 'result': result})}\n\n"

        except Exception as e:
            error_trace = traceback.format_exc()
            logger.error(f"[SSE {task_id}] Stream error:\n{error_trace}")

            error_msg = f"❌ Error: {str(e)}"
            yield f"data: {json.dumps({'status': 'error', 'message': error_msg, 'traceback': error_trace})}\n\n"

    return Response(generate(), mimetype='text/event-stream')


# ============================================================================
# ROUTES - Results & Downloads
# ============================================================================

@app.route('/processing')
def processing_page():
    """Display processing page with real-time updates"""
    task_id = request.args.get('task_id')
    if not task_id:
        return render_template('error.html', error='No task ID provided')

    return render_template('processing.html', task_id=task_id)


@app.route('/result')
def show_result():
    """Display results page"""
    task_id = request.args.get('task_id')

    logger.info(f"Result page requested with task_id: {task_id}")
    logger.info(f"Available workflow_results keys: {list(workflow_results.keys())}")

    result = None

    if task_id and task_id in workflow_results:
        result = workflow_results[task_id]
        logger.info(f"Found result for task_id {task_id} in workflow_results")
    else:
        result = session.get('result')
        if result:
            logger.info(f"Found result in session (fallback)")
        else:
            logger.warning(f"No result found for task_id {task_id}")

    if not result:
        return render_template('error.html', error='No result found. Please run a workflow first.')

    is_api_result = result.get('is_api_result', False)
    download_urls = result.get('download_urls', [])
    base64_file = result.get('base64_file')

    return render_template(
        'result.html',
        result=result,
        is_api_result=is_api_result,
        download_urls=download_urls,
        base64_file=base64_file
    )


@app.route('/download/<path:filepath>')
def download_file(filepath: str):
    """Download generated files"""
    try:
        from urllib.parse import unquote
        import re

        filepath = unquote(filepath)
        logger.info(f"📥 Download request for: {filepath}")

        if filepath.startswith('D:') and not filepath.startswith('D:\\'):
            logger.warning(f"⚠️ Detected malformed path (missing backslashes)")
            path_without_drive = filepath[2:]

            if 'Vanshita sharma' in path_without_drive:
                path_without_drive = path_without_drive.replace('Vanshita sharma', '\\Vanshita sharma\\', 1)
            if 'Output' in path_without_drive:
                path_without_drive = path_without_drive.replace('Output', 'Output\\', 1)

            path_without_drive = re.sub(r'(Engagement_Letters|Tax_Packages)', r'\1\\', path_without_drive)
            path_without_drive = re.sub(r'(EL_[a-z]+_[a-z]+_\d{8}_\d{6})', r'\1\\', path_without_drive)

            filepath = f"D:{path_without_drive}"
            logger.info(f"🔧 Reconstructed path: {filepath}")

        full_path = Path(filepath)

        if not full_path.exists():
            logger.warning(f"⚠️ Path not found, trying to locate file...")

            if '\\' in filepath:
                filename = filepath.split('\\')[-1]
            else:
                match = re.search(r'(EL_[A-Z_]+_\d{8}\.docx)$', filepath)
                if match:
                    filename = match.group(1)
                else:
                    filename = Path(filepath).name

            logger.info(f"Looking for file: {filename}")

            output_base = Path(r"D:\Vanshita sharma\Output")
            found_files = list(output_base.rglob(filename))

            if found_files:
                full_path = found_files[0]
                logger.info(f"✅ Found file at: {full_path}")
            else:
                logger.error(f"❌ File not found anywhere: {filename}")
                return jsonify({'error': f'File not found: {filename}'}), 404

        if not full_path.exists():
            logger.error(f"❌ File not found: {full_path}")
            return jsonify({'error': f'File not found: {full_path.name}'}), 404

        output_base = Path(r"D:\Vanshita sharma\Output")
        try:
            full_path.resolve().relative_to(output_base.resolve())
            logger.info(f"✅ Security check passed")
        except ValueError:
            logger.error(f"❌ Access denied - file outside output directory")
            return jsonify({'error': 'Access denied'}), 403

        file_size = full_path.stat().st_size
        logger.info(f"✅ Sending file: {full_path.name} ({file_size:,} bytes)")

        return send_file(
            str(full_path),
            as_attachment=True,
            download_name=full_path.name
        )

    except Exception as e:
        logger.error(f"❌ Download error: {e}", exc_info=True)
        return jsonify({'error': str(e)}), 500


@app.route('/api/proxy/<tool_id>/<path:filepath>')
def proxy_api_download(tool_id: str, filepath: str):
    """Proxy downloads from API tools"""
    try:
        logger.info(f"📥 API Proxy download: {tool_id}/{filepath}")

        tool_ports = {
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
        }

        port = tool_ports.get(tool_id, 5000)
        api_url = f"http://localhost:{port}/api/v1/download/{filepath}"

        logger.info(f"Fetching from: {api_url}")

        import requests
        response = requests.get(api_url, stream=True, timeout=30)

        if response.status_code != 200:
            logger.error(f"API returned status {response.status_code}")
            return jsonify({'error': 'File not found in API'}), 404

        filename = filepath
        if 'Content-Disposition' in response.headers:
            import re
            cd = response.headers['Content-Disposition']
            match = re.search(r'filename="?([^"]+)"?', cd)
            if match:
                filename = match.group(1)

        logger.info(f"✅ Serving file: {filename}")

        from flask import Response as FlaskResponse

        def generate():
            for chunk in response.iter_content(chunk_size=8192):
                yield chunk

        return FlaskResponse(
            generate(),
            headers={
                'Content-Disposition': f'attachment; filename="{filename}"',
                'Content-Type': response.headers.get('Content-Type', 'application/octet-stream')
            }
        )

    except Exception as e:
        logger.error(f"❌ Proxy error: {e}", exc_info=True)
        return jsonify({'error': str(e)}), 500


# ============================================================================
# ROUTES - Utility
# ============================================================================

@app.route('/clear-session', methods=['POST'])
def clear_session():
    """Clear session data for new workflow"""
    task_id = session.get('task_id')

    # ✨ NEW: Cleanup chunk temp directory if exists
    uploaded_files = session.get('uploaded_files', {})
    if uploaded_files.get('chunk_info', {}).get('temp_dir'):
        temp_dir = uploaded_files['chunk_info']['temp_dir']
        if os.path.exists(temp_dir):
            try:
                import shutil
                shutil.rmtree(temp_dir)
                logger.info(f"🧹 Cleaned up chunk temp directory: {temp_dir}")
            except Exception as e:
                logger.warning(f"Could not cleanup chunk temp dir {temp_dir}: {e}")

    clear_conversation_from_session(session)

    session.clear()
    if task_id and task_id in workflow_results:
        del workflow_results[task_id]

    upload_folder = app.config['UPLOAD_FOLDER']
    for file in upload_folder.glob('*'):
        try:
            if file.is_file():
                file.unlink()
        except Exception as e:
            logger.warning(f"Could not delete {file}: {e}")

    return jsonify({'success': True})


@app.route('/clear-conversation', methods=['POST'])
def clear_conversation():
    """Clear conversation state for starting fresh conversational workflow"""
    try:
        clear_conversation_from_session(session)
        logger.info("Conversation cleared successfully")
        return jsonify({
            'success': True,
            'message': 'Conversation cleared - ready for new workflow'
        })
    except Exception as e:
        logger.error(f'Clear conversation error: {e}', exc_info=True)
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/health')
def health_check():
    """Health check endpoint with conversational mode status"""
    together_api_key = os.getenv('TOGETHER_API_KEY')

    conversational_available = False
    try:
        test_meta = MetaOrchestrator(together_api_key=together_api_key)
        test_wrapper = FlaskOrchestratorWrapper(test_meta, None, together_api_key)
        conversational_available = test_wrapper.is_conversational_enabled()
    except Exception as e:
        logger.warning(f"Conversational mode check failed: {e}")

    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.now().isoformat(),
        'ai_provider': 'Together AI',
        'model': 'Meta-Llama-3.1-70B-Instruct-Turbo',
        'api_key_configured': bool(together_api_key),
        'dual_mode': True,
        'conversational_mode_available': conversational_available,
        'capabilities': ['conversational', 'action', 'document_generation']
    })


# ============================================================================
# ERROR HANDLERS
# ============================================================================

@app.errorhandler(404)
def not_found(error):
    return render_template('error.html', error='Page not found'), 404


@app.errorhandler(500)
def internal_error(error):
    return render_template('error.html', error='Internal server error'), 500


@app.errorhandler(413)
def file_too_large(error):
    return jsonify({'error': 'File too large. Maximum size is 1GB'}), 413


# ============================================================================
# MAIN
# ============================================================================

if __name__ == '__main__':
    together_api_key = os.getenv('TOGETHER_API_KEY')
    if not together_api_key:
        logger.error("❌ TOGETHER_API_KEY not found in environment!")
        logger.error("Please set it: $env:TOGETHER_API_KEY='your_key_here'")
        sys.exit(1)

    logger.info(f"✅ Together AI API key configured: {together_api_key[:10]}...")
    logger.info(f"🤖 Using model: Meta-Llama-3.1-70B-Instruct-Turbo")
    logger.info(f"💬 Dual-Mode Enabled: Conversational + Action")
    logger.info(f"📦 Base64 File Download: Enabled (Directory Maker, etc.)")

    app.run(
        host='0.0.0.0',
        port=5004,
        debug=False,
        use_reloader=False,
        threaded=True
    )