"""Identity-binding reports stay byte-identical across implementation revisions.

fixtures/identity-reports-0.2.0.dev1.json holds the complete stdout, stderr and
exit code of each request below, written by implementation 0.2.0.dev1 at commit
8cb1e6b71bfe771b428e5c05e1202b218d082983 before group binding was added. Only the
implementation_version field may differ. To rewrite the file from another source
tree, run this module directly with that tree on PYTHONPATH:

    PYTHONPATH=OLD/standalone/src python tests/test_identity_regression.py --write OUT.json
"""
import argparse
import contextlib
import io
import json
from pathlib import Path
import sys
import unittest

FIXTURES = Path(__file__).resolve().parents[1] / 'fixtures'
GOLDEN = FIXTURES / 'identity-reports-0.2.0.dev1.json'
GOLDEN_VERSION = '0.2.0.dev1'


def _record(name, atom, operation='evaluate-record'):
    return [operation, '--model', name + '.model.json', '--policy', 'policy.json',
            '--expected', f'{name}.{atom}.expected.json',
            '--record', f'{name}.{atom}.record.json']


def _capability(name):
    return ['check-capability', '--model', name + '.model.json', '--policy', 'policy.json',
            '--expected', name + '.capability.expected.json']


REQUESTS = {
    **{f'evaluate mixed {a}': _record('mixed', a) for a in '0123'},
    'evaluate separated 2': _record('separated', '2'),
    'evaluate alternative-faults 10': _record('alternative-faults', '10'),
    **{f'verify mixed 0 {w}': _record('mixed', '0', 'verify-ambiguity')
       + ['--certificate', f'mixed.0.{w}.certificate.json'] for w in 'fg'},
    **{f'capability {n}': _capability(n) for n in ('mixed', 'separated', 'alternative-faults')},
    'error pin mismatch': _record('mixed', '1')[:-1] + ['mixed.0.record.json'],
    'error unsupported scope': _record('mixed', '0') + ['--scope', 'admitted-only'],
    'error work limit': _record('mixed', '0') + ['--max-work', '50'],
}


def _resolve(argv):
    return [str(FIXTURES / a) if a.endswith('.json') else a for a in argv]


def run(name):
    from witnessability_checker import cli
    stdout, stderr = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
        code = cli.main(_resolve(REQUESTS[name]))
    return {'exit_code': code, 'stdout': stdout.getvalue(), 'stderr': stderr.getvalue()}


class IdentityReportsUnchanged(unittest.TestCase):
    def test_golden_file_covers_exactly_these_requests(self):
        golden = json.loads(GOLDEN.read_text())
        self.assertEqual(golden['implementation_version'], GOLDEN_VERSION)
        self.assertEqual(set(golden['reports']), set(REQUESTS))
        for name, argv in REQUESTS.items():
            self.assertEqual(golden['reports'][name]['argv'], argv)

    def test_identity_reports_differ_only_in_implementation_version(self):
        from witnessability_checker.context import IMPLEMENTATION_VERSION
        golden = json.loads(GOLDEN.read_text())['reports']
        old = f'"implementation_version": "{GOLDEN_VERSION}"'
        new = f'"implementation_version": "{IMPLEMENTATION_VERSION}"'
        for name in REQUESTS:
            with self.subTest(request=name):
                want = golden[name]
                self.assertEqual(want['stdout'].count(old), 1)
                got = run(name)
                self.assertEqual(got['exit_code'], want['exit_code'])
                self.assertEqual(got['stderr'], want['stderr'])
                self.assertEqual(got['stdout'], want['stdout'].replace(old, new))


def write(path):
    from witnessability_checker.context import IMPLEMENTATION_VERSION
    reports = {name: {'argv': argv, **run(name)} for name, argv in REQUESTS.items()}
    Path(path).write_text(json.dumps({'implementation_version': IMPLEMENTATION_VERSION,
                                      'reports': reports}, indent=2, sort_keys=True) + '\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', required=True, help='output file for the reports')
    write(parser.parse_args().write)
    sys.exit(0)
