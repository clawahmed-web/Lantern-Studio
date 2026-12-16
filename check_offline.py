"""Run the editor and real HTML exports offline. No server or saved profile needed."""
from pathlib import Path
from test_download import read_download
from shutil import which

from playwright.sync_api import sync_playwright


# These are all terminal paths through the reference story, including both
# destinations of the score gate at the lighthouse and the guard's offer.
REFERENCE = {
    '000': [4, 4], '001': [4, 3], '010': [4, 3], '0110': [4, 5], '0111': [6, 2],
    '100': [4, 3], '1010': [4, 5], '1011': [6, 2], '1100': [4, 3], '1101': [6, 0],
    '1110': [6, 2], '1111': [6, -1],
}

# Exercise a complete route per example, including retries and item consumption.
EXAMPLES = {
    'cave': ('1001', [3, 1]),
    'sea': ('000', [4, 2]),
    'space': ('00201', [2, 1]),
    'city': ('2000102', [3, 2]),
    'ohm': ('0100', [2, 2]),
    'precipitation': ('100100', [3, 2]),
    'room': ('0', [1, 1]),
    'port': ('1111', [6, -1]),
}


def load_offline(browser, label, html, failures):
    """Supply only the main document from memory. Flag even failed requests."""
    ctx = browser.new_context(offline=True, service_workers='block', reduced_motion='reduce')
    page = ctx.new_page()
    page.set_default_timeout(15000)
    url = 'https://lantern.invalid/' + label + '.html'
    pending = [html]

    def intercept(route):
        req = route.request
        if pending and req.url == url and req.is_navigation_request() and req.frame == page.main_frame:
            route.fulfill(body=pending.pop(), content_type='text/html; charset=utf-8')
        else:
            failures.append((label, req.resource_type, req.url[:180]))
            route.abort()

    ctx.route('**/*', intercept)
    page.on('pageerror', lambda error: failures.append((label, str(error))))
    page.on('websocket', lambda socket: failures.append((label, socket.url[:180])))
    page.goto(url)
    assert not pending and page.evaluate('!navigator.onLine'), label
    assert page.evaluate('[!!fixed,playing]') == [label != 'editor'] * 2, label
    return page


def decisions(page, path, expected):
    result = page.evaluate("""path => {
        for (const key of path) {
            const button = $('actions').querySelectorAll('button')[Number(key)]
            if (!button || button.disabled || !current().choices.length)
                throw Error('Missing decision at scene ' + idx + ', path ' + path)
            button.click()
        }
        if (current().choices.length || !$('dialog').textContent.trim())
            throw Error('Unfinished route ' + path)
        return [idx, total]
    }""", path)
    assert result == expected, (path, result, expected)


def reference(page):
    for path, expected in REFERENCE.items():
        decisions(page, path, expected)
        page.evaluate("$('actions').firstElementChild.click()")
        assert page.evaluate('idx===0 && total===0')
    page.wait_for_function("$('hero').complete && $('hero').naturalWidth > 0")


def example(page, name):
    if name in ('cave', 'sea', 'space', 'city'):
        page.wait_for_selector('#sky canvas')
    elif name == 'ohm':
        assert page.locator('#actions button').first.is_disabled()
        page.fill('#ohmV', '12')
        assert page.text_content('#ohmAmp') == '2 A'
    elif name == 'room':
        page.set_viewport_size({'width': 390, 'height': 810})
        assert page.locator('#actions button').first.is_disabled()
        for _ in range(3):
            for corner in [0, 1]:
                page.locator('#roomTarget circle').nth(corner).click()
    decisions(page, *EXAMPLES[name])
    if name == 'cave':
        assert page.evaluate('!bag.size')


def export(page, name=None):
    with page.expect_download() as download:
        page.evaluate("""name=>{
            if (name) {
                project=examples.find(([id])=>id===name)[1]()
                idx=total=0
            }
            exportStory()
        }""", name)
    assert download.value.suggested_filename == 'Story.html'
    return read_download(download.value).decode('utf-8')


def check_preflight(page):
    page.evaluate('tab=4;edit()')
    page.click('#checkOffline')
    assert page.get_attribute('#offlineReport', 'data-ok') == 'true'
    # Corrupt an unvisited scene in memory. Never render or fetch its media.
    page.evaluate("""()=>{
        const scene=project.scenes.at(-1), old=scene.bg
        scene.bg='https://missing.invalid/photo.png'
        $('checkOffline').click()
        scene.bg=old
    }""")
    assert page.get_attribute('#offlineReport','data-ok')=='false'
    assert 'المشهد 7' in page.text_content('#offlineReport')
    page.click('#checkOffline')
    assert page.get_attribute('#offlineReport', 'data-ok') == 'true'
    page.evaluate('tab=0;edit()')


def main():
    failures = []
    with sync_playwright() as w:
        browser = w.chromium.launch(executable_path=which('chromium') or which('google-chrome'),
                                    args=['--no-sandbox', '--enable-unsafe-swiftshader'])
        editor = load_offline(browser, 'editor', Path('Studio.html').read_text(encoding='utf-8'), failures)
        check_preflight(editor)
        reference(editor)
        for label, html in [('export', export(editor)), ('disk', Path('Story.html').read_text(encoding='utf-8'))]:
            player = load_offline(browser, label, html, failures)
            assert not player.locator("#checkOffline").count()
            reference(player)
            player.context.close()
        assert set(editor.evaluate('examples.map(([id])=>id)')) == set(EXAMPLES)
        for name in EXAMPLES:
            editor.evaluate('name=>{project=examples.find(([id])=>id===name)[1]();idx=total=0;tab=4;edit()}', name)
            editor.click('#checkOffline')
            assert editor.get_attribute('#offlineReport','data-ok')=='true', name
            player = load_offline(browser, name, export(editor, name), failures)
            example(player, name)
            player.context.close()
        editor.context.close()
        browser.close()
    assert not failures, failures
    print('PASS offline • 12 routes each in editor, export and Story.html, 8 examples, no external requests')


if __name__ == '__main__':
    main()
