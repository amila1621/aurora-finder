// Mirrors the backend's SetPasswordRequest (auth/schemas.py): 8 to 72 characters. Keep them in sync.
export const PASSWORD_MIN_LENGTH = 8;
export const PASSWORD_MAX_LENGTH = 72;

// Pydantic counts code points, not UTF-16 units, so an emoji is one character on both sides.
const length = (password) => [...password].length;

export function checkPassword(password) {
  const len = length(password);
  const longEnough = len >= PASSWORD_MIN_LENGTH;
  const shortEnough = len <= PASSWORD_MAX_LENGTH;
  return { longEnough, shortEnough, valid: longEnough && shortEnough };
}

const STRENGTH_LABELS = ['', 'Weak', 'Fair', 'Good', 'Strong'];

/**
 * A rough 0-4 guide shown next to the password, never a gate: the server only requires the length rules above.
 * Rewards length and a mix of character types, and caps a password made of a couple of repeated characters.
 */
export function passwordStrength(password) {
  const len = length(password);
  if (len === 0) return { score: 0, label: STRENGTH_LABELS[0] };

  const classes = [/[a-z]/, /[A-Z]/, /\d/, /[^A-Za-z0-9]/].filter((re) => re.test(password)).length;
  const distinct = new Set(password).size;

  let score = 1;
  if (len >= PASSWORD_MIN_LENGTH && distinct >= 4) {
    if (len >= 12 || classes >= 2) score = 2;
    if ((classes >= 3 && len >= 10) || (classes >= 2 && len >= 14)) score = 3;
    if (classes >= 3 && len >= 14) score = 4;
  }
  return { score, label: STRENGTH_LABELS[score] };
}

/**
 * The email carried in a signup token, for display only. The token is a JWT our server signed; this reads its
 * payload without verifying it, which is fine because nothing trusts the result — the server re-verifies the
 * whole token when the password is submitted. Returns null for anything that doesn't look like one.
 */
export function emailFromSignupToken(token) {
  if (typeof token !== 'string') return null;
  const parts = token.split('.');
  if (parts.length !== 3) return null;
  try {
    const base64 = parts[1].replace(/-/g, '+').replace(/_/g, '/');
    const json = decodeURIComponent(
      atob(base64)
        .split('')
        .map((c) => `%${`00${c.charCodeAt(0).toString(16)}`.slice(-2)}`)
        .join('')
    );
    const { email } = JSON.parse(json);
    return typeof email === 'string' && email ? email : null;
  } catch (_) {
    return null;
  }
}
