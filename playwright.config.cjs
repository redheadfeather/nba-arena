const {defineConfig} = require('@playwright/test');
const path = require('path');
const python = process.env.PYTHON || path.resolve(process.platform === 'win32' ? '.venv/Scripts/python.exe' : '.venv/bin/python');
module.exports = defineConfig({
  testDir: './tests/e2e', timeout: 30000, workers: 1,
  use: {baseURL: 'http://127.0.0.1:5002', viewport: {width: 1440, height: 1000},
    launchOptions: process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE ? {executablePath:process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE} : {},
    screenshot: 'only-on-failure', trace: 'retain-on-failure'},
  webServer: {command: `"${python}" -B -m tests.fixture_server`, url:'http://127.0.0.1:5002/api/health', reuseExistingServer:false, timeout:30000},
});
