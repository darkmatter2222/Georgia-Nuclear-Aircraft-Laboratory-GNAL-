"""Browser checks for the Pages workflow. Never follow third-party links."""
from pathlib import Path
import os
import shutil
from playwright.sync_api import sync_playwright

from gnal import check, ROOT


def verify():
    chrome = os.getenv('CHROME_BIN') or shutil.which('google-chrome') or shutil.which('chromium')
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=chrome)
        for width in (390, 1366):
            page = browser.new_page(viewport=dict(width=width, height=960), offline=True)
            errors = []
            page.on('pageerror', lambda exc: errors.append(str(exc)))
            page.set_default_timeout(5000)
            page.goto((ROOT/'_site/index.html').as_uri())
            expected = page.evaluate('data.timeline.length')
            if expected:
                check(page.locator('.timeline>li').count() == expected, 'Timeline mismatch')
                check(page.evaluate('''Array.from(document.querySelectorAll('.timeline>li')).every(
                    (li,i)=>li.dataset.date===data.timeline[i].date &&
                    li.querySelector('h3 a[href]') && li.querySelector('.timeline-sources a[href]'))'''),
                    'Missing citation or wrong date')
                check(page.evaluate("document.documentElement.scrollWidth <= innerWidth"), 'Timeline overflow')
                for category in page.evaluate('[...new Set(data.timeline.map(x=>x.category))]'):
                    page.locator('.timeline-controls').get_by_role('button', name=category, exact=True).click()
                    count = page.evaluate('k=>data.timeline.filter(x=>x.category===k).length', category)
                    check(page.locator('.timeline>li').count() == count, 'Wrong category count')
                page.locator('.timeline-controls button').first.click()
                page.locator('.years button').first.click()
                page.locator('input').fill('no-match-7fd5a39b')
                check(not page.locator('.timeline>li').count(), 'Search did not filter events')
                page.locator('input').fill('')
                page.locator('.timeline button').first.click()
                page.locator('.graph line').first.wait_for()
                check(page.evaluate('document.documentElement.scrollWidth <= innerWidth'), 'Map overflow')
                page.locator('.graph .doc').first.click()
                page.locator('.panel a[href]').wait_for()
                page.go_back()
                page.locator('.panel button').first.click()
                page.locator('article details[open]').wait_for()
            page.locator('header a[href="#photos"]').click()
            page.locator('figure img').wait_for()
            page.wait_for_function("document.querySelector('figure img').naturalWidth > 0")
            page.locator('header a[href="#contribute"]').click()
            check(page.locator('#contribute a[href*="issues/new?template="]').count() == 2, 'Missing forms')
            check(page.evaluate('document.documentElement.scrollWidth <= innerWidth'), 'Page overflow')
            page.goto((ROOT/'_site/timeline/index.html').as_uri())
            check(page.locator('main li').count() == expected, 'Static timeline mismatch')
            page.goto((ROOT/'_site/faq/index.html').as_uri())
            page.locator('#answers summary').first.click()
            page.locator('#answers .technical .refs a').first.wait_for()
            page.locator('#query').fill('cobalt-60')
            check(page.locator('#answers li:visible').count() > 0, 'FAQ search')
            page.locator('#query').fill('zzz-unknown-999')
            check(page.locator('#answers li:visible').count() == 0, 'FAQ filter')
            page.locator('#query').fill('')
            page.locator('#verdict').select_option('Disputed')
            check(page.locator('#answers li:visible').count() > 0, 'FAQ disputes')
            check(page.evaluate('document.documentElement.scrollWidth <= innerWidth'), 'FAQ overflow')
            check(not errors, errors)
            print('Browser checks passed at', width)
            page.close()
        browser.close()


if __name__ == '__main__':
    verify()
