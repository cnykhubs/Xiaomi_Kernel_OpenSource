import importlib.util
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location('init_coverage', Path(__file__).resolve().parents[1] / 'audit-init-module-coverage.py')
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

class InitCoverage(unittest.TestCase):
    def test_commands_comments_events_and_duplicate(self):
        text = '''# insmod /wrong.ko
on early-init
    exec u:r:vendor_modprobe:s0 -- /vendor/bin/modprobe -a -d /vendor/lib/modules foo foo bar.ko
on boot
    insmod /vendor/lib/modules/exfat.ko # comment
'''
        rows = list(mod.requests(text))
        self.assertEqual([x[3] for x in rows], ['foo.ko', 'foo.ko', 'bar.ko', 'exfat.ko'])
        self.assertEqual(rows[-1][1:3], ('on boot', 'insmod'))
        self.assertEqual(rows[0][0], 3)

    def test_unrecognized_forms_are_not_interpreted(self):
        self.assertEqual(list(mod.requests('on boot\n  exec -- /vendor/bin/modprobe foo\n')), [])

if __name__ == '__main__':
    unittest.main()
