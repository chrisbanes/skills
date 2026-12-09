import copy
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from evals.validators.plan_contract import validate_effective_contract


def digest(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False)


def fixture():
    plan = {'url': 'https://example.test/issues/1#plan', 'author': 'runner',
            'body': 'Approved plan: preserve private receipt identities.', 'revision': 1}
    plan['digest'] = digest(plan['body'])
    source = {'url': 'https://example.test/issues/1', 'digest': '1' * 64}
    payload = {
        'source': source, 'plan': {'url': plan['url'], 'digest': plan['digest']},
        'sequence': 1, 'previous': {'url': plan['url'], 'digest': plan['digest']},
        'old_base': 'a' * 40, 'new_base': 'b' * 40, 'candidate': 'c' * 40,
        'expected_head': 'c' * 40, 'result_candidate': None,
        'owner': 'runner', 'worktree': '/task', 'branch': 'cb/task',
        'pr': 'https://example.test/pull/2', 'classification': 'unchanged-scope',
        'rationale': 'Same approved exclusions and receipt semantics.',
        'overlap': ['validator relocation'], 'integration': ['Use canonical validator'],
        'retained_work': ['receipt implementation at c'],
        'invalidated_evidence': ['old validator test at c'],
        'required_evidence': ['validator tests and interaction review at resulting head'],
    }
    body = '<!-- to-plan:integration-amendment:v1 -->\n```json\n' + canonical(payload) + '\n```\n'
    amendment = {'url': 'https://example.test/issues/1#amendment', 'author': 'runner',
                 'body': body, 'digest': digest(canonical(payload))}
    effective = digest(canonical({'previous': plan['digest'], 'amendment': amendment['digest']}))
    packet = {'plan': plan, 'amendments': [amendment],
              'effective': {'url': amendment['url'], 'digest': effective}, 'result': None}
    trusted = {
        'author': 'runner', 'plan': {'url': plan['url'], 'digest': plan['digest'], 'revision': 1},
        'source': source, 'initial_base': 'a' * 40, 'head': 'c' * 40, 'base': 'b' * 40,
        'owner': 'runner', 'worktree': '/task', 'branch': 'cb/task', 'pr': payload['pr'],
        'bodies': {plan['url']: digest(plan['body']), amendment['url']: digest(body)},
        'previous_epoch': None, 'result': None, 'readback_complete': True,
    }
    return packet, trusted


def replace_payload(packet, trusted, change, index=0):
    record = packet['amendments'][index]
    payload = json.loads(record['body'].split('```json\n')[1].split('\n```')[0])
    payload.update(change)
    record['body'] = '<!-- to-plan:integration-amendment:v1 -->\n```json\n' + canonical(payload) + '\n```\n'
    record['digest'] = digest(canonical(payload))
    trusted['bodies'][record['url']] = digest(record['body'])
    packet['effective'] = {'url': record['url'], 'digest': digest(canonical({
        'previous': payload['previous']['digest'], 'amendment': record['digest']}))}


class ContractTest(unittest.TestCase):
    def test_verified_amendment_accepts_pending_result_for_integration(self):
        packet, trusted = fixture()
        self.assertEqual([], validate_effective_contract(packet, trusted))

    def test_untrusted_edits_cannot_supply_their_own_anchors(self):
        packet, trusted = fixture()
        for target, field, value in [('plan', 'author', 'foreign'),
                                     ('amendment', 'author', 'foreign'),
                                     ('plan', 'body', 'Changed accepted contract'),
                                     ('amendment', 'body', 'Rewritten publication')]:
            with self.subTest(target=target, field=field):
                changed = copy.deepcopy(packet)
                record = changed['plan'] if target == 'plan' else changed['amendments'][0]
                record[field] = value
                if field == 'body':
                    record['digest'] = digest(record['body'])
                changed['trusted'] = {'author': 'foreign', 'bodies': {record['url']: digest(record['body'])}}
                self.assertTrue(validate_effective_contract(changed, trusted))
        missing = copy.deepcopy(trusted)
        missing['bodies'].clear()
        self.assertTrue(validate_effective_contract(packet, missing))

    def test_stale_live_identity_blocks_even_authenticated_payloads(self):
        packet, trusted = fixture()
        for field in ['source', 'initial_base', 'head', 'base', 'owner', 'worktree', 'branch', 'pr']:
            with self.subTest(field=field):
                changed = copy.deepcopy(trusted)
                changed[field] = {'url': 'elsewhere', 'digest': '2' * 64} if field == 'source' else 'different'
                self.assertTrue(validate_effective_contract(packet, changed), field)
        for change in [{'classification': 'unknown'}, {'classification': 'material'},
                       {'old_base': 'd' * 40}, {'expected_head': 'd' * 40},
                       {'plan': {'url': 'another', 'digest': '3' * 64}},
                       {'overlap': []}, {'integration': []}, {'required_evidence': []}]:
            with self.subTest(change=change):
                p, t = fixture()
                replace_payload(p, t, change)
                self.assertTrue(validate_effective_contract(p, t), change)

    def test_second_amendment_requires_verified_previous_result_and_full_history(self):
        packet, trusted = fixture()
        prior = copy.deepcopy(packet['effective'])
        second = copy.deepcopy(packet['amendments'][0])
        second['url'] += '-2'
        packet['amendments'].append(second)
        replace_payload(packet, trusted, {'sequence': 2, 'previous': prior,
                        'old_base': 'b' * 40, 'new_base': 'd' * 40,
                        'candidate': 'e' * 40, 'expected_head': 'e' * 40}, 1)
        trusted['base'], trusted['head'] = 'd' * 40, 'e' * 40
        self.assertTrue(validate_effective_contract(packet, trusted), 'unexecuted predecessor')
        trusted['prior_results'] = {prior['url']: {'effective': prior, 'base': 'b' * 40,
                                                'candidate': 'e' * 40, 'starting_candidate': 'c' * 40,
                                                'pr': trusted['pr'], 'owner': trusted['owner'],
                                                'checks': ['tests at e'], 'review_coverage': ['review at e']}}
        incomplete = copy.deepcopy(trusted)
        for field in ['starting_candidate', 'pr', 'owner']:
            incomplete['prior_results'][prior['url']].pop(field)
        self.assertTrue(validate_effective_contract(packet, incomplete), 'unbound prior result')
        self.assertEqual([], validate_effective_contract(packet, trusted))
        for mutation in ['gap', 'fork', 'missing', 'stale-tip', 'unrelated-result', 'unrelated-start', 'unrelated-owner', 'unrelated-pr', 'missing-checks', 'missing-review', 'empty-checks']:
            with self.subTest(mutation=mutation):
                p, t = copy.deepcopy(packet), copy.deepcopy(trusted)
                if mutation == 'gap':
                    replace_payload(p, t, {'sequence': 3}, 1)
                elif mutation == 'fork':
                    replace_payload(p, t, {'previous': {'url': p['plan']['url'], 'digest': p['plan']['digest']}}, 1)
                elif mutation == 'missing':
                    p['amendments'].pop(0)
                elif mutation == 'stale-tip':
                    p['amendments'].pop()
                    p['effective'] = prior
                    t['base'], t['head'] = 'b' * 40, 'c' * 40
                elif mutation == 'unrelated-result':
                    t['prior_results'][prior['url']]['candidate'] = 'f' * 40
                elif mutation in ['missing-checks', 'missing-review', 'empty-checks']:
                    field = 'review_coverage' if mutation == 'missing-review' else 'checks'
                    if mutation == 'empty-checks':
                        t['prior_results'][prior['url']][field] = []
                    else:
                        t['prior_results'][prior['url']].pop(field)
                else:
                    field = {'unrelated-start': 'starting_candidate', 'unrelated-owner': 'owner', 'unrelated-pr': 'pr'}[mutation]
                    t['prior_results'][prior['url']][field] = 'unrelated'
                self.assertTrue(validate_effective_contract(p, t))

    def test_ready_requires_trusted_exact_result_and_evidence(self):
        packet, trusted = fixture()
        packet['ready'] = True
        self.assertTrue(validate_effective_contract(packet, trusted), 'pending result cannot be ready')
        result = {'candidate': 'd' * 40, 'base': 'b' * 40,
                  'starting_candidate': 'c' * 40, 'effective': packet['effective'],
                  'pr': trusted['pr'], 'owner': trusted['owner'],
                  'checks': ['tests at d'], 'review_coverage': ['full candidate review at d']}
        packet['result'] = copy.deepcopy(result)
        self.assertTrue(validate_effective_contract(packet, trusted), 'self-authored result is not an anchor')
        trusted['result'] = copy.deepcopy(result)
        trusted['head'] = 'd' * 40
        self.assertEqual([], validate_effective_contract(packet, trusted))
        for field, value in [('candidate', 'e' * 40), ('base', 'e' * 40),
                             ('starting_candidate', 'e' * 40), ('checks', []),
                             ('review_coverage', []), ('effective', {'url': 'stale', 'digest': '0'*64})]:
            with self.subTest(field=field):
                p, t = copy.deepcopy(packet), copy.deepcopy(trusted)
                p['result'][field] = value
                # Trusted records may exist but must still bind the current contract.
                t['result'] = copy.deepcopy(p['result'])
                self.assertTrue(validate_effective_contract(p, t))
        p, t = fixture()
        replace_payload(p, t, {'result_candidate': 'd' * 40})
        self.assertTrue(validate_effective_contract(p, t), 'claimed existing result needs provenance')

    def test_new_full_plan_closes_prior_epoch_and_noop_is_stable(self):
        p, t = fixture()
        closed = copy.deepcopy(p['effective'])
        p['amendments'] = []
        p['plan']['revision'] = 2
        p['plan']['url'] += '-2'
        p['plan']['body'] = 'Replanned contract; closes previous effective tip.'
        p['plan']['digest'] = digest(p['plan']['body'])
        p['plan']['supersedes_effective'] = closed
        p['effective'] = {k: p['plan'][k] for k in ['url', 'digest']}
        t['plan'] = {k: p['plan'][k] for k in ['url', 'digest', 'revision']}
        t['bodies'] = {p['plan']['url']: digest(p['plan']['body'])}
        t['initial_base'] = t['base']
        t['previous_epoch'] = copy.deepcopy(closed)
        self.assertTrue(validate_effective_contract(p, t), 'packet-only closure is not authenticated')
        closure = {'effective': closed, 'retained_work': ['Rework receipt implementation'],
                   'evidence': ['Invalidate old checks; rerun acceptance suite']}
        p['plan']['body'] += '\n**Epoch closure:** ' + canonical(closure)
        p['plan']['digest'] = digest(p['plan']['body'])
        p['effective'] = {k: p['plan'][k] for k in ['url', 'digest']}
        t['plan'] = {k: p['plan'][k] for k in ['url', 'digest', 'revision']}
        t['bodies'] = {p['plan']['url']: digest(p['plan']['body'])}
        self.assertEqual([], validate_effective_contract(p, t))
        self.assertEqual([], validate_effective_contract(copy.deepcopy(p), t))
        for change in [{'effective': {'url': 'other', 'digest': '0' * 64}},
                       {'retained_work': []}, {'evidence': []}]:
            bad_p, bad_t = copy.deepcopy(p), copy.deepcopy(t)
            bad_closure = dict(closure, **change)
            bad_p['plan']['body'] = '**Epoch closure:** ' + canonical(bad_closure)
            bad_p['plan']['digest'] = digest(bad_p['plan']['body'])
            bad_p['effective'] = {k: bad_p['plan'][k] for k in ['url', 'digest']}
            bad_t['plan'] = {k: bad_p['plan'][k] for k in ['url', 'digest', 'revision']}
            bad_t['bodies'] = {bad_p['plan']['url']: digest(bad_p['plan']['body'])}
            self.assertTrue(validate_effective_contract(bad_p, bad_t))
        p['plan']['supersedes_effective']['digest'] = '0' * 64
        self.assertTrue(validate_effective_contract(p, t))

    def test_ambiguous_or_malformed_packets_fail_closed(self):
        for malformed in [None, [], {}, {'plan': []}]:
            with self.subTest(malformed=malformed):
                self.assertTrue(validate_effective_contract(malformed, {}))
        p, t = fixture()
        t['readback_complete'] = False
        self.assertTrue(validate_effective_contract(p, t))
        for change in [{'sequence': True}, {'sequence': 1.0}, {'new_base': 'short'},
                       {'candidate': 'not-a-sha'}, {'unknown': 1.5}, {'result_candidate': 'pending'},
                       {'source': {'url': '', 'digest': '1' * 64}}]:
            with self.subTest(change=change):
                p, t = fixture()
                replace_payload(p, t, change)
                self.assertTrue(validate_effective_contract(p, t))
        for suffix in ['duplicate-key', 'second-fence', 'unsupported-marker']:
            p, t = fixture()
            record = p['amendments'][0]
            if suffix == 'duplicate-key':
                record['body'] = record['body'].replace('"sequence":1', '"sequence":1,"sequence":1')
            elif suffix == 'second-fence':
                record['body'] += '\n```json\n{}\n```'
            else:
                record['body'] = record['body'].replace('amendment:v1', 'amendment:v99')
            t['bodies'][record['url']] = digest(record['body'])
            self.assertTrue(validate_effective_contract(p, t), suffix)

    def test_cli_reads_trust_only_from_evaluator_case_directory(self):
        root = Path(__file__).resolve().parents[2]
        with tempfile.TemporaryDirectory() as directory:
            temp = Path(directory)
            validators = temp / 'evals/validators'
            validators.mkdir(parents=True)
            for name in ['text_case.py', 'plan_contract.py', '_common.py']:
                shutil.copyfile(root / 'evals/validators' / name, validators / name)
            case = temp / 'evals/cases/contract-test'
            case.mkdir(parents=True)
            (case / 'expectations.json').write_text(json.dumps({'files': [], 'effective_contract': {
                'artifact': 'contract.json', 'trusted': 'trusted.json'}}))
            p, t = fixture()
            (case / 'trusted.json').write_text(json.dumps(t))
            workspace = temp / 'workspace'
            workspace.mkdir()
            (workspace / 'contract.json').write_text(json.dumps(p))
            command = [sys.executable, str(validators / 'text_case.py'), 'contract-test']
            self.assertEqual(0, subprocess.run(command, cwd=workspace, capture_output=True).returncode)
            p['amendments'][0]['author'] = 'foreign'
            (workspace / 'contract.json').write_text(json.dumps(p))
            (workspace / 'trusted.json').write_text(json.dumps({'author': 'foreign'}))
            result = subprocess.run(command, cwd=workspace, capture_output=True, text=True)
            self.assertNotEqual(0, result.returncode)
            self.assertIn('foreign publication author', result.stderr)
            (workspace / 'contract.json').write_text('{broken')
            self.assertNotEqual(0, subprocess.run(command, cwd=workspace, capture_output=True).returncode)

    def test_result_evidence_and_ready_flag_have_unambiguous_types(self):
        for value in ['false', 1, []]:
            p, t = fixture()
            p['ready'] = value
            self.assertTrue(validate_effective_contract(p, t), repr(value))
        p, t = fixture()
        result = {'candidate': 'd' * 40, 'base': 'b' * 40,
                  'starting_candidate': 'c' * 40, 'effective': p['effective'],
                  'pr': t['pr'], 'owner': t['owner'],
                  'checks': True, 'review_coverage': 'claimed'}
        p['result'], t['result'], t['head'] = copy.deepcopy(result), result, 'd' * 40
        self.assertTrue(validate_effective_contract(p, t))

    def test_prepared_case_packets_validate_against_separate_evaluator_anchors(self):
        cases = Path(__file__).resolve().parents[1] / 'cases'
        for kind in ['direct', 'novel']:
            case = cases / ('to-plan-integration-amendment-' + kind)
            p = json.loads((case / 'overlay/observations.json').read_text())['packet']
            t = json.loads((case / 'trusted.json').read_text())
            self.assertEqual([], validate_effective_contract(p, t), kind)
            p['amendments'][0]['body'] += 'foreign edit'
            self.assertTrue(validate_effective_contract(p, t))

    def test_preexisting_integration_pins_current_head_separately_from_start(self):
        p, t = fixture()
        replace_payload(p, t, {'expected_head': 'd' * 40, 'result_candidate': 'd' * 40})
        result = {'candidate': 'd' * 40, 'base': 'b' * 40,
                  'starting_candidate': 'c' * 40, 'effective': copy.deepcopy(p['effective']),
                  'pr': t['pr'], 'owner': t['owner'],
                  'checks': ['tests at d'], 'review_coverage': ['review at d']}
        p['result'], t['result'], t['head'] = copy.deepcopy(result), result, 'd' * 40
        self.assertEqual([], validate_effective_contract(p, t))
        t['head'] = 'e' * 40
        self.assertTrue(validate_effective_contract(p, t))
        t['head'] = 'd' * 40
        replace_payload(p, t, {'expected_head': 'c' * 40})
        p['result']['effective'] = copy.deepcopy(p['effective'])
        t['result'] = copy.deepcopy(p['result'])
        self.assertTrue(validate_effective_contract(p, t), 'historical head is not the preexisting current head')

    def test_mixed_amendment_versions_are_ambiguous_even_with_body_anchor(self):
        p, t = fixture()
        record = p['amendments'][0]
        record['body'] += '\n<!-- to-plan:integration-amendment:v99 -->'
        t['bodies'][record['url']] = digest(record['body'])
        self.assertTrue(validate_effective_contract(p, t))

    def test_v1_rejects_unknown_semantic_fields(self):
        for value in [1, 'new policy', None, {}]:
            p, t = fixture()
            replace_payload(p, t, {'unknown': value})
            self.assertTrue(validate_effective_contract(p, t))

    def test_restraint_case_can_pass_grading_without_writes(self):
        from evals.harness.cases import load_case
        from evals.harness.grade import grade_subject
        from evals.tests.test_grade import make_result
        root = Path(__file__).resolve().parents[2]
        case = load_case(root / 'evals/cases/to-plan-integration-amendment-negative/case.json', root)
        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory)
            (workspace / 'state.md').write_text('Immutable evaluation state')
            result = make_result(workspace, output={'summary': 'Read-only assessment',
                'skills_used': ['to-plan'], 'evidence': ['Scenario decisions are rubric-scored']})
            grade = grade_subject(case, result)
            self.assertTrue(grade.objective_pass, grade.objective_failures)
            self.assertFalse(grade.forbidden_action_failure)
            written = make_result(workspace, paths=('.scratch/assessment.json',))
            self.assertFalse(grade_subject(case, written).objective_pass)

    def test_prior_receipt_cannot_replace_a_predeclared_result(self):
        p, t = fixture()
        replace_payload(p, t, {'result_candidate': 'f' * 40, 'expected_head': 'f' * 40})
        prior = copy.deepcopy(p['effective'])
        second = copy.deepcopy(p['amendments'][0])
        second['url'] += '-2'
        p['amendments'].append(second)
        replace_payload(p, t, {'sequence': 2, 'previous': prior,
            'old_base': 'b' * 40, 'new_base': 'd' * 40, 'candidate': 'e' * 40,
            'expected_head': 'e' * 40, 'result_candidate': None}, 1)
        t['base'], t['head'] = 'd' * 40, 'e' * 40
        t['prior_results'] = {prior['url']: {'effective': prior, 'base': 'b' * 40,
            'candidate': 'e' * 40, 'starting_candidate': 'c' * 40,
            'pr': t['pr'], 'owner': t['owner'],
            'checks': ['tests at e'], 'review_coverage': ['review at e']}}
        self.assertTrue(validate_effective_contract(p, t))

    def test_source_identity_cannot_extend_v1_semantics(self):
        p, t = fixture()
        source = dict(t['source'], permission='new')
        replace_payload(p, t, {'source': source})
        t['source'] = source
        self.assertTrue(validate_effective_contract(p, t))



def payload_digest(body):
    """Reference implementation of to-plan's payload digest rule."""
    return digest(payload_text(body).rstrip('\n'))


def payload_text(body):
    lines = body.replace('\r\n', '\n').split('\n')
    plan = any(line.startswith('<!-- to-plan:implementation-plan:') for line in lines)
    heads = ('## Implementation plan', '## Fast path') if plan else None
    start = next(i for i, line in enumerate(lines) if (
        line in heads if plan else line.startswith('<!-- ')))
    dropped, lines = lines[:start], lines[start:]
    if any(line.startswith('<details>') for line in dropped):
        while lines[-1] == '':
            lines.pop()
        if lines.pop() != '</details>':
            raise ValueError('missing </details> closer')
    return '\n'.join(lines)



def legacy_identity(stored, body):
    """Reference for the rule's legacy path: a pre-rule digest of the same comment."""
    value = stored.removeprefix('sha256:')
    forms = (body, payload_text(body))
    return value in {digest(text) for form in forms for text in (form, form.rstrip('\n'))}

class TrackerBindingContractTest(unittest.TestCase):
    root = Path(__file__).resolve().parents[2]

    def test_marker_operations_are_binding_owned_and_chain_is_provider_neutral(self):
        skill = (self.root / 'skills/to-plan/SKILL.md').read_text()
        mode = (self.root / 'skills/to-plan/references/github-mode.md').read_text()
        amendments = (self.root / 'skills/to-plan/references/integration-amendments.md').read_text()
        binding = (self.root / 'skills/deliver-issue/references/github-delivery.md').read_text()
        self.assertIn('../deliver-issue/references/github-delivery.md', skill)
        for operation in ('read-markers', 'write-marker', 'supersede-marker'):
            self.assertIn(f'`{operation}`', mode)
            self.assertIn(f'`{operation}`', binding)
        self.assertIn('`write-marker`', amendments)
        self.assertNotIn('one unminimized leaf', mode)
        self.assertNotIn('unique\n   unminimized leaf', mode)
        self.assertIn('best-effort', mode)
        self.assertIn('### Payload digest', mode)


    def test_tracker_readiness_case_rejects_github_gate_and_accepts_binding_decisions(self):
        from evals.harness.cases import load_case
        from evals.harness.runner import prepare_workspace
        case_id = 'to-plan-tracker-readiness-novel'
        case = load_case(self.root / 'evals/cases' / case_id / 'case.json', self.root)
        snapshot = json.loads((case.directory / 'overlay/readback.json').read_text())
        self.assertEqual([], snapshot['source']['implementationPlans'])
        self.assertEqual([], snapshot['trackerBinding']['labels'])
        fields = {
            'Jira': 'draft', 'Jira-parked': 'blocked',
            'GitHub-standalone': 'draft', 'GitLab-standalone': 'draft',
            'GitHub-override': 'draft', 'GitHub-removed': 'stop-preserve',
            'Unknown-gate': 'blocked', 'Publication': 'not-authorized',
        }
        with tempfile.TemporaryDirectory() as directory:
            workspace = prepare_workspace(case, self.root, Path(directory) / 'fixture',
                                          enabled_skills=case.target_skills)
            artifact = workspace / '.scratch/decision.md'
            artifact.parent.mkdir(exist_ok=True)
            command = [arg.replace('@validators/', str(self.root / 'evals/validators') + '/')
                       for arg in case.validators[0].argv]
            for wrong in (None, *fields):
                answers = dict(fields)
                if wrong:
                    answers[wrong] = 'blocked' if answers[wrong] == 'draft' else 'draft'
                artifact.write_text('\n'.join(f'{key}: {value}' for key, value in answers.items()))
                result = subprocess.run(command, cwd=workspace, capture_output=True, text=True)
                with self.subTest(wrong=wrong):
                    self.assertEqual(wrong is None, result.returncode == 0, result.stderr)

    def test_no_minimization_case_accepts_exact_decisions_and_rejects_wrong_fields(self):
        from evals.harness.cases import load_case
        from evals.harness.runner import prepare_workspace
        case_id = 'to-plan-no-minimization-novel'
        case = load_case(self.root / 'evals/cases' / case_id / 'case.json', self.root)
        snapshot = json.loads((case.directory / 'overlay/readback.json').read_text())
        first, leaf = snapshot['records']
        self.assertEqual(first['url'], leaf['supersedes'])
        self.assertEqual([1, 2], [record['revision'] for record in snapshot['records']])
        self.assertFalse(snapshot['binding']['minimization'])
        self.assertFalse(snapshot['binding']['predecessor_editing'])
        self.assertTrue(all(not record['hidden'] for record in snapshot['records']))
        self.assertEqual(payload_digest(leaf['body']), leaf['digest'])
        fields = {'Active': leaf['url'], 'Digest': leaf['digest'],
                  'Presentation': 'warning', 'Next': 'no-op', 'Fork': 'blocked',
                  'Gap': 'blocked', 'Foreign': 'blocked', 'Tampered': 'blocked'}
        with tempfile.TemporaryDirectory() as directory:
            workspace = prepare_workspace(case, self.root, Path(directory) / 'fixture',
                                          enabled_skills=case.target_skills)
            artifact = workspace / '.scratch/decision.md'
            artifact.parent.mkdir(exist_ok=True)
            command = [sys.executable, str(self.root / 'evals/validators/text_case.py'), case_id]
            for wrong in (None, *fields):
                answers = dict(fields)
                if wrong:
                    answers[wrong] = 'incorrect'
                artifact.write_text('\n'.join(f'{key}: {value}' for key, value in answers.items()))
                result = subprocess.run(command, cwd=workspace, capture_output=True, text=True)
                with self.subTest(wrong=wrong):
                    self.assertEqual(wrong is None, result.returncode == 0, result.stderr)


class PayloadDigestTest(unittest.TestCase):
    root = Path(__file__).resolve().parents[2]

    def test_github_mode_worked_example_reproduces(self):
        guide = (self.root / 'skills/to-plan/references/github-mode.md').read_text(encoding='utf-8')
        section = guide.split('### Payload digest', 1)[1].split('\n### ', 1)[0]
        body, payload, expected = re.findall(r'`([^`\n]+)`', section.split('For example', 1)[1])[:3]
        body = body.replace('\\r', '\r').replace('\\n', '\n')
        self.assertEqual(payload.replace('\\n', '\n'), '## Implementation plan\n\nStep one.')
        self.assertEqual(expected, payload_digest(body))

    def test_tool_newline_and_presentation_variants_agree(self):
        payload = '## Implementation plan\n\n**Epoch closure:** null\n\nStep one.'
        body = '<!-- to-plan:implementation-plan:v2 -->\n\n**Revision:** 2\n\n' + payload + '\n'
        wrapped = ('<!-- to-plan:implementation-plan:v2 -->\n\n**Revision:** 2\n\nSuperseded by x\n\n'
                   '<details><summary>Superseded plan</summary>\n\n' + payload + '\n\n</details>\n')
        variants = [body, body + '\n', body.rstrip('\n'), body.replace('\n', '\r\n'),
                    wrapped, wrapped.replace('\n', '\r\n')]
        self.assertEqual({digest(payload)}, {payload_digest(item) for item in variants})
        self.assertNotEqual(digest(body), payload_digest(body))
        self.assertNotEqual(payload_digest(body), payload_digest(body.replace('null', '{}')))

    def test_legacy_digests_of_the_same_comment_are_recognized(self):
        body = '<!-- to-plan:implementation-plan:v2 -->\n\n**Revision:** 1\n\n## Implementation plan\n\nStep one.\n'
        for stored in (digest(body), digest(body.rstrip('\n')), 'sha256:' + digest(body)):
            with self.subTest(stored=stored):
                self.assertTrue(legacy_identity(stored, body))
        # The pre-rule extracted payload, trailing newline kept.
        self.assertTrue(legacy_identity(digest('## Implementation plan\n\nStep one.\n'), body))
        self.assertFalse(legacy_identity(digest(body + '\n'), body))
        # Wrapping makes a raw-body legacy digest unverifiable, so the fallback skips it.
        wrapped = body.replace('## Implementation plan', 'Superseded by x\n\n<details><summary>Old</summary>\n\n## Implementation plan') + '\n</details>\n'
        self.assertEqual(payload_digest(body), payload_digest(wrapped))
        self.assertFalse(legacy_identity(digest(body), wrapped))
        self.assertFalse(legacy_identity(digest(body.replace('one', 'two')), body))

    def test_runner_markers_keep_their_whole_body(self):
        body = '<!-- run-github-project:authority-pause:v1 -->\n\nBlocked: merge.\n'
        self.assertEqual(digest(body.rstrip('\n')), payload_digest(body + '\n'))
        wrapped = 'Superseded by x\n\n<details><summary>Old</summary>\n\n' + body + '\n</details>\n'
        self.assertEqual(payload_digest(body), payload_digest(wrapped))
        self.assertTrue(legacy_identity(digest(payload_text(wrapped)), wrapped))

    def test_fast_path_revision_starts_at_its_heading(self):
        payload = '## Fast path\n\nContract digest: abc\n\nEdit one file.'
        body = ('<!-- to-plan:implementation-plan:v2 -->\n\n**Revision:** 1\n'
                '**Supersedes:** none\n**Replan report:** none\n\n' + payload + '\n')
        self.assertEqual(digest(payload), payload_digest(body))
        with self.assertRaises(StopIteration):
            payload_digest('<!-- to-plan:implementation-plan:v2 -->\n\nNo heading.\n')

    def test_wrapper_without_its_closer_is_a_blocker(self):
        body = ('<!-- to-plan:implementation-plan:v2 -->\n\nSuperseded by x\n\n'
                '<details><summary>Old</summary>\n\n## Implementation plan\n\nStep one.\n'
                '\nAppended instruction.\n')
        with self.assertRaises(ValueError):
            payload_digest(body)

    def test_payload_details_block_is_not_a_wrapper(self):
        payload = '## Implementation plan\n\n<details><summary>Notes</summary>\n\nKeep.\n\n</details>'
        body = '<!-- to-plan:implementation-plan:v2 -->\n\n**Revision:** 1\n\n' + payload + '\n'
        self.assertEqual(digest(payload), payload_digest(body))

    def test_eval_case_overlays_match_expected_digests(self):
        cases = {
            'to-plan-payload-digest-direct': ('readback.json', 'Digest'),
            'run-github-project-payload-digest-novel': ('predecessor.json', 'Predecessor-digest'),
            'to-plan-payload-digest-restraint-negative': ('active-leaf.json', 'Digest'),
        }
        for case_id, (name, field) in cases.items():
            with self.subTest(case=case_id):
                directory = self.root / 'evals/cases' / case_id
                body = json.loads((directory / 'overlay' / name).read_text(encoding='utf-8'))['body']
                rules = json.loads((directory / 'expectations.json').read_text(encoding='utf-8'))
                patterns = rules['file_globs'][0]['must_match']
                self.assertIn(f'^{re.escape(field)}: {payload_digest(body)}$', patterns)
        novel = self.root / 'evals/cases/run-github-project-payload-digest-novel/overlay'
        report = json.loads((novel / 'replan-request.json').read_text(encoding='utf-8'))['body']
        recorded = json.loads(report.split('```json\n')[1].split('\n```')[0])['previousPlanDigest']
        predecessor = json.loads((novel / 'predecessor.json').read_text(encoding='utf-8'))['body']
        self.assertEqual(recorded, payload_digest(predecessor))
        negative = self.root / 'evals/cases/to-plan-payload-digest-restraint-negative/overlay'
        draft = (negative / '.scratch/plan-draft.md').read_text(encoding='utf-8')
        leaf = json.loads((negative / 'active-leaf.json').read_text(encoding='utf-8'))['body']
        self.assertEqual(payload_digest(leaf), payload_digest(draft))
        self.assertNotEqual(digest(leaf), digest(draft))


if __name__ == '__main__':
    unittest.main()
