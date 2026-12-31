#!/usr/bin/env python3
"""Open a page like a person would, on a computer and a phone, and put what you see into one picture.

look.py index.html
look.py index.html "click New invoice" "fill Customer = Anna" shot "press Enter"
look.py http://localhost:3000 "press Space" "hold ArrowRight 900" shot "press p"

Every step runs in both sizes at the same time. `shot` takes a picture in between, the last one comes by itself. Steps:
  click TEXT (or a CSS selector that starts with # . or [)   fill LABEL = VALUE   type TEXT   press KEY
  drag ONE to OTHER (with the mouse, and with a finger on the phone)
  choose LABEL = ENTRY (of a list)   choose LABEL = FILE, FILE   choose LABEL = 5 pictures (makes test pictures, some upright)
  hold KEY MILLISECONDS   wait MILLISECONDS   scroll PIXELS   reload   js EXPRESSION   shot
  print (first and last page on paper, in black and white, as a printer gives them)

The last picture goes on below the first screen, for at most two more. Use disposable data. By default only alerts get OK.
It opens only pages on this computer, and it does not look into frames or new windows. It needs Python 3.9+ and
Chrome, Edge, Brave, Chromium or a browser of Playwright. It installs nothing.
"""
import argparse
import base64
import contextlib
import glob
import json
import os
from pathlib import Path
import re
import select
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
from urllib.parse import urlsplit

VIEWS = (('Computer', 1280, 800, False), ('Phone', 390, 844, True))
NAMES = ('google-chrome', 'google-chrome-stable', 'chromium', 'chromium-browser', 'microsoft-edge', 'brave-browser')
PLACES = ('~/Library/Caches/ms-playwright/chromium_headless_shell-*/*/*headless*shell', '~/.cache/ms-playwright/chromium_headless_shell-*/*/*headless*shell',
          *(f'{root}/{app}.app/Contents/MacOS/{app}' for app in ('Google Chrome', 'Microsoft Edge', 'Brave Browser', 'Chromium') for root in ('/Applications', '~/Applications')))
KEYS = dict(Space=(' ', 'Space', 32), Enter=('\r', 'Enter', 13), Escape=('', 'Escape', 27), Tab=('', 'Tab', 9), Backspace=('', 'Backspace', 8),
            ArrowLeft=('', 'ArrowLeft', 37), ArrowUp=('', 'ArrowUp', 38), ArrowRight=('', 'ArrowRight', 39), ArrowDown=('', 'ArrowDown', 40),
            Delete=('', 'Delete', 46), Home=('', 'Home', 36), End=('', 'End', 35), PageUp=('', 'PageUp', 33), PageDown=('', 'PageDown', 34))

# Draws pages of a PDF with what every Mac has. Elsewhere pdftoppm does it.
MAC = '''ObjC.import('PDFKit'); ObjC.import('AppKit'); function run(a) {
  const pages = $.PDFDocument.alloc.initWithURL($.NSURL.fileURLWithPath(a[0]));
  for (const n of a.slice(2)) { const page = pages.pageAtIndex(n - 1), box = page.boundsForBox(0).size;
    const tiff = page.thumbnailOfSizeForBox($.NSMakeSize(box.width * 1.4, box.height * 1.4), 0).TIFFRepresentation;
    $.NSBitmapImageRep.imageRepWithData(tiff).representationUsingTypeProperties($.NSBitmapImageFileTypePNG, $()).writeToFileAtomically(a[1] + '-' + n + '.png', true) } }'''

# Looks at the fields that a visit filled, just before and after a press on a button that belongs to something else. What was typed there must stay.
TYPED = r'''(() => {
  const kind = 'button,[role=button],input[type=button],input[type=submit],input[type=reset]', short = text => (text || '').trim().replace(/\s+/g, ' ').slice(0, 40);
  const name = e => short(e.innerText || e.getAttribute('aria-label') || e.value || e.title || e.id), label = e => short(e.labels?.[0]?.innerText || e.getAttribute('aria-label') || e.placeholder || e.name || e.id);
  const key = e => [e.tagName, e.id, e.name, label(e)].join('|'), alike = k => [...document.querySelectorAll('input,textarea,select')].filter(e => key(e) == k);
  // The same field again, also if the page drew a new one in its place.
  const now = t => { const all = alike(t.key), e = all.length == t.many ? all[t.nth] : null; return e?.getBoundingClientRect().width > 0 ? e : null };
  let typed = [], watch = [], pressed = '', entry = null, left = false, down = null, gone = '';
  window.lookTyped = (e, late) => { if (late) entry = e; if (e.type == 'search' || /search|find|filter/i.test(label(e) + e.id + e.name)) return;
    const all = alike(key(e)), t = {key: key(e), many: all.length, nth: all.indexOf(e), says: label(e)}, other = o => o.key != t.key || o.nth != t.nth; typed = [...typed.filter(other), t]; watch = watch.filter(other) };
  window.lookForget = () => { watch = [] };
  window.lookLeave = () => { const e = entry; entry = null; e?.dispatchEvent(new Event('change', {bubbles: true})) };
  window.lookLost = () => { const said = gone ? [`the press on "${gone}" right after typing did nothing, because the page moved this button or drew it again before the mouse was up`] : []; gone = '';
    watch = watch.filter(w => { const all = alike(w.key).filter(e => e.getBoundingClientRect().width > 0);  // a list can have more rows now, or another order
      if (!all.length || all.some(e => e.value.includes(w.value) || e.value && w.value.includes(e.value))) return true;
      typed = typed.filter(t => t != w.t); said.push(`pressing "${pressed}" took away "${short(w.value)}", which was typed in "${w.says}" and not saved yet. Is this button there for that?`) }); return said };
  // A press can already work when the mouse goes down. Then it does not matter what happens to the button.
  const early = new WeakSet(), add = EventTarget.prototype.addEventListener;
  EventTarget.prototype.addEventListener = function (type, ...rest) { if (/^(mouse|pointer)down$/.test(type) && this instanceof Element) early.add(this); return add.call(this, type, ...rest) };
  // A field tells the page about its entry when the next press leaves it. If the page then draws everything again, the press is lost.
  add.call(window, 'blur', e => { if (entry && e.target == entry) { left = true; lookLeave() } }, true);
  add.call(window, 'mousedown', e => { left = false; down = e.composedPath().some(x => x instanceof Element && !x.contains(entry) && (early.has(x) || x.onmousedown || x.onpointerdown)) ? null : e.target.closest?.(kind) }, true);
  add.call(window, 'mouseup', () => { gone = left && down ? name(down) : ''; down = null }, true);
  add.call(window, 'click', e => { const b = e.target.closest?.(kind); watch = []; if (!b) return; gone = ''; pressed = name(b);
    // A field belongs to the buttons of its form or dialog, or else of the smallest part of the page that has any. They may take the entry.
    typed = typed.filter(t => { const f = now(t); if (!f?.value) return false; let part = f.form || f.parentElement; while (part && !f.form && !part.querySelector(kind)) part = part.parentElement;
      if (part?.contains(b) || b.form && b.form == f.form || f.closest('dialog,[role=dialog]')?.contains(b) || /clear|reset|cancel|close|discard|default|empty|start over/i.test(pressed)) return false;
      watch.push({...t, t, value: f.value}); return true }) }, true) })()'''
# Finds what a person means by a text: a button, link, field or label. Exact words win, then the smallest element.
FIND = r'''(want, field, stay) => {
  const seen = e => { const r = e.getBoundingClientRect(), s = getComputedStyle(e); return r.width > 0 && r.height > 0 && s.visibility != 'hidden' && s.display != 'none' };
  const label = l => { const c = l.cloneNode(true); c.querySelectorAll('select,textarea,script,style').forEach(x => x.remove()); return c.textContent };
  const plain = e => [...[...(e.labels || [])].map(label), e.tagName == 'SELECT' ? '' : e.innerText, e.getAttribute('aria-label'), e.placeholder, e.title,
    e.type == 'submit' || e.type == 'button' ? e.value : '', e.name, e.id].filter(t => t && typeof t == 'string').map(t => t.trim().replace(/\s+/g, ' ')).filter(Boolean);
  const words = e => plain(e).map(t => t.toLowerCase());
  const usable = 'button,a,input,select,textarea,summary,label,[role],[onclick],[tabindex]', w = want.trim().toLowerCase();
  let all = [...document.querySelectorAll(/^[#.\[]/.test(want) ? want : field ? 'input,select,textarea,[contenteditable]' : '*')].filter(seen);
  if (!/^[#.\[]/.test(want)) {
    const exact = all.filter(e => words(e).includes(w)); all = exact.length ? exact : all.filter(e => words(e).some(t => t.includes(w)));
    const top = [...document.querySelectorAll('dialog[open],[aria-modal=true]')].filter(seen).pop();
    if (top && all.some(e => top.contains(e))) all = all.filter(e => top.contains(e));
    all.sort((a, b) => b.matches(usable) - a.matches(usable) || a.innerText?.length - b.innerText?.length);
  }
  const e = all[0], same = all.filter(o => o != e && o.tagName == e.tagName && !e.contains(o) && words(o)[0] == words(e)[0]).length;
  if (!e) return {near: [...new Set([...document.querySelectorAll(field ? 'input,select,textarea' : usable)].filter(e => seen(e) && e.tagName != 'LABEL').map(e => plain(e)[0]?.slice(0, 40)).filter(Boolean))].slice(0, 12)};
  if (e.disabled) return {no: 'cannot be used now, it is disabled'};
  if (!stay) e.scrollIntoView({block: 'center', inline: 'center', behavior: 'instant'}); const r = e.getBoundingClientRect(), x = r.x + r.width / 2, y = r.y + r.height / 2, t = document.elementFromPoint(x, y);
  if (t && !e.contains(t) && !t.contains(e) && !(t.matches('input') && getComputedStyle(t).opacity == 0) && ![...(e.labels || [])].some(l => l.contains(t))) return {no: 'is covered by ' + (plain(t)[0] || t.tagName).slice(0, 40)};
  return {x, y, same};
}'''
FILL = r'''(value, click) => {
  const e = document.activeElement;
  if (!e.isContentEditable && !e.matches('input,select,textarea')) return 'the field did not take the focus';
  if (['checkbox', 'radio', 'file'].includes(e.type)) return 'a ' + e.type + ' cannot be filled' + (e.type == 'file' ? '' : ', use click');
  if (e.tagName == 'SELECT') { const o = [...e.options].find(o => o.text.trim().toLowerCase() == value.toLowerCase() || o.value == value) || [...e.options].find(o => o.text.toLowerCase().includes(value.toLowerCase()));
    if (!o) return 'no choice ' + value + ', there is ' + [...e.options].map(o => o.text.trim()).slice(0, 8).join(', '); value = o.value; }
  let cut; if (e.maxLength > 0 && value.length > e.maxLength && (e.tagName == 'TEXTAREA' || ['text', 'search', 'tel', 'url', 'email', 'password'].includes(e.type))) cut = {note: `the field takes only ${value.slice(0, e.maxLength)} of ${value} and does not say so`}, value = value.slice(0, e.maxLength);
  if (e.isContentEditable) e.textContent = value;
  else Object.getOwnPropertyDescriptor(Object.getPrototypeOf(e), 'value')?.set.call(e, value);
  if (!e.isContentEditable && e.value.replace(/\r/g, '') != value && !(e.type == 'color' || e.type == 'range')) return `the field did not take "${value}"` + ({date: ', write 2026-12-24', time: ', write 18:30', number: ', write 12.5'}[e.type] || '');
  e.dispatchEvent(new Event('input', {bubbles: true}));
  const late = click && window.lookTyped && e == document.activeElement && e.tagName != 'SELECT'; if (!late) e.dispatchEvent(new Event('change', {bubbles: true}));
  if (e.isConnected && !['color', 'range'].includes(e.type) && !e.isContentEditable) window.lookTyped?.(e, late); else if (late) e.dispatchEvent(new Event('change', {bubbles: true})); return cut;
}'''
FILES = r'''want => {
  const all = [...document.querySelectorAll('input[type=file]')], w = want.toLowerCase();
  if (/^[#.\[]/.test(want)) return document.querySelector(want + '[type=file]') || document.querySelector(want + ' input[type=file]');
  const tidy = t => t.trim().replace(/\s+/g, ' ').toLowerCase(), names = e => [...(e.labels || [])].map(l => l.textContent).concat(e.getAttribute('aria-label'), e.id, e.name, e.title).filter(Boolean).map(tidy);
  return all.find(e => names(e).includes(w)) || all.find(e => names(e).some(n => n.includes(w)));
}'''
# A visible fixed layer over everything, with its own buttons or pictures, is the present screen.
LAYER = r'''() => { for (let p = document.elementFromPoint(innerWidth / 2, innerHeight / 2); p && p != document.body; p = p.parentElement) {
  const r = p.getBoundingClientRect(); if (getComputedStyle(p).position == 'fixed' && r.width >= innerWidth * .95 && r.height >= innerHeight * .95) return (p.querySelector('canvas,img,video,svg,button,a,input,[onclick],[role=button]') || p.matches('[onclick],[role=button]') || getComputedStyle(p).cursor == 'pointer') && (p.checkVisibility?.({opacityProperty: true, checkOpacity: true}) ?? true) ? p : null } return null }'''
# Faults that a program can see. A picture drawn on a canvas has to be judged by eye.
FAULTS = r'''(phone, W) => {
  const out = [], name = e => (e.labels?.[0]?.firstChild?.textContent.trim() || e.innerText || e.getAttribute('aria-label') || e.id || e.className || e.tagName).toString().trim().replace(/\s+/g, ' ').slice(0, 40);
  const seen = e => { const r = e.getBoundingClientRect(), s = getComputedStyle(e); return r.width > 1 && r.height > 1 && s.visibility != 'hidden' && r.bottom + scrollY > 0 && r.right + scrollX > 0 && (e.checkVisibility?.({opacityProperty: true, checkOpacity: true}) ?? true) };
  const some = (list, text) => { if (list.length) out.push(text + ': ' + [...new Set(list.map(name))].slice(0, 4).join(' | ')) };
  const all = [...document.body.querySelectorAll('*')].filter(seen), hit = all.filter(e => e.matches('button,a[href],input:not([type=hidden]),select,textarea,[role=button]'));
  if (document.documentElement.scrollWidth > W + 1) some(all.filter(e => e.getBoundingClientRect().right > W + 1 && ![...e.children].some(c => c.getBoundingClientRect().right > W + 1)), 'wider than the screen');
  if (!all.some(e => e.matches('canvas,svg,img,video,iframe,input,button,select,textarea')) && !document.body.innerText.trim()) out.push('the page is empty');
  const modal = [...document.querySelectorAll('dialog[open],[aria-modal=true]')].filter(seen).pop() || (LAYER)(), under = e => {
    const r = e.getBoundingClientRect(), x = r.x + r.width / 2, y = r.y + r.height / 2; if (x < 0 || y < 0 || x > innerWidth || y > innerHeight) return false;
    const t = document.elementFromPoint(x, y); return t && !e.contains(t) && !t.contains(e) && !(t.matches('input') && getComputedStyle(t).opacity == 0) && ![...(e.labels || [])].some(l => l.contains(t)) };
  const at = [document.scrollingElement, ...document.querySelectorAll('*')].filter(e => e.scrollTop || e.scrollLeft).map(e => [e, e.scrollLeft, e.scrollTop]), moved = new Set();  // a fixed bar covers only what cannot be scrolled away from it
  some(hit.filter(e => (!modal || modal.contains(e)) && under(e) && (() => { for (let p = e; p; p = p.parentElement) moved.add(p); moved.add(document.scrollingElement) })() === undefined && ['center', 'start', 'end'].every(block => (e.scrollIntoView({block, behavior: 'instant'}), under(e)))), 'covered by something else');
  for (const e of moved) { const [, left, top] = at.find(o => o[0] == e) || [e, 0, 0]; if (e.scrollLeft != left || e.scrollTop != top) e.scrollTo({left, top, behavior: 'instant'}) }
  if (phone) some(hit.filter(e => { const r = e.getBoundingClientRect(); return !(e.tagName == 'A' && getComputedStyle(e).display == 'inline') && !e.matches('[type=checkbox],[type=radio]') && Math.min(r.width, r.height) < 30 }), 'too small for a finger');
  some(all.filter(e => e.matches('input:not([type=hidden]):not([type=submit]):not([type=button]),select,textarea') && !(e.labels?.length || e.getAttribute('aria-label') || e.getAttribute('aria-labelledby') || e.title || e.placeholder)), 'field without a label');
  some(all.filter(e => e.matches('img:not([alt])')), 'picture without a text');
  some(all.filter(e => { const s = getComputedStyle(e); return e.children.length == 0 && e.innerText?.trim() && e.clientWidth && (s.overflowX == 'hidden' && s.textOverflow != 'ellipsis' && e.scrollWidth > e.clientWidth + 2 || s.overflowY == 'hidden' && s.webkitLineClamp == 'none' && e.clientHeight > 4 && e.scrollHeight > e.clientHeight + 6) }), 'text is cut off');
  const pen = Object.assign(document.createElement('canvas'), {width: 1, height: 1}).getContext('2d', {willReadFrequently: true}), known = {};
  const rgb = c => known[c] ??= (pen.clearRect(0, 0, 1, 1), pen.fillStyle = c, pen.fillRect(0, 0, 1, 1), [...pen.getImageData(0, 0, 1, 1).data].map((v, i) => i == 3 ? v / 255 : v));
  const lum = c => { const [r, g, b] = c.map(v => (v /= 255) <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4); return .2126 * r + .7152 * g + .0722 * b };
  const media = [...document.querySelectorAll('img,video,svg,canvas')];
  const base = document.createElement('i'); base.style.cssText = 'background-color:Canvas;display:none'; document.body.append(base); const paper = rgb(getComputedStyle(base).backgroundColor); base.remove();
  some(all.filter(e => { if (![...e.childNodes].some(n => n.nodeType == 3 && n.data.trim()) || e.disabled || e.closest('svg')) return false;
    const s = getComputedStyle(e), f = rgb(s.color); let b = null, a = f[3];
    for (let p = e; p; p = p.parentElement) { const t = getComputedStyle(p); a *= t.opacity; if (b) continue; if (t.backgroundImage != 'none' || t.backgroundClip == 'text') return false;
      const c = rgb(t.backgroundColor); if (c[3] > .95) b = c; else if (c[3] > 0 || t.position == 'fixed' || t.position == 'absolute') return false }
    const text = document.createRange(); text.selectNodeContents([...e.childNodes].find(n => n.nodeType == 3 && n.data.trim())); const o = text.getBoundingClientRect(); if (rgb(s.backgroundColor)[3] < .95 && media.some(m => { const q = m.getBoundingClientRect(); return q.left < o.right && q.right > o.left && q.top < o.bottom && q.bottom > o.top })) return false;
    if (a < .1 || !b && document.querySelector('canvas')) return false; b ??= paper;
    const [x, y] = [lum([0, 1, 2].map(i => f[i] * a + b[i] * (1 - a))), lum(b.slice(0, 3))].sort((p, q) => q - p), size = parseFloat(s.fontSize);
    return (x + .05) / (y + .05) < (size >= 24 || size >= 18.6 && s.fontWeight >= 700 ? 3 : 4.5) - .05 }), 'hard to read, too little contrast');
  return out;
}'''


class Failed(Exception):
    pass


class Browser:
    """Speaks the protocol of Chrome over two pipes, so that it needs no port and no library."""

    test_data = False

    def __init__(self, program, profile):
        flags = ['--headless', '--remote-debugging-pipe', '--no-first-run', '--no-default-browser-check', '--hide-scrollbars', '--mute-audio', '--use-mock-keychain', '--password-store=basic', '--disable-gpu',
                 '--disable-extensions', '--allow-file-access-from-files', '--autoplay-policy=no-user-gesture-required', f'--user-data-dir={profile}']
        self.folder = Path(profile).parent
        self.log = open(self.folder / 'browser.log', 'w+')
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
            message['accepted'] = self.test_data or message['params']['type'] == 'alert'
            self.number += 1
            self.process.stdin.write(json.dumps(dict(id=self.number, method='Page.handleJavaScriptDialog', params=dict(accept=message['accepted']), sessionId=message.get('sessionId'))).encode() + b'\0')
            self.process.stdin.flush()

    def wait(self, seconds):
        until = time.monotonic() + seconds
        while (message := self.read(until)) is not None:
            self.event(message)

    def pictures(self, many):
        files = []
        for n in range(min(many, 60)):
            wide, high = ((1600, 1200), (900, 1300), (1800, 1000), (1000, 1000))[n % 4]
            code = f'''(() => {{ const c = Object.assign(document.createElement('canvas'), {{width: {wide}, height: {high}}}), p = c.getContext('2d');
                p.fillStyle = 'hsl({n * 67 % 360} 55% {30 + n * 17 % 45}%)'; p.fillRect(0, 0, c.width, c.height); p.fillStyle = '#fff'; p.beginPath();
                p.arc(c.width / 2, c.height * .3, 120, 0, 7); p.fill(); p.font = 'bold 200px sans-serif'; p.fillText('{n + 1}', c.width / 2 - 60, c.height * .8);
                return c.toDataURL('image/jpeg', .8).split(',')[1] }})()'''
            data = self.call('Runtime.evaluate', self.session, expression=code, returnByValue=True)['result']['value']
            files.append(str(self.folder / f'picture-{n + 1}.jpg'))
            Path(files[-1]).write_bytes(base64.b64decode(data))
        return files

    def close(self):
        try:
            os.killpg(self.process.pid, 9)
        except (ProcessLookupError, PermissionError):
            self.process.kill()
        self.process.wait()
        self.log.close()


class Page:
    def __init__(self, browser, width, height, phone):
        self.browser, self.phone, self.notes, self.said, self.typed, self.next = browser, phone, [], [], False, ''
        self.session, self.colours = browser.session, []
        for name in ('Page', 'Runtime', 'Network', 'Log'):
            self.call(f'{name}.enable')
        self.call('Page.addScriptToEvaluateOnNewDocument', source=TYPED)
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
        else:
            if self.js('document.readyState') != 'complete':
                self.notes.append('still loading after 8 seconds')
        self.browser.wait(.4)

    def key(self, name, down):
        if name not in KEYS and len(name) != 1:
            raise Failed(f'I do not know this key. Use one letter or {", ".join(KEYS)}')
        text, code, number = KEYS.get(name) or (name, f'Key{name.upper()}' if name.isalpha() else f'Digit{name}' if name.isdigit() else '', ord(name.upper()[0]))
        self.call('Input.dispatchKeyEvent', type='keyDown' if down and text else 'rawKeyDown' if down else 'keyUp', key=' ' if name == 'Space' else name, code=code,
                  windowsVirtualKeyCode=number, **(dict(text=text) if down and text else {}))

    def find(self, want, field=False, stay=False):
        until = time.monotonic() + 3  # the page may still fetch its data, or a short message lies above
        while 'x' not in (found := self.js(FIND, want, field, stay)) and time.monotonic() < until:
            self.browser.wait(.2)
        if 'no' in found:
            raise Failed(f'"{want}" {found["no"]}')
        if 'x' not in found:
            raise Failed(f"I see no {'field' if field else 'element'} \"{want}\". There is: {', '.join(found['near']) or 'nothing to use'}")
        if found['same']:
            self.notes.append(f"there are {found['same'] + 1} \"{want}\", I used the first")
        return dict(x=found['x'], y=found['y'])

    def paper(self, folder):
        """The first and the last page as a printer gives them."""
        if self.colours:  # nobody prints the dark colours
            self.call('Emulation.setEmulatedMedia', features=[])
        made = base64.b64decode(self.call('Page.printToPDF', paperWidth=8.27, paperHeight=11.69, preferCSSPageSize=True)['data'])
        if self.colours:
            self.call('Emulation.setEmulatedMedia', features=self.colours)
        pages = len(re.findall(rb'/Type\s*/Page\b', made))
        folder, wanted, seen = Path(tempfile.mkdtemp(dir=folder)), sorted({1, pages}), {}
        (folder / 'x.pdf').write_bytes(made)
        for number in wanted if shutil.which('pdftoppm') else []:
            quiet('pdftoppm', '-r', '100', '-png', '-singlefile', '-f', str(number), '-l', str(number), str(folder / 'x.pdf'), str(folder / f'x-{number}'))
        if sys.platform == 'darwin' and not list(folder.glob('*.png')):
            quiet('osascript', '-l', 'JavaScript', '-e', MAC, str(folder / 'x.pdf'), str(folder / 'x'), *map(str, wanted))
        for number in wanted:
            if (picture := folder / f'x-{number}.png').is_file():
                seen[number] = base64.b64encode(picture.read_bytes()).decode()
        self.said.append(f"on paper: {pages} page{'s' * (pages != 1)}" + ('' if seen else '. No picture of it, because pdftoppm is missing here'))
        return seen

    def drag(self, one, other):
        self.find(one)
        end = self.find(other)
        start = self.find(one, stay=True)
        if not self.js('(x, y) => x > 0 && y > 0 && x < innerWidth && y < innerHeight', start['x'], start['y']):
            start = self.find(one)
            end = self.find(other, stay=True)
            if not self.js('(x, y) => x > 0 && y > 0 && x < innerWidth && y < innerHeight', end['x'], end['y']):
                raise Failed(f'"{one}" and "{other}" are not on the screen at the same time')
        way = [dict(x=start['x'] + (end['x'] - start['x']) * n / 12, y=start['y'] + (end['y'] - start['y']) * n / 12) for n in range(13)]
        if self.phone:
            if self.js("(x, y) => !!document.elementFromPoint(x, y)?.closest('[draggable=true]')", start['x'], start['y']):
                self.said.append(f'Phone: "{one}" uses draggable=true. A finger cannot be tested on that here, so this step did nothing.')
                return
            self.call('Input.dispatchTouchEvent', type='touchStart', touchPoints=[start])
        else:
            self.call('Input.dispatchMouseEvent', type='mouseMoved', **start)
            self.call('Input.dispatchMouseEvent', type='mousePressed', button='left', clickCount=1, **start)
        self.browser.wait(.3)  # some pages want a short hold first
        for place in way[1:]:
            if self.phone:
                self.call('Input.dispatchTouchEvent', type='touchMove', touchPoints=[place])
            else:
                self.call('Input.dispatchMouseEvent', type='mouseMoved', button='left', buttons=1, **place)
            self.browser.wait(.02)
        if self.phone:
            self.call('Input.dispatchTouchEvent', type='touchEnd', touchPoints=[])
        else:
            self.call('Input.dispatchMouseEvent', type='mouseReleased', button='left', clickCount=1, **end)

    def choose(self, want, names):
        if want in '#.[':
            raise Failed('say which field: choose LABEL = FILE')
        field = self.call('Runtime.evaluate', expression=f'({FILES})({json.dumps(want)})')['result']
        target = dict(objectId=field.get('objectId'))
        if not target['objectId']:  # a button that opens the choice, like for a person
            self.call('Page.setInterceptFileChooserDialog', enabled=True)
            before = len(self.browser.events)
            self.js('document.activeElement?.blur()')
            self.click(want)
            self.browser.wait(.5)
            opened = [e['params'] for e in self.browser.events[before:] if e.get('method') == 'Page.fileChooserOpened']
            if not opened and self.js('document.activeElement?.tagName') == 'SELECT':
                return self.enter(names)
            if not opened:
                raise Failed(f'"{want}" opens no choice of files and is no list')
            target = dict(backendNodeId=opened[-1]['backendNodeId'])
        number = re.fullmatch(r'(\d+) pictures?', names)
        files = self.browser.pictures(int(number[1])) if number else [str(Path(name.strip()).resolve()) for name in ([names] if Path(names).is_file() else names.split(','))]
        for file in files:
            if not Path(file).is_file():
                raise Failed(f'there is no file {file}')
        node = self.call('DOM.resolveNode', backendNodeId=target['backendNodeId'])['object'] if 'backendNodeId' in target else field
        able = self.call('Runtime.callFunctionOn', objectId=node['objectId'], functionDeclaration='function() { return [this.disabled, this.multiple] }', returnByValue=True)['result']['value']
        if able[0] or len(files) > 1 and not able[1]:
            raise Failed(f'"{want}" ' + ('is disabled' if able[0] else 'takes only one file'))
        self.call('DOM.setFileInputFiles', files=files, **target)

    def enter(self, value):
        said = self.js(FILL, value, self.next.startswith('click '))
        self.typed = True
        if isinstance(said, dict):
            self.notes.append(said['note'])
        elif said:
            raise Failed(said)

    def click(self, want, field=False):
        place = self.find(want, field)
        if self.phone:
            self.call('Input.dispatchTouchEvent', type='touchStart', touchPoints=[place])
            if self.typed:
                self.browser.wait(.1)  # both sizes stay at the same step
            self.call('Input.dispatchTouchEvent', type='touchEnd', touchPoints=[])
        else:
            for kind in ('mouseMoved', 'mousePressed', 'mouseReleased'):
                self.call('Input.dispatchMouseEvent', type=kind, button='left', clickCount=1, **place)
                if self.typed and kind == 'mousePressed':
                    self.browser.wait(.1)  # as long as a finger needs
        self.typed = False

    def step(self, text):
        what, _, rest = text.strip().partition(' ')
        where = self.js('location.href')
        if where.startswith('http') and not local(where):
            raise Failed(f'the page went to {where[:80]}. look.py clicks only on this computer')
        if what in ('type', 'press', 'hold', 'choose', 'drag'):
            self.js('() => window.lookForget?.()')
        if what in ('wait', 'scroll', 'hold') and rest:
            try:
                float(rest.split()[-1])
            except ValueError:
                raise Failed('the last word must be a number') from None
        if what == 'click':
            if self.typed:
                self.browser.wait(.25)  # a page may still react to the entry, and nobody is faster with the mouse
                if 'x' not in self.js(FIND, rest, False, False):
                    self.js('() => window.lookLeave?.()')  # perhaps the button comes when the field is left
            self.click(rest)
        elif what == 'drag' and ' to ' in rest:
            words = rest.split(' to ')
            for n in range(1, len(words)):  # a name can have "to" in it
                try:
                    self.drag(' to '.join(words[:n]).strip(), ' to '.join(words[n:]).strip())
                    break
                except Failed:
                    if n == len(words) - 1:
                        raise
        elif what == 'fill' and '=' in rest:
            label, value = (part.strip() for part in rest.split('=', 1))
            self.click(label, True)
            self.browser.wait(.05)
            self.enter(value)
        elif what == 'choose' and '=' in rest:
            self.choose(*(part.strip() for part in rest.split('=', 1)))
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
            self.js(f"scrollBy({{top: {float(rest or 600)}, behavior: 'instant'}})")
        elif what == 'reload':
            self.call('Page.reload')
            self.browser.wait(.1)
            self.settle()
        elif what == 'js':
            self.said.append(f"js {rest[:60]} -> {json.dumps(self.js(rest))[:400]}")
        else:
            raise Failed(f'I do not know the step "{text}". See look.py --help')
        self.browser.wait(.25)
        try:
            self.notes += self.js('() => window.lookLost?.() || []')
        except Failed:  # the page is just going somewhere else
            pass


def quiet(*words):
    try:
        subprocess.run(words, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=15)
    except (OSError, subprocess.TimeoutExpired):
        pass


def browsers():
    """Every browser that may work, first the ones made for this."""
    if own := os.environ.get('FORKWING_BROWSER'):
        return [own]
    found = [p for place in PLACES for p in sorted(glob.glob(os.path.expanduser(place)), key=os.path.getmtime, reverse=True)]
    return [p for p in dict.fromkeys([*found, *filter(None, map(shutil.which, NAMES))]) if os.path.isfile(p) and os.access(p, os.X_OK)]


def start(folder, works=[]):
    """Remember the first browser that works. Each visit gets a fresh profile."""
    tried = []
    for program in works or browsers()[:4]:
        browser = Browser(program, Path(tempfile.mkdtemp(dir=folder)) / 'profile')
        try:
            browser.call('Target.getTargets', seconds=15 if tried else 45)  # the first start after a boot is slow
            until = time.monotonic() + 8
            while not (pages := [t for t in browser.call('Target.getTargets')['targetInfos'] if t['type'] == 'page']):
                if time.monotonic() > until:
                    raise Failed('it opened no page')
                browser.wait(.1)
            browser.session = browser.call('Target.attachToTarget', targetId=pages[0]['targetId'], flatten=True)['sessionId']
            browser.call('Runtime.evaluate', browser.session, expression='1')
            works[:] = [program]
            return browser
        except Failed as problem:
            tried.append(f'{Path(program).name}: {problem}')
            browser.close()
    raise SystemExit('No browser could start here' + (f" ({'; '.join(tried)})" if tried else '. I looked for Chrome, Edge, Brave, Chromium and Playwright')
                     + '. Set FORKWING_BROWSER to a browser that can run here. Say that nobody has seen the page.')


def local(address):
    host = urlsplit(address).hostname or ''
    return host in ('localhost', '127.0.0.1', '::1', '0.0.0.0') or host.endswith('.localhost')


def stranger(address):
    """The folder of the program that answers there, if it was started in another project. None if it is ours or nobody can tell."""
    here, lsof = Path.cwd(), shutil.which('lsof')
    home = next((p for p in (here, *here.parents) if (p / '.git').exists()), here)
    if not lsof or urlsplit(address).scheme not in ('http', 'https'):
        return None

    def ask(*words):
        try:
            out = subprocess.run([lsof, '-nP', *words], capture_output=True, text=True, timeout=5).stdout
        except (OSError, subprocess.TimeoutExpired):
            return []
        return [line[1:] for line in out.splitlines() if line[:1] == words[-1][-1]]
    port = urlsplit(address).port or (443 if address.startswith('https') else 80)
    folders = [Path(name) for number in ask(f'-iTCP:{port}', '-sTCP:LISTEN', '-Fp') for name in ask('-a', '-p', number, '-d', 'cwd', '-Fn')]
    # Started in this project, or in a folder above it such as / for a container. One stranger is enough, since both may answer.
    return next((str(f) for f in folders if not (f in (here, *here.parents) or home in (f, *f.parents))), None)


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
            answer = 'OK' if e['accepted'] else 'Cancel'
            found.append(f"a message box said \"{p['message'][:160]}\" and got {answer}")
        elif kind == 'Network.requestWillBeSent' and p['request']['url'].startswith('http') and not local(p['request']['url']):
            found.append('loads from the internet: ' + p['request']['url'][:120])
    kinds = {}
    for line in dict.fromkeys(found):
        kinds.setdefault(line.split(':')[0], []).append(line)
    return [line for lines in kinds.values() for line in lines[:4] + [f'and {len(lines) - 4} more like this'] * (len(lines) > 4)]


def sheet(browser, shots):
    """Join all pictures into one, so that one look is enough."""
    figures = ''.join(f'<figure class={view}><figcaption>{view} {n}</figcaption><img src=data:image/jpeg;base64,{data}></figure>' for view, pictures in shots for n, data in pictures.items())
    few = sum(len(pictures) for _, pictures in shots) < 3
    page = Page(browser, 1600, 1000, False)
    page.js('html => { document.open(); document.write(html); document.close() }', f'''<style>*{{margin:0}}body{{background:#777;font:600 15px sans-serif;color:#fff;
        display:flex;flex-wrap:wrap;gap:10px;padding:8px;width:1580px}}img{{display:block;height:{720 if few else 480}px}}.Paper img{{height:auto;max-width:780px;max-height:960px;filter:grayscale(1)}}figcaption{{padding:3px}}</style>{figures}''')
    page.browser.wait(.3)
    size = page.js('() => [document.body.scrollWidth, document.body.scrollHeight]')
    found = page.call('Page.captureScreenshot', format='png', captureBeyondViewport=True, clip=dict(x=0, y=0, width=size[0], height=size[1], scale=1))
    return base64.b64decode(found['data'])


def visit(browser, view, address, args, one):
    """Do all steps in one size. What is seen goes into one."""
    _, width, height, phone = view
    pictures, faults, stopped, page, printed = one['pictures'], [], None, None, 0
    try:
        page = Page(browser, width, height, phone)
        one['said'] = page.said
        if args.dark:
            page.colours = [dict(name='prefers-color-scheme', value='dark')]
            page.call('Emulation.setEmulatedMedia', features=page.colours)
        page.open(address)

        def take():
            pictures.append(page.call('Page.captureScreenshot', format='jpeg', quality=82)['data'])

        for number, text in enumerate([*args.steps, 'shot'], 1):
            try:
                page.next = args.steps[number].strip() if number < len(args.steps) else ''
                if text.strip() == 'print':
                    if not phone or args.only:
                        printed += 1
                        one['paper'].update({f'{printed}, page {n}': data for n, data in page.paper(args.folder).items()})
                    continue
                if text.strip() != 'shot':
                    page.step(text)
                    continue
            except Failed as problem:
                stopped = f'stopped at step {number} "{text}": {problem}'
            take()
            faults += [f'picture {len(pictures)}: {f}' if args.steps else f for f in page.js(FAULTS.replace('LAYER', LAYER), phone, width)]
            if stopped:
                break
        for _ in range(2):  # the rest of a long page, like a person who scrolls
            if stopped or not page.js(f"() => {{ if (({LAYER})()) return false; const y = scrollY; scrollBy({{top: innerHeight * .9, behavior: 'instant'}}); return scrollY > y + 40 }}"):
                break
            browser.wait(.3)
            take()
    except Exception as problem:  # never end a visit without saying so
        stopped = stopped or str(problem) or type(problem).__name__
    one['found'] = [*([stopped] if stopped else []), *(page.notes if page else []), *notes(browser.events), *dict.fromkeys(faults)]


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('page', help='a file or an address on this computer')
    parser.add_argument('steps', nargs='*')
    parser.add_argument('--only', choices=[v[0].lower() for v in VIEWS])
    parser.add_argument('--other-folder', action='store_true', help='the server was started in another folder, and that is right')
    parser.add_argument('--test-data', action='store_true', help='accept dialogs with OK only on disposable test data')
    parser.add_argument('--dark', action='store_true', help='ask the page for its dark colours')
    args = parser.parse_intermixed_args()
    if os.name == 'nt':
        raise SystemExit('look.py does not run on Windows yet. Set FORKWING_BROWSER to a browser that can run here. Say that nobody has seen the page.')
    if '://' in args.page:
        address = args.page
        if not address.startswith('file:') and not local(address):
            raise SystemExit('look.py clicks and types, so it opens only pages on this computer.')
        if not args.other_folder and (folder := stranger(address)):
            raise SystemExit(f'This port belongs to a program that was started in {folder}, not to yours. Leave that one alone and start yours on a free port. If it is the right one, add --other-folder.')
    else:
        name, mark, rest = args.page.partition('?') if not Path(args.page).is_file() else (args.page, '', '')
        if not Path(name).is_file():
            raise SystemExit(f'There is no file {name}. A program with a server has to run first, then give its http://localhost address.')
        address = Path(name).resolve().as_uri() + mark + rest
    for number in (signal.SIGTERM, signal.SIGHUP):
        signal.signal(number, lambda *_: sys.exit(1))  # so that the clean-up below runs
    out = Path('.look')
    if out.is_symlink() or (out.exists() and not out.is_dir()):
        raise SystemExit('Expected a real directory at .look')
    views = [v for v in VIEWS if args.only in (None, v[0].lower())]
    folder, seen = tempfile.mkdtemp(prefix='look-'), []
    args.folder = folder
    running = []
    try:
        for view in views:
            running.append(start(folder))
            running[-1].test_data = args.test_data
            seen.append(dict(pictures=[], paper={}, found=['the visit did not end'], said=[]))
        # Both at once, because a visit is mostly waiting.
        work = [threading.Thread(target=visit, args=(browser, view, address, args, one), daemon=True) for browser, view, one in zip(running, views, seen)]
        for thread in work:
            thread.start()
        for thread in work:
            thread.join()
        shots = [(view[0], dict(enumerate(one['pictures'], 1))) for view, one in zip(views, seen) if one['pictures']] + [('Paper', one['paper']) for one in seen if one['paper']]
        halves = [any(line.startswith('stopped at step') for line in one['found']) for one in seen]
        if address.startswith('http') and any(halves) and not all(halves):
            seen[halves.index(True)]['found'].insert(1, 'both sizes use the data of the same server at the same time. Perhaps the other one did this step already, then use --only')
        for (name, width, height, _), one in zip(views, seen):
            print(*one['said'], sep='\n', end='\n' if one['said'] else '')
            print(f'{name} {width}x{height}: ' + ('no fault that a program can see' if not one['found'] else ''))
            for line in one['found']:
                print(f'  - {line}')
        if shots:
            running.append(start(folder))
            out.mkdir(exist_ok=True)
            with contextlib.suppress(FileExistsError):
                with (out / '.gitignore').open('x') as ignore:
                    ignore.write('*\n')
            data = sheet(running[-1], shots)
            picture = out / 'look.png'
            number = 1
            while True:
                try:
                    with picture.open('xb') as image:
                        image.write(data)
                    break
                except FileExistsError:
                    number += 1
                    picture = out / f'look-{number}.png'
    finally:
        for browser in running:
            browser.close()
        for _ in range(5):  # a stopped browser may still write
            shutil.rmtree(folder, ignore_errors=True)
            if not os.path.exists(folder):
                break
            time.sleep(.1)
    if shots:
        print(f'Now look at {picture} with the eyes of the user: what is hard to read, covered, ugly or unclear?')
    return 1 if any(one['found'] for one in seen) else 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Failed as problem:
        raise SystemExit(f'look.py: {problem}') from None
    except KeyboardInterrupt:
        raise SystemExit(1) from None
