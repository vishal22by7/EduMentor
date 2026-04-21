/**
 * deviceFingerprint.js - Client-Side Device Fingerprinting
 * 
 * Generates a unique, privacy-friendly device fingerprint for anonymous profiles.
 * No cookies, no tracking - just browser/device characteristics.
 */

/**
 * Generate a unique device fingerprint
 * @returns {Promise<string>} Device fingerprint hash
 */
export async function generateDeviceFingerprint() {
  const components = [];

  // 1. Screen resolution
  components.push(`${screen.width}x${screen.height}x${screen.colorDepth}`);

  // 2. Timezone
  components.push(Intl.DateTimeFormat().resolvedOptions().timeZone);

  // 3. Language
  components.push(navigator.language);

  // 4. Platform
  components.push(navigator.platform);

  // 5. CPU cores
  components.push(navigator.hardwareConcurrency || 'unknown');

  // 6. Device memory (if available)
  components.push(navigator.deviceMemory || 'unknown');

  // 7. User agent (simplified)
  components.push(navigator.userAgent.substring(0, 100));

  // 8. Touch support
  components.push(navigator.maxTouchPoints || 0);

  // Combine all components
  const fingerprint = components.join('|');

  // Hash the fingerprint
  const hash = await hashString(fingerprint);

  return `fp_${hash}`;
}

/**
 * Get or create device fingerprint from localStorage
 * @returns {Promise<string>} Device fingerprint
 */
export async function getDeviceFingerprint() {
  const STORAGE_KEY = 'edumentor_device_fp';

  // Check if already generated
  let fingerprint = localStorage.getItem(STORAGE_KEY);

  if (!fingerprint) {
    // Generate new fingerprint
    fingerprint = await generateDeviceFingerprint();
    localStorage.setItem(STORAGE_KEY, fingerprint);
  }

  return fingerprint;
}

/**
 * Hash a string using SHA-256
 * @param {string} str - String to hash
 * @returns {Promise<string>} Hex hash
 */
async function hashString(str) {
  const encoder = new TextEncoder();
  const data = encoder.encode(str);
  const hashBuffer = await crypto.subtle.digest('SHA-256', data);
  const hashArray = Array.from(new Uint8Array(hashBuffer));
  const hashHex = hashArray.map(b => b.toString(16).padStart(2, '0')).join('');
  return hashHex.substring(0, 16); // First 16 chars for brevity
}

/**
 * Clear device fingerprint (logout)
 */
export function clearDeviceFingerprint() {
  localStorage.removeItem('edumentor_device_fp');
}

/**
 * Check if user is authenticated
 * @returns {boolean}
 */
export function isAuthenticated() {
  return localStorage.getItem('edumentor_profile_id') !== null;
}

/**
 * Save profile ID after magic link authentication
 * @param {string} profileId - Profile ID
 */
export function saveProfileId(profileId) {
  localStorage.setItem('edumentor_profile_id', profileId);
}

/**
 * Get saved profile ID
 * @returns {string|null}
 */
export function getProfileId() {
  return localStorage.getItem('edumentor_profile_id');
}

/**
 * Logout (clear profile)
 */
export function logout() {
  localStorage.removeItem('edumentor_profile_id');
  // Keep fingerprint for anonymous usage
}
