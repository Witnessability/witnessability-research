"""Semantics finite-joint-group-1: declared binding groups acting inside domains.

Expected verdicts come from fixtures/MANUAL-EXPECTATIONS.md, written before the
group fixtures were evaluated. The differential test compares the checker with
the direct procedure of the claim-adjudication supplement, which enumerates
corrupted records and quotients them into orbits of the closed group.
"""
import contextlib
import copy
import io
from itertools import combinations, product
import json
from pathlib import Path
import random
import tempfile
import unittest

from witnessability_checker import cli
from witnessability_checker.analysis import check_capability, evaluate_record
from witnessability_checker.common import (Budget, ComputeLimit, InvalidCertificate,
                                           InvalidInput, Unsupported)
from witnessability_checker.context import (GROUP_SEMANTICS_VERSION, SCHEMA_VERSION,
                                            SEMANTICS_VERSION, make_pins, validate_document)
from witnessability_checker.model import parse_model
from witnessability_checker.verify import verify_ambiguity

FIXTURES = Path(__file__).resolve().parents[1] / 'fixtures'
POLICY = {'id': 'declared-model', 'version': '1', 'acknowledged_assumptions': True}
GROUP_FIXTURES = ('group-swap', 'group-trivial', 'group-anchor-diagonal',
                  'group-anchor-diagonal-one-fault', 'group-anchor-product')


def load(name):
    return json.loads((FIXTURES / name).read_text())


def document(name):
    return load(name + '.model.json')


def record_of(raw_model, key):
    """Fixture keys: the atom for one domain, else one character per domain."""
    return [key] if len(raw_model['domains']) == 1 else list(key)


def as_group(doc, generators=()):
    result = copy.deepcopy(doc)
    result['semantics_version'] = GROUP_SEMANTICS_VERSION
    result['model']['binding'] = {'generators': list(generators)}
    return result


def records(model):
    return [list(r) for r in product(*model.alphabets)]


def actions(raw_model):
    index = {d: i for i, d in enumerate(raw_model['domains'])}
    result = []
    for generator in raw_model['binding']['generators']:
        action = [{} for _ in raw_model['domains']]
        for domain, mapping in generator.items():
            action[index[domain]] = mapping
        result.append(action)
    return result


def act(action, record):
    return [move.get(atom, atom) for move, atom in zip(action, record)]


def invoke(arguments):
    stdout, stderr = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
        code = cli.main([str(FIXTURES / a) if a.endswith('.json') else a for a in arguments])
    return code, json.loads(stdout.getvalue())


def request(operation, name, key=None, certificate=None):
    argv = [operation, '--model', name + '.model.json', '--policy', 'policy.json']
    if key is None:
        return argv + ['--expected', name + '.capability.expected.json']
    argv += ['--expected', f'{name}.{key}.expected.json', '--record', f'{name}.{key}.record.json']
    return argv + (['--certificate', certificate] if certificate else [])


def certificate_from(doc, model, collision):
    record = collision['record']
    pins = make_pins(doc, model, POLICY, record)
    return record, pins, {
        'schema_version': SCHEMA_VERSION, 'semantics_version': doc['semantics_version'],
        'pins': pins, 'record': record,
        'witnesses': [{'history': h, 'honest': honest, 'fault': fault}
                      for h, honest, fault in zip(collision['histories'],
                                                  collision['honest_records'],
                                                  collision['faults'])]}


class HandDerivedExpectations(unittest.TestCase):
    def test_every_manual_expectation_holds(self):
        expectations = load('manual-expectations.json')['models']
        self.assertTrue(set(GROUP_FIXTURES) <= set(expectations))
        for name, expected in expectations.items():
            doc = document(name)
            model = validate_document(doc, Budget())
            with self.subTest(model=name):
                self.assertEqual(check_capability(model, Budget())['capability'],
                                 expected['raw_capability'])
            for key, verdict in expected['records'].items():
                with self.subTest(model=name, record=key):
                    result = evaluate_record(model, record_of(doc['model'], key), Budget())
                    self.assertEqual(result['verdict'], verdict)

    def test_saturated_supports_and_compatible_histories(self):
        model = validate_document(document('group-swap'), Budget())
        self.assertEqual(model.semantics, GROUP_SEMANTICS_VERSION)
        self.assertEqual(dict(model.joint), {
            'no-entry': (('none',),), 'to-A': (('A',), ('B',)), 'to-B': (('B',), ('A',))})
        self.assertEqual(dict(model.declared_joint), {
            'no-entry': (('none',),), 'to-A': (('A',),), 'to-B': (('B',),)})
        for key in ('A', 'B'):
            self.assertEqual(evaluate_record(model, [key], Budget())['compatible_histories'],
                             ['to-A', 'to-B'])
        model = validate_document(document('group-anchor-diagonal'), Budget())
        self.assertEqual(dict(model.joint), {'h0': (('0', '0', '0'), ('1', '1', '1')),
                                             'h1': (('1', '1', '0'), ('0', '0', '1'))})
        model = validate_document(document('group-anchor-product'), Budget())
        for history in ('h0', 'h1'):
            self.assertEqual(sorted(model.joint[history]), sorted(product('01', repeat=3)))

    def test_first_collisions_match_the_hand_derivation(self):
        expected = {
            'group-swap': {'histories': ['to-A', 'to-B'], 'record': ['A'],
                           'honest_records': [['A'], ['A']], 'faults': [[], []]},
            'group-anchor-diagonal-one-fault': {
                'histories': ['h0', 'h1'], 'record': ['1', '0', '0'],
                'honest_records': [['0', '0', '0'], ['1', '1', '0']],
                'faults': [['d1'], ['d2']]},
            'group-anchor-product': {
                'histories': ['h0', 'h1'], 'record': ['0', '0', '0'],
                'honest_records': [['0', '0', '0'], ['0', '0', '0']], 'faults': [[], []]},
        }
        for name, collision in expected.items():
            with self.subTest(model=name):
                code, report = invoke(request('check-capability', name))
                self.assertEqual(code, 0)
                self.assertEqual(report['result']['collision'], collision)


class CommandLine(unittest.TestCase):
    def test_reports_carry_the_group_semantics(self):
        cases = [(request('evaluate-record', 'group-swap', 'A'),
                  {'verdict': 'UNRESOLVED', 'compatible_histories': ['to-A', 'to-B']}),
                 (request('evaluate-record', 'group-trivial', 'A'),
                  {'verdict': 'FALSE', 'compatible_histories': ['to-A']}),
                 (request('verify-ambiguity', 'group-swap', 'A',
                          'group-swap.A.certificate.json'),
                  {'valid': True, 'record_verdict': 'UNRESOLVED', 'raw_capability': False})]
        for name in ('group-anchor-diagonal-one-fault',):
            for key in ('100', '011'):
                cases.append((request('verify-ambiguity', name, key,
                                      f'{name}.{key}.certificate.json'),
                              {'valid': True, 'record_verdict': 'UNRESOLVED',
                               'raw_capability': False}))
        for argv, result in cases:
            with self.subTest(argv=argv):
                code, report = invoke(argv)
                self.assertEqual(code, 0)
                self.assertEqual(report['versions']['semantics_version'],
                                 GROUP_SEMANTICS_VERSION)
                self.assertEqual(report['result'], result)
                self.assertEqual(report['pins'], report['expected_pins'])

    def test_capability_certificate_round_trip(self):
        for name in ('group-swap', 'group-anchor-diagonal-one-fault', 'group-anchor-product'):
            with self.subTest(model=name):
                code, report = invoke(request('check-capability', name))
                self.assertEqual(code, 0)
                certificate = report['result']['certificate']
                self.assertEqual(certificate['semantics_version'], GROUP_SEMANTICS_VERSION)
                doc = document(name)
                model = validate_document(doc, Budget())
                self.assertTrue(verify_ambiguity(model, certificate['record'], certificate,
                                                 expected_pins=certificate['pins'],
                                                 budget=Budget()))
        code, report = invoke(request('check-capability', 'group-trivial'))
        self.assertEqual((code, report['result']['capability']), (0, True))
        self.assertIsNone(report['result']['certificate'])

    def test_semantics_reported_once_versions_are_valid(self):
        doc = document('group-swap')
        doc['model']['binding']['generators'][0]['unknown'] = {'a': 'b'}
        broken = copy.deepcopy(doc)
        broken['semantics_version'] = 'finite-joint-group-2'
        for value, status, semantics in ((doc, 'invalid_input', GROUP_SEMANTICS_VERSION),
                                         (broken, 'unsupported', SEMANTICS_VERSION)):
            with self.subTest(status=status), tempfile.TemporaryDirectory() as td:
                path = Path(td) / 'model.json'
                path.write_text(json.dumps(value))
                argv = request('check-capability', 'group-swap')
                argv[2] = str(path)
                code, report = invoke(argv)
                self.assertEqual(report['status'], status)
                self.assertNotEqual(code, 0)
                self.assertEqual(report['versions']['semantics_version'], semantics)

    def test_fixture_pins_are_current(self):
        for name in GROUP_FIXTURES:
            doc = document(name)
            model = validate_document(doc, Budget())
            self.assertEqual(load(name + '.capability.expected.json'),
                             make_pins(doc, model, POLICY))
            for key in load('manual-expectations.json')['models'][name]['records']:
                with self.subTest(model=name, record=key):
                    record = load(f'{name}.{key}.record.json')
                    self.assertEqual(record, record_of(doc['model'], key))
                    self.assertEqual(load(f'{name}.{key}.expected.json'),
                                     make_pins(doc, model, POLICY, record))


class GroupProperties(unittest.TestCase):
    def test_trivial_group_reproduces_identity_results(self):
        for name in ('mixed', 'separated', 'alternative-faults'):
            identity_doc = document(name)
            group_doc = as_group(identity_doc)
            identity = validate_document(identity_doc, Budget())
            group = validate_document(group_doc, Budget())
            with self.subTest(model=name):
                self.assertEqual(dict(group.joint), dict(identity.joint))
                self.assertEqual(check_capability(group, Budget()),
                                 check_capability(identity, Budget()))
                for record in records(identity) + [['outside'] * len(identity.domains)]:
                    self.assertEqual(evaluate_record(group, record, Budget()),
                                     evaluate_record(identity, record, Budget()))
                pins = make_pins(identity_doc, identity, POLICY)
                group_pins = make_pins(group_doc, group, POLICY)
                self.assertEqual(group_pins['claim'], pins['claim'])
                self.assertNotEqual(group_pins['model'], pins['model'])
                self.assertNotEqual(group_pins['context'], pins['context'])

    def test_records_in_one_orbit_share_verdict_and_histories(self):
        for name in GROUP_FIXTURES:
            doc = document(name)
            model = validate_document(doc, Budget())
            for record in records(model):
                for action in actions(doc['model']):
                    with self.subTest(model=name, record=record):
                        self.assertEqual(evaluate_record(model, record, Budget()),
                                         evaluate_record(model, act(action, record), Budget()))

    def test_pins_bind_the_declaration_not_the_saturation(self):
        doc = document('group-swap')
        model = validate_document(doc, Budget())
        self.assertEqual(model.to_dict()['binding'], doc['model']['binding'])
        self.assertEqual(model.to_dict()['joint'], doc['model']['joint'])
        self.assertEqual(validate_document({**doc, 'model': model.to_dict()}, Budget()).pin,
                         model.pin)
        reordered = copy.deepcopy(doc)
        mapping = reordered['model']['binding']['generators'][0]['entry']
        reordered['model']['binding']['generators'][0]['entry'] = dict(
            reversed(list(mapping.items())))
        self.assertEqual(validate_document(reordered, Budget()).pin, model.pin)
        product_doc = document('group-anchor-product')
        swapped = copy.deepcopy(product_doc)
        swapped['model']['binding']['generators'].reverse()
        one, two = (validate_document(d, Budget()) for d in (product_doc, swapped))
        self.assertEqual(sorted(one.joint['h1']), sorted(two.joint['h1']))
        self.assertNotEqual(one.pin, two.pin)


class Certificates(unittest.TestCase):
    def setUp(self):
        self.doc = document('group-anchor-diagonal-one-fault')
        self.model = validate_document(self.doc, Budget())
        self.record = ['0', '1', '1']
        self.pins = load('group-anchor-diagonal-one-fault.011.expected.json')
        self.certificate = load('group-anchor-diagonal-one-fault.011.certificate.json')

    def verify(self, certificate):
        return verify_ambiguity(self.model, self.record, certificate,
                                expected_pins=self.pins, budget=Budget())

    def test_undeclared_saturated_honest_records_are_accepted(self):
        self.assertEqual([w['honest'] for w in self.certificate['witnesses']],
                         [['1', '1', '1'], ['0', '0', '1']])
        self.assertTrue(self.verify(self.certificate))

    def test_invalid_witnesses_establish_nothing(self):
        outside_exposure = copy.deepcopy(self.certificate)
        outside_exposure['witnesses'][0]['honest'] = ['0', '0', '0']
        outside_support = copy.deepcopy(self.certificate)
        outside_support['witnesses'][0].update(honest=['0', '1', '1'], fault=[])
        for certificate in (outside_exposure, outside_support):
            with self.assertRaises(InvalidCertificate):
                self.verify(certificate)

    def test_certificate_semantics_must_be_the_models(self):
        certificate = copy.deepcopy(self.certificate)
        certificate['semantics_version'] = SEMANTICS_VERSION
        with self.assertRaises(Unsupported):
            self.verify(certificate)
        identity_doc = copy.deepcopy(self.doc)
        identity_doc['semantics_version'] = SEMANTICS_VERSION
        identity_doc['model']['binding'] = 'identity'
        identity = validate_document(identity_doc, Budget())
        with self.assertRaises(Unsupported):
            verify_ambiguity(identity, self.record, self.certificate,
                             expected_pins=self.pins, budget=Budget())


class BindingValidation(unittest.TestCase):
    def model(self):
        return copy.deepcopy(document('group-swap')['model'])

    def test_malformed_bindings_are_invalid_input(self):
        swap = {'A': 'B', 'B': 'A'}
        bindings = [
            'identity', {}, {'generators': [], 'extra': True}, {'generators': {}},
            {'generators': ['entry']}, {'generators': [{}]},
            {'generators': [{'unknown': swap}]},
            {'generators': [{'entry': []}]}, {'generators': [{'entry': {}}]},
            {'generators': [{'entry': {'C': 'A', 'A': 'C'}}]},
            {'generators': [{'entry': {'A': 'C', 'C': 'A'}}]},
            {'generators': [{'entry': {'A': 'A'}}]},
            {'generators': [{'entry': {'A': 'B'}}]},
            {'generators': [{'entry': {'A': 'none', 'B': 'none'}}]},
            {'generators': [{'entry': {'A': 2, 'B': 'A'}}]},
            {'generators': [{'entry': swap}, {'entry': dict(reversed(list(swap.items())))}]},
        ]
        for binding in bindings:
            raw = self.model()
            raw['binding'] = binding
            with self.subTest(binding=binding), self.assertRaises(InvalidInput):
                parse_model(raw, Budget(), semantics=GROUP_SEMANTICS_VERSION)

    def test_identity_semantics_is_unchanged_for_object_bindings(self):
        raw = self.model()
        with self.assertRaises(InvalidInput):
            parse_model(raw, Budget())
        raw['binding'] = 'permutation'
        with self.assertRaises(Unsupported):
            parse_model(raw, Budget())
        with self.assertRaises(Unsupported):
            parse_model(self.model(), Budget(), semantics='finite-joint-group-2')

    def test_structural_limits_are_compute_limits(self):
        raw = self.model()
        raw['binding'] = {'generators': [{'entry': {'A': 'B', 'B': 'A'}} for _ in range(17)]}
        with self.assertRaises(ComputeLimit):
            parse_model(raw, Budget(), semantics=GROUP_SEMANTICS_VERSION)
        atoms = [str(i) for i in range(64)]
        cycle = {a: atoms[(i + 1) % 64] for i, a in enumerate(atoms)}
        large = {'name': 'large-orbit', 'claim': 'c', 'histories': ['f', 't'],
                 'truth': {'f': False, 't': True}, 'domains': ['a', 'b', 'c'],
                 'alphabets': [atoms] * 3, 'joint': {'f': [['0'] * 3], 't': [['1'] * 3]},
                 'faults': [[]], 'binding': {'generators': [{'a': cycle}, {'b': cycle},
                                                            {'c': cycle}]}}
        with self.assertRaisesRegex(ComputeLimit, 'saturated joint support'):
            parse_model(large, Budget(), semantics=GROUP_SEMANTICS_VERSION)


# ---------- differential comparison with the supplement's direct procedure ----------

def closure(generators, alphabets):
    """All group elements as per-domain index permutations (supplement method)."""
    identity = tuple(tuple(range(len(a))) for a in alphabets)
    group, frontier = {identity}, [identity]
    while frontier:
        found = []
        for element in frontier:
            for generator in generators:
                composed = tuple(tuple(g[e[x]] for x in range(len(e)))
                                 for g, e in zip(generator, element))
                if composed not in group:
                    group.add(composed)
                    found.append(composed)
        frontier = found
    return sorted(group)


def direct(raw_model):
    """Exposure as orbit representatives of every corrupted honest record."""
    alphabets = raw_model['alphabets']
    position = [{atom: i for i, atom in enumerate(a)} for a in alphabets]
    generators = [tuple(tuple(position[i][action[i].get(atom, atom)] for atom in a)
                        for i, a in enumerate(alphabets)) for action in actions(raw_model)]
    group = closure(generators, alphabets)

    def representative(record):
        indices = [position[i][atom] for i, atom in enumerate(record)]
        return min(tuple(g[i][x] for i, x in enumerate(indices)) for g in group)

    exposure = {}
    for history, support in raw_model['joint'].items():
        exposure[history] = set()
        for honest in support:
            for fault in raw_model['faults']:
                axes = [alphabets[i] if domain in fault else [honest[i]]
                        for i, domain in enumerate(raw_model['domains'])]
                exposure[history].update(representative(u) for u in product(*axes))
    return exposure, representative


def random_model(rng, index):
    width = rng.randint(1, 3)
    domains = [f'd{i}' for i in range(width)]
    alphabets = [[f'a{j}' for j in range(rng.choice((2, 3)))] for _ in domains]
    space = [list(r) for r in product(*alphabets)]
    histories = [f'h{i}' for i in range(rng.randint(2, 4))]
    truth = [False, True] + [rng.random() < 0.5 for _ in histories[2:]]
    rng.shuffle(truth)
    joint = {h: rng.sample(space, min(len(space), rng.randint(1, 3))) for h in histories}
    generators = []
    for _ in range(rng.randint(0, 2)):
        generator = {}
        for domain, alphabet in zip(domains, alphabets):
            image = alphabet[:]
            if rng.random() < 0.6:
                rng.shuffle(image)
            moved = {a: b for a, b in zip(alphabet, image) if a != b}
            if moved:
                generator[domain] = moved
        if generator and generator not in generators:
            generators.append(generator)
    seeds = [rng.sample(domains, rng.randint(0, width)) for _ in range(rng.randint(1, 2))]
    faults = sorted({tuple(sorted(sub)) for seed in seeds for n in range(len(seed) + 1)
                     for sub in combinations(seed, n)}, key=lambda f: (len(f), f))
    return {'schema_version': SCHEMA_VERSION, 'semantics_version': GROUP_SEMANTICS_VERSION,
            'model': {'name': f'random-{index}', 'claim': 'random binary predicate',
                      'binding': {'generators': generators}, 'histories': histories,
                      'truth': dict(zip(histories, truth)), 'domains': domains,
                      'alphabets': alphabets, 'joint': joint,
                      'faults': [list(f) for f in faults]}}


class DirectOrbitQuotient(unittest.TestCase):
    def test_checker_agrees_with_direct_orbit_quotient(self):
        rng = random.Random(20261126)
        nontrivial = 0
        for index in range(400):
            doc = random_model(rng, index)
            raw = doc['model']
            nontrivial += bool(raw['binding']['generators'])
            model = validate_document(doc, Budget())
            exposure, representative = direct(raw)
            for record in records(model):
                key = representative(record)
                compatible = [h for h in raw['histories'] if key in exposure[h]]
                values = {raw['truth'][h] for h in compatible}
                verdict = ('OUTSIDE_MODEL' if not values else 'UNRESOLVED' if len(values) == 2
                           else 'TRUE' if True in values else 'FALSE')
                with self.subTest(model=index, record=record):
                    self.assertEqual(evaluate_record(model, record, Budget()),
                                     {'verdict': verdict, 'compatible_histories': compatible})
            collide = any(exposure[f] & exposure[t] for f in raw['histories']
                          for t in raw['histories'] if not raw['truth'][f] and raw['truth'][t])
            result = check_capability(model, Budget())
            with self.subTest(model=index):
                self.assertEqual(result['capability'], not collide)
            if result['collision'] is not None:
                record, pins, certificate = certificate_from(doc, model, result['collision'])
                self.assertTrue(verify_ambiguity(model, record, certificate,
                                                 expected_pins=pins, budget=Budget()))
        self.assertGreater(nontrivial, 200)


if __name__ == '__main__':
    unittest.main()
