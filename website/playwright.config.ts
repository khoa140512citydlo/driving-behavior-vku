import { defineConfig } from '@playwright/test'
import {existsSync} from 'node:fs'

const baseURL=process.env.DRIVING_TEST_URL??'http://127.0.0.1:8772'
export default defineConfig({
  testDir:'tests',timeout:150000,expect:{timeout:12000},retries:0,workers:1,
  use:{baseURL,viewport:{width:1440,height:900},reducedMotion:'reduce',
    channel:existsSync('C:/Program Files/Google/Chrome/Application/chrome.exe')?'chrome':
      existsSync('C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe')?'msedge':undefined,
    screenshot:'only-on-failure',trace:'retain-on-failure'},
})
