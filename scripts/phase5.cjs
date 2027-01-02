const { chromium } = require('../frontend/node_modules/playwright-core')
const { spawn, execFileSync } = require('child_process'),
  fs = require('fs'),
  os = require('os'),
  path = require('path'),
  assert = require('node:assert/strict')
const root = process.cwd(),
  tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'sf-courses-'))
const env = {
  ...process.env,
  OPENAI_API_KEY: '',
  GEMINI_API_KEY: '',
  AI_PRIMARY_PROVIDER: 'mock',
  AI_FALLBACK_PROVIDERS: '',
  AI_ALLOW_PAID_FALLBACK: 'false',
  DATABASE_URL: 'sqlite:///' + tmp + '/qa.db',
  STORAGE_DIR: tmp + '/docs',
  VITE_API_URL: 'http://127.0.0.1:18754/api',
  PYTHONPATH: root + '/backend;' + root + '/backend/tests',
  QA: tmp,
}
const opts = { cwd: root + '/backend', env, windowsHide: true, stdio: 'inherit' }
const serve = () =>
  spawn(
    'python',
    ['-m', 'uvicorn', 'app.main:app', '--host', '127.0.0.1', '--port', '18754', '--log-level', 'error'],
    opts,
  )
async function wait(url, proc) {
  for (let i = 0; i < 100; i++) {
    if (proc.exitCode !== null) throw Error('Server failed')
    try {
      if ((await fetch(url)).ok) return
    } catch {}
    await new Promise((r) => setTimeout(r, 300))
  }
  throw Error('startup timeout')
}
async function stop(p) {
  if (p && p.exitCode === null)
    await new Promise((r) => {
      p.once('exit', r)
      p.kill()
    })
}
;(async () => {
  let browser, backend, vite, p
  try {
    execFileSync('python', ['-m', 'alembic', 'upgrade', 'head'], opts)
    execFileSync(
      'python',
      [
        '-c',
        "from test_vocabulary import fixture_bytes; import os,pathlib; [(pathlib.Path(os.environ['QA'])/('words.'+ext)).write_bytes(fixture_bytes(ext)) for ext in ('xlsx','pdf')]",
      ],
      opts,
    )
    backend = serve()
    vite = spawn(
      process.execPath,
      ['node_modules/vite/bin/vite.js', '--host', '127.0.0.1', '--strictPort', '--port', '5173'],
      { ...opts, cwd: root + '/frontend' },
    )
    await Promise.all([wait(env.VITE_API_URL + '/health', backend), wait('http://127.0.0.1:5173', vite)])
    browser = await chromium.launch({ channel: 'msedge', headless: true })
    p = await browser.newPage()
    p.setDefaultTimeout(15000)
    p.on('pageerror', (e) => {
      console.log('ERROR', e.message)
      process.exitCode = 1
    })
    const btn = (name) => p.getByRole('button', { name, exact: true }).first().click()
    const label = (name) =>
      ['Feedback', 'Format'].includes(name)
        ? p.getByRole('combobox', { name, exact: true })
        : p.getByLabel(name, { exact: true }).first()
    const see = async (str) => p.getByText(str, { exact: true }).first().waitFor()
    const quiz = async (answers, restart = false) => {
      await see('Quiz player')
      for (let [i, a] of answers.entries()) {
        await label('Your answer').fill(a)
        await btn('Save answer')
        await see(i + 1 + ' of ' + answers.length + ' saved')
        if (restart && i === 0) {
          await p.reload()
          await see('1 of ' + answers.length + ' saved')
          assert.equal(await label('Your answer').inputValue(), a)
          await stop(backend)
          backend = serve()
          await wait(env.VITE_API_URL + '/health', backend)
          await p.reload()
          await see('1 of ' + answers.length + ' saved')
          assert.equal(await label('Your answer').inputValue(), a)
          console.log('G: restored after refresh and restart')
        }
        if (i < answers.length - 1) await btn('Next')
      }
      await btn('Submit quiz')
      await btn('Confirm submission')
      await see('Practice result')
    }
    const base = 'http://127.0.0.1:5173'
    const api = async (path) => {
      const r = await fetch(env.VITE_API_URL + path)
      assert.equal(r.status, 200)
      return r.json()
    }
    const click = async (str) => p.getByText(str, { exact: true }).first().click()
    const submit = async () => {
      await btn('Submit quiz')
      await btn('Confirm submission')
      await see('Practice result')
    }
    const back = async () => {
      await p.getByRole('link', { name: 'Back to course' }).click()
      await see('Chapter exercises')
    }
    const approve = async () => {
      await btn('Approve question')
      await p.getByRole('button', { name: 'Approve question' }).first().waitFor({ state: 'hidden' })
    }
    await p.goto(base + '/documents')
    const uploaded = p.waitForResponse((r) => r.url().endsWith('/documents/upload'))
    await p
      .locator('input[type=file]')
      .setInputFiles({
        name: 'chapter.txt',
        mimeType: 'text/plain',
        buffer: Buffer.from(
          '# Algebra\nSquare $x^2$ values\nQ: What is two squared?\nA) Four\nB) Five\nAnswer: A\nExplanation: Two times two is four.\n# Geometry\nShapes',
        ),
      })
    assert.equal((await uploaded).status(), 200)
    await p.goto(base + '/courses')
    await click('Create a course')
    await label('Course title').fill('QA Course')
    await p.getByRole('checkbox', { name: /chapter/i }).check()
    await btn('Generate outline')
    await label('Chapter 1').fill('Numbers')
    await btn('Approve structure')
    await see('1. Numbers')
    await btn('Generate lesson')
    await p.locator('.katex').first().waitFor()
    await p.locator('summary').filter({ hasText: 'Source references' }).first().click()
    await p
      .getByText(/chapter.* · /i)
      .first()
      .waitFor()
    await btn('Publish lesson')
    await btn('Mark complete')
    await see('Mark incomplete')
    console.log('A passed · structured upload, edit, approval, rendered lesson, sources and completion')
    await btn('Extract source exercises')
    await see('SOURCE_EXTRACTED')
    assert((await p.locator('.rich small').last().innerText()).includes('Sources'))
    await approve()
    await btn('Start chapter quiz')
    await btn('Four')
    await see('1 of 1 saved')
    await submit()
    await see('100%')
    const saved = p.url()
    console.log('B passed · existing question, provenance, chapter quiz')
    await back()
    await p.getByLabel('TRUE FALSE', { exact: true }).check()
    await btn('Generate supplemental questions')
    await see('AI_GENERATED')
    await approve()
    await p.getByLabel('TRUE FALSE', { exact: true }).uncheck()
    await label('Question count').fill('2')
    await btn('Start course final')
    await btn('Four')
    await see('1 of 2 saved')
    await btn('Next')
    await btn('True')
    await see('2 of 2 saved')
    await submit()
    await see('100%')
    console.log('C passed · mock supplement and mixed-origin final')
    await back()
    await label('ESSAY').check()
    await btn('Generate supplemental questions')
    await approve()
    await btn('Start chapter quiz')
    await quiz(['Square values'])
    await see('Pending review')
    await btn('Request AI suggestion')
    await btn('Correct proposal')
    await label('Earned points').fill('0.5')
    await p.getByRole('textbox', { name: /Review feedback/ }).fill('Partial evidence')
    await btn('Save grade')
    await see('50%')
    await p.reload()
    await see('50%')
    await p.goto(saved)
    await see('100%')
    console.log('E passed · pending, mock feedback, corrected grade and historical results')
    const courses = await api('/courses')
    const url = '/courses/' + courses[0].id
    const course = await api(url)
    const draft = url + '/lessons/' + course.chapters[1].lessons[0].id
    // Seed an abruptly interrupted request in the isolated database, then restart the real server.
    await stop(backend)
    execFileSync(
      'python',
      [
        '-c',
        "from app.db import SessionLocal; from app.models import GenerationJob; db=SessionLocal(); db.add(GenerationJob(status='RUNNING',task_category='LESSON_GENERATION',fingerprint='interrupted',related={'course':'" +
          course.id +
          "'})); db.commit()",
      ],
      opts,
    )
    backend = serve()
    await wait(env.VITE_API_URL + '/health', backend)
    assert((await api('/ai/jobs')).some((j) => j.status === 'INTERRUPTED'))
    const retried = async () => {
      const r = await fetch(env.VITE_API_URL + draft, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: '{}',
      })
      assert.equal(r.status, 200)
      return (await r.json()).chapters[1].lessons[0].draft.job
    }
    assert.equal(await retried(), await retried())
    assert.equal((await api(url)).completed, 1)
    console.log('F passed · simulated interrupted job, process restart and safe repeat')
    {
      const ext = 'xlsx'
      await p.goto('http://127.0.0.1:5173/vocabulary')
      await btn('Import vocabulary')
      await label('Upload document').setInputFiles(tmp + '/words.' + ext)
      await btn('Preview entries')
      await label('Collection name').fill('QA ' + ext)
      await btn('Import 1 entry')
      await see('QA ' + ext)
      await label('Format').selectOption('typing')
      await label('Feedback').selectOption('ASSESSMENT')
      await label('Shuffle questions').uncheck()
      await see('4 eligible questions')
      await btn('Start practice')
      await quiz(['がっこう', 'wrong', '学校', '学校'], true)
      await see('75%')
      const historical = p.url()
      await p.getByRole('link', { name: 'Back to vocabulary' }).click()
      await see('QA ' + ext)
      await see('1 / 1 correct')

      await btn('Review incorrect')
      await see('1 eligible questions')
      await btn('Start review')
      await quiz(['Trường học'])
      await see('100%')
      await p.goto(historical)
      await see('75%')
      console.log('G: XLSX, four directions, incorrect review and preserved original result')
    }
  } catch (e) {
    console.log(e.message)
    if (p) console.log((await p.locator('body').innerText()).slice(-1400))
    process.exitCode = 1
  } finally {
    if (browser) await browser.close()
    await stop(backend)
    await stop(vite)
  }
})()
