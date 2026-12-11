import { defineConfig } from '@playwright/test'
const bridge = process.env.STUDIO_BRIDGE_TEST === '1'
export default defineConfig({ testDir:'./tests/ui', use:{baseURL:'http://127.0.0.1:4173',browserName:'chromium'},webServer:[
  {command:'npm run preview -- --port 4173',url:'http://127.0.0.1:4173',reuseExistingServer:false},
  ...(bridge?[{command:'python ../scripts/studio_bridge.py --binary ../target/debug/farsiintegrity --port 4174',url:'http://127.0.0.1:4174',reuseExistingServer:false,env:{FI_STUDIO_TOKEN:'fixture_'+'a'.repeat(32)}}]:[])
] })
