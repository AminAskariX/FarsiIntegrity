import {test,expect} from '@playwright/test'
test('real local Rust audit from Studio',async({page})=>{
  test.skip(process.env.STUDIO_BRIDGE_TEST!=='1','requires built local Rust binary')
  await page.goto('http://127.0.0.1:4174')
  await page.getByLabel('Switch language').click()
  await page.getByTestId('local-toggle').click()
  await page.getByTestId('local-file').setInputFiles({name:'input.txt',mimeType:'text/plain',buffer:Buffer.from('علي-private')})
  await page.getByTestId('local-run').click()
  await expect(page.getByTestId('local-result')).toContainText('Total findings: 1')
  await expect(page.getByTestId('local-result')).toContainText('unicode.arabic-letter')
  await expect(page.getByTestId('local-result')).not.toContainText('private')
})
