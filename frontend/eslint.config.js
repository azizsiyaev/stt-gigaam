import reactHooks from 'eslint-plugin-react-hooks'
import tseslint from 'typescript-eslint'

export default tseslint.config(
  { ignores: ['dist', 'coverage', 'node_modules'] },
  ...tseslint.configs.strict,
  {
    files: ['src/**/*.{ts,tsx}'],
    languageOptions: {
      parserOptions: { ecmaFeatures: { jsx: true } },
      globals: {
        AudioContext: 'readonly', AudioWorkletNode: 'readonly', Blob: 'readonly',
        File: 'readonly', FormData: 'readonly', URL: 'readonly', WebSocket: 'readonly',
        document: 'readonly', fetch: 'readonly', navigator: 'readonly', performance: 'readonly',
        window: 'readonly', console: 'readonly', setTimeout: 'readonly',
      },
    },
    plugins: { 'react-hooks': reactHooks },
    rules: {
      ...reactHooks.configs.recommended.rules,
      '@typescript-eslint/no-confusing-void-expression': 'off',
    },
  },
)
