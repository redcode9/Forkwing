"""look.py with a real browser. Without one only the message is tested."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
LOOK = ROOT / 'skills/forkwing/scripts/look.py'
sys.path.insert(0, str(LOOK.parent))
import look  # noqa: E402

GOOD = '''<!DOCTYPE html><meta name=viewport content="width=device-width"><title>Names</title><style>button,input,select{min-height:44px;font-size:16px}</style>
<label>Name <input id=n></label><label>Size <select><option>Small<option>Large</select></label>
<button onclick="list.textContent = n.value + ' ' + document.querySelector('select').value; localStorage.x = (+localStorage.x || 0) + 1">Save</button><p id=list></p>
<script>addEventListener('keydown', e => { if (e.code == 'Space') document.title = 'held'; }); addEventListener('keyup', e => { if (e.code == 'Space') document.title += ' done' })</script>'''
BAD = '''<!DOCTYPE html><meta name=viewport content="width=device-width"><body style="background:#fff"><p style="color:#ccc">Pale words</p><input>
<button style="width:12px;height:12px;padding:0;font-size:8px">Tiny</button><div style="width:900px">Wide row</div>
<div style="position:relative"><button>Hidden</button><div style="position:absolute;inset:0;background:red"></div></div>
<img src="data:image/gif;base64,R0lGODlhAQABAAAAACw=" width=20 height=20><script>console.error('saved nothing'); alert('Hello'); missing()</script>'''


class Look(unittest.TestCase):
    def setUp(self):
        self.folder = Path(self.enterContext(tempfile.TemporaryDirectory()))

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
    def test_a_step_that_fails_says_what_is_there(self):
        run = self.run_look(GOOD, 'click Delete', '--only', 'phone')
        self.assertEqual(run.returncode, 1)
        self.assertIn('stopped at step 1 "click Delete": I see no element "Delete". ', run.stdout)
        self.assertIn('There is: Name, Size, Save', run.stdout)
        self.assertNotIn('Computer', run.stdout)

    def test_without_a_browser_it_says_so(self):
        run = self.run_look(GOOD, env={'PATH': '/usr/bin:/bin', 'HOME': str(self.folder), 'FORKWING_BROWSER': '/usr/bin/false'})
        self.assertNotEqual(run.returncode, 0)
        self.assertIn('nobody has seen the page', run.stderr)


if __name__ == '__main__':
    unittest.main()
