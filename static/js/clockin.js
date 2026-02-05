/**
 * Clock-in JavaScript - Handles phone number input, GPS, and API submission
 */

// Australian phone number regex patterns
const PHONE_PATTERNS = [
    /^04\d{8}$/,           // 04XX XXX XXX (10 digits)
    /^\+614\d{8}$/,        // +61 4XX XXX XXX
    /^61\s?4\d{8}$/        // 61 4XX XXX XXX
];

const STORAGE_KEY = 'homecare_phone_number';

let userLocation = null;

// DOM elements
const form = document.getElementById('clockin-form');
const phoneInput = document.getElementById('phone');
const submitBtn = document.getElementById('submit-btn');
const errorMessage = document.getElementById('error-message');
const gpsStatus = document.getElementById('gps-status');

/**
 * Validate Australian phone number
 */
function validatePhone(phone) {
    const cleaned = phone.replace(/\s+/g, '');
    return PHONE_PATTERNS.some(pattern => pattern.test(cleaned));
}

/**
 * Normalize phone number to standard format
 */
function normalizePhone(phone) {
    let cleaned = phone.replace(/\s+/g, '');

    // Convert +61 to 0
    if (cleaned.startsWith('+614')) {
        cleaned = '0' + cleaned.substring(3);
    } else if (cleaned.startsWith('614')) {
        cleaned = '0' + cleaned.substring(2);
    }

    return cleaned;
}

/**
 * Load saved phone number from localStorage
 */
function loadSavedPhone() {
    const saved = localStorage.getItem(STORAGE_KEY);
    if (saved) {
        phoneInput.value = saved;
        console.log('Loaded saved phone number');
    }
}

/**
 * Save phone number to localStorage
 */
function savePhone(phone) {
    localStorage.setItem(STORAGE_KEY, phone);
}

/**
 * Get user's GPS location
 */
function getLocation() {
    return new Promise((resolve, reject) => {
        if (!navigator.geolocation) {
            reject(new Error('Geolocation is not supported by your browser'));
            return;
        }

        gpsStatus.innerHTML = '<span class="loading">📍 Getting your location...</span>';

        navigator.geolocation.getCurrentPosition(
            (position) => {
                userLocation = {
                    latitude: position.coords.latitude,
                    longitude: position.coords.longitude
                };
                gpsStatus.innerHTML = '<span class="success">✓ Location acquired</span>';
                submitBtn.disabled = false;
                resolve(userLocation);
            },
            (error) => {
                let errorMsg = 'Could not get your location';
                switch (error.code) {
                    case error.PERMISSION_DENIED:
                        errorMsg = 'Location permission denied. Please enable location access.';
                        break;
                    case error.POSITION_UNAVAILABLE:
                        errorMsg = 'Location information unavailable.';
                        break;
                    case error.TIMEOUT:
                        errorMsg = 'Location request timed out.';
                        break;
                }
                gpsStatus.innerHTML = `<span class="error">✕ ${errorMsg}</span>`;
                reject(new Error(errorMsg));
            },
            {
                enableHighAccuracy: true,
                timeout: 10000,
                maximumAge: 0
            }
        );
    });
}

/**
 * Show error message
 */
function showError(message) {
    errorMessage.textContent = message;
    errorMessage.style.display = 'block';
    setTimeout(() => {
        errorMessage.style.display = 'none';
    }, 5000);
}

/**
 * Set loading state
 */
function setLoading(loading) {
    submitBtn.disabled = loading;
    const btnText = submitBtn.querySelector('.btn-text');
    const btnLoading = submitBtn.querySelector('.btn-loading');

    if (loading) {
        btnText.style.display = 'none';
        btnLoading.style.display = 'inline-flex';
    } else {
        btnText.style.display = 'inline';
        btnLoading.style.display = 'none';
    }
}

/**
 * Submit clock-in
 */
async function submitClockin(event) {
    event.preventDefault();

    const phone = phoneInput.value.trim();

    // Validate phone number
    if (!validatePhone(phone)) {
        showError('Please enter a valid Australian mobile number (e.g., 0412 345 678 or +61 412 345 678)');
        return;
    }

    // Check GPS location
    if (!userLocation) {
        showError('Please wait for GPS location to be acquired');
        return;
    }

    setLoading(true);

    try {
        const normalizedPhone = normalizePhone(phone);

        // Get user agent
        const userAgent = navigator.userAgent;

        // Prepare request data
        const requestData = {
            phone_number: normalizedPhone,
            latitude: userLocation.latitude,
            longitude: userLocation.longitude,
            user_agent: userAgent
        };

        // Submit to API
        const response = await fetch(
            `/api/clockin/submit?picc_data=${encodeURIComponent(tagData.piccData)}&cmac=${encodeURIComponent(tagData.cmac)}`,
            {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify(requestData)
            }
        );

        const data = await response.json();

        if (response.ok && data.success) {
            // Save phone number for next time
            savePhone(normalizedPhone);

            // Redirect to success page or show success message
            // For now, show alert (you can create a success page template)
            alert(`Clock-in successful!\n\nWelcome ${data.worker_name}\nClient: ${data.client_name}\nTime: ${new Date(data.visited_at).toLocaleString()}`);

            // Optionally redirect
            // window.location.href = '/success';
        } else {
            // Handle error
            const errorDetail = data.detail || data.error || 'Clock-in failed';
            showError(errorDetail);

            // If phone number not registered, clear saved phone
            if (errorDetail.includes('not registered')) {
                localStorage.removeItem(STORAGE_KEY);
            }
        }
    } catch (error) {
        console.error('Clock-in error:', error);
        showError('Network error. Please check your connection and try again.');
    } finally {
        setLoading(false);
    }
}

/**
 * Initialize on page load
 */
document.addEventListener('DOMContentLoaded', () => {
    // Load saved phone number
    loadSavedPhone();

    // Get GPS location
    getLocation().catch(error => {
        console.error('GPS error:', error);
    });

    // Add form submit handler
    form.addEventListener('submit', submitClockin);

    // Real-time phone validation
    phoneInput.addEventListener('input', () => {
        const phone = phoneInput.value.trim();
        if (phone && !validatePhone(phone)) {
            phoneInput.setCustomValidity('Please enter a valid Australian mobile number');
        } else {
            phoneInput.setCustomValidity('');
        }
    });
});
