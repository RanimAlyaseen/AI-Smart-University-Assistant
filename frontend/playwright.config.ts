import { defineConfig, devices } from '@playwright/test';

/**
 * E2E tests run the real app against the contract mock (docs/architecture/tools/mock_server.py).
 * The mock needs Python + PyYAML. Override the command with MOCK_CMD, e.g. on Windows with uv:
 *   set MOCK_CMD=uv run --no-project --with pyyaml python tools/mock_server.py openapi/openapi.yaml 4010
 */
const python = process.platform === 'win32' ? 'python' : 'python3';
export default defineConfig({
  testDir: './e2e',
  fullyParallel: false,
  workers: 1,
  reporter: [['list'], ['html', { open: 'never', outputFolder: 'playwright-report' }]],
  use: { baseURL: 'http://localhost:5174', trace: 'retain-on-failure' },
  projects: [{ name: 'chromium', use: { ...devices['Desktop Chrome'] } }],
  webServer: [
    {
      command: process.env.MOCK_CMD ?? `${python} tools/mock_server.py openapi/openapi.yaml 4010`,
      cwd: '../docs/architecture',
      url: 'http://127.0.0.1:4010/api/v1/health',
      reuseExistingServer: true,
    },
    {
      command: 'npm run dev -- --port 5174 --strictPort --bypass-lock',
      url: 'http://localhost:5174',
      env: { VITE_API_TARGET: 'http://127.0.0.1:4010', VITE_MOCK_MODE: 'true' },
      reuseExistingServer: false,
    },
  ],
});
