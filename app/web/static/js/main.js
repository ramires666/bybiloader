/**
 * Main JavaScript file for the Cryptocurrency Data Processor web interface.
 * Contains common functions and utilities used across all pages.
 */

// Global variables
let apiBaseUrl = '/api';

/**
 * Show a status alert message.
 * 
 * @param {string} type - The type of alert (success, danger, warning, info)
 * @param {string} message - The message to display
 * @param {number} timeout - The time in milliseconds before auto-hiding (default: 5000)
 */
function showStatusAlert(type, message, timeout = 5000) {
    const statusAlert = document.getElementById('status-alert');
    const statusMessage = document.getElementById('status-message');
    
    if (!statusAlert || !statusMessage) {
        // If status alert elements don't exist, create them
        createStatusAlert();
        return showStatusAlert(type, message, timeout);
    }
    
    // Remove existing alert classes
    statusAlert.classList.remove('alert-success', 'alert-danger', 'alert-warning', 'alert-info', 'd-none');
    
    // Add appropriate alert class
    statusAlert.classList.add(`alert-${type}`);
    
    // Set message
    statusMessage.textContent = message;
    
    // Show the alert
    statusAlert.classList.remove('d-none');
    
    // Auto-hide after timeout
    setTimeout(() => {
        statusAlert.classList.add('d-none');
    }, timeout);
}

/**
 * Create a status alert element if it doesn't exist.
 */
function createStatusAlert() {
    const statusAlert = document.createElement('div');
    statusAlert.id = 'status-alert';
    statusAlert.className = 'alert d-none';
    statusAlert.setAttribute('role', 'alert');
    
    const statusMessage = document.createElement('span');
    statusMessage.id = 'status-message';
    
    statusAlert.appendChild(statusMessage);
    document.body.appendChild(statusAlert);
}

/**
 * Format a number with commas for thousands.
 * 
 * @param {number} num - The number to format
 * @returns {string} The formatted number
 */
function formatNumber(num) {
    if (num >= 1000000) {
        return (num / 1000000).toFixed(1) + 'M';
    }
    if (num >= 1000) {
        return (num / 1000).toFixed(1) + 'K';
    }
    return num.toString().replace(/\B(?=(\d{3})+(?!\d))/g, ',');
}

/**
 * Format a date string to a localized format.
 * 
 * @param {string} dateString - The date string to format
 * @returns {string} The formatted date string
 */
function formatDate(dateString) {
    if (!dateString) return '-';
    
    const date = new Date(dateString);
    return date.toLocaleDateString() + ' ' + date.toLocaleTimeString();
}

/**
 * Format a date string to a short date format.
 * 
 * @param {string} dateString - The date string to format
 * @returns {string} The formatted date string
 */
function formatShortDate(dateString) {
    if (!dateString) return '-';
    
    const date = new Date(dateString);
    return date.toLocaleDateString();
}

/**
 * Convert a file size in bytes to a human-readable format.
 * 
 * @param {number} bytes - The file size in bytes
 * @returns {string} The human-readable file size
 */
function formatFileSize(bytes) {
    if (bytes === 0) return '0 Bytes';
    
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB', 'TB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
}

/**
 * Show a loading spinner on an element.
 * 
 * @param {HTMLElement} element - The element to show the spinner on
 * @param {boolean} show - Whether to show or hide the spinner
 * @param {string} size - The size of the spinner (sm, md, lg)
 */
function toggleLoadingSpinner(element, show, size = 'md') {
    if (!element) return;
    
    if (show) {
        // Save original content
        element.setAttribute('data-original-content', element.innerHTML);
        
        // Create spinner
        const spinner = document.createElement('span');
        spinner.className = `spinner-border spinner-border-${size} me-2`;
        spinner.setAttribute('role', 'status');
        spinner.setAttribute('aria-hidden', 'true');
        
        // Clear element and add spinner
        element.innerHTML = '';
        element.appendChild(spinner);
        element.disabled = true;
    } else {
        // Restore original content
        const originalContent = element.getAttribute('data-original-content');
        if (originalContent) {
            element.innerHTML = originalContent;
        }
        element.disabled = false;
    }
}

/**
 * Make an API request with error handling.
 * 
 * @param {string} endpoint - The API endpoint
 * @param {Object} options - The fetch options
 * @returns {Promise} The fetch promise
 */
async function apiRequest(endpoint, options = {}) {
    const url = `${apiBaseUrl}${endpoint}`;
    
    // Set default options
    const defaultOptions = {
        headers: {
            'Content-Type': 'application/json'
        }
    };
    
    // Merge options
    const fetchOptions = {
        ...defaultOptions,
        ...options
    };
    
    // Stringify body if it's an object
    if (fetchOptions.body && typeof fetchOptions.body === 'object') {
        fetchOptions.body = JSON.stringify(fetchOptions.body);
    }
    
    try {
        const response = await fetch(url, fetchOptions);
        
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        
        return await response.json();
    } catch (error) {
        console.error('API request failed:', error);
        throw error;
    }
}

/**
 * Get the value of a URL parameter.
 * 
 * @param {string} name - The parameter name
 * @returns {string|null} The parameter value or null if not found
 */
function getUrlParameter(name) {
    const urlParams = new URLSearchParams(window.location.search);
    return urlParams.get(name);
}

/**
 * Set a URL parameter.
 * 
 * @param {string} name - The parameter name
 * @param {string} value - The parameter value
 */
function setUrlParameter(name, value) {
    const url = new URL(window.location);
    url.searchParams.set(name, value);
    window.history.pushState({}, '', url);
}

/**
 * Remove a URL parameter.
 * 
 * @param {string} name - The parameter name
 */
function removeUrlParameter(name) {
    const url = new URL(window.location);
    url.searchParams.delete(name);
    window.history.pushState({}, '', url);
}

/**
 * Copy text to the clipboard.
 * 
 * @param {string} text - The text to copy
 * @returns {Promise} A promise that resolves when the text is copied
 */
async function copyToClipboard(text) {
    if (!navigator.clipboard) {
        // Fallback for older browsers
        const textArea = document.createElement('textarea');
        textArea.value = text;
        document.body.appendChild(textArea);
        textArea.select();
        document.execCommand('copy');
        document.body.removeChild(textArea);
        return Promise.resolve();
    }
    
    return navigator.clipboard.writeText(text);
}

/**
 * Show a tooltip on an element.
 * 
 * @param {HTMLElement} element - The element to show the tooltip on
 * @param {string} message - The tooltip message
 * @param {string} placement - The tooltip placement (top, bottom, left, right)
 */
function showTooltip(element, message, placement = 'top') {
    if (!element) return;
    
    // Create tooltip
    const tooltip = document.createElement('div');
    tooltip.className = 'tooltip bs-tooltip-' + placement;
    tooltip.setAttribute('role', 'tooltip');
    
    const arrow = document.createElement('div');
    arrow.className = 'tooltip-arrow';
    
    const inner = document.createElement('div');
    inner.className = 'tooltip-inner';
    inner.textContent = message;
    
    tooltip.appendChild(arrow);
    tooltip.appendChild(inner);
    
    // Position tooltip
    document.body.appendChild(tooltip);
    
    const elementRect = element.getBoundingClientRect();
    const tooltipRect = tooltip.getBoundingClientRect();
    
    let top, left;
    
    switch (placement) {
        case 'top':
            top = elementRect.top - tooltipRect.height;
            left = elementRect.left + (elementRect.width / 2) - (tooltipRect.width / 2);
            break;
        case 'bottom':
            top = elementRect.bottom;
            left = elementRect.left + (elementRect.width / 2) - (tooltipRect.width / 2);
            break;
        case 'left':
            top = elementRect.top + (elementRect.height / 2) - (tooltipRect.height / 2);
            left = elementRect.left - tooltipRect.width;
            break;
        case 'right':
            top = elementRect.top + (elementRect.height / 2) - (tooltipRect.height / 2);
            left = elementRect.right;
            break;
    }
    
    tooltip.style.top = top + 'px';
    tooltip.style.left = left + 'px';
    
    // Show tooltip
    setTimeout(() => {
        tooltip.classList.add('show');
    }, 10);
    
    // Hide tooltip after delay
    setTimeout(() => {
        tooltip.classList.remove('show');
        setTimeout(() => {
            document.body.removeChild(tooltip);
        }, 300);
    }, 2000);
}

/**
 * Initialize all tooltips on the page.
 */
function initializeTooltips() {
    const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });
}

/**
 * Initialize all popovers on the page.
 */
function initializePopovers() {
    const popoverTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="popover"]'));
    popoverTriggerList.map(function (popoverTriggerEl) {
        return new bootstrap.Popover(popoverTriggerEl);
    });
}

/**
 * Initialize all modals on the page.
 */
function initializeModals() {
    const modalTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="modal"]'));
    modalTriggerList.map(function (modalTriggerEl) {
        return new bootstrap.Modal(modalTriggerEl);
    });
}

/**
 * Initialize all components on the page.
 */
function initializeComponents() {
    initializeTooltips();
    initializePopovers();
    initializeModals();
}

// Processing Status Manager Class
class ProcessingStatusManager {
    constructor() {
        this.statusElement = null;
        this.statusText = null;
        this.pollingInterval = null;
        this.currentStatus = null;
        this.isPolling = false;
    }

    initialize() {
        this.statusElement = document.getElementById('processing-status');
        this.statusText = document.getElementById('processing-text');

        if (!this.statusElement || !this.statusText) {
            console.warn('Processing status elements not found');
            return;
        }

        // Start polling for status updates
        this.startPolling();

        // Listen for page visibility changes to manage polling
        document.addEventListener('visibilitychange', () => {
            if (document.hidden) {
                this.stopPolling();
            } else {
                this.startPolling();
            }
        });
    }

    startPolling() {
        if (this.isPolling) return;

        this.isPolling = true;
        this.updateStatus(); // Initial update
        this.pollingInterval = setInterval(() => {
            this.updateStatus();
        }, 5000); // Poll every 5 seconds
    }

    stopPolling() {
        if (!this.isPolling) return;

        this.isPolling = false;
        if (this.pollingInterval) {
            clearInterval(this.pollingInterval);
            this.pollingInterval = null;
        }
    }

    async updateStatus() {
        try {
            const response = await fetch('/api/download/progress');
            const data = await response.json();

            if (data.status === 'success') {
                const progress = data.data;
                this.updateStatusDisplay(progress);
            }
        } catch (error) {
            console.error('Error updating processing status:', error);
            this.hideStatus();
        }
    }

    updateStatusDisplay(progress) {
        const totalSymbols = progress.total_symbols || 0;
        const downloadedSymbols = progress.downloaded_symbols || 0;
        const progressPercent = progress.progress_percent || 0;

        if (totalSymbols > 0 && downloadedSymbols < totalSymbols) {
            // Show processing status
            const statusText = `Downloading: ${downloadedSymbols}/${totalSymbols} (${progressPercent}%)`;
            this.showStatus(statusText);
        } else {
            // Hide status when not processing
            this.hideStatus();
        }
    }

    showStatus(text) {
        if (this.statusElement && this.statusText) {
            this.statusText.textContent = text;
            this.statusElement.style.display = 'flex';
        }
    }

    hideStatus() {
        if (this.statusElement) {
            this.statusElement.style.display = 'none';
        }
    }

    destroy() {
        this.stopPolling();
    }
}

// Initialize processing status manager
function initializeProcessingStatus() {
    processingStatusManager = new ProcessingStatusManager();
    processingStatusManager.initialize();
}

// Cleanup on page unload
window.addEventListener('beforeunload', () => {
    if (processingStatusManager) {
        processingStatusManager.destroy();
    }
});

// Initialize components when DOM is ready
document.addEventListener('DOMContentLoaded', function() {
    initializeComponents();
    initializeProcessingStatus();
});