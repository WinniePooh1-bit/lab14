import { defineConfig, devices } from '@playwright/test';

// Лаб 14, Ажил 3: локал HTML файл дээр ажиллана, сервер хэрэггүй.
export default defineConfig({
  testDir: './tests_pw',
  reporter: 'list',     // 'html' нь тест унасан үед сервер нээж терминалыг (tee-г) түгжинэ
  retries: 0,
  use: {
    actionTimeout: 10000,          // v2 дээр 30 сек биш 10 сек-д TimeoutError өгнө
    trace: 'retain-on-failure',
  },
  projects: [{ name: 'chromium', use: { ...devices['Desktop Chrome'] } }],
});
