const assert = require('node:assert/strict');
const {chromium} = require('playwright-core');
const axe = require('axe-core');
const {readFile} = require('node:fs/promises');
const {randomInt} = require('node:crypto');

async function register(page, browser, origin) {
    const id = String(randomInt(81000000, 82000000));
    await page.fill('#id_other_names', 'Trial');
    await page.click('#dob_day_btn');
    await page.locator('#dob_pop_day button:focus').waitFor();
    await page.keyboard.press('Escape');
    await page.locator('#dob_day_btn:focus[aria-expanded="false"]').waitFor();
    await page.keyboard.press('Enter');
    for (const [part, text] of [['day', /^12$/], ['month', /^Jan/], ['year', /^1990$/]]) {
        await page.locator('#dob_pop_' + part + ' button').filter({hasText: text}).click();
    }
    await page.locator('#dob_year_btn:focus').waitFor();
    await page.keyboard.press('Enter');
    await page.locator('#dob_pop_year button:focus[aria-pressed="true"]').waitFor();
    await page.keyboard.press('Escape');
    await page.fill('#id_number_input', id);
    await page.fill('#id_phone', '0700000000');
    await page.click('[data-next-step="2"]');
    await page.click('[data-next-step="3"]');
    await page.selectOption('#field-county', {label: 'Mombasa'});
    await page.selectOption('#field-constituency', {index: 1});
    await page.selectOption('#field-ward', {index: 1});
    await page.check('.ukweli-pledge-check');
    await page.click('.ukweli-join-submit');
    await page.waitForURL(origin + '/join/success/');
    await page.getByText(id, {exact: true}).first().waitFor();
    const card = await page.locator('.ukweli-download-cta').getAttribute('href');
    assert.match(card, /^\/member\/[a-f0-9-]+\/card\/$/);
    await page.click('.ukweli-download-cta');
    await page.locator('.ukweli-card-dl-btn').waitFor();
    const [download] = await Promise.all([
        page.waitForEvent('download'), page.click('.ukweli-card-dl-btn')
    ]);
    assert.equal((await readFile(await download.path())).subarray(0, 5).toString(), '%PDF-');
    const other = await browser.newContext();
    try {
        for (const path of [card, card + 'status/']) {
            assert.equal((await other.request.get(origin + path, {maxRedirects: 0})).status(), 404);
        }
    } finally {
        await other.close();
    }
}

async function verify() {
    const browser = await chromium.launch({channel: 'chrome'});
    try {
        for (const width of [390, 1440]) {
            const page = await browser.newPage({viewport: {width, height: 900}, serviceWorkers: 'block'});
            page.setDefaultTimeout(6000);
            const origin = process.env.BROWSER_ORIGIN || 'http://127.0.0.1:18967';
            await page.route('**/*', route => new URL(route.request().url()).origin === origin
                ? route.continue() : route.abort());
            for (const path of ['/', '/join/']) {
                const response = await page.goto(origin + path);
                assert.equal(response.status(), 200);
                await page.keyboard.press('Tab');
                assert.equal(await page.locator('.skip-main:focus').count(), 1);
                await page.keyboard.press('Enter');
                await page.locator('#main-content:focus').waitFor();
                await page.evaluate(axe.source);
                const findings = await page.evaluate(async () => {
                    const {violations} = await window.axe.run(document);
                    return violations.map(v => [v.id, v.nodes.map(n => ({
                        target: n.target,
                        impact: n.impact,
                        summary: n.failureSummary?.split('\n').slice(-1)[0]
                    }))]);
                });
                console.log(width, path, JSON.stringify(findings));
                if (findings.length) process.exitCode = 1;
                if (path === '/' && width === 390) {
                    const welcomeClose = page.locator('#welcome-modal button[aria-label="Close welcome message"]');
                    if (await welcomeClose.isVisible()) await welcomeClose.click({force: true});
                    const menu = page.locator('#mobile-more-sheet');
                    const menuButton = page.locator('#mobile-more-btn');
                    await menuButton.click();
                    assert.equal(await menu.getAttribute('aria-hidden'), 'false');
                    assert.equal(await menu.evaluate(element => element.inert), false);
                    assert.equal(await menu.locator('a[href], button:not([disabled])').first().evaluate(
                        element => document.activeElement === element
                    ), true);
                    await page.keyboard.press('Escape');
                    assert.equal(await menu.getAttribute('aria-hidden'), 'true');
                    assert.equal(await menu.evaluate(element => element.inert), true);
                    assert.equal(await menuButton.evaluate(element => document.activeElement === element), true);
                }
                if (path === '/join/') {
                    await page.locator('[data-next-step]:visible').first().click();
                    await page.locator('#id_surname:invalid:focus').waitFor();
                    await page.locator('#id_surname').fill('Synthetic');
                    await page.keyboard.press('Tab');
                    await page.locator('#id_other_names:focus').waitFor();
                    await register(page, browser, origin);
                }
            }
            await page.close();
        }
    } finally {
        await browser.close();
    }
}

verify().catch(error => { console.error(error); process.exitCode = 1; });
