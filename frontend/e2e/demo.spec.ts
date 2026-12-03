import { expect, test } from '@playwright/test'

function silentWav(): Buffer {
  const samples = 3200
  const data = Buffer.alloc(samples * 2)
  const header = Buffer.alloc(44)
  header.write('RIFF', 0)
  header.writeUInt32LE(36 + data.length, 4)
  header.write('WAVEfmt ', 8)
  header.writeUInt32LE(16, 16)
  header.writeUInt16LE(1, 20)
  header.writeUInt16LE(1, 22)
  header.writeUInt32LE(16000, 24)
  header.writeUInt32LE(32000, 28)
  header.writeUInt16LE(2, 32)
  header.writeUInt16LE(16, 34)
  header.write('data', 36)
  header.writeUInt32LE(data.length, 40)
  return Buffer.concat([header, data])
}

test('loads status and transcribes a file through the real API', async ({ page }) => {
  await page.goto('/')
  await expect(page.getByText('Service online')).toBeVisible()
  await page.getByText('Audio file').click()
  await page.locator('input[type=file]').setInputFiles({
    name: 'silence.wav',
    mimeType: 'audio/wav',
    buffer: silentWav(),
  })
  await page.getByRole('button', { name: 'Transcribe file' }).click()
  await expect(page.getByText('тестовая расшифровка')).toBeVisible()
})

test('opens and finalizes a fake microphone stream', async ({ page }) => {
  await page.goto('/')
  await page.getByRole('button', { name: /Start recording/ }).click()
  await expect(page.getByText('recording', { exact: true })).toBeVisible()
  await page.getByRole('button', { name: /Stop & finalize/ }).click()
  await expect(page.getByText('тест завершён')).toBeVisible()
})
