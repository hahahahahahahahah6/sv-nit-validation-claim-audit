import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from sv_nit_validation_claim_audit.audit import audit, claims, evidence, prose
from sv_nit_validation_claim_audit.phrases import NITVALIDATION, NONITVALIDATION, GENERIC_NAMES

class AuditTests(unittest.TestCase):
    def test_phrases(self):
        for values, count in ((NITVALIDATION, 50), (NONITVALIDATION, 24), (GENERIC_NAMES, 24)):
            self.assertEqual(len(values), count)
            self.assertEqual(len(set(values)), count)
        for phrase in NITVALIDATION:
            self.assertEqual(claims(phrase), (True, False), phrase)
        for phrase in NONITVALIDATION:
            self.assertTrue(any(p in phrase for p in NITVALIDATION), phrase)
            self.assertEqual(claims(phrase), (False, True), phrase)
        self.assertEqual(claims('validate nit and no nit validation'), (True, True))
        self.assertEqual(claims('science fiction'), (False, False))
        self.assertEqual(claims(prose('```\nvalidate nit\n```')), (False, False))

    def test_routes_and_shadows(self):
        for source in ('from stdnum.sv.nit import validate\nvalidate(x)', 'from stdnum.sv.nit import is_valid as v\nv(x)', 'import stdnum.sv.nit as c\nc.validate(x)', 'from stdnum.sv import nit\nnit.is_valid(x)', 'import stdnum\nstdnum.sv.nit.validate(x)', 'from stdnum import sv\nsv.nit.validate(x)'):
            self.assertTrue(evidence(source), source)
        for name in GENERIC_NAMES:
            self.assertTrue(evidence('obj.' + name + '(x)'), name)
        for source in ('validate(x)', 'x.validate(x)', 'from stdnum.sv.nit import validate', 'from stdnum.sv.nit import compact\ncompact(x)', 'from stdnum.sv.nit import validate\ndef validate(x): pass\nvalidate(x)', 'import stdnum.sv.nit as c\nc = object()\nc.validate(x)', 'from stdnum.sv import dui\ndui.validate(x)'):
            self.assertFalse(evidence(source), source)

    def test_audit_and_cli(self):
        env = dict(os.environ, PYTHONPATH=str(ROOT / 'src'))
        def run(*args):
            return subprocess.run([sys.executable, '-m', 'sv_nit_validation_claim_audit', *args], env=env, capture_output=True, text=True)
        self.assertEqual(run('--version').stdout.strip(), '0.1.0')
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'README.md').write_text('validate nit')
            result = run('audit', tmp, '--json')
            self.assertEqual(result.returncode, 2)
            finding = json.loads(result.stdout)['findings'][0]
            self.assertEqual(finding['id'], 'documented-sv-nit-validation-claim-false')
            self.assertEqual(run('audit', tmp, '--fail-on', finding['id']).returncode, 1)
            self.assertEqual(run('audit', tmp, '--ignore', finding['id']).returncode, 0)
            (root / 'tests').mkdir()
            (root / 'tests/test_x.py').write_text('from stdnum.sv.nit import validate\nvalidate(x)')
            self.assertEqual(audit(root)['findings'][0]['severity'], 'MEDIUM')
            (root / 'main.py').write_text('from stdnum.sv.nit import validate\nvalidate(x)')
            self.assertEqual(run('audit', tmp).returncode, 0)
            (root / 'README.md').write_text('no nit validation')
            self.assertEqual(json.loads(run('audit', tmp, '--json').stdout)['findings'][0]['id'], 'documented-no-sv-nit-validation-claim-false')
            self.assertIn('Claim:', run('audit', tmp, '--verbose').stderr)
        self.assertEqual(run('audit', '/nonexistent/vn-nit-test').returncode, 1)

    def test_self_audit(self):
        self.assertEqual(claims(prose((ROOT / 'README.md').read_text())), (False, False))
        self.assertEqual(audit(ROOT)['findings'], [])

    @unittest.skipUnless(importlib.util.find_spec('stdnum') is not None, 'python-stdnum is not installed')
    def test_upstream_facts(self):
        from stdnum.sv import nit
        from stdnum.exceptions import InvalidChecksum, InvalidFormat, InvalidLength, InvalidComponent
        for value in ('0614-050707-104-8', '06140507071048', 'SV 0614-050707-104-8',
                      'sv06140507071048', '9614-050707-104-1', '1614-050707-104-6',
                      '0614-050707-001-1', '0614-050707-100-3', '0614-050707-101-3'):
            self.assertTrue(nit.is_valid(value), value)
        for value, exc in (('', InvalidLength), ('06140507', InvalidLength),
                           ('0614050707104', InvalidLength), ('061405070710488', InvalidLength),
                           ('0614050707104A', InvalidFormat), ('26140507071048', InvalidComponent),
                           ('0614-050707-104-0', InvalidChecksum)):
            with self.subTest(value=value):
                with self.assertRaises(exc):
                    nit.validate(value)
        for name in ('validate', 'is_valid', 'compact', 'clean', 'calc_check_digit', 'format'):
            self.assertTrue(hasattr(nit, name))
        self.assertEqual(nit.compact(' sv 0614-050707-104-8 '), '06140507071048')
        self.assertEqual(nit.calc_check_digit('0614050707104'), '8')
        self.assertEqual(nit.format('06140507071048'), '0614-050707-104-8')

if __name__ == '__main__':
    unittest.main()
