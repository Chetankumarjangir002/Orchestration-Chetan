
"""
Unified API Client for Vachi.ai Tools
UPDATED: Added Directory Maker ZIP file support
UPDATED: Added Cover Letter Crafter Tool (port 5010)
FIXED: Directory Maker now sends file content as base64 instead of file path
ADDED: Chunked file processing for large files (>25MB)
"""

import requests
import yaml
import logging
import os
import base64
from pathlib import Path
from typing import Dict, Any, Optional, List, Generator

# Import file chunker for large file handling
try:
    from .file_chunker import FileChunker, ChunkResult, merge_chunk_results, needs_chunking, get_file_size_mb
except ImportError:
    from file_chunker import FileChunker, ChunkResult, merge_chunk_results, needs_chunking, get_file_size_mb

logger = logging.getLogger(__name__)


class VachiAPIClient:
    """Unified API client for all Vachi.ai tools"""

    def __init__(self, catalog_path: Optional[str] = None):
        if catalog_path is None:
            catalog_path = Path(__file__).parent / 'tool_catalog.yaml'

        # If catalog exists, load it; otherwise use hardcoded config
        if Path(catalog_path).exists():
            with open(catalog_path, 'r') as f:
                catalog = yaml.safe_load(f)
                self.tools = {tool['id']: tool for tool in catalog['tools']}
        else:
            # Hardcoded configuration (fallback)
            logger.warning("tool_catalog.yaml not found, using hardcoded configuration")
            self.tools = self._get_default_tools()

        self.session = requests.Session()
        self.session.headers.update({'User-Agent': 'VachiAI-ChatAssistant/1.0'})

        logger.info(f"✅ VachiAPIClient initialized with {len(self.tools)} tools")

    def _get_default_tools(self) -> Dict[str, Dict[str, Any]]:
        """
        Default tool configuration (used if tool_catalog.yaml not found)
        """
        return {
            'accufund_formatter': {
                'id': 'accufund_formatter',
                'name': 'Accufund Formatter',
                'description': 'Format Excel files for Accufund accounting system import',
                'category': 'accounting',
                'base_url': 'http://localhost:5000',
                'api_endpoint': '/api/v1/execute',
                'http_method': 'POST',
                'health_endpoint': '/health',
                'port': 5000
            },
            'tracker_1099': {
                'id': 'tracker_1099',
                'name': '1099 Tracker',
                'description': 'Track and classify vendors for 1099 tax reporting',
                'category': 'tax',
                'base_url': 'http://localhost:5001',
                'api_endpoint': '/api/v1/execute',
                'http_method': 'POST',
                'health_endpoint': '/health',
                'port': 5001
            },
            'directory_maker': {
                'id': 'directory_maker',
                'name': 'Directory Maker',
                'description': 'Creates formatted directories from Excel/CSV/ZIP data',
                'category': 'document_generation',
                'base_url': 'http://localhost:3000',
                'api_endpoint': '/api/v1/execute',
                'info_endpoint': '/api/v1/info',
                'health_endpoint': '/health',
                'http_method': 'POST',
                'port': 3000,
                'required_params': ['file'],
                'optional_params': ['directory_type', 'output_format', 'template']
            },
            'gl_comparison': {
                'id': 'gl_comparison',
                'name': 'GL Comparison Tool',
                'description': 'Compare AP Aging with General Ledger to identify discrepancies',
                'category': 'accounting',
                'base_url': 'http://localhost:5003',
                'api_endpoint': '/api/v1/execute',
                'http_method': 'POST',
                'health_endpoint': '/health',
                'port': 5003
            },
            'capital_outlay': {
                'id': 'capital_outlay',
                'name': 'Capital Addition Sampling & Testwork',
                'description': 'Comprehensive capital expenditure analysis and audit workpaper generation',
                'category': 'audit',
                'base_url': 'http://localhost:5005',
                'api_endpoint': '/api/v1/execute',
                'http_method': 'POST',
                'health_endpoint': '/health',
                'port': 5005
            },
            'audit_liability': {
                'id': 'audit_liability',
                'name': 'Audit Liability Tool',
                'description': 'Analyze subsequent period payments to identify unrecorded liabilities',
                'category': 'audit',
                'base_url': 'http://localhost:5006',
                'api_endpoint': '/api/v1/execute',
                'http_method': 'POST',
                'health_endpoint': '/health',
                'port': 5006
            },
            'soc1_process_control': {
                'id': 'soc1_process_control',
                'name': 'SOC-1 Process Control Analysis',
                'description': 'AI-powered document processing for SOC-1 audit controls with OCR and N8N integration',
                'category': 'audit',
                'base_url': 'http://localhost:5007',
                'api_endpoint': '/api/v1/execute',
                'http_method': 'POST',
                'health_endpoint': '/health',
                'port': 5007
            },
            'securities_deposits': {
                'id': 'securities_deposits',
                'name': 'Securities Deposits Analysis',
                'description': 'AI-powered analysis of securities deposits for audit purposes',
                'category': 'audit',
                'base_url': 'http://localhost:5008',
                'api_endpoint': '/api/v1/execute',
                'http_method': 'POST',
                'health_endpoint': '/health',
                'port': 5008
            },
            'rrf_generator': {
                'id': 'rrf_generator',
                'name': 'RRF Generator',
                'description': 'Generate Letter of Instruction from RRF-1 PDF forms by extracting data and populating Word templates',
                'category': 'tax',
                'base_url': 'http://localhost:5009',
                'api_endpoint': '/api/v1/execute',
                'http_method': 'POST',
                'health_endpoint': '/health',
                'port': 5009
            },
            'cover_letter_crafter': {
                'id': 'cover_letter_crafter',
                'name': 'Cover Letter Crafter',
                'description': 'Generate tax return cover letters from Excel data containing Form 990 instructions',
                'category': 'tax',
                'base_url': 'http://localhost:5010',
                'api_endpoint': '/api/v1/execute',
                'http_method': 'POST',
                'health_endpoint': '/health',
                'port': 5010
            },
            'rm_testwork': {
                'id': 'rm_testwork',
                'name': 'R&M Testwork Agent',
                'description': 'Audit tool for Repair & Maintenance expense testing to identify potential capitalization errors',
                'category': 'audit',
                'base_url': 'http://localhost:5011',
                'api_endpoint': '/api/v1/execute',
                'http_method': 'POST',
                'health_endpoint': '/health',
                'port': 5011
            },
            'je_testwork': {
                'id': 'je_testwork',
                'name': 'Journal Entry Testwork Agent',
                'description': 'AI-powered audit tool for journal entry risk analysis, sample selection, and workpaper generation',
                'category': 'audit',
                'base_url': 'http://localhost:5012',
                'api_endpoint': '/api/v1/execute',
                'http_method': 'POST',
                'health_endpoint': '/health',
                'port': 5012
            },
            'prepaid_expense_analysis': {
                'id': 'prepaid_expense_analysis',
                'name': 'Prepaid Expense Analysis',
                'description': 'Analyze prepaid expenses by comparing GL, TB, and invoice data',
                'category': 'audit',
                'base_url': 'http://localhost:5013',
                'api_endpoint': '/api/v1/execute',
                'http_method': 'POST',
                'health_endpoint': '/api/v1/health',
                'port': 5013
            },
            'rrf_status_tracker': {
                'id': 'rrf_status_tracker',
                'name': 'RRF Status Tracker',
                'description': 'Check charity registration status for multiple EINs and update Monday.com',
                'category': 'compliance',
                'base_url': 'http://localhost:5015',
                'api_endpoint': '/api/v1/execute',
                'http_method': 'POST',
                'health_endpoint': '/health',
                'port': 5015
            },
            'budget_preparation': {
                'id': 'budget_preparation',
                'name': 'Budget Preparation Assistance',
                'description': 'AI-powered budget preparation with MongoDB storage, file handling, and Gemini recommendations',
                'category': 'financial_management',
                'base_url': 'http://localhost:5016',
                'api_endpoint': '/api/budgets',
                'http_method': 'POST',
                'health_endpoint': '/api/health',
                'port': 5016
            },
            'py_mapper_990': {
                'id': 'py_mapper_990',
                'name': '990 PY Mapper',
                'description': 'Process Excel files for 990 Prior Year mapping (SOR, SOFE, SOFP sheets)',
                'category': 'tax',
                'base_url': 'http://localhost:5017',
                'api_endpoint': '/api/v1/execute',
                'http_method': 'POST',
                'health_endpoint': '/health',
                'port': 5017
            }
        }

    def get_tool_info(self, tool_id: str) -> Optional[Dict[str, Any]]:
        """Get information about a specific tool"""
        return self.tools.get(tool_id)

    def list_all_tools(self) -> List[Dict[str, Any]]:
        """List all available tools"""
        return list(self.tools.values())

    def execute_tool(
        self,
        tool_id: str,
        params: Dict[str, Any],
        files: Optional[Dict[str, Any]] = None,
        timeout: int = 300
    ) -> Dict[str, Any]:
        """
        Execute a tool via API

        Args:
            tool_id: Tool identifier (e.g., 'cover_letter_crafter')
            params: Tool parameters
            files: Dictionary of file paths to upload {field_name: file_path}
            timeout: Request timeout in seconds

        Returns:
            Standardized response dictionary
        """
        try:
            tool_config = self.tools.get(tool_id)
            if not tool_config:
                raise ValueError(f"Unknown tool: {tool_id}")

            base_url = tool_config['base_url']
            endpoint = tool_config['api_endpoint']
            method = tool_config['http_method']
            url = f"{base_url}{endpoint}"

            logger.info(f"🔧 Calling {tool_id}: {method} {url}")

            # ============================================================
            # SPECIAL HANDLING FOR DIRECTORY MAKER - Send file content as base64
            # Supports: Excel (.xlsx, .xls), CSV (.csv), ZIP (.zip)
            # ============================================================
            if tool_id == 'directory_maker':
                # Get file path from params (passed from meta_orchestrator)
                file_path = params.get('file_path')
                
                logger.info(f"📁 Directory Maker file_path: {file_path}")
                
                # Build JSON payload
                json_payload = {
                    'action': params.get('action', 'generate_excel_with_macros'),
                    'directory_type': params.get('directory_type', 'custom'),
                    'data': params.get('data', []),
                    'options': {
                        'includeSubfolders': True,
                        'includeMacros': True,
                        'output_format': params.get('output_format', 'xlsm')
                    }
                }
                
                # Read file and send as base64 (works across different servers)
                if file_path and os.path.exists(file_path):
                    file_ext = os.path.splitext(file_path)[1].lower()
                    
                    with open(file_path, 'rb') as f:
                        file_content = f.read()
                    
                    file_base64 = base64.b64encode(file_content).decode('utf-8')
                    file_name = os.path.basename(file_path)
                    
                    json_payload['file_data'] = {
                        'filename': file_name,
                        'content': file_base64,
                        'extension': file_ext,
                        'size': len(file_content)
                    }
                    
                    logger.info(f"📦 Sending file as base64: {file_name} ({len(file_content)} bytes)")
                    
                    if file_ext == '.zip':
                        logger.info(f"📦 ZIP file detected")
                    elif file_ext in ['.xlsx', '.xls']:
                        logger.info(f"📊 Excel file detected")
                    elif file_ext == '.csv':
                        logger.info(f"📋 CSV file detected")
                else:
                    logger.warning(f"⚠️ File not found: {file_path}")
                
                response = self.session.request(
                    method=method,
                    url=url,
                    json=json_payload,
                    timeout=timeout
                )
                
                response.raise_for_status()
                result = response.json()

                return {
                    'success': True,
                    'tool_id': tool_id,
                    'tool_name': tool_config['name'],
                    'result': result,
                    'status_code': response.status_code
                }
            
            # ============================================================
            # STANDARD HANDLING FOR OTHER TOOLS - Multipart file upload
            # ============================================================
            files_to_upload = {}
            if files:
                for field_name, file_path in files.items():
                    if file_path and os.path.exists(file_path):
                        files_to_upload[field_name] = open(file_path, 'rb')
                        logger.info(f"📁 Uploading file: {field_name} = {file_path}")

            try:
                if files_to_upload:
                    response = self.session.request(
                        method=method,
                        url=url,
                        data=params,
                        files=files_to_upload,
                        timeout=timeout
                    )
                else:
                    response = self.session.request(
                        method=method,
                        url=url,
                        json=params,
                        timeout=timeout
                    )

                response.raise_for_status()
                result = response.json()

                return {
                    'success': True,
                    'tool_id': tool_id,
                    'tool_name': tool_config['name'],
                    'result': result,
                    'status_code': response.status_code
                }

            finally:
                # Close all file handles
                for f in files_to_upload.values():
                    try:
                        f.close()
                    except Exception:
                        pass

        except requests.exceptions.Timeout:
            logger.error(f"Timeout calling {tool_id}")
            return {
                'success': False,
                'tool_id': tool_id,
                'error': f'Request timeout after {timeout} seconds',
                'error_type': 'timeout_error'
            }
        except requests.exceptions.ConnectionError:
            logger.error(f"Connection error calling {tool_id}")
            return {
                'success': False,
                'tool_id': tool_id,
                'error': f'Could not connect to {url}. Is the service running?',
                'error_type': 'connection_error'
            }
        except requests.exceptions.HTTPError as e:
            logger.error(f"HTTP error calling {tool_id}: {e}")
            return {
                'success': False,
                'tool_id': tool_id,
                'error': f'HTTP error: {e}',
                'error_type': 'http_error'
            }
        except Exception as e:
            logger.error(f"Tool execution error for {tool_id}: {e}")
            return {
                'success': False,
                'tool_id': tool_id,
                'error': str(e),
                'error_type': 'internal_error'
            }

    def execute_tool_chunked(
        self,
        tool_id: str,
        params: Dict[str, Any],
        file_path: str,
        file_field: str = 'file_path',
        chunk_size_mb: float = 25.0,
        timeout: int = 300,
        progress_callback: Optional[callable] = None
    ) -> Dict[str, Any]:
        """
        Execute a tool with automatic chunking for large files.

        This method automatically handles files larger than chunk_size_mb by:
        1. Splitting the file into smaller chunks
        2. Processing each chunk separately
        3. Merging the results

        Args:
            tool_id: Tool identifier (e.g., 'directory_maker')
            params: Tool parameters (file_path will be overridden for each chunk)
            file_path: Path to the file to process
            file_field: Parameter name for file path (default: 'file_path')
            chunk_size_mb: Maximum size per chunk in MB (default: 25MB)
            timeout: Request timeout in seconds per chunk
            progress_callback: Optional callback(chunk_index, total_chunks, status)

        Returns:
            Merged result dictionary from all chunks
        """
        try:
            # Check if file exists
            if not os.path.exists(file_path):
                return {
                    'success': False,
                    'tool_id': tool_id,
                    'error': f'File not found: {file_path}',
                    'error_type': 'file_not_found'
                }

            # Get file size
            file_size_mb = get_file_size_mb(file_path)
            logger.info(f"📁 File size: {file_size_mb:.2f}MB, Chunk threshold: {chunk_size_mb}MB")

            # Check if chunking is needed
            if file_size_mb <= chunk_size_mb:
                logger.info(f"✅ File is small enough, processing directly")
                params[file_field] = file_path
                return self.execute_tool(tool_id, params, timeout=timeout)

            # File needs chunking
            logger.info(f"📦 Large file detected ({file_size_mb:.2f}MB), chunking...")

            # Initialize chunker
            chunker = FileChunker(chunk_size_mb=chunk_size_mb)
            chunk_result = chunker.chunk_file(file_path)

            if chunk_result.error:
                return {
                    'success': False,
                    'tool_id': tool_id,
                    'error': f'Chunking failed: {chunk_result.error}',
                    'error_type': 'chunking_error'
                }

            if not chunk_result.chunks:
                return {
                    'success': False,
                    'tool_id': tool_id,
                    'error': 'Chunking produced no chunks',
                    'error_type': 'chunking_error'
                }

            logger.info(f"✅ Created {chunk_result.chunk_count} chunks")

            # Process each chunk
            all_results = []
            total_chunks = chunk_result.chunk_count

            for i, chunk_path in enumerate(chunk_result.chunks):
                chunk_num = i + 1
                logger.info(f"🔄 Processing chunk {chunk_num}/{total_chunks}: {Path(chunk_path).name}")

                # Call progress callback if provided
                if progress_callback:
                    try:
                        progress_callback(i, total_chunks, 'processing')
                    except Exception as cb_error:
                        logger.warning(f"Progress callback error: {cb_error}")

                # Create params for this chunk
                chunk_params = params.copy()
                chunk_params[file_field] = chunk_path

                # Add chunk metadata to params
                chunk_params['_chunk_info'] = {
                    'chunk_index': i,
                    'total_chunks': total_chunks,
                    'original_file': file_path,
                    'chunk_metadata': chunk_result.chunk_metadata[i] if i < len(chunk_result.chunk_metadata) else {}
                }

                # Execute tool for this chunk
                result = self.execute_tool(tool_id, chunk_params, timeout=timeout)

                # Add chunk info to result
                result['chunk_index'] = i
                result['chunk_path'] = chunk_path

                all_results.append(result)

                # Log chunk result
                if result.get('success'):
                    logger.info(f"   ✅ Chunk {chunk_num}/{total_chunks} completed")
                else:
                    logger.warning(f"   ⚠️ Chunk {chunk_num}/{total_chunks} failed: {result.get('error')}")

            # Cleanup temp chunk files
            logger.info(f"🧹 Cleaning up temporary chunk files...")
            chunker.cleanup_chunks(chunk_result)

            # Merge results
            logger.info(f"📊 Merging results from {len(all_results)} chunks...")
            merged_result = merge_chunk_results(all_results, chunk_result.file_type)

            # Add metadata
            merged_result['tool_id'] = tool_id
            merged_result['tool_name'] = self.tools.get(tool_id, {}).get('name', tool_id)
            merged_result['chunked'] = True
            merged_result['original_file'] = file_path
            merged_result['original_size_mb'] = file_size_mb
            merged_result['file_type'] = chunk_result.file_type

            logger.info(f"✅ Chunked processing complete: {merged_result['chunks_processed']}/{total_chunks} successful")

            return merged_result

        except Exception as e:
            logger.error(f"Chunked execution error for {tool_id}: {e}", exc_info=True)
            return {
                'success': False,
                'tool_id': tool_id,
                'error': str(e),
                'error_type': 'chunked_execution_error'
            }

    def execute_tool_chunked_generator(
        self,
        tool_id: str,
        params: Dict[str, Any],
        file_path: str,
        file_field: str = 'file_path',
        chunk_size_mb: float = 25.0,
        timeout: int = 300
    ) -> Generator[Dict[str, Any], None, None]:
        """
        Execute a tool with chunking, yielding progress updates.

        This is useful for SSE streaming - yields updates as each chunk is processed.

        Args:
            tool_id: Tool identifier
            params: Tool parameters
            file_path: Path to the file to process
            file_field: Parameter name for file path
            chunk_size_mb: Maximum size per chunk in MB
            timeout: Request timeout per chunk

        Yields:
            Progress dictionaries with status updates and results
        """
        try:
            # Check if file exists
            if not os.path.exists(file_path):
                yield {
                    'type': 'error',
                    'message': f'File not found: {file_path}',
                    'success': False
                }
                return

            file_size_mb = get_file_size_mb(file_path)

            # Check if chunking is needed
            if file_size_mb <= chunk_size_mb:
                yield {
                    'type': 'info',
                    'message': f'File is {file_size_mb:.1f}MB, processing directly...'
                }
                params[file_field] = file_path
                result = self.execute_tool(tool_id, params, timeout=timeout)
                yield {
                    'type': 'complete',
                    'result': result,
                    'chunked': False
                }
                return

            # File needs chunking
            yield {
                'type': 'info',
                'message': f'Large file detected ({file_size_mb:.1f}MB), splitting into chunks...'
            }

            # Initialize chunker
            chunker = FileChunker(chunk_size_mb=chunk_size_mb)
            chunk_result = chunker.chunk_file(file_path)

            if chunk_result.error:
                yield {
                    'type': 'error',
                    'message': f'Chunking failed: {chunk_result.error}',
                    'success': False
                }
                return

            total_chunks = chunk_result.chunk_count
            yield {
                'type': 'chunking_complete',
                'message': f'Created {total_chunks} chunks',
                'chunk_count': total_chunks
            }

            # Process each chunk
            all_results = []

            for i, chunk_path in enumerate(chunk_result.chunks):
                chunk_num = i + 1

                yield {
                    'type': 'chunk_start',
                    'chunk_index': i,
                    'chunk_total': total_chunks,
                    'message': f'Processing chunk {chunk_num}/{total_chunks}...',
                    'chunk_metadata': chunk_result.chunk_metadata[i] if i < len(chunk_result.chunk_metadata) else {}
                }

                # Create params for this chunk
                chunk_params = params.copy()
                chunk_params[file_field] = chunk_path

                # Execute tool for this chunk
                result = self.execute_tool(tool_id, chunk_params, timeout=timeout)
                result['chunk_index'] = i
                all_results.append(result)

                yield {
                    'type': 'chunk_complete',
                    'chunk_index': i,
                    'chunk_total': total_chunks,
                    'success': result.get('success', False),
                    'message': f'Chunk {chunk_num}/{total_chunks} {"completed" if result.get("success") else "failed"}',
                    'result': result
                }

            # Cleanup
            yield {
                'type': 'info',
                'message': 'Cleaning up temporary files...'
            }
            chunker.cleanup_chunks(chunk_result)

            # Merge results
            merged_result = merge_chunk_results(all_results, chunk_result.file_type)
            merged_result['tool_id'] = tool_id
            merged_result['chunked'] = True
            merged_result['original_file'] = file_path

            yield {
                'type': 'complete',
                'result': merged_result,
                'chunked': True,
                'chunks_processed': merged_result['chunks_processed'],
                'chunks_failed': merged_result['chunks_failed']
            }

        except Exception as e:
            logger.error(f"Chunked generator error: {e}", exc_info=True)
            yield {
                'type': 'error',
                'message': str(e),
                'success': False
            }

    def health_check(self, tool_id: str) -> bool:
        """
        Check if a tool is healthy

        Args:
            tool_id: Tool identifier

        Returns:
            True if healthy, False otherwise
        """
        try:
            tool_config = self.tools.get(tool_id)
            if not tool_config:
                return False

            base_url = tool_config['base_url']
            health_endpoint = tool_config.get('health_endpoint', '/health')
            url = f"{base_url}{health_endpoint}"

            response = self.session.get(url, timeout=5)
            return response.status_code == 200
        except Exception:
            return False

    def health_check_all(self) -> Dict[str, bool]:
        """
        Check health status of all tools

        Returns:
            Dictionary mapping tool_id to health status
        """
        return {tool_id: self.health_check(tool_id) for tool_id in self.tools}