"""look.py with a real browser. Without one only the message is tested."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest

ROOT = Path(__file__).resolve().parents[2]
LOOK = ROOT / 'skills/forkwing/scripts/look.py'
sys.path.insert(0, str(LOOK.parent))
import look  # noqa: E402

GOOD = '''<!DOCTYPE html><meta name=viewport content="width=device-width"><title>Names</title><style>button,input,select{min-height:44px;font-size:16px}</style>
<form><input type=hidden name=title><input type=hidden name=name><input type=hidden name=id></form>
<label>Name <input id=n></label><label>Size <select><option>Small<option>Large</select></label>
<button onclick="list.textContent = n.value + ' ' + document.querySelector('select').value; localStorage.x = (+localStorage.x || 0) + 1">Save</button><p id=list></p>
<script>addEventListener('keydown', e => { if (e.code == 'Space') document.title = 'held'; }); addEventListener('keyup', e => { if (e.code == 'Space') document.title += ' done' })</script>'''
BAD = '''<!DOCTYPE html><meta name=viewport content="width=device-width"><body style="background:#fff"><p style="color:#ccc">Pale words</p><input>
<button style="width:12px;height:12px;padding:0;font-size:8px">Tiny</button><div style="width:900px">Wide row</div>
<div style="position:relative"><button>Hidden</button><div style="position:absolute;inset:0;background:red"></div></div>
<img src="data:image/gif;base64,R0lGODlhAQABAAAAACw=" width=20 height=20><script>console.error('saved nothing'); alert('Hello'); missing()</script>'''


class Look(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def run_look(self, page, *steps, **more):
        (self.folder / 'index.html').write_text(page)
        return subprocess.run([sys.executable, str(LOOK), 'index.html', *steps], cwd=self.folder, capture_output=True, text=True, timeout=110, **more)

    @unittest.skipUnless(look.browsers(), 'no browser here')
    def test_it_uses_the_page_like_a_person(self):
        run = self.run_look(GOOD, 'hold Space 100', 'fill Name = Ann', 'fill Size = Large', 'shot', 'click Save',
                            'js [list.textContent, document.title, localStorage.x]')
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        # Both sizes start with an empty storage.
        self.assertEqual(run.stdout.count('["Ann Large", "held done", "1"]'), 2)
        self.assertEqual((self.folder / '.look/look.png').read_bytes()[:4], b'\x89PNG')
        self.assertEqual((self.folder / '.look/.gitignore').read_text(), '*\n')

    @unittest.skipUnless(look.browsers(), 'no browser here')
    def test_it_names_faults(self):
        run = self.run_look(BAD)
        self.assertEqual(run.returncode, 1)
        computer, phone = run.stdout.split('Phone 390x844')
        for words in ('too little contrast: Pale words', 'field without a label', 'covered by something else: Hidden', 'picture without a text',
                      'saved nothing', 'missing is not defined', 'a message box said "Hello"'):
            self.assertIn(words, computer)
        self.assertIn('wider than the screen: Wide row', phone)
        self.assertRegex(phone, r'too small for a finger: .*Tiny')
        self.assertNotIn('wider than', computer)

    @unittest.skipUnless(look.browsers(), 'no browser here')
    def test_the_page_on_paper(self):
        page = """<!DOCTYPE html><meta name=viewport content="width=device-width"><meta http-equiv="Content-Security-Policy" content="style-src 'nonce-a'"><title>List</title>
            <style nonce=a>@page{size:A4 SIDE} button{min-height:44px;font-size:16px} p{background:#ddf;color:#000} #kept{print-color-adjust:exact} #white{color:#fff;background:#234} .row{height:500px} @media print{button{display:none} .wide{width:1500px}}</style>
            <button>Print</button><p id=lost>Mo</p><p id=kept>Tu</p><p id=white>We</p><div class=row></div><div class=row></div><div class="row WIDE"></div>
            <script>addEventListener('beforeprint', () => document.title += ' b'); addEventListener('afterprint', () => document.title += ' a')</script>"""
        after = "js [matchMedia('print').matches, innerWidth, document.querySelectorAll('[data-look-paper]').length, document.adoptedStyleSheets.length, getComputedStyle(lost).backgroundColor]"
        run = self.run_look(page.replace('SIDE', 'portrait'), 'print', after)
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        self.assertEqual(run.stdout.count('on paper: 2 pages, portrait'), 1, run.stdout)  # the phone prints nothing
        self.assertEqual(run.stdout.count('0, 0, "rgb(221, 221, 255)"]'), 2, run.stdout)
        self.assertIn('[false, 1280, ', run.stdout)
        run = self.run_look(page.replace('SIDE', 'landscape').replace('WIDE', 'wide'), '--only', 'computer', 'print')
        self.assertRegex(run.stdout, r'on paper: \d pages, landscape')
        self.assertRegex(run.stdout, r'on paper: the content is 15\d\d wide and the paper 1047, so it is cut or gets smaller')

        browser = look.start(self.folder)
        try:
            sheet = look.Page(browser, 1280, 800, False)
            sheet.open((self.folder / 'index.html').as_uri())
            sheet.js(look.PAPER, True)
            colours = sheet.js("() => ['lost', 'kept', 'white'].map(i => { const s = getComputedStyle(document.getElementById(i)); return [s.backgroundColor, s.color] })")
        finally:
            browser.close()
        none = 'rgba(0, 0, 0, 0)'
        self.assertEqual(colours, [[none, 'rgb(0, 0, 0)'], ['rgb(221, 221, 255)', 'rgb(0, 0, 0)'], [none, 'rgb(119, 119, 119)']])

    @unittest.skipUnless(look.browsers(), 'no browser here')
    def test_a_press_that_empties_another_field(self):
        page = """<!DOCTYPE html><meta name=viewport content="width=device-width"><title>Fees</title><style>button,input{min-height:44px;font-size:16px}</style><div id=app></div><script>
            let names = [], price = ''; const draw = () => { app.innerHTML = `<section><label>Name <input id=n></label><button onclick="names.push(n.value); draw()">Add</button></section>
            <section><label>Price <input id=p value="${KEPT}"></label><button onclick="price = p.value; draw()">Save price</button></section><p>${names}</p>` }; draw()</script>"""
        run = self.run_look(page.replace('KEPT', 'price'), 'fill Price = 25', 'fill Name = Mo', 'click Add', 'fill Price = 30', 'click Save price')
        self.assertEqual(run.stdout.count('pressing "Add" took away "25", which was typed in "Price" and not saved yet'), 2, run.stdout + run.stderr)
        self.assertEqual(run.stdout.count('took away'), 2, run.stdout)  # what a button sends may go away
        run = self.run_look(page.replace('KEPT', "window.p ? p.value : ''"), 'fill Price = 25', 'fill Name = Mo', 'click Add')
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)

    @unittest.skipUnless(look.browsers(), 'no browser here')
    def test_a_press_that_is_lost_after_typing(self):
        page = """<!DOCTYPE html><meta name=viewport content="width=device-width"><title>Plan</title><style>button,input{min-height:44px;font-size:16px}</style>
            <label>Title <input id=t onchange="setTimeout(draw, 20)"></label><div id=jobs></div><p id=done></p><script>
            const draw = () => { KEEP jobs.innerHTML = '<button onclick="done.textContent = `open ${t.value}`">Edit</button>' }; draw()</script>"""
        run = self.run_look(page.replace('KEEP', ''), 'fill Title = Loft', 'click Edit', 'js done.textContent', '--only', 'computer')
        self.assertIn('the press on "Edit" right after typing did nothing', run.stdout, run.stderr)
        self.assertIn('-> ""', run.stdout)
        run = self.run_look(page.replace('KEEP', "if (jobs.innerHTML) return void (jobs.style.marginTop = '300px');"), 'fill Title = Loft', 'click Edit', '--only', 'computer')
        self.assertIn('the press on "Edit" right after typing did nothing', run.stdout, run.stderr)
        run = self.run_look(page.replace('KEEP', 'if (jobs.innerHTML) return;'), 'fill Title = Loft', 'click Edit', 'js done.textContent')
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        self.assertEqual(run.stdout.count('-> "open Loft"'), 2)

    @unittest.skipUnless(look.browsers(), 'no browser here')
    def test_a_field_that_changes_for_a_good_reason(self):
        page = """<!DOCTYPE html><meta name=viewport content="width=device-width"><title>Tasks</title><style>button,input{min-height:44px;font-size:16px}</style>
            <form onsubmit="event.preventDefault(); list.textContent += task.value; task.value = ''"><label>Task <input id=task></label></form><p id=list></p>
            <form><label>Price <input id=p onchange="p.value = (+p.value).toFixed(2); more.hidden = false"></label></form><form><label>Find <input id=f></label></form><form><label>Note <input id=n></label></form>
            <button onclick="f.value = ''">Theme</button><button onclick="n.value = ''">Clear</button><button id=more hidden onclick="list.textContent += ' more'">More</button><label>Pin <input id=pin maxlength=4></label>
            <div><button id=menu onmousedown="list.textContent += ' menu'; menu.remove()">Menu</button></div>"""
        run = self.run_look(page, 'fill Task = Milk', 'press Enter', 'fill Price = 25', 'click More', 'fill Find = x', 'click Theme', 'fill Note = y', 'click Clear', 'fill Note = z', 'click Menu',
                            'js list.textContent + p.value', '--only', 'computer')
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        self.assertIn('-> "Milk more menu25.00"', run.stdout)
        run = self.run_look(page, 'fill Pin = 12345', 'js pin.value', '--only', 'computer')
        self.assertIn('the field takes only 1234 of 12345 and does not say so', run.stdout)
        self.assertIn('-> "1234"', run.stdout)

    @unittest.skipUnless(look.browsers(), 'no browser here')
    def test_a_list_that_grows_and_a_change_without_a_click(self):
        run = self.run_look("""<!DOCTYPE html><meta name=viewport content="width=device-width"><title>Lines</title><style>button,input{min-height:44px;font-size:16px}</style>
            <div id=rows></div><div><button onclick="n++; draw()">Add line</button></div><p id=o></p><script>
            let n = 2, t; const draw = () => { rows.innerHTML = '<div><label>Item <input onchange="t = Date.now()"></label><button>Remove</button></div>'.repeat(n) }; draw()</script>""",
            'fill Item = Milk', 'wait 600', 'js Date.now() - t > 500', 'click Add line', '--only', 'computer')
        self.assertIn('-> true', run.stdout, run.stderr)
        self.assertIn('pressing "Add line" took away "Milk"', run.stdout)

    @unittest.skipUnless(look.browsers(), 'no browser here')
    def test_a_step_that_fails_says_what_is_there(self):
        run = self.run_look(GOOD, 'click Delete', '--only', 'phone')
        self.assertEqual(run.returncode, 1)
        self.assertIn('stopped at step 1 "click Delete": I see no element "Delete". ', run.stdout)
        self.assertIn('There is: Name, Size, Save', run.stdout)
        self.assertNotIn('Computer', run.stdout)

    @unittest.skipUnless(look.browsers(), 'no browser here')
    def test_it_waits_a_moment_like_a_person(self):
        run = self.run_look('''<!DOCTYPE html><meta name=viewport content="width=device-width"><body><script>
            setTimeout(() => { document.body.innerHTML = '<button style="min-height:44px" onclick="document.title = 1">Open</button><div id=o style="position:fixed;inset:0;background:#fff">Saved</div>';
                setTimeout(() => o.remove(), 900) }, 1200)</script>''', 'click Open', 'js document.title')
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        self.assertEqual(run.stdout.count('-> "1"'), 2)

    @unittest.skipUnless(look.browsers(), 'no browser here')
    def test_it_says_that_both_sizes_share_a_server(self):
        class Once(BaseHTTPRequestHandler):
            pages = [b'<button style="min-height:44px">First start</button>']

            def do_GET(self):
                self.send_response(200)
                self.end_headers()
                self.wfile.write(b'<!DOCTYPE html><meta name=viewport content="width=device-width"><p>Ready</p>' + (self.pages.pop() if self.path == '/' and self.pages else b''))

            def log_message(self, *_):
                pass
        server = ThreadingHTTPServer(('127.0.0.1', 0), Once)
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        run = subprocess.run([sys.executable, str(LOOK), f'http://127.0.0.1:{server.server_port}/', 'click First start', '--other-folder'], cwd=self.folder, capture_output=True, text=True, timeout=110)
        self.assertEqual(run.stdout.count('stopped at step 1'), 1, run.stdout + run.stderr)
        self.assertEqual(run.stdout.count('both sizes use the data of the same server'), 1)

    @unittest.skipUnless(shutil.which('lsof'), 'no lsof here')
    def test_one_stranger_on_the_port_is_enough(self):
        code = "import socket, sys, time; s = socket.socket(int(sys.argv[1])); s.bind((sys.argv[2], int(sys.argv[3]))); s.listen(); print(s.getsockname()[1], flush=True); time.sleep(60)"
        port, servers = 0, []
        here = Path.cwd()
        self.addCleanup(os.chdir, here)
        for name, family, host in (('mine', socket.AF_INET, '127.0.0.1'), ('other', socket.AF_INET6, '::1')):
            (self.folder / name).mkdir()
            servers.append(subprocess.Popen([sys.executable, '-c', code, str(int(family)), host, str(port)], cwd=self.folder / name, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True))
            self.addCleanup(servers[-1].wait)
            self.addCleanup(servers[-1].kill)
            self.addCleanup(servers[-1].stdout.close)
            line = servers[-1].stdout.readline()
            if not line:
                self.skipTest('no IPv6 here')
            port = int(line)
        for name, other in (('mine', 'other'), ('other', 'mine')):
            os.chdir(self.folder / name)
            self.assertEqual(look.stranger(f'http://localhost:{port}/'), str((self.folder / other).resolve()))

    @unittest.skipUnless(shutil.which('lsof'), 'no lsof here')
    def test_it_knows_whose_program_answers(self):
        mine, other = self.folder / 'mine', self.folder / 'other'
        for folder in (mine / 'web', other):
            folder.mkdir(parents=True)
        code = "import http.server as h; s = h.HTTPServer(('127.0.0.1', 0), h.SimpleHTTPRequestHandler); print(s.server_port, flush=True); s.serve_forever()"
        with subprocess.Popen([sys.executable, '-c', code], cwd=mine / 'web', stdout=subprocess.PIPE, text=True) as server:
            self.addCleanup(server.kill)
            address = f'http://localhost:{int(server.stdout.readline())}/'
            here = Path.cwd()
            self.addCleanup(os.chdir, here)
            os.chdir(mine)
            self.assertIsNone(look.stranger(address))
            (self.folder / '.git').mkdir()  # one project with two parts
            os.chdir(other)
            self.assertIsNone(look.stranger(address))
            (self.folder / '.git').rmdir()
            self.assertEqual(look.stranger(address), str((mine / 'web').resolve()))
            run = subprocess.run([sys.executable, str(LOOK), address, 'click Buy'], cwd=other, capture_output=True, text=True, timeout=110)
            self.assertNotEqual(run.returncode, 0)
            self.assertIn('belongs to a program that was started in', run.stderr)
            self.assertFalse((other / '.look').exists())
            server.kill()
        self.assertIsNone(look.stranger(address))

    @unittest.skipUnless(look.browsers(), 'no browser here')
    def test_choose_also_takes_an_entry_of_a_list(self):
        run = self.run_look(GOOD, 'fill Name = Ann', 'choose Size = Large', 'click Save', 'js list.textContent')
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        self.assertEqual(run.stdout.count('"Ann Large"'), 2)
        run = self.run_look('<!DOCTYPE html><select id=a><option>One<option>Two</select><button onmousedown="event.preventDefault()">Send</button>', 'choose #a = Two', 'choose Send = One', '--only', 'computer')
        self.assertIn('"Send" opens no choice of files and is no list', run.stdout)
        run = self.run_look(GOOD, 'choose Size = Huge', '--only', 'phone')
        self.assertIn('no choice Huge, there is Small, Large', run.stdout)

    @unittest.skipUnless(look.browsers(), 'no browser here')
    def test_a_good_dark_page_with_a_dialog_is_not_blamed(self):
        run = self.run_look('''<!DOCTYPE html><meta name=viewport content="width=device-width"><style>:root{color-scheme:dark}button{min-height:44px}
            #o{position:fixed;inset:0}#m{position:fixed;top:40px;background:#222}</style><p>Light on dark</p><button>Behind</button>
            <div id=o><div id=m role=dialog aria-modal=true><button>Close</button></div></div>''')
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)

    @unittest.skipUnless(look.browsers(), 'no browser here')
    def test_it_reads_the_whole_page_and_all_colours(self):
        run = self.run_look('''<!DOCTYPE html><p style="color:oklch(90% 0 0)">Pale</p><p style="opacity:.2">Thin</p><div style="height:3000px"></div>
            <footer style="color:#ccc">Foot</footer><script>for (let i = 0; i < 9; i++) console.error('tick ' + i)</script>''', '--only', 'computer')
        self.assertIn('too little contrast: Pale | Thin | Foot', run.stdout)
        self.assertIn('and 5 more like this', run.stdout)

    @unittest.skipUnless(look.browsers(), 'no browser here')
    def test_a_step_that_does_nothing_is_not_silent(self):
        page = '''<!DOCTYPE html><meta name=viewport content="width=device-width"><label><input type=checkbox> I agree</label><label>Date <input type=date></label>
            <button disabled>Send</button><div style="position:relative;width:90px"><button>Buy</button><b style="position:absolute;inset:0;background:red">Ad</b></div>'''
        for step, said in (('fill I agree = yes', 'use click'), ('fill Date = 24.12.2026', 'write 2026-12-24'), ('click Send', 'is disabled'),
                           ('click Buy', 'is covered by Ad'), ('press Return', 'do not know this key'), ('wait 1s', 'must be a number')):
            with self.subTest(step):
                self.assertIn(said, self.run_look(page, '--only', 'computer', step).stdout)

    @unittest.skipUnless(look.browsers(), 'no browser here')
    def test_a_good_page_is_not_blamed_and_not_moved(self):
        picture = "data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' width='9' height='9'><rect width='9' height='9'/></svg>"
        run = self.run_look(f'''<!DOCTYPE html><meta name=viewport content="width=device-width"><style>html{{scroll-behavior:smooth}}button{{min-height:44px}}</style>
            <div style="position:relative;height:90px;color:#fff"><img alt="" src="{picture}" style="position:absolute;z-index:-1;width:300px;height:90px">Title on a picture</div>
            <nav style="position:fixed;top:0;opacity:0;pointer-events:none"><button style="width:9px">Closed</button></nav><button>Under the menu</button>
            <div style="position:relative;width:150px"><button>Choose photo</button><input type=file aria-label=Photo style="position:absolute;inset:0;opacity:0;width:150px"></div>
            <div id=chat style="height:100px;overflow:auto;position:relative"><div style="height:400px"></div><button>Old</button></div>
            <div style="position:fixed;top:250px;left:0;width:90px;height:50px;background:#eee"></div><div style="height:3000px"></div>''',
                            'shot', 'js chat.scrollTop', 'scroll 900', 'js scrollY')
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        self.assertEqual((run.stdout.count('chat.scrollTop -> 0'), run.stdout.count('scrollY -> 900')), (2, 2), run.stdout)

    @unittest.skipUnless(look.browsers(), 'no browser here')
    def test_it_drags_with_the_mouse_and_a_finger(self):
        run = self.run_look('''<!DOCTYPE html><meta name=viewport content="width=device-width"><style>div{padding:20px;margin:20px;border:1px solid}#a{touch-action:none}</style>
            <div id=a>Ann</div><div id=b>Chair</div><div draggable=true id=c>Card</div><div id=d>Done</div><p id=p></p><script>
            a.onpointerdown = e => a.setPointerCapture(e.pointerId)
            a.onpointerup = e => p.textContent += document.elementsFromPoint(e.clientX, e.clientY)[0].id + e.pointerType
            d.ondragover = e => e.preventDefault(); d.ondrop = e => { e.preventDefault(); p.textContent += ' dropped' }</script>''',
                            'drag Ann to Chair', 'js p.textContent', 'drag #c to #d', 'js p.textContent', '--only', 'computer')
        self.assertIn('-> "bmouse"', run.stdout)
        self.assertIn('-> "bmouse dropped"', run.stdout)
        run = self.run_look((self.folder / 'index.html').read_text(), 'drag Ann to Chair', 'js p.textContent', '--only', 'phone')
        self.assertIn('-> "btouch"', run.stdout)

    @unittest.skipUnless(look.browsers(), 'no browser here')
    def test_it_chooses_files_and_waits_once_for_both_sizes(self):
        page = '''<!DOCTYPE html><meta name=viewport content="width=device-width"><label style="display:block;padding:20px">Add photos<input type=file multiple hidden></label>
            <button onclick="document.querySelector('input').click()">Upload</button>
            <script>document.querySelector('input').onchange = e => document.title = [...e.target.files].map(f => f.type || f.name).join()</script>'''
        (self.folder / 'my list.csv').write_text('a')
        start = time.monotonic()
        run = self.run_look(page, 'choose Add photos = 3 pictures', 'js document.title', 'choose Upload = my list.csv', 'js document.title', 'wait 9000')
        self.assertEqual(run.stdout.count('"image/jpeg,image/jpeg,image/jpeg"'), 2, run.stdout + run.stderr)
        self.assertEqual(run.stdout.count('csv"'), 2, run.stdout)
        self.assertLess(time.monotonic() - start, 17)

    @unittest.skipUnless(look.browsers(), 'no browser here')
    def test_a_full_screen_layer_is_the_screen(self):
        page = '''<!DOCTYPE html><button style="margin:300px;min-height:44px">Below</button><div style="height:2000px"></div><div style="position:fixed;inset:0;background:#000;color:#fff">%s</div>'''
        self.assertEqual(self.run_look(page % 'The film <button style="min-height:44px">Close</button>', '--only', 'computer').returncode, 0)
        self.assertEqual(self.run_look((page % 'Tap to start').replace('inset:0', 'inset:0;cursor:pointer'), '--only', 'computer').returncode, 0)
        self.assertIn('covered by something else: Below', self.run_look(page % 'Loading', '--only', 'computer').stdout)

    @unittest.skipUnless(look.browsers(), 'no browser here')
    def test_a_visit_that_breaks_is_no_clean_page(self):
        run = self.run_look(GOOD, 'hold a inf')
        self.assertEqual((run.returncode, run.stdout.count('no fault'), run.stderr), (1, 0, ''), run.stdout)

    @unittest.skipUnless(look.browsers(), 'no browser here')
    def test_it_takes_the_right_field_and_only_what_it_accepts(self):
        page = '''<!DOCTYPE html><label>Profile photo<input type=file onchange="document.title = 'profile'"></label><label>Photo<input type=file onchange="document.title = files[0].name"></label>
            <label>Old<input type=file disabled></label>'''
        (self.folder / 'Smith, Ann.csv').write_text('a')
        self.assertIn('-> "Smith, Ann.csv"', self.run_look(page, '--only', 'computer', 'choose Photo = Smith, Ann.csv', 'js document.title').stdout)
        self.assertIn('takes only one file', self.run_look(page, '--only', 'computer', 'choose Photo = 2 pictures').stdout)
        page = '''<!DOCTYPE html><input type=file hidden id=f onchange="document.title += 'x'"><button onclick="f.click()">Avatar</button><button>Invoice</button>'''
        run = self.run_look(page, '--only', 'computer', 'choose Avatar = Smith, Ann.csv', 'js document.title', 'choose Invoice = Smith, Ann.csv')
        self.assertIn('-> "x"', run.stdout)
        self.assertIn('"Invoice" opens no choice of files', run.stdout)

    @unittest.skipUnless(look.browsers(), 'no browser here')
    def test_it_refuses_a_disabled_field(self):
        page = '<!DOCTYPE html><label>Old<input type=file disabled></label>'
        self.assertIn('is disabled', self.run_look(page, '--only', 'computer', 'choose Old = 1 picture').stdout)

    def test_it_never_uses_a_live_site(self):
        run = subprocess.run([sys.executable, str(LOOK), 'https://example.com'], cwd=self.folder, capture_output=True, text=True, timeout=20)
        self.assertIn('only pages on this computer', run.stderr)

    def test_a_licence_file_is_no_browser(self):
        for path in look.browsers():
            self.assertNotIn('LICENSE', path)

    def test_without_a_browser_it_says_so(self):
        run = self.run_look(GOOD, env={'PATH': '/usr/bin:/bin', 'HOME': str(self.folder), 'FORKWING_BROWSER': '/usr/bin/false'})
        self.assertNotEqual(run.returncode, 0)
        self.assertIn('nobody has seen the page', run.stderr)


if __name__ == '__main__':
    unittest.main()
