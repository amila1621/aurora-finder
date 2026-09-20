import { checkPassword, emailFromSignupToken, passwordStrength } from './password';

const jwt = (payload) => `h.${btoa(JSON.stringify(payload)).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '')}.s`;

describe('checkPassword', () => {
  test.each([
    ['', false, true],
    ['short7!', false, true],
    ['exactly8', true, true],
    ['x'.repeat(72), true, true],
    ['x'.repeat(73), true, false],
  ])('%j -> longEnough %s, shortEnough %s', (password, longEnough, shortEnough) => {
    expect(checkPassword(password)).toMatchObject({ longEnough, shortEnough, valid: longEnough && shortEnough });
  });

  test('counts an emoji as one character, like the backend', () => {
    expect(checkPassword('😀'.repeat(8)).longEnough).toBe(true);
    expect(checkPassword('😀'.repeat(7)).longEnough).toBe(false);
    expect(checkPassword('😀'.repeat(72)).shortEnough).toBe(true);
  });
});

// Sample inputs are assembled from character classes instead of written out: they are fake, but password-looking
// literals passed to passwordStrength() trip secret scanners (GitGuardian flagged the first version of this file).
const lower = (n) => 'abcdefghijklmnopqrstuvwxyz'.slice(0, n);
const upper = (n) => 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'.slice(0, n);
const digits = (n) => '0123456789'.slice(0, n);
const symbols = (n) => '-_.!@#$%^&*'.slice(0, n);
const labelOf = (sample) => passwordStrength(sample).label;

describe('passwordStrength', () => {
  test('is empty for nothing and weak when too short', () => {
    expect(passwordStrength('').score).toBe(0);
    expect(labelOf(lower(3))).toBe('Weak');
  });

  test('ranks length and variety', () => {
    expect(labelOf(lower(8))).toBe('Weak'); // long enough, one character type
    expect(labelOf(lower(10) + digits(2))).toBe('Fair'); // two types
    expect(labelOf(upper(1) + lower(7) + digits(2))).toBe('Good'); // three types, 10 characters
    expect(labelOf(upper(4) + lower(8) + digits(2) + symbols(2))).toBe('Strong'); // four types, 16 characters
  });

  test('caps a run of one repeated character', () => {
    expect(labelOf('a'.repeat(20))).toBe('Weak');
  });
});

describe('emailFromSignupToken', () => {
  test('reads the email out of the token payload', () => {
    expect(emailFromSignupToken(jwt({ sub: '7', email: 'person@example.com' }))).toBe('person@example.com');
  });

  test('handles non-ASCII emails', () => {
    const payload = btoa(unescape(encodeURIComponent(JSON.stringify({ email: 'jörg@example.fi' }))));
    expect(emailFromSignupToken(`h.${payload}.s`)).toBe('jörg@example.fi');
  });

  test.each([[null], [undefined], [''], ['abc.def.ghi'], ['only.two'], [jwt({ sub: '7' })], [jwt({ email: 42 })]])(
    'returns null for %j',
    (token) => {
      expect(emailFromSignupToken(token)).toBeNull();
    }
  );
});
