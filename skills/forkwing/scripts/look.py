#!/usr/bin/env python3
"""Open a page like a person would, on a computer and a phone, and put what you see into one picture.

look.py index.html
look.py index.html "click New invoice" "fill Customer = Anna" shot "press Enter"
look.py http://localhost:3000 "press Space" "hold ArrowRight 900" shot "press p"

Every step runs in both sizes. `shot` takes a picture in between, the last one comes by itself. Steps:
  click TEXT (or a CSS selector that starts with # . or [)   fill LABEL = VALUE   type TEXT   press KEY
  hold KEY MILLISECONDS   wait MILLISECONDS   scroll PIXELS   reload   js EXPRESSION   shot

It needs Python 3.9+ and Chrome, Edge, Brave, Chromium or a browser of Playwright. It installs nothing.
"""
import argparse
import base64
import glob
import json
import os
from pathlib import Path
import select
import shutil
import subprocess
import sys
import tempfile
import time

VIEWS = (('Computer', 1280, 800, False), ('Phone', 390, 844, True))
NAMES = ('google-chrome', 'google-chrome-stable', 'chromium', 'chromium-browser', 'microsoft-edge', 'brave-browser')
PLACES = ('~/Library/Caches/ms-playwright/chromium_headless_shell-*/*/*headless*shell', '~/.cache/ms-playwright/chromium_headless_shell-*/*/*headless*shell',
          *(f'{root}/{app}.app/Contents/MacOS/{app}' for app in ('Google Chrome', 'Microsoft Edge', 'Brave Browser', 'Chromium') for root in ('/Applications', '~/Applications')))
KEYS = dict(Space=(' ', 'Space', 32), Enter=('\r', 'Enter', 13), Escape=('', 'Escape', 27), Tab=('', 'Tab', 9), Backspace=('', 'Backspace', 8),
            ArrowLeft=('', 'ArrowLeft', 37), ArrowUp=('', 'ArrowUp', 38), ArrowRight=('', 'ArrowRight', 39), ArrowDown=('', 'ArrowDown', 40))

# Finds what a person means by a text: a button, link, field or label. Exact words win, then the smallest element.
FIND = r'''(want, field) => {
  const seen = e => { const r = e.getBoundingClientRect(), s = getComputedStyle(e); return r.width > 0 && r.height > 0 && s.visibility != 'hidden' && s.display != 'none' };
  const label = l => { const c = l.cloneNode(true); c.querySelectorAll('select,textarea,script,style').forEach(x => x.remove()); return c.textContent };
  const plain = e => [...[...(e.labels || [])].map(label), e.tagName == 'SELECT' ? '' : e.innerText, e.getAttribute('aria-label'), e.placeholder, e.title,
    e.type == 'submit' || e.type == 'button' ? e.value : '', e.name, e.id].filter(Boolean).map(t => t.trim().replace(/\s+/g, ' ')).filter(Boolean);
  const words = e => plain(e).map(t => t.toLowerCase());
  const usable = 'button,a,input,select,textarea,summary,label,[role],[onclick],[tabindex]', w = want.trim().toLowerCase();
  let all = [...document.querySelectorAll(/^[#.\[]/.test(want) ? want : field ? 'input,select,textarea,[contenteditable]' : '*')].filter(seen);
  if (!/^[#.\[]/.test(want)) {
    const same = all.filter(e => words(e).includes(w)); all = same.length ? same : all.filter(e => words(e).some(t => t.includes(w)));
    const top = [...document.querySelectorAll('dialog[open],[aria-modal=true]')].filter(seen).pop();
    if (top && all.some(e => top.contains(e))) all = all.filter(e => top.contains(e));
    all.sort((a, b) => b.matches(usable) - a.matches(usable) || a.innerText?.length - b.innerText?.length);
  }
  const e = all[0];
  if (!e) return {near: [...new Set([...document.querySelectorAll(field ? 'input,select,textarea' : usable)].filter(e => seen(e) && e.tagName != 'LABEL').map(e => plain(e)[0]?.slice(0, 40)).filter(Boolean))].slice(0, 12)};
  e.scrollIntoView({block: 'center', inline: 'center'}); const r = e.getBoundingClientRect();
  return {x: r.x + r.width / 2, y: r.y + r.height / 2, tag: e.tagName, kind: e.type};
}'''
FILL = r'''(value) => {
  const e = document.activeElement;
  if (e.tagName == 'SELECT') { const o = [...e.options].find(o => o.text.trim().toLowerCase() == value.toLowerCase() || o.value == value) || [...e.options].find(o => o.text.toLowerCase().includes(value.toLowerCase()));
    if (!o) return 'no choice ' + value + ', there is ' + [...e.options].map(o => o.text.trim()).slice(0, 8).join(', '); value = o.value; }
  if (e.isContentEditable) e.textContent = value;
  else Object.getOwnPropertyDescriptor(Object.getPrototypeOf(e), 'value')?.set.call(e, value);
  e.dispatchEvent(new Event('input', {bubbles: true})); e.dispatchEvent(new Event('change', {bubbles: true}));
}'''
# Faults that a program can see. A picture drawn on a canvas has to be judged by eye.
FAULTS = r'''(phone, W) => {
  const out = [], name = e => (e.labels?.[0]?.firstChild?.textContent.trim() || e.innerText || e.getAttribute('aria-label') || e.id || e.className || e.tagName).toString().trim().replace(/\s+/g, ' ').slice(0, 40);
  const seen = e => { const r = e.getBoundingClientRect(), s = getComputedStyle(e); return r.width > 1 && r.height > 1 && s.visibility != 'hidden' && s.opacity > .1 && r.bottom > 0 && r.top < innerHeight };
  const some = (list, text) => { if (list.length) out.push(text + ': ' + [...new Set(list.map(name))].slice(0, 4).join(' | ')) };
  const all = [...document.body.querySelectorAll('*')].filter(seen), hit = all.filter(e => e.matches('button,a[href],input:not([type=hidden]),select,textarea,[role=button]'));
  if (document.documentElement.scrollWidth > W + 1) some(all.filter(e => e.getBoundingClientRect().right > W + 1 && ![...e.children].some(c => c.getBoundingClientRect().right > W + 1)), 'wider than the screen');
  if (!all.some(e => e.matches('canvas,svg,img,video')) && !document.body.innerText.trim()) out.push('the page is empty');
  some(hit.filter(e => { const r = e.getBoundingClientRect(), x = r.x + r.width / 2, y = r.y + r.height / 2; if (x < 0 || y < 0 || x > W || y > innerHeight) return false;
    const t = document.elementFromPoint(x, y); return t && !e.contains(t) && !t.contains(e) && ![...(e.labels || [])].some(l => l.contains(t)) && !document.querySelector('dialog[open],[aria-modal=true]')?.contains(t); }), 'covered by something else');
  if (phone) some(hit.filter(e => { const r = e.getBoundingClientRect(); return !(e.tagName == 'A' && getComputedStyle(e).display == 'inline') && !e.matches('[type=checkbox],[type=radio]') && Math.min(r.width, r.height) < 30 }), 'too small for a finger');
  some(all.filter(e => e.matches('input:not([type=hidden]):not([type=submit]):not([type=button]),select,textarea') && !(e.labels?.length || e.getAttribute('aria-label') || e.getAttribute('aria-labelledby') || e.title || e.placeholder)), 'field without a label');
  some(all.filter(e => e.matches('img:not([alt])')), 'picture without a text');
  some(all.filter(e => { const s = getComputedStyle(e); return e.children.length == 0 && e.innerText?.trim() && s.overflowX == 'hidden' && s.textOverflow != 'ellipsis' && e.scrollWidth > e.clientWidth + 2 }), 'text is cut off');
  const rgb = c => { const m = c.match(/[\d.]+/g); return m && c.startsWith('rgb') ? m.map(Number) : null }, lum = c => { const [r, g, b] = c.map(v => (v /= 255) <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4); return .2126 * r + .7152 * g + .0722 * b };
  some(all.filter(e => { if (![...e.childNodes].some(n => n.nodeType == 3 && n.data.trim()) || e.disabled) return false; const s = getComputedStyle(e), f = rgb(s.color); let b = null;
    for (let p = e; p && !b; p = p.parentElement) { const t = getComputedStyle(p); if (t.backgroundImage != 'none' || p.matches('svg')) return false; const c = rgb(t.backgroundColor); if (c && (c[3] ?? 1) > .95) b = c; else if (c && c[3] > 0) return false }
    if (document.querySelector('canvas') && !b) return false; b ??= [255, 255, 255]; if (!f || (f[3] ?? 1) < .95) return false; const [x, y] = [lum(f.slice(0, 3)), lum(b.slice(0, 3))].sort((p, q) => q - p);
    return (x + .05) / (y + .05) < (parseFloat(s.fontSize) >= 24 || parseFloat(s.fontSize) >= 18.6 && s.fontWeight >= 700 ? 3 : 4.5) - .05 }), 'hard to read, too little contrast');
  return out;
}'''


class Failed(Exception):
    pass


class Browser:
    """Speaks the protocol of Chrome over two pipes, so that it needs no port and no library."""

    def __init__(self, program, profile, extra=()):
        flags = ['--headless', '--remote-debugging-pipe', '--no-first-run', '--no-default-browser-check', '--hide-scrollbars', '--mute-audio', '--disable-gpu',
                 '--disable-extensions', '--allow-file-access-from-files', '--autoplay-policy=no-user-gesture-required', f'--user-data-dir={profile}', *extra]
        self.log = open(Path(profile).parent / 'browser.log', 'w+')
        self.process = subprocess.Popen(['/bin/sh', '-c', 'exec "$@" 3<&0 4>&1 >/dev/null', 'sh', program, *flags, 'about:blank'],
                                        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=self.log, start_new_session=True)
        self.number, self.rest, self.events = 0, b'', []

    def read(self, until):
        """One message, or None when the time is over."""
        while b'\0' not in self.rest:
            left = until - time.monotonic()
            if left <= 0 or not select.select([self.process.stdout], [], [], left)[0]:
                return None
            data = os.read(self.process.stdout.fileno(), 1 << 20)
            if not data:
                raise Failed('the browser stopped')
            self.rest += data
        message, self.rest = self.rest.split(b'\0', 1)
        return json.loads(message)

    def call(self, method, session=None, seconds=15, **values):
        self.number += 1
        number = self.number
        try:
            self.process.stdin.write(json.dumps(dict(id=number, method=method, params=values, **(dict(sessionId=session) if session else {}))).encode() + b'\0')
            self.process.stdin.flush()
        except BrokenPipeError:
            raise Failed('the browser stopped') from None
        until = time.monotonic() + seconds
        while (message := self.read(until)) is not None:
            if message.get('id') == number:
                if 'error' in message:
                    raise Failed(f"{method}: {message['error']['message']}")
                return message['result']
            self.event(message)
        raise Failed(f'{method} took more than {seconds} seconds')

    def event(self, message):
        self.events.append(message)
        if message.get('method') == 'Page.javascriptDialogOpening':  # nobody is there to answer it
            self.number += 1
            self.process.stdin.write(json.dumps(dict(id=self.number, method='Page.handleJavaScriptDialog', params=dict(accept=True), sessionId=message.get('sessionId'))).encode() + b'\0')
            self.process.stdin.flush()

    def wait(self, seconds):
        until = time.monotonic() + seconds
        while (message := self.read(until)) is not None:
            self.event(message)

    def close(self):
        try:
            os.killpg(self.process.pid, 9)
        except (ProcessLookupError, PermissionError):
            self.process.kill()
        self.process.wait()
        self.log.close()


class Page:
    def __init__(self, browser, width, height, phone):
        self.browser, self.phone = browser, phone
        self.session = browser.session
        for name in ('Page', 'Runtime', 'Network', 'Log'):
            self.call(f'{name}.enable')
        self.call('Emulation.setDeviceMetricsOverride', width=width, height=height, deviceScaleFactor=1, mobile=phone)
        if phone:
            self.call('Emulation.setTouchEmulationEnabled', enabled=True)

    def call(self, method, **values):
        return self.browser.call(method, self.session, **values)

    def js(self, code, *values):
        found = self.call('Runtime.evaluate', expression=f"({code})({', '.join(map(json.dumps, values))})" if values or '=>' in code[:30] else code,
                          returnByValue=True, awaitPromise=True, userGesture=True)
        if 'exceptionDetails' in found:
            detail = found['exceptionDetails']
            raise Failed((detail.get('exception') or {}).get('description', detail['text']).split('\n')[0])
        return found['result'].get('value')

    def open(self, address):
        found = self.call('Page.navigate', url=address)
        if found.get('errorText'):
            raise Failed(f"{address}: {found['errorText']}")
        self.settle()

    def settle(self):
        until = time.monotonic() + 8
        while time.monotonic() < until and self.js('document.readyState') != 'complete':
            self.browser.wait(.05)
        self.browser.wait(.4)

    def key(self, name, down):
        text, code, number = KEYS.get(name) or (name, f'Key{name.upper()}' if name.isalpha() else f'Digit{name}' if name.isdigit() else '', ord(name.upper()[0]))
        self.call('Input.dispatchKeyEvent', type='keyDown' if down and text else 'rawKeyDown' if down else 'keyUp', key=' ' if name == 'Space' else name, code=code,
                  windowsVirtualKeyCode=number, **(dict(text=text) if down and text else {}))

    def click(self, want, field=False):
        found = self.js(FIND, want, field)
        if 'x' not in found:
            raise Failed(f"I see no {'field' if field else 'element'} \"{want}\". There is: {', '.join(found['near']) or 'nothing to use'}")
        place = dict(x=found['x'], y=found['y'])
        if self.phone:
            self.call('Input.dispatchTouchEvent', type='touchStart', touchPoints=[place])
            self.call('Input.dispatchTouchEvent', type='touchEnd', touchPoints=[])
        else:
            for kind in ('mouseMoved', 'mousePressed', 'mouseReleased'):
                self.call('Input.dispatchMouseEvent', type=kind, button='left', clickCount=1, **place)

    def step(self, text):
        what, _, rest = text.strip().partition(' ')
        if what == 'click':
            self.click(rest)
        elif what == 'fill' and '=' in rest:
            label, value = (part.strip() for part in rest.split('=', 1))
            self.click(label, True)
            self.browser.wait(.05)
            if said := self.js(FILL, value):
                raise Failed(said)
        elif what == 'type':
            self.call('Input.insertText', text=rest)
        elif what in ('press', 'hold') and rest:
            name, _, long = rest.partition(' ')
            self.key(name, True)
            self.browser.wait(float(long or 60) / 1000)
            self.key(name, False)
        elif what == 'wait':
            self.browser.wait(min(float(rest or 500), 20000) / 1000)
        elif what == 'scroll':
            self.js(f'scrollBy(0, {float(rest or 600)})')
        elif what == 'reload':
            self.call('Page.reload')
            self.browser.wait(.1)
            self.settle()
        elif what == 'js':
            print(f"js {rest[:60]} -> {json.dumps(self.js(rest))[:400]}")
        else:
            raise Failed(f'I do not know the step "{text}". See look.py --help')
        self.browser.wait(.25)


def browsers():
    """Every browser that may work, first the ones made for this."""
    if own := os.environ.get('FORKWING_BROWSER'):
        return [own]
    found = [p for place in PLACES for p in sorted(glob.glob(os.path.expanduser(place)), key=os.path.getmtime, reverse=True)]
    return list(dict.fromkeys([*found, *filter(None, map(shutil.which, NAMES))]))


def start(folder, works=[]):
    """A new browser with an empty profile. A strict sandbox stops the normal start, then one process without its own sandbox still works.
    works remembers what did, so that it is searched only once."""
    tried = []
    for program, extra in works or [(p, e) for p in browsers()[:4] for e in ((), ('--no-sandbox', '--single-process'))]:
        browser = Browser(program, Path(tempfile.mkdtemp(dir=folder)) / 'profile', extra)
        try:
            until = time.monotonic() + 8
            while not (pages := [t for t in browser.call('Target.getTargets')['targetInfos'] if t['type'] == 'page']):
                if time.monotonic() > until:
                    raise Failed('it opened no page')
                browser.wait(.1)
            browser.session = browser.call('Target.attachToTarget', targetId=pages[0]['targetId'], flatten=True)['sessionId']
            browser.call('Runtime.evaluate', browser.session, expression='1')
            works[:] = [(program, extra)]
            return browser
        except Failed as problem:
            tried.append(f'{Path(program).name}: {problem}')
            browser.close()
    raise SystemExit('No browser could start here' + (f" ({'; '.join(tried)})" if tried else '. I looked for Chrome, Edge, Brave, Chromium and Playwright')
                     + '. Say in your report that nobody has seen the page.')


def notes(events):
    """What went wrong while the page ran."""
    found = []
    for e in events:
        kind, p = e.get('method'), e.get('params', {})
        if kind == 'Runtime.exceptionThrown':
            d = p['exceptionDetails']
            found.append('error: ' + (d.get('exception') or {}).get('description', d['text']).split('\n')[0][:200] + f" (line {d.get('lineNumber', 0) + 1})")
        elif kind == 'Runtime.consoleAPICalled' and p['type'] == 'error':
            found.append('console error: ' + ' '.join(str(a.get('value', a.get('description', ''))) for a in p['args'])[:200])
        elif kind == 'Log.entryAdded' and p['entry']['level'] == 'error':
            found.append(f"error: {p['entry']['text'][:160]} {p['entry'].get('url', '')[-80:]}")
        elif kind == 'Page.javascriptDialogOpening':
            found.append(f"a message box said \"{p['message'][:160]}\" and got OK")
        elif kind == 'Network.requestWillBeSent' and p['request']['url'].startswith('http') and p['request']['url'].split('/')[2].split(':')[0] not in ('localhost', '127.0.0.1', '[::1]'):
            found.append('loads from the internet: ' + p['request']['url'][:120])
    return list(dict.fromkeys(found))


def sheet(browser, shots, target):
    """Join all pictures into one, so that one look is enough."""
    figures = ''.join(f'<figure><figcaption>{view} {n}</figcaption><img src=data:image/jpeg;base64,{data}></figure>' for view, pictures in shots for n, data in enumerate(pictures, 1))
    few = sum(len(pictures) for _, pictures in shots) < 3
    page = Page(browser, 1600, 1000, False)
    page.js('html => { document.open(); document.write(html); document.close() }', f'''<style>*{{margin:0}}body{{background:#777;font:600 15px sans-serif;color:#fff;
        display:flex;flex-wrap:wrap;gap:10px;padding:8px;width:1580px}}img{{display:block;height:{720 if few else 480}px}}figcaption{{padding:3px}}</style>{figures}''')
    page.browser.wait(.3)
    size = page.js('() => [document.body.scrollWidth, document.body.scrollHeight]')
    found = page.call('Page.captureScreenshot', format='png', captureBeyondViewport=True, clip=dict(x=0, y=0, width=size[0], height=size[1], scale=1))
    target.write_bytes(base64.b64decode(found['data']))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('page', help='a file or an address on this computer')
    parser.add_argument('steps', nargs='*')
    parser.add_argument('--only', choices=[v[0].lower() for v in VIEWS])
    parser.add_argument('--dark', action='store_true', help='ask the page for its dark colours')
    args = parser.parse_args()
    if os.name == 'nt':
        raise SystemExit('look.py does not run on Windows yet. Say in your report that nobody has seen the page.')
    address = args.page if '://' in args.page else Path(args.page).resolve().as_uri()
    if '://' not in args.page and not Path(args.page).is_file():
        raise SystemExit(f'There is no file {args.page}')
    # In the project, because an agent may not read pictures anywhere else. Git does not see it.
    out = Path('.look')
    out.mkdir(exist_ok=True)
    (out / '.gitignore').write_text('*\n')
    shots, bad = [], 0
    folder, browser = tempfile.mkdtemp(prefix='look-'), None
    try:
        for view, width, height, phone in VIEWS:
            if args.only and view.lower() != args.only:
                continue
            if browser:
                browser.close()
            browser = start(folder)  # nothing saved by the first view may reach the second
            pictures, faults, stopped = [], [], None
            page = Page(browser, width, height, phone)
            if args.dark:
                page.call('Emulation.setEmulatedMedia', features=[dict(name='prefers-color-scheme', value='dark')])
            try:
                page.open(address)
                for number, text in enumerate([*args.steps, 'shot'], 1):
                    try:
                        if text.strip() != 'shot':
                            page.step(text)
                            continue
                    except Failed as problem:
                        stopped = f'stopped at step {number} "{text}": {problem}'
                    pictures.append(page.call('Page.captureScreenshot', format='jpeg', quality=82)['data'])
                    faults += [f'picture {len(pictures)}: {f}' if args.steps else f for f in page.js(FAULTS, phone, width)]
                    if stopped:
                        break
            except Failed as problem:
                stopped = str(problem)
            found = [*([stopped] if stopped else []), *notes(browser.events), *faults]
            bad += len(found)
            print(f'{view} {width}x{height}: ' + ('no fault that a program can see' if not found else ''))
            for line in found[:14]:
                print(f'  - {line}')
            if pictures:
                shots.append((view, pictures))
        if shots:
            sheet(browser, shots, out / 'look.png')
    finally:
        if browser:
            browser.close()
        shutil.rmtree(folder, ignore_errors=True)  # a stopped browser may still write
    if shots:
        print(f'Now look at {out / "look.png"} with the eyes of the user: what is hard to read, covered, ugly or unclear?')
    return 1 if bad else 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Failed as problem:
        raise SystemExit(f'look.py: {problem}') from None
