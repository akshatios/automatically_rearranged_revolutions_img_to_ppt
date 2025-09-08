// PowerPoint Generator Frontend JavaScript
// Handles all user interactions, API communication, and UI updates

// Configuration
const API_BASE_URL = 'http://localhost:8001';

// Global State
let selectedFiles = [];
let selectedTemplate = null;
let availableTemplates = {};
let currentSessionId = null;
let uploadedImages = [];
let currentDownloadUrl = null;

// DOM Elements
const uploadArea = document.getElementById('uploadArea');
const fileInput = document.getElementById('fileInput');
const browseBtn = document.getElementById('browseBtn');
const imageGallery = document.getElementById('imageGallery');
const templateGrid = document.getElementById('templateGrid');
const generateBtn = document.getElementById('generateBtn');
const downloadBtn = document.getElementById('downloadBtn');

// Initialize Application
document.addEventListener('DOMContentLoaded', function() {
    console.log('🚀 PowerPoint Generator initialized');
    initializeEventListeners();
    loadTemplates();
    checkAPIConnection();
});

// Event Listeners Setup
function initializeEventListeners() {
    // File upload events
    browseBtn.addEventListener('click', () => fileInput.click());
    fileInput.addEventListener('change', handleFileSelect);
    
    // Drag and drop events
    uploadArea.addEventListener('dragover', handleDragOver);
    uploadArea.addEventListener('dragleave', handleDragLeave);
    uploadArea.addEventListener('drop', handleFileDrop);
    uploadArea.addEventListener('click', () => fileInput.click());
    
    // Prevent default drag behaviors on document
    document.addEventListener('dragover', e => e.preventDefault());
    document.addEventListener('drop', e => e.preventDefault());
    
    // Form events
    document.getElementById('presentationTitle').addEventListener('input', validateForm);
    
    console.log('✅ Event listeners initialized');
}

// API Communication Functions
async function makeAPICall(endpoint, options = {}) {
    const url = `${API_BASE_URL}${endpoint}`;
    
    try {
        const response = await fetch(url, {
            headers: {
                'Accept': 'application/json',
                ...options.headers
            },
            ...options
        });
        
        if (!response.ok) {
            throw new Error(`API Error: ${response.status} ${response.statusText}`);
        }
        
        // Handle different content types
        const contentType = response.headers.get('content-type');
        if (contentType && contentType.includes('application/json')) {
            return await response.json();
        } else if (contentType && (
            contentType.includes('application/octet-stream') ||
            contentType.includes('application/vnd.openxmlformats-officedocument.presentationml.presentation') ||
            endpoint.includes('/download/')
        )) {
            return response; // Return response object for file downloads
        }
        
        return response;
        
    } catch (error) {
        console.error('❌ API Call failed:', error);
        throw error;
    }
}

async function checkAPIConnection() {
    try {
        const response = await makeAPICall('/health');
        console.log('✅ API Connection successful:', response);
        return true;
    } catch (error) {
        console.error('❌ API Connection failed:', error);
        showError('Cannot connect to server. Please make sure the API is running on port 8001.');
        return false;
    }
}

async function loadTemplates() {
    try {
        const templates = await makeAPICall('/templates');
        availableTemplates = templates;
        renderTemplates();
        console.log('✅ Templates loaded:', Object.keys(templates).length);
    } catch (error) {
        console.error('❌ Failed to load templates:', error);
        showError('Failed to load templates. Please refresh the page.');
    }
}

// File Handling Functions
function handleFileSelect(event) {
    const files = Array.from(event.target.files);
    processFiles(files);
}

function handleFileDrop(event) {
    event.preventDefault();
    uploadArea.classList.remove('dragover');
    
    const files = Array.from(event.dataTransfer.files);
    const imageFiles = files.filter(file => file.type.startsWith('image/'));
    
    if (imageFiles.length === 0) {
        showError('Please select image files only.');
        return;
    }
    
    processFiles(imageFiles);
}

function handleDragOver(event) {
    event.preventDefault();
    uploadArea.classList.add('dragover');
}

function handleDragLeave(event) {
    event.preventDefault();
    uploadArea.classList.remove('dragover');
}

function processFiles(files) {
    // Validate files
    const validFiles = [];
    const maxSize = 10 * 1024 * 1024; // 10MB
    const supportedTypes = ['image/jpeg', 'image/jpg', 'image/png', 'image/bmp', 'image/tiff', 'image/webp'];
    
    files.forEach(file => {
        if (!supportedTypes.includes(file.type.toLowerCase())) {
            showError(`${file.name}: Unsupported file format. Please use JPG, PNG, BMP, TIFF, or WebP.`);
            return;
        }
        
        if (file.size > maxSize) {
            showError(`${file.name}: File too large. Maximum size is 10MB.`);
            return;
        }
        
        validFiles.push(file);
    });
    
    if (validFiles.length > 0) {
        selectedFiles = [...selectedFiles, ...validFiles];
        previewImages();
        uploadImages();
    }
}

function previewImages() {
    imageGallery.innerHTML = '';
    
    selectedFiles.forEach((file, index) => {
        const reader = new FileReader();
        reader.onload = function(e) {
            const imagePreview = document.createElement('div');
            imagePreview.className = 'image-preview';
            imagePreview.innerHTML = `
                <img src="${e.target.result}" alt="${file.name}" />
                <button class="image-remove" onclick="removeImage(${index})" title="Remove image">
                    <i class="fas fa-times"></i>
                </button>
                <div class="image-info">
                    <div>${file.name}</div>
                    <div>${formatFileSize(file.size)} • ${getImageDimensions(e.target.result)}</div>
                </div>
            `;
            imageGallery.appendChild(imagePreview);
        };
        reader.readAsDataURL(file);
    });
    
    // Show preview section
    document.getElementById('previewSection').style.display = 'block';
    console.log(`📸 Previewing ${selectedFiles.length} images`);
}

function removeImage(index) {
    selectedFiles.splice(index, 1);
    
    if (selectedFiles.length === 0) {
        document.getElementById('previewSection').style.display = 'none';
        document.getElementById('templateSection').style.display = 'none';
        document.getElementById('settingsSection').style.display = 'none';
        document.getElementById('generateSection').style.display = 'none';
        currentSessionId = null;
        uploadedImages = [];
    } else {
        previewImages();
        uploadImages(); // Re-upload remaining images
    }
}

function clearImages() {
    selectedFiles = [];
    uploadedImages = [];
    currentSessionId = null;
    document.getElementById('previewSection').style.display = 'none';
    document.getElementById('templateSection').style.display = 'none';
    document.getElementById('settingsSection').style.display = 'none';
    document.getElementById('generateSection').style.display = 'none';
    fileInput.value = '';
    console.log('🗑️ All images cleared');
}

async function uploadImages() {
    if (selectedFiles.length === 0) return;
    
    const formData = new FormData();
    selectedFiles.forEach(file => {
        formData.append('files', file);
    });
    
    if (currentSessionId) {
        formData.append('session_id', currentSessionId);
    }
    
    try {
        showProgress('Uploading images...', 30);
        
        const response = await makeAPICall('/upload-images', {
            method: 'POST',
            body: formData
        });
        
        currentSessionId = response.session_id;
        uploadedImages = response.processed_images;
        
        console.log(`✅ Uploaded ${response.processed_count} images`);
        console.log(`💡 Suggested template: ${response.suggested_template}`);
        
        // Show template selection
        document.getElementById('templateSection').style.display = 'block';
        showTemplateRecommendation(response.suggested_template);
        
        // Show settings and generate sections
        document.getElementById('settingsSection').style.display = 'block';
        document.getElementById('generateSection').style.display = 'block';
        
        hideProgress();
        
    } catch (error) {
        console.error('❌ Upload failed:', error);
        showError('Failed to upload images. Please try again.');
        hideProgress();
    }
}

// Template Functions
function renderTemplates() {
    templateGrid.innerHTML = '';
    document.getElementById('templateCount').textContent = `${Object.keys(availableTemplates).length} templates available`;
    
    Object.entries(availableTemplates).forEach(([templateId, template]) => {
        const templateCard = document.createElement('div');
        templateCard.className = 'template-card';
        templateCard.onclick = () => selectTemplate(templateId);
        
        templateCard.innerHTML = `
            <div class="template-preview">
                <div class="template-icon">
                    ${getTemplateIcon(templateId)}
                </div>
            </div>
            <div class="template-info">
                <h4>${template.name}</h4>
                <p>${template.description}</p>
                <div class="template-meta">
                    <span>Max ${template.max_images} images</span>
                    <span>Recommended: ${template.recommended_images}</span>
                </div>
            </div>
        `;
        
        templateGrid.appendChild(templateCard);
    });
}

function selectTemplate(templateId) {
    selectedTemplate = templateId;
    
    // Update UI
    document.querySelectorAll('.template-card').forEach(card => {
        card.classList.remove('selected');
    });
    event.currentTarget.classList.add('selected');
    
    console.log(`🎨 Selected template: ${templateId}`);
    validateForm();
}

function showTemplateRecommendation(recommendedTemplate) {
    const recommendation = document.getElementById('templateRecommendation');
    const template = availableTemplates[recommendedTemplate];
    
    if (template) {
        recommendation.innerHTML = `
            <div style="display: flex; align-items: center; gap: 1rem;">
                <i class="fas fa-lightbulb" style="font-size: 1.5rem;"></i>
                <div>
                    <h4>AI Recommendation: ${template.name}</h4>
                    <p>Perfect for ${uploadedImages.length} images - ${template.description}</p>
                </div>
                <button class="btn-primary" onclick="selectTemplate('${recommendedTemplate}')">
                    Use Recommended
                </button>
            </div>
        `;
        recommendation.style.display = 'block';
    }
}

function getTemplateIcon(templateId) {
    const icons = {
        'single_image': '<i class="fas fa-image"></i>',
        'two_images_horizontal': '<i class="fas fa-columns"></i>',
        'two_images_vertical': '<i class="fas fa-bars"></i>',
        'four_images_grid': '<i class="fas fa-th"></i>',
        'six_images_grid': '<i class="fas fa-th-large"></i>',
        'collage_mixed': '<i class="fas fa-puzzle-piece"></i>',
        'title_with_images': '<i class="fas fa-heading"></i>'
    };
    return icons[templateId] || '<i class="fas fa-image"></i>';
}

// Form Validation
function validateForm() {
    const title = document.getElementById('presentationTitle').value;
    const hasImages = uploadedImages.length > 0;
    const hasTemplate = selectedTemplate !== null;
    
    const isValid = title.trim() && hasImages && hasTemplate;
    generateBtn.disabled = !isValid;
    
    if (isValid) {
        generateBtn.classList.remove('disabled');
    } else {
        generateBtn.classList.add('disabled');
    }
    
    return isValid;
}

// PowerPoint Generation
async function generatePresentation() {
    if (!validateForm()) {
        showError('Please fill in all required fields and select a template.');
        return;
    }
    
    const formData = new FormData();
    formData.append('session_id', currentSessionId);
    formData.append('title', document.getElementById('presentationTitle').value);
    formData.append('subtitle', document.getElementById('presentationSubtitle').value);
    formData.append('template_type', selectedTemplate);
    formData.append('slide_title', document.getElementById('slideTitle').value);
    
    try {
        // Hide other sections and show progress
        hideAllSections();
        showProgress('Generating PowerPoint...', 50);
        
        // Simulate progress updates
        setTimeout(() => updateProgress('Processing images...', 70), 1000);
        setTimeout(() => updateProgress('Arranging layout...', 85), 2000);
        setTimeout(() => updateProgress('Finalizing presentation...', 95), 3000);
        
        const response = await makeAPICall('/generate-ppt', {
            method: 'POST',
            body: formData
        });
        
        console.log('✅ Presentation generated successfully:', response);
        
        // Show success
        hideProgress();
        showSuccess(response);
        
    } catch (error) {
        console.error('❌ Generation failed:', error);
        showError('Failed to generate presentation. Please try again.');
        hideProgress();
    }
}

// UI State Management
function showProgress(message, progress = 0) {
    document.getElementById('progressSection').style.display = 'block';
    document.getElementById('progressTitle').textContent = message;
    document.getElementById('progressText').textContent = 'Please wait while we create your presentation';
    document.getElementById('progressFill').style.width = progress + '%';
}

function updateProgress(message, progress) {
    document.getElementById('progressTitle').textContent = message;
    document.getElementById('progressFill').style.width = progress + '%';
}

function hideProgress() {
    document.getElementById('progressSection').style.display = 'none';
}

function showSuccess(response) {
    const successSection = document.getElementById('successSection');
    
    // Update success stats
    document.getElementById('statImages').textContent = uploadedImages.length;
    document.getElementById('statTime').textContent = response.generation_time;
    document.getElementById('statTemplate').textContent = availableTemplates[selectedTemplate]?.name || selectedTemplate;
    
    // Store download URL globally for the onclick handler
    currentDownloadUrl = response.download_url;
    console.log('✅ Download URL stored:', currentDownloadUrl);
    
    // Setup fallback download link
    const fallbackLink = document.getElementById('fallbackDownload');
    if (fallbackLink) {
        fallbackLink.href = `${API_BASE_URL}${currentDownloadUrl}`;
        fallbackLink.style.display = 'inline-block';
        console.log('✅ Fallback download link setup:', fallbackLink.href);
    }
    
    successSection.style.display = 'block';
    
    // Scroll to success section
    successSection.scrollIntoView({ behavior: 'smooth' });
}

function hideAllSections() {
    const sections = [
        'previewSection', 'templateSection', 'settingsSection', 
        'generateSection', 'successSection'
    ];
    
    sections.forEach(id => {
        document.getElementById(id).style.display = 'none';
    });
}

function resetApp() {
    // Reset all state
    selectedFiles = [];
    selectedTemplate = null;
    currentSessionId = null;
    uploadedImages = [];
    
    // Reset form
    document.getElementById('presentationTitle').value = 'My Photo Presentation';
    document.getElementById('presentationSubtitle').value = '';
    document.getElementById('slideTitle').value = '';
    fileInput.value = '';
    
    // Hide all sections
    hideAllSections();
    
    // Clear galleries
    imageGallery.innerHTML = '';
    document.querySelectorAll('.template-card').forEach(card => {
        card.classList.remove('selected');
    });
    
    // Scroll to top
    window.scrollTo({ top: 0, behavior: 'smooth' });
    
    console.log('🔄 App reset');
}

// Test function to debug download button
function testDownloadButton() {
    console.log('🔍 Testing download button functionality...');
    console.log('Current download URL:', currentDownloadUrl);
    console.log('Button element:', document.getElementById('downloadBtn'));
    
    // Test with a dummy URL
    currentDownloadUrl = '/download/test.pptx';
    console.log('Set test URL:', currentDownloadUrl);
    
    alert('Check console for debug info. Current URL: ' + (currentDownloadUrl || 'None'));
}

// Simple Download Handler for HTML onclick
function handleDownloadClick() {
    console.log('🎯 Download button clicked via onclick!');
    console.log('Current state:');
    console.log('- currentDownloadUrl:', currentDownloadUrl);
    console.log('- Button element:', document.getElementById('downloadBtn'));
    
    if (!currentDownloadUrl) {
        console.error('❌ No download URL available');
        showError('Download URL not available. Please try generating the presentation again.');
        return;
    }
    
    console.log('✅ Proceeding with download:', currentDownloadUrl);
    downloadPresentation(currentDownloadUrl);
}

// Download Function
async function downloadPresentation(downloadUrl) {
    try {
        console.log('📥 Starting download:', downloadUrl);
        
        // Get current download button (in case it was cloned)
        const currentDownloadBtn = document.getElementById('downloadBtn');
        currentDownloadBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Downloading...';
        currentDownloadBtn.disabled = true;
        
        // Try direct fetch method first
        let downloadSuccess = false;
        
        try {
            const response = await fetch(`${API_BASE_URL}${downloadUrl}`, {
                method: 'GET',
                headers: {
                    'Accept': 'application/vnd.openxmlformats-officedocument.presentationml.presentation, application/octet-stream'
                }
            });
            
            if (!response.ok) {
                throw new Error(`HTTP ${response.status}: ${response.statusText}`);
            }
            
            console.log('✅ Response received, creating blob...');
            const blob = await response.blob();
            
            if (blob.size === 0) {
                throw new Error('Downloaded file is empty');
            }
            
            const url = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.style.display = 'none';
            a.href = url;
            a.download = downloadUrl.split('/').pop() || 'presentation.pptx';
            
            document.body.appendChild(a);
            a.click();
            
            setTimeout(() => {
                document.body.removeChild(a);
                window.URL.revokeObjectURL(url);
            }, 100);
            
            downloadSuccess = true;
            console.log('📥 Download completed successfully via fetch');
            
        } catch (fetchError) {
            console.warn('⚠️ Fetch method failed, trying fallback:', fetchError.message);
            
            // Fallback: Open download URL in new window/tab
            const fullUrl = `${API_BASE_URL}${downloadUrl}`;
            const newWindow = window.open(fullUrl, '_blank');
            
            if (newWindow) {
                console.log('✅ Download initiated via window.open');
                downloadSuccess = true;
            } else {
                // If popup blocked, show direct link
                const userConfirmed = confirm(
                    'Download popup was blocked. Click OK to open the download link directly.'
                );
                if (userConfirmed) {
                    window.location.href = fullUrl;
                    downloadSuccess = true;
                }
            }
        }
        
        if (!downloadSuccess) {
            throw new Error('All download methods failed');
        }
        
    } catch (error) {
        console.error('❌ Download failed:', error);
        
        // Show detailed error with manual download option
        const downloadLink = `${API_BASE_URL}${downloadUrl}`;
        showError(
            `Download failed: ${error.message}. ` +
            `You can try downloading manually by copying this link: ${downloadLink}`
        );
    } finally {
        // Get current download button (in case it was cloned)
        const currentDownloadBtn = document.getElementById('downloadBtn');
        currentDownloadBtn.innerHTML = '<i class="fas fa-download"></i> Download PowerPoint';
        currentDownloadBtn.disabled = false;
    }
}

// Modal Functions
function showHelp() {
    document.getElementById('helpModal').classList.add('show');
}

function closeHelpModal() {
    document.getElementById('helpModal').classList.remove('show');
}

function showError(message) {
    document.getElementById('errorMessage').textContent = message;
    document.getElementById('errorModal').classList.add('show');
    console.error('❌ Error:', message);
}

function closeErrorModal() {
    document.getElementById('errorModal').classList.remove('show');
}

// Utility Functions
function formatFileSize(bytes) {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(1)) + ' ' + sizes[i];
}

function getImageDimensions(src) {
    return new Promise((resolve) => {
        const img = new Image();
        img.onload = function() {
            resolve(`${this.width}x${this.height}`);
        };
        img.src = src;
    });
}

// Keyboard Shortcuts
document.addEventListener('keydown', function(event) {
    // ESC key closes modals
    if (event.key === 'Escape') {
        closeHelpModal();
        closeErrorModal();
    }
    
    // Ctrl/Cmd + U opens file dialog
    if ((event.ctrlKey || event.metaKey) && event.key === 'u') {
        event.preventDefault();
        fileInput.click();
    }
    
    // Enter key in title field focuses next field
    if (event.key === 'Enter' && event.target.id === 'presentationTitle') {
        event.preventDefault();
        document.getElementById('presentationSubtitle').focus();
    }
});

// Handle page visibility changes
document.addEventListener('visibilitychange', function() {
    if (document.hidden) {
        console.log('👁️ Page hidden');
    } else {
        console.log('👁️ Page visible');
        // Optionally refresh API connection
        if (currentSessionId) {
            console.log('🔄 Refreshing connection...');
        }
    }
});

// Handle beforeunload for unsaved changes
window.addEventListener('beforeunload', function(event) {
    if (selectedFiles.length > 0 && !document.getElementById('successSection').style.display === 'block') {
        event.preventDefault();
        event.returnValue = 'You have unsaved changes. Are you sure you want to leave?';
    }
});

// Service Worker Registration (if available)
if ('serviceWorker' in navigator) {
    window.addEventListener('load', function() {
        // Register service worker for offline functionality (optional)
        console.log('🔧 Service Worker support detected');
    });
}

// Performance monitoring
if ('performance' in window) {
    window.addEventListener('load', function() {
        setTimeout(() => {
            const perfData = performance.timing;
            const loadTime = perfData.loadEventEnd - perfData.navigationStart;
            console.log(`⚡ Page loaded in ${loadTime}ms`);
        }, 0);
    });
}

// Export functions for testing (if needed)
if (typeof module !== 'undefined' && module.exports) {
    module.exports = {
        formatFileSize,
        validateForm,
        processFiles
    };
}

console.log('📋 PowerPoint Generator Frontend loaded successfully!');
