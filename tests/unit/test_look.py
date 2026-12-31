"""No browser process in these tests."""
import contextlib
import io
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

from skills.forkwing.scripts import look


class Look(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(folder.name)
        Path('index.html').touch()

    def test_denied_start(self):
        with patch.object(look, 'browsers', return_value=['denied']), patch.object(look, 'Browser') as browser:
            browser.return_value.call.side_effect = look.Failed('denied')
            with self.assertRaises(SystemExit) as end:
                look.start('.')
            self.assertEqual(browser.call_count, 1)
            self.assertNotIn('--no-sandbox', str(browser.call_args))
            self.assertIn('FORKWING_BROWSER', str(end.exception))

    def test_only_the_first_browser_gets_more_time(self):
        with patch.object(look, 'browsers', return_value=['cold', 'next']), patch.object(look, 'Browser') as browser:
            browser.return_value.call.side_effect = look.Failed('slow')
            self.assertRaises(SystemExit, look.start, '.')
            self.assertEqual([call.kwargs['seconds'] for call in browser.return_value.call.call_args_list], [45, 15])

    def test_keep_every_file_and_print_the_new_path(self):
        out = Path('.look')
        out.mkdir()
        (out / '.gitignore').write_text('mine')
        (out / 'look.png').write_text('old')
        (out / 'look-2.png').symlink_to('look.png')

        def visit(browser, view, address, args, one):
            one.update(pictures=['shot'], found=[])

        output = io.StringIO()
        with patch.object(sys, 'argv', ['look.py', 'index.html', '--only', 'phone']), \
                patch.object(look, 'start', return_value=Mock()), patch.object(look, 'visit', visit), \
                patch.object(look, 'sheet', return_value=b'new'), contextlib.redirect_stdout(output):
            self.assertEqual(look.main(), 0)
        self.assertEqual((out / 'look.png').read_text(), 'old')
        self.assertEqual((out / '.gitignore').read_text(), 'mine')
        self.assertIn('.look/look-3.png', output.getvalue())
        self.assertEqual((out / 'look-3.png').read_text(), 'new')

    def test_decline_confirmation_by_default(self):
        browser = look.Browser.__new__(look.Browser)
        browser.process, browser.events, browser.number = Mock(), [], 0
        browser.event(dict(method='Page.javascriptDialogOpening', params=dict(type='confirm', message='Delete?')))
        self.assertIn(b'"accept": false', browser.process.stdin.write.call_args.args[0])
        self.assertIn('Cancel', look.notes(browser.events)[0])

        browser.test_data = True
        browser.event(dict(method='Page.javascriptDialogOpening', params=dict(type='confirm', message='Test?')))
        self.assertIn(b'"accept": true', browser.process.stdin.write.call_args.args[0])
        self.assertIn('OK', look.notes(browser.events)[1])
