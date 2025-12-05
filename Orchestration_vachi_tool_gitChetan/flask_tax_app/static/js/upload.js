/**
 * File Upload Handler for Tax Processing System
 * Files are now OPTIONAL - system supports conversational queries
 */

// Store uploaded files globally
window.uploadedFiles = {};

document.addEventListener('DOMContentLoaded', function() {
    const uploadAreas = document.querySelectorAll('.upload-area');

    uploadAreas.forEach(area => {
        const input = area.querySelector('input[type="file"]');
        const fileInfo = area.querySelector('.file-info');

        // Click to browse
        area.addEventListener('click', () => input.click());

        // Drag and drop
        area.addEventListener('dragover', (e) => {
            e.preventDefault();
            area.classList.add('drag-over');
        });

        area.addEventListener('dragleave', () => {
            area.classList.remove('drag-over');
        });

        area.addEventListener('drop', (e) => {
            e.preventDefault();
            area.classList.remove('drag-over');

            const files = e.dataTransfer.files;
            if (files.length > 0) {
                handleFileUpload(input, files[0], fileInfo);
            }
        });

        // File input change
        input.addEventListener('change', (e) => {
            if (e.target.files.length > 0) {
                handleFileUpload(input, e.target.files[0], fileInfo);
            }
        });
    });
});

/**
 * Handle file upload
 */
async function handleFileUpload(input, file, fileInfo) {
    // Validate file type
    const allowedTypes = ['application/vnd.ms-excel',
                         'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
                         'text/csv'];

    if (!allowedTypes.includes(file.type) && !file.name.match(/\.(xlsx|xls|csv)$/i)) {
        alert('Please upload only Excel files (.xlsx, .xls) or CSV files');
        return;
    }

    // Validate file size (1GB max)
    if (file.size > 1 * 1024 * 1024 * 1024) {
        alert('File size must be less than 1GB');
        return;
    }

    // Show uploading status
    fileInfo.innerHTML = `
        <div class="upload-progress">
            <div class="spinner"></div>
            <span>Uploading ${file.name}...</span>
        </div>
    `;

    // Create form data
    const formData = new FormData();

    // Determine which input this is
    const inputName = input.name;
    formData.append(inputName, file);

    try {
        // Upload file
        const response = await fetch('/upload', {
            method: 'POST',
            body: formData
        });

        const result = await response.json();

        if (result.success) {
            // Store uploaded file info
            Object.assign(window.uploadedFiles, result.files);

            // Show success
            fileInfo.innerHTML = `
                <div class="upload-success">
                    <span class="file-icon">📄</span>
                    <span class="file-name">${file.name}</span>
                    <span class="file-size">${formatFileSize(file.size)}</span>
                    <button class="remove-file" onclick="removeFile('${inputName}')">×</button>
                </div>
            `;

            // Update UI to show files are optional
            updateOptionalFileStatus();
        } else {
            fileInfo.innerHTML = `
                <div class="upload-error">
                    <span>❌ Upload failed: ${result.error}</span>
                </div>
            `;
        }
    } catch (error) {
        console.error('Upload error:', error);
        fileInfo.innerHTML = `
            <div class="upload-error">
                <span>❌ Upload failed. Please try again.</span>
            </div>
        `;
    }
}

/**
 * Remove uploaded file
 */
function removeFile(inputName) {
    // Remove from stored files
    delete window.uploadedFiles[inputName];

    // Reset UI
    const input = document.querySelector(`input[name="${inputName}"]`);
    if (input) {
        input.value = '';
        const fileInfo = input.closest('.upload-area').querySelector('.file-info');
        fileInfo.innerHTML = '';
    }

    // Update optional file status
    updateOptionalFileStatus();
}

/**
 * Update UI to show that files are optional
 */
function updateOptionalFileStatus() {
    const hasFiles = Object.keys(window.uploadedFiles).length > 0;

    // Find or create status message
    let statusMsg = document.getElementById('file-optional-status');

    if (!statusMsg) {
        statusMsg = document.createElement('div');
        statusMsg.id = 'file-optional-status';
        statusMsg.className = 'info-message';

        const uploadSection = document.querySelector('.upload-section');
        if (uploadSection) {
            uploadSection.appendChild(statusMsg);
        }
    }

    if (hasFiles) {
        statusMsg.innerHTML = `
            <span class="info-icon">✅</span>
            <span>Files uploaded. Ready for document generation!</span>
        `;
        statusMsg.style.display = 'block';
    } else {
        statusMsg.innerHTML = `
            <span class="info-icon">💡</span>
            <span>Files are optional. You can ask questions without uploading files!</span>
        `;
        statusMsg.style.display = 'block';
    }
}

/**
 * Format file size for display
 */
function formatFileSize(bytes) {
    if (bytes === 0) return '0 Bytes';

    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));

    return Math.round(bytes / Math.pow(k, i) * 100) / 100 + ' ' + sizes[i];
}

// Initialize optional file status on load
document.addEventListener('DOMContentLoaded', () => {
    setTimeout(updateOptionalFileStatus, 100);
});