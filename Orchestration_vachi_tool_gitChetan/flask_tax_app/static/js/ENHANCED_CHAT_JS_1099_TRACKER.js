
function display1099TrackerProgress(steps, finalDownloadUrl = null) {
    const messageDiv = createMessageDiv('assistant');
    const contentDiv = messageDiv.querySelector('.message-content');

    let html = `
        <div class="tracker-1099-result">
            <div class="success-message">
                <i class="fas fa-check-circle"></i>
                1099 Vendor Tracking Complete!
            </div>
            
            <!-- Progress Bar -->
            <div class="tracker-progress">
                <div class="progress-step">
                    <div class="progress-circle completed">1</div>
                    <div class="progress-label">Add Vendors</div>
                </div>
                <div class="progress-step">
                    <div class="progress-circle ${steps.length >= 2 ? 'completed' : 'pending'}">2</div>
                    <div class="progress-label">Classify</div>
                </div>
                <div class="progress-step">
                    <div class="progress-circle ${steps.length >= 3 ? 'completed' : 'pending'}">3</div>
                    <div class="progress-label">Generate Report</div>
                </div>
            </div>
    `;

    // Summary Stats
    if (steps[0]) {
        const step1 = steps[0];
        html += `
            <div class="tracker-summary">
                <div class="summary-stat">
                    <span class="stat-value">${step1.vendors_processed || 0}</span>
                    <span class="stat-label">Vendors Processed</span>
                </div>
                <div class="summary-stat">
                    <span class="stat-value">$${(step1.total_amount || 0).toLocaleString()}</span>
                    <span class="stat-label">Total Amount</span>
                </div>
                <div class="summary-stat">
                    <span class="stat-value">${step1.session_id ? step1.session_id.substring(0, 8) : 'N/A'}...</span>
                    <span class="stat-label">Session ID</span>
                </div>
            </div>
        `;
    }

    // Step Details
    steps.forEach((step, index) => {
        const stepNum = index + 1;
        const stepName = step.action.toUpperCase();

        html += `<div class="tracker-step">`;
        html += `<h4>Step ${stepNum}: ${stepName}</h4>`;
        html += `<ul>`;

        if (step.action === 'add') {
            html += `<li>Vendors Processed: <strong>${step.vendors_processed || 0}</strong></li>`;
            html += `<li>Total Amount: <strong>$${(step.total_amount || 0).toLocaleString('en-US', {minimumFractionDigits: 2, maximumFractionDigits: 2})}</strong></li>`;
            html += `<li>Session ID: <code>${step.session_id || 'N/A'}</code></li>`;
        } else if (step.action === 'classify') {
            html += `<li>Vendors Classified: <strong>${step.classified_count || 0}</strong></li>`;

            if (step.categories) {
                html += `</ul>`;
                html += `<div class="category-breakdown">`;
                Object.entries(step.categories).forEach(([category, count]) => {
                    html += `
                        <div class="category-item">
                            <span class="category-name">${category}</span>
                            <span class="category-count">${count}</span>
                        </div>
                    `;
                });
                html += `</div>`;
                html += `<ul>`;
            }
        } else if (step.action === 'report') {
            html += `<li>Report Generated: <strong>✓ Complete</strong></li>`;
            if (step.vendors_count) {
                html += `<li>Total Vendors in Report: <strong>${step.vendors_count}</strong></li>`;
            }
        }

        html += `</ul>`;
        html += `</div>`;
    });

    // Download Button
    if (finalDownloadUrl || (steps[2] && steps[2].download_url)) {
        const downloadUrl = finalDownloadUrl || steps[2].download_url;
        const baseUrl = 'http://localhost:5001'; // 1099 Tracker port

        html += `
            <div class="download-section">
                <a href="${baseUrl}${downloadUrl}" 
                   download="1099_vendor_report.xlsx"
                   class="download-button"
                   target="_blank">
                    <i class="fas fa-download"></i>
                    Download 1099 Vendor Report
                </a>
                <p class="download-filename">
                    <i class="fas fa-file-excel"></i>
                    1099_vendor_report.xlsx
                </p>
            </div>
        `;
    }

    html += `</div>`;

    contentDiv.innerHTML = html;
    addMessageMetadata(messageDiv, 'API Tool - 1099 Tracker (Multi-Step)', false);
    scrollToBottom();
}

/**
 * Show loading state during multi-step process
 */
function show1099TrackerLoading(currentStep) {
    const messageDiv = createMessageDiv('assistant');
    const contentDiv = messageDiv.querySelector('.message-content');

    const stepNames = ['Adding Vendors', 'Classifying', 'Generating Report'];

    const html = `
        <div class="tracker-loading">
            <div class="loading-spinner"></div>
            <div class="loading-text">
                <strong>Step ${currentStep}/3:</strong> ${stepNames[currentStep - 1]}...
            </div>
        </div>
    `;

    contentDiv.innerHTML = html;
    scrollToBottom();

    return messageDiv;
}

/**
 * Enhanced SSE handler for 1099 tracker
 * Add this to your existing streamResponse() function
 */
function handleTrackerResult(data) {
    // Check if this is a 1099 tracker result
    if (data.tool_id === 'tracker_1099' && data.result && data.result.result) {
        const apiResult = data.result.result;
        const action = apiResult.action;

        // Store steps in a temporary array
        if (!window.tracker1099Steps) {
            window.tracker1099Steps = [];
        }

        // Add this step's result
        window.tracker1099Steps.push({
            action: action,
            ...apiResult.result
        });

        // If this is the final step (report), display everything
        if (action === 'report') {
            const downloadUrl = apiResult.result.download_url;
            display1099TrackerProgress(window.tracker1099Steps, downloadUrl);

            // Clear temporary storage
            window.tracker1099Steps = [];
        } else {
            // Show loading for next step
            show1099TrackerLoading(window.tracker1099Steps.length + 1);
        }

        return true; // Handled
    }

    return false; // Not a tracker result
}

/**
 * Integration with existing SSE handler
 * Modify your streamResponse() function's SSE handler like this:
 */
/*
eventSource.onmessage = (event) => {
    try {
        const data = JSON.parse(event.data);
        console.log('SSE Event:', data);

        // Check for 1099 tracker result first
        if (handleTrackerResult(data)) {
            return; // Handled by tracker handler
        }

        // ... rest of your existing SSE handler code ...

    } catch (error) {
        console.error('SSE parse error:', error);
    }
};
*/

/**
 * Example Usage:
 *
 * When user sends: "Track vendors for 1099"
 *
 * 1. Server processes through meta_orchestrator
 * 2. Agent executes 3 API calls sequentially
 * 3. Each result comes back through SSE
 * 4. handleTrackerResult() captures each step
 * 5. After final step, display1099TrackerProgress() shows complete UI
 * 6. User sees progress bar, stats, and download button
 */

/**
 * Test Function (for debugging)
 */
function test1099TrackerDisplay() {
    const mockSteps = [
        {
            action: 'add',
            vendors_processed: 215,
            total_amount: 1207912.35,
            session_id: '41fc3bc5-79b2-462c-a336-489ff2aadd98'
        },
        {
            action: 'classify',
            classified_count: 215,
            categories: {
                '1099-Eligible': 180,
                'Non-Reportable': 25,
                'W-9 Required': 10
            }
        },
        {
            action: 'report',
            vendors_count: 215,
            download_url: '/api/v1/download/1099_report_2024.xlsx'
        }
    ];

    display1099TrackerProgress(mockSteps);
}

// To test in browser console:
// test1099TrackerDisplay();