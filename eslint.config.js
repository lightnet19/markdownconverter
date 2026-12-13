// ESLint (flat config) for the frontend. Correctness rules only: formatting is not enforced.
import js from '@eslint/js';
import globals from 'globals';

export default [
  { ignores: ['frontend/vendor/**', 'node_modules/**'] },
  js.configs.recommended,
  {
    files: ['frontend/js/**/*.js'],
    languageOptions: {
      ecmaVersion: 2022,
      sourceType: 'module',
      globals: {
        ...globals.browser,
        // Classic scripts loaded before the modules (see index.html).
        I18N: 'readonly',
        marked: 'readonly',
        DOMPurify: 'readonly',
      },
    },
    rules: {
      eqeqeq: ['error', 'always'],
      'no-var': 'error',
      'prefer-const': 'error',
      'no-implied-eval': 'error',
      'no-new-func': 'error',
      'no-eval': 'error',
      'no-unused-vars': ['error', { args: 'after-used', caughtErrors: 'none' }],
    },
  },
  {
    // i18n.js is a classic script that defines the global I18N.
    files: ['frontend/js/i18n.js'],
    languageOptions: { sourceType: 'script', globals: { I18N: 'writable' } },
    rules: { 'no-unused-vars': 'off', 'no-redeclare': 'off' },
  },
];
