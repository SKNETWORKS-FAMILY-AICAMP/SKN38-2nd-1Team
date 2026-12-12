const assert = require("node:assert/strict");
const {chromium, webkit} = require("playwright");

async function check() {
  const [engine = "webkit", url = "http://127.0.0.1:8661/"] = process.argv.slice(2);
  const browser = await ({chromium, webkit})[engine].launch({executablePath: process.env.BROWSER_PATH});
  try {
    const page = await browser.newPage({viewport: {width: 1280, height: 720}, reducedMotion: "reduce"});
    const main = page.locator('[data-testid="stMain"]');
    const layer = page.locator(".start-layer");
    const icon = page.locator(".hero [data-open]");
    const choice = layer.locator('[data-slot="0"]');
    const scrollTop = () => main.evaluate(el => el.scrollTop);
    const settled = () => layer.evaluate(el => Promise.all(el.getAnimations().map(animation => animation.finished)));
    async function fillsViewport() {
      const {width, height} = page.viewportSize();
      assert.deepEqual(await layer.boundingBox(), {x: 0, y: 0, width, height});
    }

    await page.goto(url);
    await icon.click();
    await fillsViewport();
    assert.equal(await layer.evaluate(el => el.getAnimations().length), 0);
    assert.equal(await layer.locator("[data-name]").evaluate(input => input.matches(":focus")), true);
    assert.equal(await layer.locator("[data-next]").isDisabled(), true);
    await layer.locator("[data-skip-name]").click();
    await choice.check();
    const backgroundTop = await scrollTop();
    await page.setViewportSize({width: 390, height: 844});
    await fillsViewport();
    await page.mouse.move(25, 240);
    await page.mouse.wheel(0, 1200);
    assert.equal(await scrollTop(), backgroundTop);

    await layer.locator(".start-home").click();
    await layer.waitFor({state: "hidden"});
    await page.emulateMedia({reducedMotion: "no-preference"});
    await page.locator(".hero [data-start]").click();
    await page.setViewportSize({width: 844, height: 390});
    await settled();
    await fillsViewport();
    assert.equal(await choice.isChecked(), true);

    await page.goBack();
    await layer.waitFor({state: "hidden"});
    await page.setViewportSize({width: 1920, height: 1080});
    await page.goForward();
    await layer.waitFor();
    await settled();
    await fillsViewport();
    assert.equal(await choice.isChecked(), true);
    await page.keyboard.press("Escape");
    await layer.waitFor({state: "hidden"});
    assert.equal(await scrollTop(), backgroundTop);
    console.log(engine, "passed");
  } finally {
    await browser.close();
  }
}

check().catch(error => {console.error(error); process.exitCode = 1;});
