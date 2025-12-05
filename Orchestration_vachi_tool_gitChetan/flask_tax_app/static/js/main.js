/**
 * Main JavaScript for Tax Processing System
 * Supports dual-mode: Conversational + Action
 */

document.addEventListener('DOMContentLoaded', function() {
    const form = document.getElementById('workflow-form');
    const generateBtn = document.getElementById('generate-btn');
    const promptInput = document.getElementById('prompt-input');

    // Handle form submission
    form.addEventListener('submit', async function(e) {
        e.preventDefault();

        const prompt = promptInput.value.trim();

        // Validate prompt
        if (!prompt) {
            showError('Please enter a prompt or question');
            return;
        }

        // Check if user uploaded files
        const hasFiles = window.uploadedFiles && Object.keys(window.uploadedFiles).length > 0;

        // Analyze if this is likely an action request (needs files) or conversational
        const isLikelyAction = isActionRequest(prompt);

        // SMART VALIDATION: Only require files for obvious action requests
        if (isLikelyAction && !hasFiles) {
            showWarning(
                'This request may require files. ' +
                'For document generation, please upload Excel file(s). ' +
                'Or click "Continue Anyway" to proceed without files.',
                true  // Show continue button
            );
            return;
        }

        // If conversational or user has files, proceed
        generateBtn.disabled = true;
        generateBtn.textContent = 'Processing...';

        try {
            // Collect form data
            const formData = {
                prompt: prompt,
                client_name: document.getElementById('client-name')?.value || '',
                tax_year: document.getElementById('tax-year')?.value || '',
                draft_type: document.getElementById('draft-type')?.value || '',
                client_type: document.getElementById('client-type')?.value || '',
                firm_type: document.getElementById('firm-type')?.value || ''
            };

            // Send request to backend
            const response = await fetch('/process', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify(formData)
            });

            const result = await response.json();

            if (result.success) {
                // Redirect to processing page with task ID
                window.location.href = `/processing?task_id=${result.task_id}`;
            } else {
                showError(result.error || 'Failed to start processing');
                generateBtn.disabled = false;
                generateBtn.textContent = 'Generate Documents';
            }
        } catch (error) {
            console.error('Error:', error);
            showError('Network error. Please try again.');
            generateBtn.disabled = false;
            generateBtn.textContent = 'Generate Documents';
        }
    });

    // Add "Continue Anyway" button handler
    window.continueWithoutFiles = function() {
        closeWarning();
        // Force submission by temporarily setting a flag
        window.forceSubmit = true;
        form.dispatchEvent(new Event('submit', { cancelable: true, bubbles: true }));
        window.forceSubmit = false;
    };
});

/**
 * Analyze if prompt is likely an action request (needs files)
 * @param {string} prompt - User's prompt
 * @returns {boolean} - True if likely needs files
 */
function isActionRequest(prompt) {
    const lowerPrompt = prompt.toLowerCase();

    // Action keywords that typically need files
    const actionKeywords = [
        'generate', 'create', 'make', 'build', 'produce',
        'process', 'prepare', 'compile', 'assemble',
        'tax package', 'engagement letter', 'draft'
    ];

    // Conversational keywords that DON'T need files
    const conversationalKeywords = [
        'what', 'how', 'why', 'when', 'where', 'who',
        'explain', 'describe', 'tell me', 'help me understand',
        'difference between', 'meaning of', 'definition',
        'is', 'are', 'can you', 'could you'
    ];

    // Check for conversational keywords first
    for (const keyword of conversationalKeywords) {
        if (lowerPrompt.includes(keyword)) {
            return false;  // Conversational query, no files needed
        }
    }

    // Check for action keywords
    for (const keyword of actionKeywords) {
        if (lowerPrompt.includes(keyword)) {
            return true;  // Action request, files likely needed
        }
    }

    // Default: if unsure, don't require files (let AI decide)
    return false;
}

/**
 * Show error message
 */
function showError(message) {
    // Remove any existing alerts
    const existingAlert = document.querySelector('.alert-error');
    if (existingAlert) existingAlert.remove();

    const alert = document.createElement('div');
    alert.className = 'alert alert-error';
    alert.innerHTML = `
        <span class="alert-icon">❌</span>
        <span class="alert-message">${message}</span>
        <button class="alert-close" onclick="this.parentElement.remove()">×</button>
    `;

    const form = document.getElementById('workflow-form');
    form.insertBefore(alert, form.firstChild);

    // Auto-remove after 5 seconds
    setTimeout(() => alert.remove(), 5000);
}

/**
 * Show warning message with optional continue button
 */
function showWarning(message, showContinue = false) {
    // Remove any existing alerts
    const existingAlert = document.querySelector('.alert-warning');
    if (existingAlert) existingAlert.remove();

    const alert = document.createElement('div');
    alert.className = 'alert alert-warning';
    alert.innerHTML = `
        <span class="alert-icon">⚠️</span>
        <span class="alert-message">${message}</span>
        ${showContinue ? '<button class="btn btn-sm" onclick="continueWithoutFiles()">Continue Anyway</button>' : ''}
        <button class="alert-close" onclick="closeWarning()">×</button>
    `;

    const form = document.getElementById('workflow-form');
    form.insertBefore(alert, form.firstChild);
}

/**
 * Close warning alert
 */
function closeWarning() {
    const alert = document.querySelector('.alert-warning');
    if (alert) alert.remove();
}

/**
 * Show success message
 */
function showSuccess(message) {
    const existingAlert = document.querySelector('.alert-success');
    if (existingAlert) existingAlert.remove();

    const alert = document.createElement('div');
    alert.className = 'alert alert-success';
    alert.innerHTML = `
        <span class="alert-icon">✅</span>
        <span class="alert-message">${message}</span>
        <button class="alert-close" onclick="this.parentElement.remove()">×</button>
    `;

    const form = document.getElementById('workflow-form');
    form.insertBefore(alert, form.firstChild);

    setTimeout(() => alert.remove(), 3000);
}