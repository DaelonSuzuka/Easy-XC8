import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace

from skip import apply_skip_rules


class SkipRulesTest(unittest.TestCase):
    def check_selection(self, patterns, sources, expected_skipped):
        with TemporaryDirectory() as directory:
            project = SimpleNamespace(build_dir=directory)
            env = SimpleNamespace(skip_rules=patterns)
            kept = apply_skip_rules(project, env, sources)
            report = Path(directory, 'skipped_files.txt').read_text().splitlines()
        self.assertEqual(report, expected_skipped)
        self.assertEqual(kept, [s for s in sources if s not in expected_skipped])

    def test_project_relative_and_single_level(self):
        self.check_selection(
            ['src/uart*.c', 'src/dac.c'],
            ['src/uart.c', 'src/lib/uart1.c', 'other/src/dac.c', 'src/uart2.c',
             'src/dac.c', 'src/dacXc', 'src/UART.c', 'src/uart.c.old'],
            ['src/uart.c', 'src/uart2.c', 'src/dac.c'],
        )

    def test_recursive_and_overlapping_patterns(self):
        self.check_selection(
            ['src/shell/**', 'src/**/uart[1-5].c'],
            ['src/uart5.c', 'src/shell/a/uart1.c', 'src/usb/uart6.c',
             'src/shell.c', 'src/a/b/uart2.c', 'src/shell/main.c'],
            ['src/uart5.c', 'src/shell/a/uart1.c', 'src/a/b/uart2.c', 'src/shell/main.c'],
        )

    def test_host_tests_always_excluded(self):
        self.check_selection([], ['a_test.c', 'src/test.c', 'src/os/b_test.c'],
                             ['a_test.c', 'src/os/b_test.c'])
