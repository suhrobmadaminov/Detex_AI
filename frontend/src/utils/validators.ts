/** Validate email format. */
export function isValidEmail(email: string): boolean {
  return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email);
}

/** Check if password meets strength requirements. */
export function isStrongPassword(password: string): boolean {
  return (
    password.length >= 8 &&
    /[A-Z]/.test(password) &&
    /[a-z]/.test(password) &&
    /\d/.test(password)
  );
}

/** Validate URL format. */
export function isValidURL(url: string): boolean {
  try {
    new URL(url);
    return true;
  } catch {
    return false;
  }
}

/** Check if file type is in the allowed list. */
export function isAllowedFileType(filename: string, allowed: string[]): boolean {
  const ext = filename.split('.').pop()?.toLowerCase() || '';
  return allowed.includes(ext);
}

/** Check if file size is within limit. */
export function isWithinSizeLimit(sizeBytes: number, maxMB: number): boolean {
  return sizeBytes <= maxMB * 1024 * 1024;
}
