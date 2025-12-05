// /**
//  * Harshwal & Company - AI Tax Assistant Chat System
//  * Handles messaging, SSE streaming, file uploads, and UI interactions
//  */

// // ============================================================================
// // STATE MANAGEMENT
// // ============================================================================

// const chatState = {
//     currentTaskId: null,
//     uploadedFiles: {},
//     isProcessing: false,
//     messageHistory: [],
//     sidebarOpen: false
// };

// // ============================================================================
// // DOM ELEMENTS
// // ============================================================================

// const elements = {
//     // Sidebar
//     sidebar: document.getElementById('sidebar'),
//     sessionsList: document.getElementById('sessionsList'),

//     // Chat area
//     welcomeScreen: document.getElementById('welcomeScreen'),
//     chatMessages: document.getElementById('chatMessages'),
//     typingIndicator: document.getElementById('typingIndicator'),

//     // Input
//     messageInput: document.getElementById('messageInput'),
//     sendBtn: document.getElementById('sendBtn'),
//     charCount: document.getElementById('charCount'),

//     // File upload
//     fileUploadSection: document.getElementById('fileUploadSection'),
//     uploadBox: document.getElementById('uploadBox'),
//     fileInput: document.getElementById('fileInput'),
//     uploadedFiles: document.getElementById('uploadedFiles'),

//     // Toast
//     toastContainer: document.getElementById('toastContainer')
// };

// // ============================================================================
// // INITIALIZATION
// // ============================================================================

// document.addEventListener('DOMContentLoaded', () => {
//     initializeEventListeners();
//     focusInput();
// });

// function initializeEventListeners() {
//     // Message input
//     elements.messageInput.addEventListener('input', handleInputChange);
//     elements.messageInput.addEventListener('keydown', handleKeyDown);

//     // File upload
//     elements.uploadBox.addEventListener('click', () => elements.fileInput.click());
//     elements.uploadBox.addEventListener('dragover', handleDragOver);
//     elements.uploadBox.addEventListener('dragleave', handleDragLeave);
//     elements.uploadBox.addEventListener('drop', handleDrop);
//     elements.fileInput.addEventListener('change', handleFileSelect);
// }

// // ============================================================================
// // UI HELPER FUNCTIONS
// // ============================================================================

// function toggleSidebar() {
//     chatState.sidebarOpen = !chatState.sidebarOpen;
//     elements.sidebar.classList.toggle('open', chatState.sidebarOpen);
// }

// function focusInput() {
//     elements.messageInput.focus();
// }

// function hideWelcomeScreen() {
//     if (elements.welcomeScreen) {
//         elements.welcomeScreen.style.display = 'none';
//     }
// }

// function showWelcomeScreen() {
//     if (elements.welcomeScreen && chatState.messageHistory.length === 0) {
//         elements.welcomeScreen.style.display = 'flex';
//     }
// }

// function clearChat() {
//     if (!confirm('Clear all messages and start over?')) return;

//     // Clear UI
//     elements.chatMessages.innerHTML = '';
//     chatState.messageHistory = [];
//     chatState.uploadedFiles = {};
//     elements.uploadedFiles.innerHTML = '';

//     // Reset session
//     fetch('/clear-session', { method: 'POST' })
//         .then(response => response.json())
//         .then(() => {
//             showWelcomeScreen();
//             showToast('success', 'Chat Cleared', 'Ready for a new conversation');
//         })
//         .catch(error => {
//             console.error('Clear session error:', error);
//         });
// }

// function startNewChat() {
//     clearChat();
// }

// function useExample(text) {
//     elements.messageInput.value = text;
//     handleInputChange();
//     focusInput();
// }

// // ============================================================================
// // INPUT HANDLING
// // ============================================================================

// function handleInputChange() {
//     const text = elements.messageInput.value;
//     const length = text.length;

//     // Update character count
//     elements.charCount.textContent = `${length} / 2000`;

//     // Auto-resize textarea
//     elements.messageInput.style.height = 'auto';
//     elements.messageInput.style.height = Math.min(elements.messageInput.scrollHeight, 120) + 'px';

//     // Enable/disable send button
//     elements.sendBtn.disabled = length === 0 || chatState.isProcessing;
// }

// function handleKeyDown(e) {
//     if (e.key === 'Enter' && !e.shiftKey) {
//         e.preventDefault();
//         sendMessage();
//     }
// }

// // ============================================================================
// // FILE UPLOAD HANDLING
// // ============================================================================

// function toggleFileUpload() {
//     const isVisible = elements.fileUploadSection.style.display === 'block';
//     elements.fileUploadSection.style.display = isVisible ? 'none' : 'block';

//     // Update attach button state
//     const attachBtn = document.querySelector('.attach-btn');
//     attachBtn.classList.toggle('active', !isVisible);
// }

// function handleDragOver(e) {
//     e.preventDefault();
//     elements.uploadBox.style.borderColor = 'var(--purple-primary)';
//     elements.uploadBox.style.background = 'var(--purple-pale)';
// }

// function handleDragLeave(e) {
//     e.preventDefault();
//     elements.uploadBox.style.borderColor = '';
//     elements.uploadBox.style.background = '';
// }

// function handleDrop(e) {
//     e.preventDefault();
//     handleDragLeave(e);

//     const files = e.dataTransfer.files;
//     if (files.length > 0) {
//         uploadFile(files[0]);
//     }
// }

// function handleFileSelect(e) {
//     const files = e.target.files;
//     if (files.length > 0) {
//         uploadFile(files[0]);
//     }
// }

// async function uploadFile(file) {
//     // Validate file type - Expanded for all supported formats
//     const allowedTypes = [
//         // Excel
//         'application/vnd.ms-excel',
//         'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
//         // CSV
//         'text/csv',
//         // PDF
//         'application/pdf',
//         // Word
//         'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
//         'application/msword',
//         // Images
//         'image/png', 'image/jpeg', 'image/jpg', 'image/gif', 'image/bmp', 'image/tiff',
//         // Text
//         'text/plain', 'text/markdown'
//     ];

//     const allowedExtensions = /\.(xlsx|xls|csv|pdf|docx|doc|png|jpg|jpeg|gif|bmp|tiff|txt|md)$/i;

//     if (!allowedTypes.includes(file.type) && !file.name.match(allowedExtensions)) {
//         showToast('error', 'Invalid File', 'Please upload Excel, CSV, PDF, Word, Image, or Text files');
//         return;
//     }

//     // Validate file size (50MB)
//     if (file.size > 50 * 1024 * 1024) {
//         showToast('error', 'File Too Large', 'Maximum file size is 50MB');
//         return;
//     }

//     // Show uploading state
//     showToast('info', 'Uploading...', `Uploading ${file.name}`);

//     // Create form data
//     const formData = new FormData();
//     formData.append('excel_file', file);

//     try {
//         const response = await fetch('/upload', {
//             method: 'POST',
//             body: formData
//         });

//         const result = await response.json();

//         if (result.success) {
//             // Store uploaded file info
//             Object.assign(chatState.uploadedFiles, result.files);

//             // Add to UI
//             addUploadedFileToUI(file.name, file.size);

//             // Show supported tools info
//             const fileInfo = result.file_info;
//             let toastMessage = `${file.name} uploaded successfully`;

//             if (fileInfo && fileInfo.tool_count > 0) {
//                 toastMessage += `\n\nSupported tools: ${fileInfo.supported_tools.join(', ')}`;
//             }

//             showToast('success', 'Upload Complete', toastMessage);
//         } else {
//             showToast('error', 'Upload Failed', result.error || 'Failed to upload file');
//         }
//     } catch (error) {
//         console.error('Upload error:', error);
//         showToast('error', 'Upload Failed', 'Network error. Please try again.');
//     }
// }

// function addUploadedFileToUI(fileName, fileSize) {
//     // Determine icon based on file extension
//     const ext = fileName.split('.').pop().toLowerCase();
//     let iconClass = 'fa-file';

//     if (['xlsx', 'xls', 'csv'].includes(ext)) {
//         iconClass = 'fa-file-excel';
//     } else if (['pdf'].includes(ext)) {
//         iconClass = 'fa-file-pdf';
//     } else if (['docx', 'doc'].includes(ext)) {
//         iconClass = 'fa-file-word';
//     } else if (['png', 'jpg', 'jpeg', 'gif', 'bmp', 'tiff'].includes(ext)) {
//         iconClass = 'fa-file-image';
//     } else if (['txt', 'md'].includes(ext)) {
//         iconClass = 'fa-file-alt';
//     }

//     const fileDiv = document.createElement('div');
//     fileDiv.className = 'uploaded-file';
//     fileDiv.innerHTML = `
//         <div class="file-info-left">
//             <i class="fas ${iconClass} file-icon"></i>
//             <div class="file-details">
//                 <div class="file-name">${fileName}</div>
//                 <div class="file-size">${formatFileSize(fileSize)}</div>
//             </div>
//         </div>
//         <button class="remove-file-btn" onclick="removeUploadedFile('${fileName}')">
//             <i class="fas fa-times"></i>
//         </button>
//     `;

//     elements.uploadedFiles.appendChild(fileDiv);
// }

// function removeUploadedFile(fileName) {
//     // Remove from state
//     delete chatState.uploadedFiles['excel_path'];

//     // Remove from UI
//     elements.uploadedFiles.innerHTML = '';

//     showToast('info', 'File Removed', 'File removed from upload queue');
// }

// function formatFileSize(bytes) {
//     if (bytes === 0) return '0 Bytes';
//     const k = 1024;
//     const sizes = ['Bytes', 'KB', 'MB', 'GB'];
//     const i = Math.floor(Math.log(bytes) / Math.log(k));
//     return Math.round(bytes / Math.pow(k, i) * 100) / 100 + ' ' + sizes[i];
// }

// // ============================================================================
// // MESSAGE HANDLING
// // ============================================================================

// async function sendMessage() {
//     const message = elements.messageInput.value.trim();

//     if (!message || chatState.isProcessing) return;

//     // Hide welcome screen
//     hideWelcomeScreen();

//     // Add user message to UI
//     addMessageToUI('user', message);

//     // Clear input
//     elements.messageInput.value = '';
//     handleInputChange();

//     // Set processing state
//     chatState.isProcessing = true;
//     elements.sendBtn.disabled = true;

//     // Show typing indicator
//     showTypingIndicator();

//     try {
//         // Prepare request data
//         const requestData = {
//             prompt: message
//         };

//         // Add optional parameters if files uploaded
//         if (Object.keys(chatState.uploadedFiles).length > 0) {
//             // Add file context
//             Object.assign(requestData, chatState.uploadedFiles);
//         }

//         // Send to backend
//         const response = await fetch('/process', {
//             method: 'POST',
//             headers: { 'Content-Type': 'application/json' },
//             body: JSON.stringify(requestData)
//         });

//         const result = await response.json();

//         if (result.success) {
//             chatState.currentTaskId = result.task_id;

//             // Start SSE streaming
//             streamResponse(result.task_id);
//         } else {
//             hideTypingIndicator();
//             addMessageToUI('assistant', `Error: ${result.error || 'Failed to process request'}`);
//             chatState.isProcessing = false;
//             elements.sendBtn.disabled = false;
//         }
//     } catch (error) {
//         console.error('Send message error:', error);
//         hideTypingIndicator();
//         addMessageToUI('assistant', 'Connection error. Please ensure the server is running.');
//         chatState.isProcessing = false;
//         elements.sendBtn.disabled = false;
//     }
// }

// // ============================================================================
// // SSE STREAMING
// // ============================================================================

// /**
//  * UPDATED SSE STREAMING SECTION FOR chat.js
//  * Replace the streamResponse function (lines ~350-500) with this version
//  */

// function streamResponse(taskId) {
//     const eventSource = new EventSource(`/stream/${taskId}`);

//     let assistantMessageDiv = null;
//     let assistantBubble = null;
//     let statusMessages = [];

//     eventSource.onmessage = (event) => {
//         try {
//             const data = JSON.parse(event.data);
//             console.log('SSE Event:', data);

//             if (data.status === 'starting' || data.status === 'analyzing' ||
//                 data.status === 'deciding' || data.status === 'info') {
//                 // Status updates - show as mini badges
//                 statusMessages.push(data.message);

//             } else if (data.status === 'question') {
//                 // ✨ Handle conversational questions
//                 hideTypingIndicator();

//                 if (!assistantMessageDiv) {
//                     assistantMessageDiv = createMessageDiv('assistant');
//                     assistantBubble = assistantMessageDiv.querySelector('.message-bubble');
//                 }

//                 // Display the question
//                 assistantBubble.innerHTML = data.message.replace(/\n/g, '<br>');

//                 // Add metadata
//                 addMessageMetadata(assistantMessageDiv, 'Conversational Mode', true);

//                 // Show progress if available
//                 if (data.progress) {
//                     const progressDiv = document.createElement('div');
//                     progressDiv.style.cssText = 'margin-top: 8px; padding: 8px; background: #f3f4f6; border-radius: 6px; font-size: 12px;';
//                     progressDiv.textContent = data.progress;
//                     assistantMessageDiv.querySelector('.message-content').appendChild(progressDiv);
//                 }

//                 // Scroll to bottom
//                 scrollToBottom();

//             } else if (data.status === 'waiting_for_input') {
//                 // ✨ System is waiting for user response
//                 hideTypingIndicator();
                
//                 // Reset processing state so user can respond
//                 chatState.isProcessing = false;
//                 elements.sendBtn.disabled = false;
//                 focusInput();
                
//                 console.log('💬 Waiting for user input. Please respond to continue the conversation.');
                
//                 // Don't close event source yet - conversation continues
//                 return;

//             } else if (data.status === 'conversation') {
//                 // CONVERSATIONAL RESPONSE - Show AI answer
//                 hideTypingIndicator();

//                 if (!assistantMessageDiv) {
//                     assistantMessageDiv = createMessageDiv('assistant');
//                     assistantBubble = assistantMessageDiv.querySelector('.message-bubble');
//                 }

//                 // Format download links and display the conversation response
//                 const formattedMessage = formatDownloadLinks(data.message);
//                 assistantBubble.innerHTML = formattedMessage;

//                 // Add metadata
//                 addMessageMetadata(assistantMessageDiv, 'Conversational Mode', true);

//             } else if (data.status === 'complete') {
//                 // ✅ COMPLETION - Handle all result types
//                 hideTypingIndicator();
//                 eventSource.close();

//                 const resultType = data.type;

//                 if (resultType === 'conversation') {
//                     // Conversational response already displayed above
//                     if (!assistantMessageDiv) {
//                         const message = data.result?.message || 'Response received';
//                         const formattedMessage = formatDownloadLinks(message);

//                         assistantMessageDiv = createMessageDiv('assistant');
//                         assistantBubble = assistantMessageDiv.querySelector('.message-bubble');
//                         assistantBubble.innerHTML = formattedMessage;

//                         addMessageMetadata(assistantMessageDiv, 'Conversational Mode', true);
//                     }

//                 } else if (resultType === 'action') {
//                     // ACTION MODE - Check for different result formats
//                     const actionResult = data.result?.result || {};
//                     const executionMethod = data.result?.execution_method;

//                     // ✅ PRIORITY 1: Check for template workflow (download_urls at top level)
//                     if (data.download_urls && data.download_urls.length > 0) {
//                         // Template workflow (engagement letters, tax packages)
//                         console.log('📄 Template workflow result detected');
//                         displayDownloadResultWithButtons(data);

//                     // ✅ PRIORITY 2: API tool result (download_urls from tool execution)
//                     } else if ((executionMethod === 'api_call' || executionMethod === 'tool_execution') && 
//                                data.download_urls && data.download_urls.length > 0) {
//                         console.log('🔧 API tool result detected');
//                         displayDownloadResultWithButtons(data);

//                     // ✅ PRIORITY 3: Document generation result (legacy format)
//                     } else if (actionResult.success && (actionResult.generated_files || actionResult.files)) {
//                         console.log('📁 Legacy document generation result detected');
                        
//                         if (!assistantMessageDiv) {
//                             assistantMessageDiv = createMessageDiv('assistant');
//                             assistantBubble = assistantMessageDiv.querySelector('.message-bubble');
//                         }

//                         assistantBubble.textContent = '✅ Documents generated successfully!';

//                         // Add document results
//                         addDocumentResults(assistantMessageDiv, actionResult);

//                         // Add metadata
//                         addMessageMetadata(assistantMessageDiv, 'Action Mode - Documents Generated', false);
                    
//                     // ❌ ERROR: No valid result format
//                     } else {
//                         console.error('❌ Unrecognized result format:', data);
//                         addMessageToUI('assistant', `Error: ${actionResult.error || data.message || 'Document generation failed'}`);
//                     }
//                 }

//                 // Reset state
//                 chatState.isProcessing = false;
//                 elements.sendBtn.disabled = false;
//                 focusInput();

//             } else if (data.status === 'error') {
//                 // ❌ ERROR
//                 hideTypingIndicator();
//                 eventSource.close();

//                 addMessageToUI('assistant', `❌ Error: ${data.message || 'An error occurred'}`);

//                 chatState.isProcessing = false;
//                 elements.sendBtn.disabled = false;
//                 focusInput();
//             }

//             // Auto-scroll
//             scrollToBottom();

//         } catch (error) {
//             console.error('SSE parse error:', error);
//         }
//     };

//     eventSource.onerror = (error) => {
//         console.error('SSE connection error:', error);
//         eventSource.close();

//         hideTypingIndicator();

//         if (!assistantMessageDiv) {
//             addMessageToUI('assistant', 'Connection lost. Please try again.');
//         }

//         chatState.isProcessing = false;
//         elements.sendBtn.disabled = false;
//         focusInput();
//     };
// }

// // ============================================================================
// // UI MESSAGE FUNCTIONS
// // ============================================================================

// function addMessageToUI(role, content, metadata = null) {
//     const messageDiv = createMessageDiv(role);
//     const bubble = messageDiv.querySelector('.message-bubble');

//     // Format download links for assistant messages
//     if (role === 'assistant') {
//         const formattedContent = formatDownloadLinks(content);
//         bubble.innerHTML = formattedContent;
//     } else {
//         bubble.textContent = content;
//     }

//     if (metadata) {
//         addMessageMetadata(messageDiv, metadata.model, metadata.specialized);
//     }

//     elements.chatMessages.appendChild(messageDiv);
//     scrollToBottom();

//     // Add to history
//     chatState.messageHistory.push({ role, content });
// }

// function createMessageDiv(role) {
//     const messageDiv = document.createElement('div');
//     messageDiv.className = `message ${role}`;

//     const avatarIcon = role === 'user' ? 'fa-user' : 'fa-robot';

//     messageDiv.innerHTML = `
//         <div class="message-avatar">
//             <i class="fas ${avatarIcon}"></i>
//         </div>
//         <div class="message-content">
//             <div class="message-bubble"></div>
//             <div class="message-meta"></div>
//         </div>
//     `;

//     elements.chatMessages.appendChild(messageDiv);
//     return messageDiv;
// }

// function addMessageMetadata(messageDiv, model, isSpecialized) {
//     const metaDiv = messageDiv.querySelector('.message-meta');

//     const timestamp = new Date().toLocaleTimeString('en-US', {
//         hour: '2-digit',
//         minute: '2-digit'
//     });

//     let html = `<span>${timestamp}</span>`;

//     if (model) {
//         const specializedClass = isSpecialized ? ' specialized' : '';
//         html += `<span class="meta-badge${specializedClass}">${model}</span>`;
//     }

//     metaDiv.innerHTML = html;
// }

// /**
//  * Display download result with button (NEW FUNCTION)
//  */
// function displayDownloadResult(resultData) {
//     const downloadUrl = resultData.download_url;
//     const fileId = resultData.file_id || downloadUrl.split('/').pop();
//     const summary = resultData.summary;
//     const toolResult = resultData.result?.result;

//     // Extract filename
//     const filename = toolResult?.summary?.original_filename || fileId || 'formatted_file.xlsx';

//     // Create message div
//     const messageDiv = createMessageDiv('assistant');
//     const contentDiv = messageDiv.querySelector('.message-content');

//     // Build download section HTML
//     const downloadHtml = `
//         <div class="download-result">
//             <div class="success-message">
//                 <i class="fas fa-check-circle"></i>
//                 File formatted successfully!
//             </div>
//             <div class="download-section">
//                 <a href="http://localhost:5000${downloadUrl}" 
//                    download="${filename}"
//                    class="download-button"
//                    target="_blank">
//                     <i class="fas fa-download"></i>
//                     Download Formatted Excel File
//                 </a>
//                 <p class="download-filename">
//                     <i class="fas fa-file-excel"></i>
//                     ${filename}
//                 </p>
//             </div>
            
//             ${summary || toolResult?.summary ? `
//                 <div class="file-summary">
//                     <strong>Processing Summary:</strong>
//                     <ul>
//                         ${(summary || toolResult?.summary)?.columns_added ? 
//                             `<li>Columns added: ${(summary || toolResult.summary).columns_added.join(', ')}</li>` : ''}
//                         ${(summary || toolResult?.summary)?.sheet_name ? 
//                             `<li>Sheet: ${(summary || toolResult.summary).sheet_name}</li>` : ''}
//                         ${(summary || toolResult?.summary)?.processing_time_ms ? 
//                             `<li>Processing time: ${((summary || toolResult.summary).processing_time_ms / 1000).toFixed(2)}s</li>` : ''}
//                     </ul>
//                 </div>
//             ` : ''}
//         </div>
//     `;

//     // Replace bubble content
//     const bubble = messageDiv.querySelector('.message-bubble');
//     bubble.innerHTML = downloadHtml;

//     // Add metadata
//     addMessageMetadata(messageDiv, 'API Tool - Accufund Formatter', false);

//     scrollToBottom();
// }

// /**
//  * Display download result with purple gradient buttons (NEW - for download_urls array)
//  */
// /**
//  * UPDATED displayDownloadResultWithButtons FUNCTION
//  * Replace the existing function (around line 850) with this version
//  */

// /**
//  * Display download result with purple gradient buttons
//  * Handles: API tools, Template workflows (engagement letters, tax packages)
//  */
// function displayDownloadResultWithButtons(completionData) {
//     const downloadUrls = completionData.download_urls || [];
//     const result = completionData.result || {};
//     const toolResult = result.result || {};
//     const toolId = completionData.tool_id;
//     const workflowType = completionData.workflow_type; // NEW: For template workflows
//     const outputDirectory = completionData.output_directory; // NEW: For file paths

//     // Create message div
//     const messageDiv = createMessageDiv('assistant');
//     const bubble = messageDiv.querySelector('.message-bubble');

//     // Build success message based on tool or workflow type
//     let successMessage = '✅ Process completed successfully!';
//     let summaryHtml = '';
//     let metadataLabel = 'Action Mode';

//     // ✅ Template Workflow Success Messages
//     if (workflowType === 'engagement_letters') {
//         successMessage = '✅ Engagement Letters Generated Successfully!';
//         metadataLabel = 'Document Generation - Engagement Letters';
        
//         if (downloadUrls.length > 0) {
//             summaryHtml = `
//                 <div class="file-summary">
//                     <strong>📊 Summary:</strong>
//                     <ul>
//                         <li>Documents generated: ${downloadUrls.length}</li>
//                         ${outputDirectory ? `<li>Location: ${outputDirectory}</li>` : ''}
//                     </ul>
//                 </div>
//             `;
//         }
//     } else if (workflowType === 'tax_package') {
//         successMessage = '✅ Tax Package Generated Successfully!';
//         metadataLabel = 'Document Generation - Tax Package';
        
//         if (downloadUrls.length > 0) {
//             summaryHtml = `
//                 <div class="file-summary">
//                     <strong>📊 Summary:</strong>
//                     <ul>
//                         <li>Documents in package: ${downloadUrls.length}</li>
//                         ${outputDirectory ? `<li>Location: ${outputDirectory}</li>` : ''}
//                     </ul>
//                 </div>
//             `;
//         }
//     } else if (workflowType === 'complete_workflow') {
//         successMessage = '✅ Complete Workflow Generated Successfully!';
//         metadataLabel = 'Document Generation - Complete Package';
        
//         summaryHtml = `
//             <div class="file-summary">
//                 <strong>📊 Summary:</strong>
//                 <ul>
//                     <li>Total documents: ${downloadUrls.length}</li>
//                     ${outputDirectory ? `<li>Location: ${outputDirectory}</li>` : ''}
//                 </ul>
//             </div>
//         `;
//     }
//     // ✅ API Tool Success Messages
//     else if (toolId === 'tracker_1099') {
//         const vendorsCount = toolResult.vendors_count || 0;
//         const categories = toolResult.categories || {};

//         successMessage = '✅ 1099 Tracker Report Generated Successfully!';
//         metadataLabel = 'API Tool - 1099 Tracker';
//         summaryHtml = `
//             <div class="file-summary">
//                 <strong>📊 Summary:</strong>
//                 <ul>
//                     <li>Total Vendors: ${vendorsCount}</li>
//                     <li>1099-Eligible: ${categories['1099-Eligible'] || 0}</li>
//                     <li>Non-Reportable: ${categories['Non-Reportable'] || 0}</li>
//                     <li>W-9 Required: ${categories['W-9 Required'] || 0}</li>
//                 </ul>
//             </div>
//         `;
//     } else if (toolId === 'accufund_formatter') {
//         successMessage = '✅ Accufund Formatting Complete!';
//         metadataLabel = 'API Tool - Accufund Formatter';
//         const summary = toolResult.summary || {};
//         if (summary.rows_processed) {
//             summaryHtml = `
//                 <div class="file-summary">
//                     <strong>📊 Processing Summary:</strong>
//                     <ul>
//                         <li>Rows processed: ${summary.rows_processed}</li>
//                         ${summary.columns_added ? `<li>Columns added: ${summary.columns_added.join(', ')}</li>` : ''}
//                     </ul>
//                 </div>
//             `;
//         }
//     } else if (toolId === 'capital_outlay') {
//         successMessage = '✅ Capital Outlay Analysis Complete!';
//         metadataLabel = 'API Tool - Capital Outlay';
//     } else if (toolId === 'audit_liability') {
//         successMessage = '✅ Audit Liability Check Complete!';
//         metadataLabel = 'API Tool - Audit Liability';
//     } else if (toolId === 'soc1_process_control') {
//         successMessage = '✅ SOC-1 Process Control Analysis Complete!';
//         metadataLabel = 'API Tool - SOC-1 Process Control';
//     }

//     // Build download buttons HTML
//     let downloadButtonsHtml = '';
//     downloadUrls.forEach((urlData, index) => {
//         let downloadUrl, filename, fullPath;

//         if (typeof urlData === 'string') {
//             // Simple string URL
//             downloadUrl = urlData;
//             filename = urlData.split('/').pop();
//         } else if (typeof urlData === 'object') {
//             // Object with url, filename, and optional full_path
//             downloadUrl = urlData.url;
//             filename = urlData.filename || downloadUrl.split('/').pop();
//             fullPath = urlData.full_path;
//         }

//         // Determine icon based on file extension
//         const ext = filename.split('.').pop().toLowerCase();
//         let iconClass = 'fa-file';
//         if (['xlsx', 'xls'].includes(ext)) iconClass = 'fa-file-excel';
//         else if (['pdf'].includes(ext)) iconClass = 'fa-file-pdf';
//         else if (['docx', 'doc'].includes(ext)) iconClass = 'fa-file-word';

//         downloadButtonsHtml += `
//             <div class="download-section">
//                 <a href="${downloadUrl}" 
//                    download="${filename}"
//                    class="download-button"
//                    target="_blank">
//                     <i class="fas fa-download"></i>
//                     Download ${downloadUrls.length > 1 ? `File ${index + 1}` : 'Document'}
//                 </a>
//                 <p class="download-filename">
//                     <i class="fas ${iconClass}"></i>
//                     ${filename}
//                 </p>
//                 ${fullPath ? `<p class="download-path" style="font-size: 11px; color: #6b7280; margin-top: 4px;">
//                     <i class="fas fa-folder"></i> ${fullPath}
//                 </p>` : ''}
//             </div>
//         `;
//     });

//     // Complete HTML
//     const completeHtml = `
//         <div class="download-result">
//             <div class="success-message">
//                 <i class="fas fa-check-circle"></i>
//                 ${successMessage}
//             </div>
//             ${summaryHtml}
//             ${downloadButtonsHtml}
//         </div>
//     `;

//     bubble.innerHTML = completeHtml;

//     // Add metadata
//     addMessageMetadata(messageDiv, metadataLabel, false);

//     scrollToBottom();
// }
// function addDocumentResults(messageDiv, result) {
//     const contentDiv = messageDiv.querySelector('.message-content');

//     const documentsDiv = document.createElement('div');
//     documentsDiv.className = 'document-result';

//     let html = `
//         <div class="document-header">
//             <i class="fas fa-folder-open"></i>
//             Generated Documents
//         </div>
//         <div class="document-list">
//     `;

//     // Handle different result structures
//     if (result.generated_files && result.generated_files.length > 0) {
//         result.generated_files.forEach(file => {
//             html += createDocumentItem(file.path, file.client_name || file.name || 'Document');
//         });
//     } else if (result.files) {
//         // Tax package structure
//         if (result.files.cover_letter) {
//             Object.entries(result.files.cover_letter).forEach(([format, path]) => {
//                 html += createDocumentItem(path, `Cover Letter (${format.toUpperCase()})`);
//             });
//         }
//         if (result.files.tax_forms) {
//             Object.entries(result.files.tax_forms).forEach(([formType, path]) => {
//                 html += createDocumentItem(path, formType.replace('_', ' ').toUpperCase());
//             });
//         }
//     }

//     html += '</div>';
//     documentsDiv.innerHTML = html;

//     contentDiv.appendChild(documentsDiv);
// }

// function addDownloadButtons(messageDiv, downloadUrls) {
//     const contentDiv = messageDiv.querySelector('.message-content');

//     downloadUrls.forEach(url => {
//         // Extract filename from URL
//         const filename = url.split('/').pop();

//         // Determine tool port based on URL or default to 5001 (1099 tracker)
//         let fullUrl = url;
//         if (url.startsWith('/api/v1/')) {
//             fullUrl = `http://localhost:5001${url}`;
//         }

//         const downloadSection = document.createElement('div');
//         downloadSection.className = 'download-section';
//         downloadSection.innerHTML = `
//             <a href="${fullUrl}" 
//                download="${filename}"
//                class="download-button"
//                target="_blank">
//                 <i class="fas fa-download"></i>
//                 Download Report
//             </a>
//             <p class="download-filename">
//                 <i class="fas fa-file-excel"></i>
//                 ${filename}
//             </p>
//         `;

//         contentDiv.appendChild(downloadSection);
//     });

//     scrollToBottom();
// }

// function createDocumentItem(path, name) {
//     const fileName = path.split('/').pop();
//     const fileExt = fileName.split('.').pop().toLowerCase();
//     const icon = fileExt === 'pdf' ? 'fa-file-pdf' : 'fa-file-word';

//     return `
//         <div class="document-item">
//             <div class="document-info">
//                 <i class="fas ${icon} document-icon"></i>
//                 <div class="document-name">${name}</div>
//             </div>
//             <button class="download-btn" onclick="downloadDocument('${path}')">
//                 <i class="fas fa-download"></i> Download
//             </button>
//         </div>
//     `;
// }

// /**
//  * Convert download URLs to clickable download buttons (ENHANCED)
//  */
// function formatDownloadLinks(message) {
//     // Match download URLs from Accufund formatter
//     const downloadRegex = /\/api\/v1\/download\/([a-f0-9\-]+\.xlsx)/gi;

//     let formattedMessage = message.replace(downloadRegex, (match, filename) => {
//         const fullUrl = `http://localhost:5000${match}`;
//         return `
//             <div class="download-section">
//                 <a href="${fullUrl}" 
//                    download="${filename}"
//                    class="download-button"
//                    target="_blank">
//                     <i class="fas fa-download"></i>
//                     Download Formatted Excel File
//                 </a>
//                 <p class="download-filename">
//                     <i class="fas fa-file-excel"></i>
//                     ${filename}
//                 </p>
//             </div>
//         `;
//     });

//     return formattedMessage;
// }

// function downloadDocument(path) {
//     window.location.href = `/download/${encodeURIComponent(path)}`;
//     showToast('success', 'Download Started', 'Your document is downloading');
// }

// function showTypingIndicator() {
//     elements.typingIndicator.style.display = 'flex';
//     scrollToBottom();
// }

// function hideTypingIndicator() {
//     elements.typingIndicator.style.display = 'none';
// }

// function scrollToBottom() {
//     elements.chatMessages.scrollTop = elements.chatMessages.scrollHeight;
// }

// // ============================================================================
// // TOAST NOTIFICATIONS
// // ============================================================================

// function showToast(type, title, message) {
//     const toast = document.createElement('div');
//     toast.className = `toast ${type}`;

//     const icons = {
//         success: 'fa-check-circle',
//         error: 'fa-exclamation-circle',
//         warning: 'fa-exclamation-triangle',
//         info: 'fa-info-circle'
//     };

//     toast.innerHTML = `
//         <i class="fas ${icons[type] || icons.info} toast-icon"></i>
//         <div class="toast-content">
//             <div class="toast-title">${title}</div>
//             <div class="toast-message">${message}</div>
//         </div>
//     `;

//     elements.toastContainer.appendChild(toast);

//     // Auto-remove after 4 seconds
//     setTimeout(() => {
//         toast.style.animation = 'slideOutRight 0.3s ease-out';
//         setTimeout(() => toast.remove(), 300);
//     }, 4000);
// }

// // ============================================================================
// // KEYBOARD SHORTCUTS
// // ============================================================================

// document.addEventListener('keydown', (e) => {
//     // Ctrl/Cmd + K - Clear chat
//     if ((e.ctrlKey || e.metaKey) && e.key === 'k') {
//         e.preventDefault();
//         clearChat();
//     }

//     // Ctrl/Cmd + / - Toggle file upload
//     if ((e.ctrlKey || e.metaKey) && e.key === '/') {
//         e.preventDefault();
//         toggleFileUpload();
//     }
// });

// // ============================================================================
// // USER GUIDE / HELP FUNCTIONS
// // ============================================================================

// /**
//  * Toggle help modal visibility
//  */
// function toggleHelp() {
//     const helpModal = document.getElementById('helpModal');
//     if (helpModal.style.display === 'none' || !helpModal.style.display) {
//         helpModal.style.display = 'flex';
//         document.body.style.overflow = 'hidden'; // Prevent background scroll
//     } else {
//         helpModal.style.display = 'none';
//         document.body.style.overflow = ''; // Restore scroll
//     }
// }

// /**
//  * Show specific help section
//  */
// function showHelpSection(sectionId) {
//     // Hide all sections
//     document.querySelectorAll('.help-section').forEach(section => {
//         section.classList.remove('active');
//     });
    
//     // Show selected section
//     const targetSection = document.getElementById(`help-${sectionId}`);
//     if (targetSection) {
//         targetSection.classList.add('active');
//     }
    
//     // Update nav buttons
//     document.querySelectorAll('.help-nav-btn').forEach(btn => {
//         btn.classList.remove('active');
//     });
//     event.target.closest('.help-nav-btn').classList.add('active');
// }

// /**
//  * Quick action handler
//  */
// function quickAction(promptText) {
//     elements.messageInput.value = promptText;
//     handleInputChange();
//     sendMessage();
// }

// // ============================================================================
// // ENHANCED KEYBOARD SHORTCUTS
// // ============================================================================

// // Add to existing keyboard shortcuts
// document.addEventListener('keydown', (e) => {
//     // Ctrl/Cmd + H - Open help
//     if ((e.ctrlKey || e.metaKey) && e.key === 'h') {
//         e.preventDefault();
//         toggleHelp();
//     }
// });


/**
 * Harshwal & Company - AI Tax Assistant Chat System
 * Handles messaging, SSE streaming, file uploads, and UI interactions
 * ENHANCED: Base64 file download support for Directory Maker and similar tools
 */

// ============================================================================
// STATE MANAGEMENT
// ============================================================================

const chatState = {
    currentTaskId: null,
    uploadedFiles: {},
    isProcessing: false,
    messageHistory: [],
    sidebarOpen: false
};

// ============================================================================
// DOM ELEMENTS
// ============================================================================

const elements = {
    // Sidebar
    sidebar: document.getElementById('sidebar'),
    sessionsList: document.getElementById('sessionsList'),

    // Chat area
    welcomeScreen: document.getElementById('welcomeScreen'),
    chatMessages: document.getElementById('chatMessages'),
    typingIndicator: document.getElementById('typingIndicator'),

    // Input
    messageInput: document.getElementById('messageInput'),
    sendBtn: document.getElementById('sendBtn'),
    charCount: document.getElementById('charCount'),

    // File upload
    fileUploadSection: document.getElementById('fileUploadSection'),
    uploadBox: document.getElementById('uploadBox'),
    fileInput: document.getElementById('fileInput'),
    uploadedFiles: document.getElementById('uploadedFiles'),

    // Toast
    toastContainer: document.getElementById('toastContainer')
};

// ============================================================================
// INITIALIZATION
// ============================================================================

document.addEventListener('DOMContentLoaded', () => {
    initializeEventListeners();
    focusInput();
});

function initializeEventListeners() {
    // Message input
    elements.messageInput.addEventListener('input', handleInputChange);
    elements.messageInput.addEventListener('keydown', handleKeyDown);

    // File upload
    elements.uploadBox.addEventListener('click', () => elements.fileInput.click());
    elements.uploadBox.addEventListener('dragover', handleDragOver);
    elements.uploadBox.addEventListener('dragleave', handleDragLeave);
    elements.uploadBox.addEventListener('drop', handleDrop);
    elements.fileInput.addEventListener('change', handleFileSelect);
}

// ============================================================================
// UI HELPER FUNCTIONS
// ============================================================================

function toggleSidebar() {
    chatState.sidebarOpen = !chatState.sidebarOpen;
    elements.sidebar.classList.toggle('open', chatState.sidebarOpen);
}

function focusInput() {
    elements.messageInput.focus();
}

function hideWelcomeScreen() {
    if (elements.welcomeScreen) {
        elements.welcomeScreen.style.display = 'none';
    }
}

function showWelcomeScreen() {
    if (elements.welcomeScreen && chatState.messageHistory.length === 0) {
        elements.welcomeScreen.style.display = 'flex';
    }
}

function clearChat() {
    if (!confirm('Clear all messages and start over?')) return;

    // Clear UI
    elements.chatMessages.innerHTML = '';
    chatState.messageHistory = [];
    chatState.uploadedFiles = {};
    elements.uploadedFiles.innerHTML = '';

    // Reset session
    fetch('/clear-session', { method: 'POST' })
        .then(response => response.json())
        .then(() => {
            showWelcomeScreen();
            showToast('success', 'Chat Cleared', 'Ready for a new conversation');
        })
        .catch(error => {
            console.error('Clear session error:', error);
        });
}

function startNewChat() {
    clearChat();
}

function useExample(text) {
    elements.messageInput.value = text;
    handleInputChange();
    focusInput();
}

// ============================================================================
// INPUT HANDLING
// ============================================================================

function handleInputChange() {
    const text = elements.messageInput.value;
    const length = text.length;

    // Update character count
    elements.charCount.textContent = `${length} / 2000`;

    // Auto-resize textarea
    elements.messageInput.style.height = 'auto';
    elements.messageInput.style.height = Math.min(elements.messageInput.scrollHeight, 120) + 'px';

    // Enable/disable send button
    elements.sendBtn.disabled = length === 0 || chatState.isProcessing;
}

function handleKeyDown(e) {
    if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        sendMessage();
    }
}

// ============================================================================
// FILE UPLOAD HANDLING
// ============================================================================

function toggleFileUpload() {
    const isVisible = elements.fileUploadSection.style.display === 'block';
    elements.fileUploadSection.style.display = isVisible ? 'none' : 'block';

    // Update attach button state
    const attachBtn = document.querySelector('.attach-btn');
    attachBtn.classList.toggle('active', !isVisible);
}

function handleDragOver(e) {
    e.preventDefault();
    elements.uploadBox.style.borderColor = 'var(--purple-primary)';
    elements.uploadBox.style.background = 'var(--purple-pale)';
}

function handleDragLeave(e) {
    e.preventDefault();
    elements.uploadBox.style.borderColor = '';
    elements.uploadBox.style.background = '';
}

function handleDrop(e) {
    e.preventDefault();
    handleDragLeave(e);

    const files = e.dataTransfer.files;
    if (files.length > 0) {
        uploadFile(files[0]);
    }
}

function handleFileSelect(e) {
    const files = e.target.files;
    if (files.length > 0) {
        uploadFile(files[0]);
    }
}

async function uploadFile(file) {
    // Validate file type - Expanded for all supported formats
   const allowedTypes = [
    // Excel
    'application/vnd.ms-excel',
    'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    // CSV
    'text/csv',
    // PDF
    'application/pdf',
    // Word
    'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
    'application/msword',
    // Images
    'image/png', 'image/jpeg', 'image/jpg', 'image/gif', 'image/bmp', 'image/tiff',
    // Text
    'text/plain', 'text/markdown',
    // ZIP Archives
    'application/zip', 'application/x-zip-compressed'
];

const allowedExtensions = /\.(xlsx|xls|csv|pdf|docx|doc|png|jpg|jpeg|gif|bmp|tiff|txt|md|zip)$/i;

    if (!allowedTypes.includes(file.type) && !file.name.match(allowedExtensions)) {
        showToast('error', 'Invalid File', 'Please upload Excel, CSV, PDF, Word, Image, or Text files');
        return;
    }

    // Validate file size (1GB)
    if (file.size > 1 * 1024 * 1024 * 1024) {
        showToast('error', 'File Too Large', 'Maximum file size is 1GB');
        return;
    }

    // Show uploading state
    showToast('info', 'Uploading...', `Uploading ${file.name}`);

    // Create form data
    const formData = new FormData();
    formData.append('excel_file', file);

    try {
        const response = await fetch('/upload', {
            method: 'POST',
            body: formData
        });

        const result = await response.json();

        if (result.success) {
            // Store uploaded file info
            Object.assign(chatState.uploadedFiles, result.files);

            // Add to UI
            addUploadedFileToUI(file.name, file.size);

            // Show supported tools info
            const fileInfo = result.file_info;
            let toastMessage = `${file.name} uploaded successfully`;

            if (fileInfo && fileInfo.tool_count > 0) {
                toastMessage += `\n\nSupported tools: ${fileInfo.supported_tools.join(', ')}`;
            }

            showToast('success', 'Upload Complete', toastMessage);
        } else {
            showToast('error', 'Upload Failed', result.error || 'Failed to upload file');
        }
    } catch (error) {
        console.error('Upload error:', error);
        showToast('error', 'Upload Failed', 'Network error. Please try again.');
    }
}

function addUploadedFileToUI(fileName, fileSize) {
    // Determine icon based on file extension
    const ext = fileName.split('.').pop().toLowerCase();
    let iconClass = 'fa-file';

    if (['xlsx', 'xls', 'csv'].includes(ext)) {
        iconClass = 'fa-file-excel';
    } else if (['pdf'].includes(ext)) {
        iconClass = 'fa-file-pdf';
    } else if (['docx', 'doc'].includes(ext)) {
        iconClass = 'fa-file-word';
    } else if (['png', 'jpg', 'jpeg', 'gif', 'bmp', 'tiff'].includes(ext)) {
        iconClass = 'fa-file-image';
    } else if (['txt', 'md'].includes(ext)) {
        iconClass = 'fa-file-alt';
    } else if (['zip'].includes(ext)) {
    iconClass = 'fa-file-archive';
    }

    const fileDiv = document.createElement('div');
    fileDiv.className = 'uploaded-file';
    fileDiv.innerHTML = `
        <div class="file-info-left">
            <i class="fas ${iconClass} file-icon"></i>
            <div class="file-details">
                <div class="file-name">${fileName}</div>
                <div class="file-size">${formatFileSize(fileSize)}</div>
            </div>
        </div>
        <button class="remove-file-btn" onclick="removeUploadedFile('${fileName}')">
            <i class="fas fa-times"></i>
        </button>
    `;

    elements.uploadedFiles.appendChild(fileDiv);
}

function removeUploadedFile(fileName) {
    // Remove from state
    delete chatState.uploadedFiles['excel_path'];

    // Remove from UI
    elements.uploadedFiles.innerHTML = '';

    showToast('info', 'File Removed', 'File removed from upload queue');
}

function formatFileSize(bytes) {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return Math.round(bytes / Math.pow(k, i) * 100) / 100 + ' ' + sizes[i];
}

// ============================================================================
// MESSAGE HANDLING
// ============================================================================

async function sendMessage() {
    const message = elements.messageInput.value.trim();

    if (!message || chatState.isProcessing) return;

    // Hide welcome screen
    hideWelcomeScreen();

    // Add user message to UI
    addMessageToUI('user', message);

    // Clear input
    elements.messageInput.value = '';
    handleInputChange();

    // Set processing state
    chatState.isProcessing = true;
    elements.sendBtn.disabled = true;

    // Show typing indicator
    showTypingIndicator();

    try {
        // Prepare request data
        const requestData = {
            prompt: message
        };

        // Add optional parameters if files uploaded
        if (Object.keys(chatState.uploadedFiles).length > 0) {
            // Add file context
            Object.assign(requestData, chatState.uploadedFiles);
        }

        // Send to backend
        const response = await fetch('/process', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(requestData)
        });

        const result = await response.json();

        if (result.success) {
            chatState.currentTaskId = result.task_id;

            // Start SSE streaming
            streamResponse(result.task_id);
        } else {
            hideTypingIndicator();
            addMessageToUI('assistant', `Error: ${result.error || 'Failed to process request'}`);
            chatState.isProcessing = false;
            elements.sendBtn.disabled = false;
        }
    } catch (error) {
        console.error('Send message error:', error);
        hideTypingIndicator();
        addMessageToUI('assistant', 'Connection error. Please ensure the server is running.');
        chatState.isProcessing = false;
        elements.sendBtn.disabled = false;
    }
}

// ============================================================================
// SSE STREAMING
// ============================================================================

function streamResponse(taskId) {
    const eventSource = new EventSource(`/stream/${taskId}`);

    let assistantMessageDiv = null;
    let assistantBubble = null;
    let statusMessages = [];

    eventSource.onmessage = (event) => {
        try {
            const data = JSON.parse(event.data);
            console.log('SSE Event:', data);

            if (data.status === 'starting' || data.status === 'analyzing' ||
                data.status === 'deciding' || data.status === 'info') {
                // Status updates - show as mini badges
                statusMessages.push(data.message);

            } else if (data.status === 'question') {
                // Handle conversational questions
                hideTypingIndicator();

                if (!assistantMessageDiv) {
                    assistantMessageDiv = createMessageDiv('assistant');
                    assistantBubble = assistantMessageDiv.querySelector('.message-bubble');
                }

                // Display the question
                assistantBubble.innerHTML = data.message.replace(/\n/g, '<br>');

                // Add metadata
                addMessageMetadata(assistantMessageDiv, 'Conversational Mode', true);

                // Show progress if available
                if (data.progress) {
                    const progressDiv = document.createElement('div');
                    progressDiv.style.cssText = 'margin-top: 8px; padding: 8px; background: #f3f4f6; border-radius: 6px; font-size: 12px;';
                    progressDiv.textContent = data.progress;
                    assistantMessageDiv.querySelector('.message-content').appendChild(progressDiv);
                }

                // Scroll to bottom
                scrollToBottom();

            } else if (data.status === 'waiting_for_input') {
                // System is waiting for user response
                hideTypingIndicator();
                
                // Reset processing state so user can respond
                chatState.isProcessing = false;
                elements.sendBtn.disabled = false;
                focusInput();
                
                console.log('💬 Waiting for user input. Please respond to continue the conversation.');
                
                // Don't close event source yet - conversation continues
                return;

            } else if (data.status === 'conversation') {
                // CONVERSATIONAL RESPONSE - Show AI answer
                hideTypingIndicator();

                if (!assistantMessageDiv) {
                    assistantMessageDiv = createMessageDiv('assistant');
                    assistantBubble = assistantMessageDiv.querySelector('.message-bubble');
                }

                // Format download links and display the conversation response
                const formattedMessage = formatDownloadLinks(data.message);
                assistantBubble.innerHTML = formattedMessage;

                // Add metadata
                addMessageMetadata(assistantMessageDiv, 'Conversational Mode', true);

    //         } else if (data.status === 'complete') {
    //             // COMPLETION - Handle all result types
    //             hideTypingIndicator();
    //             eventSource.close();

    //             const resultType = data.type;

    //             if (resultType === 'conversation') {
    //                 // Conversational response already displayed above
    //                 if (!assistantMessageDiv) {
    //                     const message = data.result?.message || 'Response received';
    //                     const formattedMessage = formatDownloadLinks(message);

    //                     assistantMessageDiv = createMessageDiv('assistant');
    //                     assistantBubble = assistantMessageDiv.querySelector('.message-bubble');
    //                     assistantBubble.innerHTML = formattedMessage;

    //                     addMessageMetadata(assistantMessageDiv, 'Conversational Mode', true);
    //                 }

    //             // } else if (resultType === 'action') {
    //             //     // ACTION MODE - Check for different result formats
    //             //     const actionResult = data.result?.result || {};
    //             //     const executionMethod = data.result?.execution_method;

    //             //     // ✨ PRIORITY 1: Check for base64 file data (Directory Maker, etc.)
    //             //     if (data.base64_file && data.base64_file.data) {
    //             //         console.log('📦 Base64 file data detected');
    //             //         displayBase64FileDownload(data);
    //             //     }
    //             //     // PRIORITY 2: Check for download_urls (template workflow or API tool)
    //             //     else if (data.download_urls && data.download_urls.length > 0) {
    //             //         console.log('📄 Download URLs detected');
    //             //         displayDownloadResultWithButtons(data);
    //             //     }
    //             //     // PRIORITY 3: Document generation result (legacy format)
    //             //     else if (actionResult.success && (actionResult.generated_files || actionResult.files)) {
    //             //         console.log('📁 Legacy document generation result detected');
                        
    //             //         if (!assistantMessageDiv) {
    //             //             assistantMessageDiv = createMessageDiv('assistant');
    //             //             assistantBubble = assistantMessageDiv.querySelector('.message-bubble');
    //             //         }

    //             //         assistantBubble.textContent = '✅ Documents generated successfully!';

    //             //         // Add document results
    //             //         addDocumentResults(assistantMessageDiv, actionResult);

    //             //         // Add metadata
    //             //         addMessageMetadata(assistantMessageDiv, 'Action Mode - Documents Generated', false);
                    
    //             //     // ERROR: No valid result format
    //             //     } else {
    //             //         console.error('❌ Unrecognized result format:', data);
    //             //         addMessageToUI('assistant', `Error: ${actionResult.error || data.message || 'Document generation failed'}`);
    //             //     }
    //             // }
    //                 } else if (resultType === 'action') {
    //     // ACTION MODE - Check for different result formats
    //     const actionResult = data.result?.result || {};
    //     const executionMethod = data.result?.execution_method;

    //     console.log('🔍 Action result:', JSON.stringify(data, null, 2));

    //     // ✨ PRIORITY 1: Check for base64 file data (Directory Maker, etc.)
    //     // Check multiple possible locations
    //     let base64File = data.base64_file;
        
    //     // If not at top level, check nested locations
    //     if (!base64File || !base64File.data) {
    //         // Check data.result.result.data (Directory Maker format)
    //         const nestedData = data.result?.result?.data;
    //         if (nestedData && nestedData.file_base64) {
    //             base64File = {
    //                 filename: nestedData.filename || 'output.xlsx',
    //                 content_type: nestedData.content_type || 'application/octet-stream',
    //                 data: nestedData.file_base64
    //             };
    //             console.log('📦 Found base64 in data.result.result.data');
    //         }
    //     }
        
    //     // Check data.result.data
    //     if (!base64File || !base64File.data) {
    //         const resultData = data.result?.data;
    //         if (resultData && resultData.file_base64) {
    //             base64File = {
    //                 filename: resultData.filename || 'output.xlsx',
    //                 content_type: resultData.content_type || 'application/octet-stream',
    //                 data: resultData.file_base64
    //             };
    //             console.log('📦 Found base64 in data.result.data');
    //         }
    //     }

    //     if (base64File && base64File.data) {
    //         console.log('📦 Base64 file data detected:', base64File.filename);
    //         // Pass the extracted base64 file to display function
    //         displayBase64FileDownload({
    //             ...data,
    //             base64_file: base64File
    //         });
    //     }
    //     // PRIORITY 2: Check for download_urls (template workflow or API tool)
    //     else if (data.download_urls && data.download_urls.length > 0) {
    //         console.log('📄 Download URLs detected');
    //         displayDownloadResultWithButtons(data);
    //     }
    //     // PRIORITY 3: Document generation result (legacy format)
    //     else if (actionResult.success && (actionResult.generated_files || actionResult.files)) {
    //         console.log('📁 Legacy document generation result detected');
            
    //         if (!assistantMessageDiv) {
    //             assistantMessageDiv = createMessageDiv('assistant');
    //             assistantBubble = assistantMessageDiv.querySelector('.message-bubble');
    //         }

    //         assistantBubble.textContent = '✅ Documents generated successfully!';

    //         // Add document results
    //         addDocumentResults(assistantMessageDiv, actionResult);

    //         // Add metadata
    //         addMessageMetadata(assistantMessageDiv, 'Action Mode - Documents Generated', false);
        
    //     // ERROR: No valid result format
    //     } else {
    //         console.error('❌ Unrecognized result format:', data);
    //         addMessageToUI('assistant', `✅ Process completed. ${data.result?.message || actionResult.message || ''}`);
    //     }
    // }

    //             // Reset state
    //             chatState.isProcessing = false;
    //             elements.sendBtn.disabled = false;
    //             focusInput();
                } else if (data.status === 'complete') {
                // ✅ COMPLETION - Handle all result types
                hideTypingIndicator();
                eventSource.close();

                const resultType = data.type;
                console.log('📋 Complete event received. Type:', resultType);
                console.log('📋 Full data:', JSON.stringify(data, null, 2));

                // ✨ FIRST: Check for base64 file in ANY response type
                let base64File = data.base64_file;
                
                // Search for base64 in nested structures if not at top level
                if (!base64File || !base64File.data) {
                    // Check data.result.result.data
                    const nestedData = data.result?.result?.data;
                    if (nestedData && nestedData.file_base64) {
                        base64File = {
                            filename: nestedData.filename || 'output.xlsx',
                            content_type: nestedData.content_type || 'application/octet-stream',
                            data: nestedData.file_base64
                        };
                        console.log('📦 Found base64 in data.result.result.data');
                    }
                }
                
                if (!base64File || !base64File.data) {
                    // Check data.result.data
                    const resultData = data.result?.data;
                    if (resultData && resultData.file_base64) {
                        base64File = {
                            filename: resultData.filename || 'output.xlsx',
                            content_type: resultData.content_type || 'application/octet-stream',
                            data: resultData.file_base64
                        };
                        console.log('📦 Found base64 in data.result.data');
                    }
                }

                // If we found base64 data, show download button regardless of response type
                if (base64File && base64File.data) {
                    console.log('📦 Base64 file detected:', base64File.filename, '- showing download button');
                    displayBase64FileDownload({
                        ...data,
                        base64_file: base64File,
                        tool_id: data.tool_id || 'directory_maker'
                    });
                }
                // Handle by response type if no base64
                else if (resultType === 'conversation') {
                    // Conversational response already displayed above
                    if (!assistantMessageDiv) {
                        const message = data.result?.message || 'Response received';
                        const formattedMessage = formatDownloadLinks(message);

                        assistantMessageDiv = createMessageDiv('assistant');
                        assistantBubble = assistantMessageDiv.querySelector('.message-bubble');
                        assistantBubble.innerHTML = formattedMessage;

                        addMessageMetadata(assistantMessageDiv, 'Conversational Mode', true);
                    }

                } else if (resultType === 'action') {
                    // ACTION MODE - Check for different result formats
                    const actionResult = data.result?.result || {};
                    const executionMethod = data.result?.execution_method;

                    console.log('🔍 Action result:', JSON.stringify(actionResult, null, 2));

                    // Check for download_urls
                    if (data.download_urls && data.download_urls.length > 0) {
                        console.log('📄 Download URLs detected');
                        displayDownloadResultWithButtons(data);
                    }
                    // Document generation result (legacy format)
                    else if (actionResult.success && (actionResult.generated_files || actionResult.files)) {
                        console.log('📁 Legacy document generation result detected');
                        
                        if (!assistantMessageDiv) {
                            assistantMessageDiv = createMessageDiv('assistant');
                            assistantBubble = assistantMessageDiv.querySelector('.message-bubble');
                        }

                        assistantBubble.textContent = '✅ Documents generated successfully!';
                        addDocumentResults(assistantMessageDiv, actionResult);
                        addMessageMetadata(assistantMessageDiv, 'Action Mode - Documents Generated', false);
                    
                    } else {
                        // Show generic success with message
                        const message = data.result?.message || actionResult.message || 'Process completed';
                        addMessageToUI('assistant', `✅ ${message}`);
                    }
                } else {
                    // Unknown type - show message
                    const message = data.result?.message || 'Process completed';
                    addMessageToUI('assistant', `✅ ${message}`);
                }

                // Reset state
                chatState.isProcessing = false;
                elements.sendBtn.disabled = false;
                focusInput();

            } else if (data.status === 'error') {
                // ERROR
                hideTypingIndicator();
                eventSource.close();

                addMessageToUI('assistant', `❌ Error: ${data.message || 'An error occurred'}`);

                chatState.isProcessing = false;
                elements.sendBtn.disabled = false;
                focusInput();
            }

            // Auto-scroll
            scrollToBottom();

        } catch (error) {
            console.error('SSE parse error:', error);
        }
    };

    eventSource.onerror = (error) => {
        console.error('SSE connection error:', error);
        eventSource.close();

        hideTypingIndicator();

        if (!assistantMessageDiv) {
            addMessageToUI('assistant', 'Connection lost. Please try again.');
        }

        chatState.isProcessing = false;
        elements.sendBtn.disabled = false;
        focusInput();
    };
}

// ============================================================================
// UI MESSAGE FUNCTIONS
// ============================================================================

function addMessageToUI(role, content, metadata = null) {
    const messageDiv = createMessageDiv(role);
    const bubble = messageDiv.querySelector('.message-bubble');

    // Format download links for assistant messages
    if (role === 'assistant') {
        const formattedContent = formatDownloadLinks(content);
        bubble.innerHTML = formattedContent;
    } else {
        bubble.textContent = content;
    }

    if (metadata) {
        addMessageMetadata(messageDiv, metadata.model, metadata.specialized);
    }

    elements.chatMessages.appendChild(messageDiv);
    scrollToBottom();

    // Add to history
    chatState.messageHistory.push({ role, content });
}

function createMessageDiv(role) {
    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${role}`;

    const avatarIcon = role === 'user' ? 'fa-user' : 'fa-robot';

    messageDiv.innerHTML = `
        <div class="message-avatar">
            <i class="fas ${avatarIcon}"></i>
        </div>
        <div class="message-content">
            <div class="message-bubble"></div>
            <div class="message-meta"></div>
        </div>
    `;

    elements.chatMessages.appendChild(messageDiv);
    return messageDiv;
}

function addMessageMetadata(messageDiv, model, isSpecialized) {
    const metaDiv = messageDiv.querySelector('.message-meta');

    const timestamp = new Date().toLocaleTimeString('en-US', {
        hour: '2-digit',
        minute: '2-digit'
    });

    let html = `<span>${timestamp}</span>`;

    if (model) {
        const specializedClass = isSpecialized ? ' specialized' : '';
        html += `<span class="meta-badge${specializedClass}">${model}</span>`;
    }

    metaDiv.innerHTML = html;
}

/**
 * Display download result with button (for URL-based downloads)
 */
function displayDownloadResult(resultData) {
    const downloadUrl = resultData.download_url;
    const fileId = resultData.file_id || downloadUrl.split('/').pop();
    const summary = resultData.summary;
    const toolResult = resultData.result?.result;

    // Extract filename
    const filename = toolResult?.summary?.original_filename || fileId || 'formatted_file.xlsx';

    // Create message div
    const messageDiv = createMessageDiv('assistant');
    const contentDiv = messageDiv.querySelector('.message-content');

    // Build download section HTML
    const downloadHtml = `
        <div class="download-result">
            <div class="success-message">
                <i class="fas fa-check-circle"></i>
                File formatted successfully!
            </div>
            <div class="download-section">
                <a href="http://localhost:5000${downloadUrl}" 
                   download="${filename}"
                   class="download-button"
                   target="_blank">
                    <i class="fas fa-download"></i>
                    Download Formatted Excel File
                </a>
                <p class="download-filename">
                    <i class="fas fa-file-excel"></i>
                    ${filename}
                </p>
            </div>
            
            ${summary || toolResult?.summary ? `
                <div class="file-summary">
                    <strong>Processing Summary:</strong>
                    <ul>
                        ${(summary || toolResult?.summary)?.columns_added ? 
                            `<li>Columns added: ${(summary || toolResult.summary).columns_added.join(', ')}</li>` : ''}
                        ${(summary || toolResult?.summary)?.sheet_name ? 
                            `<li>Sheet: ${(summary || toolResult.summary).sheet_name}</li>` : ''}
                        ${(summary || toolResult?.summary)?.processing_time_ms ? 
                            `<li>Processing time: ${((summary || toolResult.summary).processing_time_ms / 1000).toFixed(2)}s</li>` : ''}
                    </ul>
                </div>
            ` : ''}
        </div>
    `;

    // Replace bubble content
    const bubble = messageDiv.querySelector('.message-bubble');
    bubble.innerHTML = downloadHtml;

    // Add metadata
    addMessageMetadata(messageDiv, 'API Tool - Accufund Formatter', false);

    scrollToBottom();
}

/**
 * Display download result with purple gradient buttons
 * Handles: API tools, Template workflows (engagement letters, tax packages)
 */
function displayDownloadResultWithButtons(completionData) {
    const downloadUrls = completionData.download_urls || [];
    const result = completionData.result || {};
    const toolResult = result.result || {};
    const toolId = completionData.tool_id;
    const workflowType = completionData.workflow_type;
    const outputDirectory = completionData.output_directory;

    // Create message div
    const messageDiv = createMessageDiv('assistant');
    const bubble = messageDiv.querySelector('.message-bubble');

    // Build success message based on tool or workflow type
    let successMessage = '✅ Process completed successfully!';
    let summaryHtml = '';
    let metadataLabel = 'Action Mode';

    // Template Workflow Success Messages
    if (workflowType === 'engagement_letters') {
        successMessage = '✅ Engagement Letters Generated Successfully!';
        metadataLabel = 'Document Generation - Engagement Letters';
        
        if (downloadUrls.length > 0) {
            summaryHtml = `
                <div class="file-summary">
                    <strong>📊 Summary:</strong>
                    <ul>
                        <li>Documents generated: ${downloadUrls.length}</li>
                        ${outputDirectory ? `<li>Location: ${outputDirectory}</li>` : ''}
                    </ul>
                </div>
            `;
        }
    } else if (workflowType === 'tax_package') {
        successMessage = '✅ Tax Package Generated Successfully!';
        metadataLabel = 'Document Generation - Tax Package';
        
        if (downloadUrls.length > 0) {
            summaryHtml = `
                <div class="file-summary">
                    <strong>📊 Summary:</strong>
                    <ul>
                        <li>Documents in package: ${downloadUrls.length}</li>
                        ${outputDirectory ? `<li>Location: ${outputDirectory}</li>` : ''}
                    </ul>
                </div>
            `;
        }
    } else if (workflowType === 'complete_workflow') {
        successMessage = '✅ Complete Workflow Generated Successfully!';
        metadataLabel = 'Document Generation - Complete Package';
        
        summaryHtml = `
            <div class="file-summary">
                <strong>📊 Summary:</strong>
                <ul>
                    <li>Total documents: ${downloadUrls.length}</li>
                    ${outputDirectory ? `<li>Location: ${outputDirectory}</li>` : ''}
                </ul>
            </div>
        `;
    }
    // API Tool Success Messages
    else if (toolId === 'tracker_1099') {
        const vendorsCount = toolResult.vendors_count || 0;
        const categories = toolResult.categories || {};

        successMessage = '✅ 1099 Tracker Report Generated Successfully!';
        metadataLabel = 'API Tool - 1099 Tracker';
        summaryHtml = `
            <div class="file-summary">
                <strong>📊 Summary:</strong>
                <ul>
                    <li>Total Vendors: ${vendorsCount}</li>
                    <li>1099-Eligible: ${categories['1099-Eligible'] || 0}</li>
                    <li>Non-Reportable: ${categories['Non-Reportable'] || 0}</li>
                    <li>W-9 Required: ${categories['W-9 Required'] || 0}</li>
                </ul>
            </div>
        `;
    } else if (toolId === 'accufund_formatter') {
        successMessage = '✅ Accufund Formatting Complete!';
        metadataLabel = 'API Tool - Accufund Formatter';
        const summary = toolResult.summary || {};
        if (summary.rows_processed) {
            summaryHtml = `
                <div class="file-summary">
                    <strong>📊 Processing Summary:</strong>
                    <ul>
                        <li>Rows processed: ${summary.rows_processed}</li>
                        ${summary.columns_added ? `<li>Columns added: ${summary.columns_added.join(', ')}</li>` : ''}
                    </ul>
                </div>
            `;
        }
    } else if (toolId === 'directory_maker') {
        successMessage = '✅ Client Directory Created Successfully!';
        metadataLabel = 'API Tool - Directory Maker';
    } else if (toolId === 'capital_outlay') {
        successMessage = '✅ Capital Outlay Analysis Complete!';
        metadataLabel = 'API Tool - Capital Outlay';
    } else if (toolId === 'audit_liability') {
        successMessage = '✅ Audit Liability Check Complete!';
        metadataLabel = 'API Tool - Audit Liability';
    } else if (toolId === 'soc1_process_control') {
        successMessage = '✅ SOC-1 Process Control Analysis Complete!';
        metadataLabel = 'API Tool - SOC-1 Process Control';
    }

    // Build download buttons HTML
    let downloadButtonsHtml = '';
    downloadUrls.forEach((urlData, index) => {
        let downloadUrl, filename, fullPath;

        if (typeof urlData === 'string') {
            downloadUrl = urlData;
            filename = urlData.split('/').pop();
        } else if (typeof urlData === 'object') {
            downloadUrl = urlData.url;
            filename = urlData.filename || downloadUrl.split('/').pop();
            fullPath = urlData.full_path;
        }

        // Determine icon based on file extension
        const ext = filename.split('.').pop().toLowerCase();
        let iconClass = 'fa-file';
        if (['xlsx', 'xls'].includes(ext)) iconClass = 'fa-file-excel';
        else if (['pdf'].includes(ext)) iconClass = 'fa-file-pdf';
        else if (['docx', 'doc'].includes(ext)) iconClass = 'fa-file-word';

        downloadButtonsHtml += `
            <div class="download-section">
                <a href="${downloadUrl}" 
                   download="${filename}"
                   class="download-button"
                   target="_blank">
                    <i class="fas fa-download"></i>
                    Download ${downloadUrls.length > 1 ? `File ${index + 1}` : 'Document'}
                </a>
                <p class="download-filename">
                    <i class="fas ${iconClass}"></i>
                    ${filename}
                </p>
                ${fullPath ? `<p class="download-path" style="font-size: 11px; color: #6b7280; margin-top: 4px;">
                    <i class="fas fa-folder"></i> ${fullPath}
                </p>` : ''}
            </div>
        `;
    });

    // Complete HTML
    const completeHtml = `
        <div class="download-result">
            <div class="success-message">
                <i class="fas fa-check-circle"></i>
                ${successMessage}
            </div>
            ${summaryHtml}
            ${downloadButtonsHtml}
        </div>
    `;

    bubble.innerHTML = completeHtml;

    // Add metadata
    addMessageMetadata(messageDiv, metadataLabel, false);

    scrollToBottom();
}

/**
 * Display download button for base64 file data
 * Handles: Directory Maker and other tools that return base64 encoded files
 */
// function displayBase64FileDownload(completionData) {
//     const base64File = completionData.base64_file;
//     const toolId = completionData.tool_id || 'unknown';
//     const result = completionData.result || {};

//     if (!base64File || !base64File.data) {
//         console.error('No base64 file data found');
//         // Fallback to URL-based download if available
//         if (completionData.download_urls && completionData.download_urls.length > 0) {
//             displayDownloadResultWithButtons(completionData);
//         }
//         return;
//     }

//     // Create message div
//     const messageDiv = createMessageDiv('assistant');
//     const bubble = messageDiv.querySelector('.message-bubble');

//     // Determine tool-specific messaging
//     let successMessage = '✅ File generated successfully!';
//     let metadataLabel = 'API Tool';

//     if (toolId === 'directory_maker') {
//         successMessage = '✅ Client Directory Created Successfully!';
//         metadataLabel = 'API Tool - Directory Maker';
//     } else if (toolId === 'accufund_formatter') {
//         successMessage = '✅ Accufund Formatting Complete!';
//         metadataLabel = 'API Tool - Accufund Formatter';
//     } else if (toolId === 'capital_outlay') {
//         successMessage = '✅ Capital Outlay Analysis Complete!';
//         metadataLabel = 'API Tool - Capital Outlay';
//     } else if (toolId === 'audit_liability') {
//         successMessage = '✅ Audit Liability Check Complete!';
//         metadataLabel = 'API Tool - Audit Liability';
//     } else if (toolId === 'tracker_1099') {
//         successMessage = '✅ 1099 Report Generated Successfully!';
//         metadataLabel = 'API Tool - 1099 Tracker';
//     }

//     // Determine file icon based on extension
//     const filename = base64File.filename || 'download.xlsx';
//     const ext = filename.split('.').pop().toLowerCase();
//     let iconClass = 'fa-file';
//     if (['xlsx', 'xls'].includes(ext)) iconClass = 'fa-file-excel';
//     else if (['pdf'].includes(ext)) iconClass = 'fa-file-pdf';
//     else if (['docx', 'doc'].includes(ext)) iconClass = 'fa-file-word';
//     else if (['zip'].includes(ext)) iconClass = 'fa-file-archive';
//     else if (['csv'].includes(ext)) iconClass = 'fa-file-csv';

//     // Create data URL for download
//     const contentType = base64File.content_type || 'application/octet-stream';
//     const dataUrl = `data:${contentType};base64,${base64File.data}`;

//     // Build HTML
//     const completeHtml = `
//         <div class="download-result">
//             <div class="success-message">
//                 <i class="fas fa-check-circle"></i>
//                 ${successMessage}
//             </div>
//             <div class="download-section">
//                 <a href="${dataUrl}" 
//                    download="${filename}"
//                    class="download-button">
//                     <i class="fas fa-download"></i>
//                     Download File
//                 </a>
//                 <p class="download-filename">
//                     <i class="fas ${iconClass}"></i>
//                     ${filename}
//                 </p>
//             </div>
//         </div>
//     `;

//     bubble.innerHTML = completeHtml;

//     // Add metadata
//     addMessageMetadata(messageDiv, metadataLabel, false);

//     scrollToBottom();
    
//     // Show success toast
//     showToast('success', 'File Ready', `${filename} is ready for download`);
// }

/**
 * Display download button for base64 file data
 * Handles: Directory Maker and other tools that return base64 encoded files
 */
    // function displayBase64FileDownload(completionData) {
    //     console.log('📥 displayBase64FileDownload called with:', completionData);
        
    //     let base64File = completionData.base64_file;
    //     const toolId = completionData.tool_id || 'unknown';

    //     // Double-check we have the data
    //     if (!base64File || !base64File.data) {
    //         console.error('❌ No base64 file data in completionData');
    //         addMessageToUI('assistant', '⚠️ File was generated but download data is missing. Please try again.');
    //         return;
    //     }

    //     console.log('✅ Base64 file ready:', base64File.filename, 'Size:', base64File.data.length, 'chars');

    //     // Create message div
    //     const messageDiv = createMessageDiv('assistant');
    //     const bubble = messageDiv.querySelector('.message-bubble');

    //     // Determine tool-specific messaging
    //     let successMessage = '✅ File generated successfully!';
    //     let metadataLabel = 'API Tool';

    //     if (toolId === 'directory_maker') {
    //         successMessage = '✅ Client Directory Created Successfully!';
    //         metadataLabel = 'API Tool - Directory Maker';
    //     } else if (toolId === 'accufund_formatter') {
    //         successMessage = '✅ Accufund Formatting Complete!';
    //         metadataLabel = 'API Tool - Accufund Formatter';
    //     } else if (toolId === 'capital_outlay') {
    //         successMessage = '✅ Capital Outlay Analysis Complete!';
    //         metadataLabel = 'API Tool - Capital Outlay';
    //     } else if (toolId === 'audit_liability') {
    //         successMessage = '✅ Audit Liability Check Complete!';
    //         metadataLabel = 'API Tool - Audit Liability';
    //     } else if (toolId === 'tracker_1099') {
    //         successMessage = '✅ 1099 Report Generated Successfully!';
    //         metadataLabel = 'API Tool - 1099 Tracker';
    //     }

    //     // Determine file icon based on extension
    //     const filename = base64File.filename || 'download.xlsx';
    //     const ext = filename.split('.').pop().toLowerCase();
    //     let iconClass = 'fa-file';
    //     if (['xlsx', 'xls', 'xlsm'].includes(ext)) iconClass = 'fa-file-excel';
    //     else if (['pdf'].includes(ext)) iconClass = 'fa-file-pdf';
    //     else if (['docx', 'doc'].includes(ext)) iconClass = 'fa-file-word';
    //     else if (['zip'].includes(ext)) iconClass = 'fa-file-archive';
    //     else if (['csv'].includes(ext)) iconClass = 'fa-file-csv';

    //     // Create data URL for download
    //     const contentType = base64File.content_type || 'application/octet-stream';
    //     const dataUrl = `data:${contentType};base64,${base64File.data}`;

    //     // Build HTML with purple gradient download button
    //     const completeHtml = `
    //         <div class="download-result">
    //             <div class="success-message">
    //                 <i class="fas fa-check-circle"></i>
    //                 ${successMessage}
    //             </div>
    //             <div class="download-section">
    //                 <a href="${dataUrl}" 
    //                 download="${filename}"
    //                 class="download-button"
    //                 onclick="showToast('success', 'Download Started', 'Your file is downloading...')">
    //                     <i class="fas fa-download"></i>
    //                     Download Generated File
    //                 </a>
    //                 <p class="download-filename">
    //                     <i class="fas ${iconClass}"></i>
    //                     ${filename}
    //                 </p>
    //             </div>
    //         </div>
    //     `;

    //     bubble.innerHTML = completeHtml;

    //     // Add metadata
    //     addMessageMetadata(messageDiv, metadataLabel, false);

    //     scrollToBottom();
        
    //     // Show success toast
    //     showToast('success', 'File Ready', `${filename} is ready for download`);
    // }
    /**
 * Display download button for base64 file data
 * Handles: Directory Maker and other tools that return base64 encoded files
 */
        function displayBase64FileDownload(completionData) {
            console.log('📥 displayBase64FileDownload called');
            
            let base64File = completionData.base64_file;
            const toolId = completionData.tool_id || 'unknown';

            if (!base64File || !base64File.data) {
                console.error('❌ No base64 file data');
                addMessageToUI('assistant', '⚠️ File was generated but download data is missing.');
                return;
            }

            console.log('✅ Creating download button for:', base64File.filename);

            // Create message div
            const messageDiv = createMessageDiv('assistant');
            const bubble = messageDiv.querySelector('.message-bubble');

            // Determine tool-specific messaging
            let successMessage = '✅ File generated successfully!';
            let metadataLabel = 'API Tool';

            if (toolId === 'directory_maker') {
                successMessage = '✅ Client Directory Created Successfully!';
                metadataLabel = 'API Tool - Directory Maker';
            } else if (toolId === 'accufund_formatter') {
                successMessage = '✅ Accufund Formatting Complete!';
                metadataLabel = 'API Tool - Accufund Formatter';
            }

            // Determine file icon
            const filename = base64File.filename || 'download.xlsx';
            const ext = filename.split('.').pop().toLowerCase();
            let iconClass = 'fa-file';
            if (['xlsx', 'xls', 'xlsm'].includes(ext)) iconClass = 'fa-file-excel';
            else if (['pdf'].includes(ext)) iconClass = 'fa-file-pdf';
            else if (['docx', 'doc'].includes(ext)) iconClass = 'fa-file-word';

            // Create data URL for download
            const contentType = base64File.content_type || 'application/octet-stream';
            const dataUrl = `data:${contentType};base64,${base64File.data}`;

            // Build HTML
            bubble.innerHTML = `
                <div class="download-result">
                    <div class="success-message">
                        <i class="fas fa-check-circle"></i>
                        ${successMessage}
                    </div>
                    <div class="download-section">
                        <a href="${dataUrl}" 
                        download="${filename}"
                        class="download-button">
                            <i class="fas fa-download"></i>
                            Download Generated File
                        </a>
                        <p class="download-filename">
                            <i class="fas ${iconClass}"></i>
                            ${filename}
                        </p>
                    </div>
                </div>
            `;

            addMessageMetadata(messageDiv, metadataLabel, false);
            scrollToBottom();
            showToast('success', 'File Ready', `${filename} is ready for download`);
        }

function addDocumentResults(messageDiv, result) {
    const contentDiv = messageDiv.querySelector('.message-content');

    const documentsDiv = document.createElement('div');
    documentsDiv.className = 'document-result';

    let html = `
        <div class="document-header">
            <i class="fas fa-folder-open"></i>
            Generated Documents
        </div>
        <div class="document-list">
    `;

    // Handle different result structures
    if (result.generated_files && result.generated_files.length > 0) {
        result.generated_files.forEach(file => {
            html += createDocumentItem(file.path, file.client_name || file.name || 'Document');
        });
    } else if (result.files) {
        // Tax package structure
        if (result.files.cover_letter) {
            Object.entries(result.files.cover_letter).forEach(([format, path]) => {
                html += createDocumentItem(path, `Cover Letter (${format.toUpperCase()})`);
            });
        }
        if (result.files.tax_forms) {
            Object.entries(result.files.tax_forms).forEach(([formType, path]) => {
                html += createDocumentItem(path, formType.replace('_', ' ').toUpperCase());
            });
        }
    }

    html += '</div>';
    documentsDiv.innerHTML = html;

    contentDiv.appendChild(documentsDiv);
}

function addDownloadButtons(messageDiv, downloadUrls) {
    const contentDiv = messageDiv.querySelector('.message-content');

    downloadUrls.forEach(url => {
        // Extract filename from URL
        const filename = url.split('/').pop();

        // Determine tool port based on URL or default to 5001 (1099 tracker)
        let fullUrl = url;
        if (url.startsWith('/api/v1/')) {
            fullUrl = `http://localhost:5001${url}`;
        }

        const downloadSection = document.createElement('div');
        downloadSection.className = 'download-section';
        downloadSection.innerHTML = `
            <a href="${fullUrl}" 
               download="${filename}"
               class="download-button"
               target="_blank">
                <i class="fas fa-download"></i>
                Download Report
            </a>
            <p class="download-filename">
                <i class="fas fa-file-excel"></i>
                ${filename}
            </p>
        `;

        contentDiv.appendChild(downloadSection);
    });

    scrollToBottom();
}

function createDocumentItem(path, name) {
    const fileName = path.split('/').pop();
    const fileExt = fileName.split('.').pop().toLowerCase();
    const icon = fileExt === 'pdf' ? 'fa-file-pdf' : 'fa-file-word';

    return `
        <div class="document-item">
            <div class="document-info">
                <i class="fas ${icon} document-icon"></i>
                <div class="document-name">${name}</div>
            </div>
            <button class="download-btn" onclick="downloadDocument('${path}')">
                <i class="fas fa-download"></i> Download
            </button>
        </div>
    `;
}

/**
 * Convert download URLs to clickable download buttons
 */
function formatDownloadLinks(message) {
    // Match download URLs from Accufund formatter
    const downloadRegex = /\/api\/v1\/download\/([a-f0-9\-]+\.xlsx)/gi;

    let formattedMessage = message.replace(downloadRegex, (match, filename) => {
        const fullUrl = `http://localhost:5000${match}`;
        return `
            <div class="download-section">
                <a href="${fullUrl}" 
                   download="${filename}"
                   class="download-button"
                   target="_blank">
                    <i class="fas fa-download"></i>
                    Download Formatted Excel File
                </a>
                <p class="download-filename">
                    <i class="fas fa-file-excel"></i>
                    ${filename}
                </p>
            </div>
        `;
    });

    return formattedMessage;
}

function downloadDocument(path) {
    window.location.href = `/download/${encodeURIComponent(path)}`;
    showToast('success', 'Download Started', 'Your document is downloading');
}

function showTypingIndicator() {
    elements.typingIndicator.style.display = 'flex';
    scrollToBottom();
}

function hideTypingIndicator() {
    elements.typingIndicator.style.display = 'none';
}

function scrollToBottom() {
    elements.chatMessages.scrollTop = elements.chatMessages.scrollHeight;
}

// ============================================================================
// TOAST NOTIFICATIONS
// ============================================================================

function showToast(type, title, message) {
    const toast = document.createElement('div');
    toast.className = `toast ${type}`;

    const icons = {
        success: 'fa-check-circle',
        error: 'fa-exclamation-circle',
        warning: 'fa-exclamation-triangle',
        info: 'fa-info-circle'
    };

    toast.innerHTML = `
        <i class="fas ${icons[type] || icons.info} toast-icon"></i>
        <div class="toast-content">
            <div class="toast-title">${title}</div>
            <div class="toast-message">${message}</div>
        </div>
    `;

    elements.toastContainer.appendChild(toast);

    // Auto-remove after 4 seconds
    setTimeout(() => {
        toast.style.animation = 'slideOutRight 0.3s ease-out';
        setTimeout(() => toast.remove(), 300);
    }, 4000);
}

// ============================================================================
// KEYBOARD SHORTCUTS
// ============================================================================

document.addEventListener('keydown', (e) => {
    // Ctrl/Cmd + K - Clear chat
    if ((e.ctrlKey || e.metaKey) && e.key === 'k') {
        e.preventDefault();
        clearChat();
    }

    // Ctrl/Cmd + / - Toggle file upload
    if ((e.ctrlKey || e.metaKey) && e.key === '/') {
        e.preventDefault();
        toggleFileUpload();
    }

    // Ctrl/Cmd + H - Open help
    if ((e.ctrlKey || e.metaKey) && e.key === 'h') {
        e.preventDefault();
        toggleHelp();
    }
});

// ============================================================================
// USER GUIDE / HELP FUNCTIONS
// ============================================================================

/**
 * Toggle help modal visibility
 */
function toggleHelp() {
    const helpModal = document.getElementById('helpModal');
    if (helpModal.style.display === 'none' || !helpModal.style.display) {
        helpModal.style.display = 'flex';
        document.body.style.overflow = 'hidden'; // Prevent background scroll
    } else {
        helpModal.style.display = 'none';
        document.body.style.overflow = ''; // Restore scroll
    }
}

/**
 * Show specific help section
 */
function showHelpSection(sectionId) {
    // Hide all sections
    document.querySelectorAll('.help-section').forEach(section => {
        section.classList.remove('active');
    });
    
    // Show selected section
    const targetSection = document.getElementById(`help-${sectionId}`);
    if (targetSection) {
        targetSection.classList.add('active');
    }
    
    // Update nav buttons
    document.querySelectorAll('.help-nav-btn').forEach(btn => {
        btn.classList.remove('active');
    });
    event.target.closest('.help-nav-btn').classList.add('active');
}

/**
 * Quick action handler
 */
function quickAction(promptText) {
    elements.messageInput.value = promptText;
    handleInputChange();
    sendMessage();
}