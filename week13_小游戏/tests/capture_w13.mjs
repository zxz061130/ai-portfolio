#!/usr/bin/env node
/**
 * W13 布虎版自测 + 截图脚本。
 * 需要 Node 22+、本机 Edge/Chrome。
 * 用法：node week13_小游戏/tests/capture_w13.mjs
 *
 * 不对网络发请求，只加载本地 file:// 页面。
 */
import { spawn } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(__dirname, '..');
const PAGE = path.join(ROOT, 'subject_game.html');
const OUT = path.join(ROOT, 'screenshots');
const TESTS = path.join(ROOT, 'tests');
const PORT = 9300 + Math.floor(Math.random() * 400);
const PROFILE = fs.mkdtempSync(path.join(os.tmpdir(), 'w13-tiger-'));
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

function findBrowser() {
  if (process.env.BROWSER && fs.existsSync(process.env.BROWSER)) return process.env.BROWSER;
  return [
    'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe',
    'C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe',
    'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',
    '/usr/bin/google-chrome',
    '/usr/bin/chromium',
    '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  ].find((p) => fs.existsSync(p));
}

async function waitForPage() {
  const started = Date.now();
  while (Date.now() - started < 20000) {
    try {
      const res = await fetch(`http://127.0.0.1:${PORT}/json/list`);
      if (res.ok) {
        const list = await res.json();
        const page = list.find((x) => x.type === 'page');
        if (page) return page;
      }
    } catch (_) {}
    await sleep(200);
  }
  throw new Error('DevTools 端口未就绪');
}

async function main() {
  const browserPath = findBrowser();
  if (!browserPath) throw new Error('未找到 Edge / Chrome；可用 BROWSER 环境变量指定');
  fs.mkdirSync(OUT, { recursive: true });
  fs.mkdirSync(TESTS, { recursive: true });

  const browser = spawn(browserPath, [
    '--headless=new', '--no-sandbox', '--disable-gpu', '--hide-scrollbars',
    '--no-first-run', '--no-default-browser-check',
    `--remote-debugging-port=${PORT}`, `--user-data-dir=${PROFILE}`,
    '--window-size=1440,920', 'about:blank',
  ], { stdio: 'ignore', windowsHide: true });

  let ws;
  try {
    const page = await waitForPage();
    ws = new WebSocket(page.webSocketDebuggerUrl);
    await new Promise((resolve, reject) => {
      ws.addEventListener('open', resolve, { once: true });
      ws.addEventListener('error', () => reject(new Error('CDP WebSocket 打开失败')), { once: true });
    });

    let seq = 0;
    const pending = new Map();
    ws.addEventListener('message', (event) => {
      let message;
      try { message = JSON.parse(event.data); } catch (_) { return; }
      if (message.id && pending.has(message.id)) {
        const job = pending.get(message.id);
        pending.delete(message.id);
        if (message.error) job.reject(new Error(JSON.stringify(message.error)));
        else job.resolve(message.result);
      }
    });
    const send = (method, params = {}) => new Promise((resolve, reject) => {
      const id = ++seq;
      pending.set(id, { resolve, reject });
      ws.send(JSON.stringify({ id, method, params }));
    });
    const evaluate = async (expression) => {
      const out = await send('Runtime.evaluate', {
        expression, awaitPromise: true, returnByValue: true, userGesture: true,
      });
      if (out.exceptionDetails) throw new Error(JSON.stringify(out.exceptionDetails));
      return out.result && out.result.value;
    };
    const waitReady = async () => {
      for (let i = 0; i < 80; i++) {
        const ok = await evaluate('typeof SubjectGame !== "undefined" && document.readyState === "complete"');
        if (ok) return;
        await sleep(100);
      }
      throw new Error('页面还没有准备好');
    };
    const shot = async (name) => {
      const data = await send('Page.captureScreenshot', { format: 'png', fromSurface: true });
      fs.writeFileSync(path.join(OUT, name), Buffer.from(data.data, 'base64'));
      console.log(`  截图：screenshots/${name}`);
    };

    await send('Page.enable');
    await send('Runtime.enable');
    await send('Emulation.setDeviceMetricsOverride', { width: 1440, height: 920, deviceScaleFactor: 1, mobile: false });
    await send('Page.navigate', { url: pathToFileURL(PAGE).href });
    await waitReady();
    await sleep(700);

    const testSource = String.raw`
      (async () => {
        const results = [];
        const record = (name, pass, details) => results.push({ name, pass: !!pass, details: details ?? null });
        const get = (id) => document.getElementById(id);
        const state = () => SubjectGame.getState();
        const label = () => get('emotionLabel').textContent;
        const mode = () => get('coach').dataset.mode;
        const img = () => get('coachImg');
        const wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
        const loaded = async (file) => {
          await wait(350);
          return img().src.endsWith(file) && !img().hidden && img().complete && img().naturalWidth > 0;
        };
        const unspentPips = () => [...document.querySelectorAll('#chancePips .chance-pip')].filter((p) => !p.classList.contains('spent')).length;

        SubjectGame.restart();
        const init = state();
        record('初始状态', init.steps === 0 && init.score === 0 && init.last === '虎' && init.chances === 3 && init.goal === 6 && init.status === 'playing', init);
        record('初始布虎', label().includes('讲解') && await loaded('tiger_explain.svg'));
        record('初始成语卡', get('cultureWord').textContent === '生龙活虎' && get('cultureMeaning').textContent.includes('活泼'));
        record('机会标记初始 3 个', unspentPips() === 3 && get('chanceCount').textContent === '3');

        SubjectGame.restart();
        SubjectGame.submit('');
        record('空输入拦截并扣机会', state().errors === 1 && state().chances === 2 && state().status === 'playing' && label().includes('纠错'), state());

        SubjectGame.restart();
        SubjectGame.submit('虎');
        record('短词拦截并扣机会', state().errors === 1 && state().chances === 2 && state().status === 'playing', state());

        SubjectGame.restart();
        SubjectGame.submit('生龙活虎');
        record('重复拦截并扣机会', state().errors === 1 && state().chances === 2 && state().status === 'playing', state());

        SubjectGame.restart();
        SubjectGame.submit('山穷水尽');
        record('首字不接并扣机会', state().errors === 1 && state().chances === 2 && state().status === 'playing' && label().includes('纠错'), state());

        SubjectGame.restart();
        SubjectGame.submit('虎虎虎虎');
        record('词库查成语并扣机会', state().errors === 1 && state().chances === 2 && state().status === 'playing', state());

        SubjectGame.restart();
        SubjectGame.submit('虎头蛇尾');
        record('正确接龙 + 鼓励', state().steps === 1 && state().score === 10 && state().chances === 3 && label().includes('鼓励') && get('box').textContent === '虎头蛇尾', state());
        record('L1 鼓励帧切换', await loaded('tiger_encourage.svg'));
        record('成语卡更新', get('cultureWord').textContent === '虎头蛇尾' && get('cultureMeaning').textContent.includes('有始无终'));

        SubjectGame.restart();
        SubjectGame.submit('山穷水尽');
        record('L1 纠错帧切换', await loaded('tiger_correct.svg') && label().includes('纠错'));

        SubjectGame.restart();
        SubjectGame.hint();
        record('提示 + 讲解', state().hints === 1 && label().includes('讲解') && !state().used.includes('虎头蛇尾'), state());
        record('L1 讲解帧切换', await loaded('tiger_explain.svg'));

        SubjectGame.restart();
        SubjectGame.simulateFallback();
        await wait(160);
        record('L0 模拟降级', state().l0 === true && mode() === 'L0' && img().hidden === true && get('fallbackNote').hidden === false, {
          l0: state().l0, mode: mode(), imgHidden: img().hidden, note: get('fallbackNote').textContent,
        });
        SubjectGame.retryImage();
        await wait(350);
        record('L0 -> L1 重试', state().l0 === false && mode() === 'L1' && img().hidden === false && await loaded('tiger_explain.svg'), state());

        SubjectGame.restart();
        ['山穷水尽', '尽心尽力', '力不从心'].forEach((w) => SubjectGame.submit(w));
        record('三次机会用完', state().status === 'lost' && state().errors === 3 && state().chances === 0 && get('ans').disabled && label().includes('纠错'), state());
        record('机会标记耗尽', unspentPips() === 0 && get('loseHint').hidden === false);

        SubjectGame.restart();
        record('失败后重开恢复', state().status === 'playing' && state().chances === 3 && !get('ans').disabled && get('loseHint').hidden === true, state());

        SubjectGame.restart();
        ['虎头蛇尾', '尾大不掉', '掉以轻心', '心花怒放', '放虎归山', '山穷水尽'].forEach((w) => SubjectGame.submit(w));
        record('六步通关', state().status === 'won' && state().steps === 6 && state().score === 60 && label().includes('鼓励'), state());
        record('通关后禁用输入', get('ans').disabled && get('submitBtn').disabled && get('hintBtn').disabled);
        record('通关提示切换', get('winHint').hidden === false && get('nextHintText').hidden === true);
        record('目标词库 48 条', get('dictCount').textContent === '48' && Object.keys(IDIOMS).length === 48);

        return { results, final: state() };
      })()
    `;

    const tested = await evaluate(testSource);
    for (const item of tested.results) {
      console.log((item.pass ? '✓ ' : '✗ ') + item.name + (item.details ? ' — ' + JSON.stringify(item.details) : ''));
    }
    const passed = tested.results.filter((r) => r.pass).length;
    const total = tested.results.length;
    console.log(`测试结果：${passed}/${total} 通过`);

    const setState = async (script) => {
      await evaluate(script);
      await sleep(700);
    };
    await setState(`SubjectGame.restart(); SubjectGame.submit('虎头蛇尾');`);
    await shot('01_鼓励_L1.png');

    await setState(`SubjectGame.restart(); SubjectGame.hint();`);
    await shot('02_讲解_L1.png');

    await setState(`SubjectGame.restart(); SubjectGame.submit('山穷水尽');`);
    await shot('03_纠错_L1.png');

    await setState(`SubjectGame.restart(); SubjectGame.simulateFallback();`);
    await shot('04_降级_L0.png');

    await setState(`SubjectGame.restart(); SubjectGame.retryImage(); ['山穷水尽','尽心尽力','力不从心'].forEach(w => SubjectGame.submit(w));`);
    await shot('06_机会用完.png');

    await setState(`SubjectGame.restart(); SubjectGame.retryImage(); ['虎头蛇尾','尾大不掉','掉以轻心','心花怒放','放虎归山','山穷水尽'].forEach(w => SubjectGame.submit(w));`);
    await shot('05_六步通关.png');

    const report = {
      generatedAt: new Date().toISOString(),
      browser: browserPath,
      page: 'week13_小游戏/subject_game.html',
      variant: '布虎闯关（起点：生龙活虎；6 步；3 次机会）',
      passed,
      total,
      results: tested.results,
      finalStateAfterTest: tested.final,
    };
    fs.writeFileSync(path.join(TESTS, 'test_results.json'), JSON.stringify(report, null, 2) + '\n', 'utf8');
    if (passed !== total) process.exitCode = 1;
  } finally {
    try { if (ws) ws.close(); } catch (_) {}
    try { browser.kill(); } catch (_) {}
    await sleep(300);
    try { fs.rmSync(PROFILE, { recursive: true, force: true }); } catch (_) {}
  }
}

main().catch((error) => {
  console.error('[失败]', error.stack || error.message || error);
  process.exitCode = 1;
});
