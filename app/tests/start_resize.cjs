// node tests/start_resize.cjs webkit http://127.0.0.1:8661/
const assert = require("node:assert/strict");
const {chromium, webkit} = require("playwright");

async function check() {
  const [engine = "webkit", url = "http://127.0.0.1:8661/"] = process.argv.slice(2);
  const browser = await ({chromium, webkit})[engine].launch({executablePath: process.env.BROWSER_PATH});
  try {
    const page = await browser.newPage({viewport: {width: 2560, height: 1440}, reducedMotion: "reduce"});
    const main = page.locator('[data-testid="stMain"]');
    const flow = page.locator(".flow");
    const start = page.locator(".hero [data-start]").first();
    const top = () => flow.evaluate(el => el.getBoundingClientRect().top);
    const scrollTop = () => main.evaluate(el => el.scrollTop);
    await page.goto(url);
    await start.click();
    await page.waitForTimeout(200);
    assert.ok(Math.abs(await top()) <= 1);

    await page.setViewportSize({width: 1100, height: 640});
    await page.waitForTimeout(250);
    assert.ok(Math.abs(await top()) <= 1, "The flow moved when the window shrank");

    // 직접 위로 스크롤하면 주소에 #start가 남아 있어도 메뉴와 첫 화면을 유지해요.
    await page.mouse.move(20, 240);
    await page.mouse.wheel(0, -2400);
    await page.waitForFunction(() => document.querySelector('[data-testid="stMain"]').scrollTop === 0);
    assert.equal(new URL(page.url()).hash, "#start");
    await page.setViewportSize({width: 390, height: 844});
    await page.waitForTimeout(250);
    assert.equal(await scrollTop(), 0);

    // 앱이 시작한 부드러운 이동 도중 회전해도 마지막에 새 화면에 도착해요.
    await page.emulateMedia({reducedMotion: "no-preference"});
    await start.click();
    await page.waitForFunction(() => document.querySelector('[data-testid="stMain"]').scrollTop > 0);
    await page.setViewportSize({width: 844, height: 390});
    await page.waitForTimeout(800);
    assert.ok(Math.abs(await top()) <= 1, "The rotation interrupted entry");

    const previousTop = await scrollTop();
    await page.goBack();
    await page.waitForFunction(y => document.querySelector('[data-testid="stMain"]').scrollTop < y, previousTop);
    await page.setViewportSize({width: 1920, height: 1080});
    await page.waitForTimeout(800);
    assert.equal(await scrollTop(), 0, "Back should finish at the hero");
    console.log(engine, "passed");
  } finally {
    await browser.close();
  }
}

check().catch(error => {console.error(error); process.exitCode = 1;});
