import { defineConfig } from 'vitest/config'

export default defineConfig({
  base: '/market-atlas/',
  test: {
    environment: 'node',
    include: ['src/**/*.test.ts', '../mcp/src/**/*.test.ts'],
  },
})
