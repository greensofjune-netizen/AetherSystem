from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import jwt
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from aether_api import access_guard
from aether_api.api import live
from aether_api.db_models import Base


def test_rd_api_routes_are_account_scoped_and_auditable(tmp_path, monkeypatch):
    engine = create_engine(
        f"sqlite:///{tmp_path / 'rd-api.db'}",
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(engine)
    sessions = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    def override_db():
        with sessions() as session:
            yield session

    live.app.dependency_overrides[live.get_db] = override_db
    client = TestClient(live.app, client=('127.0.0.1', 12345))
    try:
        assert client.post('/api/auth/register', json={
            'name': 'R&D Owner',
            'email': 'rd@example.test',
            'password': 'correct-horse-battery',
        }).status_code == 201

        monkeypatch.setenv('ENVIRONMENT', 'development')
        monkeypatch.delenv('AETHER_LOCAL_CLEANUP_PREVIEW', raising=False)
        assert client.get('/api/local/cleanup-preview').status_code == 403
        monkeypatch.setenv('AETHER_LOCAL_CLEANUP_PREVIEW', 'true')
        monkeypatch.setattr(live, 'temporary_files_preview', lambda: {'status': 'available', 'actionsExecuted': False})
        preview = client.get('/api/local/cleanup-preview')
        assert preview.status_code == 200
        assert preview.headers['cache-control'] == 'no-store'
        assert preview.json()['actionsExecuted'] is False
        remote_client = TestClient(live.app, client=('192.0.2.1', 12345))
        remote_client.cookies.update(client.cookies)
        assert remote_client.get('/api/local/cleanup-preview').status_code == 403
        assert TestClient(live.app, client=('127.0.0.1', 12345)).get('/api/local/cleanup-preview').status_code == 401
        monkeypatch.setenv('ENVIRONMENT', 'preview')
        assert client.get('/api/local/cleanup-preview').status_code == 403

        monkeypatch.delenv('AETHER_LOCAL_SECURITY_TOOLS', raising=False)
        monkeypatch.setenv('ENVIRONMENT', 'development')
        assert client.get('/api/local/security-snapshot').status_code == 403
        monkeypatch.setenv('AETHER_LOCAL_SECURITY_TOOLS', 'true')
        monkeypatch.setattr(live, 'defender_snapshot', lambda: {'status': 'available', 'actionsExecuted': False})
        snapshot = client.get('/api/local/security-snapshot')
        assert snapshot.status_code == 200
        assert snapshot.headers['cache-control'] == 'no-store'
        assert snapshot.json()['actionsExecuted'] is False
        remote_client = TestClient(live.app, client=('192.0.2.1', 12345))
        remote_client.cookies.update(client.cookies)
        assert remote_client.get('/api/local/security-snapshot').status_code == 403
        assert TestClient(live.app, client=('127.0.0.1', 12345)).get('/api/local/security-snapshot').status_code == 401
        monkeypatch.setenv('ENVIRONMENT', 'preview')
        assert client.get('/api/local/security-snapshot').status_code == 403

        monkeypatch.delenv('AETHER_LOCAL_DEVICE_TOOLS', raising=False)
        assert client.get('/api/local/device-inventory').status_code == 403
        monkeypatch.setenv('AETHER_LOCAL_DEVICE_TOOLS', 'true')
        monkeypatch.setenv('ENVIRONMENT', 'development')
        monkeypatch.setattr(live, 'device_inventory', lambda: {'devices': [], 'actionsExecuted': False})
        assert client.get('/api/local/device-inventory').json()['actionsExecuted'] is False
        remote_client = TestClient(live.app, client=('192.0.2.1', 12345))
        remote_client.cookies.update(client.cookies)
        assert remote_client.get('/api/local/device-inventory').status_code == 403
        monkeypatch.setenv('ENVIRONMENT', 'preview')
        assert client.get('/api/local/device-inventory').status_code == 403
        monkeypatch.delenv('ENVIRONMENT')

        scout = client.post('/api/operator/scout', json={'scope': 'baseline'})
        assert scout.status_code == 200
        assert scout.json()['tool'] == 'scout'
        assert scout.json()['executedMutations'] is False

        observer = client.post('/api/operator/observe', json={'snapshot': {'api': 'healthy'}})
        assert observer.status_code == 200
        assert observer.json()['actionsExecuted'] is False

        reporter = client.post('/api/operator/report', json={
            'title': 'Aether evidence report',
            'observations': [observer.json()],
            'verified': False,
        })
        assert reporter.status_code == 200
        assert reporter.json()['status'] == 'UNVERIFIED'

        forged_report = client.post('/api/operator/report', json={
            'title': 'Unsubstantiated claim',
            'observations': [],
            'verified': True,
        })
        assert forged_report.status_code == 422

        matrix = client.get('/api/operator/approval-matrix')
        assert matrix.status_code == 200
        actions = {item['action'] for item in matrix.json()['humanApprovalRequired']}
        assert {'cloud_deployment', 'credential_change', 'delete_or_restore'} <= actions

        foundation = client.get('/api/foundation/status')
        assert foundation.status_code == 200
        assert foundation.json()['foundationEdition'] is True
        assert len(foundation.json()['gates']) == 6

        release = client.get('/api/foundation/release')
        assert release.status_code == 200
        assert release.json()['release'] == 'Aetheria Foundation Edition'

        capabilities = client.get('/api/operator/capabilities')
        assert capabilities.status_code == 200
        assert len(capabilities.json()['capabilities']) == 18
        assert any(item['id'] == 'life-preservation-policy' for item in capabilities.json()['capabilities'])
        protocols_response = client.get('/api/operator/recovery-drills')
        assert protocols_response.status_code == 200
        protocols = protocols_response.json()['protocols']
        assert [protocol['level'] for protocol in protocols] == [1, 2, 3, 4]
        assert protocols_response.json()['executionAvailable'] is False
        assert TestClient(live.app, client=('127.0.0.1', 12345)).get(
            '/api/operator/recovery-drills'
        ).status_code == 401

        assignment_body = {
            'drillId': 'restart-continuity',
            'assignee': 'R&D Owner',
            'assignmentConfirmed': False,
        }
        assert client.post(
            '/api/operator/recovery-drills/assign', json=assignment_body
        ).status_code == 403
        assignment_body['assignmentConfirmed'] = True
        assignment = client.post(
            '/api/operator/recovery-drills/assign', json=assignment_body
        )
        assert assignment.status_code == 201, assignment.text
        run = assignment.json()
        assert run['completionMark'] == 'UNCHECKED'
        assert run['tasksAndEventsRecorded'] is True
        assert run['actionsExecuted'] is False

        drill = next(item for item in protocols if item['id'] == 'restart-continuity')
        check_ids = [
            *(f"task:{step['id']}" for step in drill['tasks']),
            *(f"behavior:{item['id']}" for item in drill['behaviors']),
        ]
        all_passed_evidence = [
            {
                'checkId': check_id,
                'outcome': 'passed',
                'evidence': f'Observed {check_id} in a disposable local drill.',
            }
            for check_id in check_ids
        ]
        incomplete = client.post(
            f"/api/operator/recovery-drills/{run['runId']}/complete",
            json={'completionConfirmed': True, 'evidence': all_passed_evidence[:-1]},
        )
        assert incomplete.status_code == 422

        failed_evidence = [dict(item) for item in all_passed_evidence]
        failed_evidence[0]['outcome'] = 'failed'
        incomplete_result = client.post(
            f"/api/operator/recovery-drills/{run['runId']}/complete",
            json={'completionConfirmed': True, 'evidence': failed_evidence},
        )
        assert incomplete_result.status_code == 200
        assert incomplete_result.json()['status'] == 'INCOMPLETE'
        assert incomplete_result.json()['completionMark'] == 'UNCHECKED'
        persisted_incomplete = client.get('/api/operator/recovery-drills/runs').json()['runs'][0]
        assert persisted_incomplete['runId'] == run['runId']
        assert persisted_incomplete['completionMark'] == 'UNCHECKED'

        completed_result = client.post(
            f"/api/operator/recovery-drills/{run['runId']}/complete",
            json={'completionConfirmed': True, 'evidence': all_passed_evidence},
        )
        assert completed_result.status_code == 200
        assert completed_result.json()['status'] == 'RECORDED_COMPLETE'
        assert completed_result.json()['completionMark'] == 'RECORDED_COMPLETE_OPERATOR_ATTESTED'
        assert completed_result.json()['independentlyVerified'] is False
        persisted_complete = client.get('/api/operator/recovery-drills/runs').json()['runs'][0]
        assert persisted_complete['completionMark'] == 'RECORDED_COMPLETE_OPERATOR_ATTESTED'
        assert all(check['status'] == 'resolved' for check in persisted_complete['checks'])
        assert client.post(
            f"/api/operator/recovery-drills/{run['runId']}/complete",
            json={'completionConfirmed': True, 'evidence': all_passed_evidence},
        ).status_code == 409
        ledger = client.get('/api/operator/timeline').json()['events']
        assert any(event['title'] == 'recovery_drill.assigned' for event in ledger)
        assert any(event['title'] == 'recovery_drill.recorded_complete' for event in ledger)

        semantic_request = {
            'phrase': 'break to make way for growth',
            'context': 'A metaphor about change',
            'interpretations': [
                {'meaning': 'Retire a process', 'implication': 'Plan a transition'},
                {'meaning': 'Physical harm', 'implication': 'Apply safeguards'},
            ],
        }
        assert TestClient(live.app, client=('127.0.0.1', 12345)).post(
            '/api/operator/semantics/compare', json=semantic_request
        ).status_code == 401
        semantic_result = client.post('/api/operator/semantics/compare', json=semantic_request)
        assert semantic_result.status_code == 200
        assert semantic_result.json()['status'] == 'CLARIFICATION_REQUIRED'
        assert semantic_result.json()['selected_interpretation'] is None
        assert len(semantic_result.json()['counterfactuals']) == 2
        assert semantic_result.json()['actions_executed'] is False
        assert client.post('/api/operator/semantics/compare', json={
            **semantic_request, 'interpretations': semantic_request['interpretations'][:1],
        }).status_code == 422

        sequence_tasks = [
            {
                'id': 'capture', 'title': 'Capture inputs', 'depends_on': [],
                'acceptance': 'All required values and units are recorded.',
                'required_inputs': ['input value', 'unit'],
                'unit_checks': ['Use meters consistently.'],
            },
            {
                'id': 'calculate', 'title': 'Calculate result', 'depends_on': ['capture'],
                'acceptance': 'Result agrees with an independent check within tolerance.',
                'calculation_method': 'Documented formula',
                'verification_method': 'Compare against reference result',
            },
        ]
        sequence_plan = client.post(
            '/api/operator/task-sequences/plan', json={'tasks': sequence_tasks}
        )
        assert sequence_plan.status_code == 200
        assert [step['id'] for step in sequence_plan.json()['steps']] == ['capture', 'calculate']
        assert sequence_plan.json()['actions_executed'] is False
        cycle = [dict(step) for step in sequence_tasks]
        cycle[0]['depends_on'] = ['calculate']
        assert client.post(
            '/api/operator/task-sequences/plan', json={'tasks': cycle}
        ).status_code == 422

        miscalculation = client.post('/api/operator/calculations/check', json={
            'expected': '5.0', 'actual': '4.5', 'tolerance': '0.1',
            'attempt': 1, 'sequenceId': sequence_plan.json()['sequenceId'], 'taskId': 'calculate',
        })
        assert miscalculation.status_code == 200
        assert miscalculation.json()['status'] == 'RECALIBRATION_REQUIRED'
        assert 'calculation.miscalculation_detected' in miscalculation.json()['events']
        assert miscalculation.json()['independentCalculation'] is False
        calculation_events = client.get('/api/operator/timeline').json()['events']
        assert any(event['title'] == 'calculation.miscalculation_detected' for event in calculation_events)
        assert any(event['title'] == 'calculation.recalibration_required' for event in calculation_events)

        sequence_evidence = {
            'capture': 'Input values and units checked against the source.',
            'calculate': 'Independent calculation comparison recorded for review.',
        }
        erroneous_sequence = client.post('/api/operator/task-sequences/complete', json={
            'sequenceId': sequence_plan.json()['sequenceId'],
            'tasks': sequence_tasks,
            'outcomes': {'capture': 'ERROR_DETECTED', 'calculate': 'ERROR_DETECTED'},
            'evidence': sequence_evidence,
            'completionConfirmed': True,
        })
        assert erroneous_sequence.status_code == 200
        assert erroneous_sequence.json()['error_detected'] is True
        assert erroneous_sequence.json()['completion_mark'] == 'UNCHECKED'
        assert 'sequence.error_detected' in erroneous_sequence.json()['events']
        incomplete_sequence = client.post('/api/operator/task-sequences/complete', json={
            'sequenceId': sequence_plan.json()['sequenceId'],
            'tasks': sequence_tasks,
            'outcomes': {'capture': 'VERIFIED', 'calculate': 'RECALIBRATION_REQUIRED'},
            'evidence': sequence_evidence,
            'completionConfirmed': True,
        })
        assert incomplete_sequence.status_code == 200
        assert incomplete_sequence.json()['completion_mark'] == 'UNCHECKED'
        assert incomplete_sequence.json()['status'] == 'INCOMPLETE'
        dependency_skip = client.post('/api/operator/task-sequences/complete', json={
            'sequenceId': sequence_plan.json()['sequenceId'],
            'tasks': sequence_tasks,
            'outcomes': {'capture': 'RECALIBRATION_REQUIRED', 'calculate': 'VERIFIED'},
            'evidence': sequence_evidence,
            'completionConfirmed': True,
        })
        assert dependency_skip.status_code == 422
        recalibrated = client.post('/api/operator/calculations/check', json={
            'expected': '5.0', 'actual': '5.0', 'tolerance': '0.1',
            'attempt': 2, 'sequenceId': sequence_plan.json()['sequenceId'], 'taskId': 'calculate',
        })
        assert recalibrated.status_code == 200
        assert recalibrated.json()['status'] == 'VERIFIED'
        completed_sequence = client.post('/api/operator/task-sequences/complete', json={
            'sequenceId': sequence_plan.json()['sequenceId'],
            'tasks': sequence_tasks,
            'outcomes': {'capture': 'VERIFIED', 'calculate': 'VERIFIED'},
            'evidence': sequence_evidence,
            'completionConfirmed': True,
        })
        assert completed_sequence.status_code == 200
        assert completed_sequence.json()['completion_mark'] == 'CHECKED'
        assert completed_sequence.json()['independentVerification'] is False
        persisted_sequences = client.get('/api/operator/task-sequences/runs').json()['runs']
        assert persisted_sequences[0]['completionMark'] == 'CHECKED'
        assert persisted_sequences[0]['stepCount'] == 2
        assert persisted_sequences[0]['independentVerification'] is False
        sequence_events = client.get('/api/operator/timeline').json()['events']
        assert any(event['title'] == 'sequence.completed' for event in sequence_events)
        assert any(event['title'] == 'sequence.incomplete' for event in sequence_events)
        assert any(event['title'] == 'sequence.error_detected' for event in sequence_events)

        command = client.post('/api/operator/command', json={
            'message': 'give me a brief of unfinished work',
        })
        assert command.status_code == 200
        assert command.json()['action'] == 'workspace_brief'
        assert command.json()['executed'] is False

        problem = client.post('/api/operator/problem-solving', json={
            'mode': 'research', 'question': 'Compare the available evidence',
        })
        assert problem.status_code == 200
        assert problem.json()['actionsExecuted'] is False
        assert len(problem.json()['steps']) == 3
        assert client.post('/api/operator/problem-solving', json={
            'mode': 'research', 'question': '   ',
        }).status_code == 422

        proof = client.get('/api/operator/proof')
        assert proof.status_code == 200
        assert proof.json()['status'] == 'verified'

        consent = client.post('/api/foundation/consent', json={
            'scopes': ['repair_mutation', 'behavior_learning'],
        })
        assert consent.status_code == 200
        assert consent.json()['recorded'] is True

        correction = client.post('/api/operator/corrections', json={
            'correction': 'Prefer a narrow test before broad refactoring.',
            'context': {'feature': 'R&D roadmap'},
        })
        assert correction.status_code == 201
        assert correction.json()['correctionRecorded'] is True

        workspace = client.post('/api/workspaces', json={
            'repository': 'repair-check',
            'branch': 'main',
            'runtime': 'Python 3.15',
        })
        assert workspace.status_code == 201
        workspace_id = workspace.json()['workspaceId']
        saved_file = client.put('/api/files/index.html', params={
            'workspaceId': workspace_id,
        }, json={
            'workspaceId': workspace_id,
            'content': '<!doctype html><title>Repair fixture</title>',
            'expectedRevision': 0,
        })
        assert saved_file.status_code == 200

        repair_plan = client.post('/api/operator/repair/plan', json={
            'workspaceId': workspace_id,
            'symptom': 'The API returns 500 after migration',
        })
        assert repair_plan.status_code == 200
        assert repair_plan.json()['status'] == 'PROPOSED'
        assert repair_plan.json()['executed'] is False

        sandbox_calls = []

        def fake_sandbox(snapshot, runtime, checks):
            sandbox_calls.append((snapshot, runtime, checks))
            return True, 'Isolated tests passed.'

        def fake_host_action(action_id, _workspace_root):
            assert action_id == 'git_status'
            return {'action': action_id, 'success': True, 'summary': 'Working tree inspected.'}

        monkeypatch.setattr(live, 'run_workspace_checks', fake_sandbox)
        monkeypatch.setattr(live, 'run_read_only_action', fake_host_action)
        diagnostics = client.post('/api/operator/repair/execute', json={
            'workspaceId': workspace_id,
            'actionIds': ['pytest_rd', 'git_status'],
            'humanApproved': True,
        })
        assert diagnostics.status_code == 200
        assert diagnostics.json()['mutationsExecuted'] is False
        assert {item['action'] for item in diagnostics.json()['results']} == {'pytest_rd', 'git_status'}
        assert all(item['success'] for item in diagnostics.json()['results'])
        assert sandbox_calls == [(
            {'index.html': '<!doctype html><title>Repair fixture</title>'},
            'Python 3.15',
            ['test'],
        )]

        cloud_diagnostics = client.post('/api/operator/repair/execute', json={
            'workspaceId': workspace_id,
            'actionIds': ['azure_status'],
            'humanApproved': False,
        })
        assert cloud_diagnostics.status_code == 200
        assert cloud_diagnostics.json()['results'][0]['success'] is False
        assert 'excluded from local' in cloud_diagnostics.json()['results'][0]['summary']

        mutation_blocked = client.post('/api/operator/repair/execute', json={
            'workspaceId': workspace_id,
            'actionIds': ['apply_workspace_patch'],
            'humanApproved': False,
        })
        assert mutation_blocked.status_code == 403

        approved_patch = client.post('/api/operator/repair/patch', json={
            'workspaceId': workspace_id,
            'path': 'src/repair_probe.py',
            'content': "VALUE = 'verified'\n",
            'expectedRevision': 0,
            'humanApproved': True,
        })
        assert approved_patch.status_code == 503

        stale_patch = client.post('/api/operator/repair/patch', json={
            'workspaceId': workspace_id,
            'path': 'src/repair_probe.py',
            'content': "VALUE = 'stale'\n",
            'expectedRevision': 0,
            'humanApproved': True,
        })
        assert stale_patch.status_code == 503

        timeline = client.get('/api/operator/timeline')
        assert timeline.status_code == 200
        sources = [event['source'] for event in timeline.json()['events']]
        assert 'human_correction' in sources
        assert 'darma_repair' in sources
        assert 'darma_repair_diagnostics' in sources
    finally:
        live.app.dependency_overrides.pop(live.get_db, None)


def test_cloudflare_access_guard_validates_signed_assertions(monkeypatch):
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    public_key = private_key.public_key()
    team = 'https://example.cloudflareaccess.com'
    audience = 'test-audience'

    class KeyClient:
        def get_signing_key_from_jwt(self, _token):
            return SimpleNamespace(key=public_key)

    monkeypatch.setattr(access_guard, '_key_client', lambda _team: KeyClient())
    monkeypatch.setenv('AETHER_REQUIRE_CLOUDFLARE_ACCESS', 'true')
    monkeypatch.setenv('AETHER_CF_ACCESS_TEAM_DOMAIN', team)
    monkeypatch.setenv('AETHER_CF_ACCESS_AUDIENCE', audience)
    client = TestClient(live.app)

    def assertion(**changes):
        claims = {'iss': team, 'aud': audience, 'exp': datetime.now(timezone.utc) + timedelta(minutes=5)}
        claims.update(changes)
        return jwt.encode(claims, private_key, algorithm='RS256', headers={'kid': 'test'})

    assert client.get('/api/foundation/status').status_code == 200
    assert client.get('/api/operator/capabilities').status_code == 403
    assert client.get('/api/operator/capabilities', headers={'Cf-Access-Jwt-Assertion': 'forged'}).status_code == 403
    assert client.get('/api/operator/capabilities', headers={'Cf-Access-Jwt-Assertion': assertion(aud='wrong')}).status_code == 403
    assert client.get('/api/operator/capabilities', headers={'Cf-Access-Jwt-Assertion': assertion(exp=datetime.now(timezone.utc) - timedelta(minutes=1))}).status_code == 403
    assert client.get('/api/operator/capabilities', headers={'Cf-Access-Jwt-Assertion': assertion()}).status_code == 401
    assert access_guard.valid_access_assertion(assertion(), team, audience) is True
    assert access_guard.valid_access_assertion(assertion(), 'https://example.invalid', audience) is False
    monkeypatch.delenv('AETHER_CF_ACCESS_AUDIENCE')
    assert client.get('/api/operator/capabilities', headers={'Cf-Access-Jwt-Assertion': assertion()}).status_code == 403
    monkeypatch.delenv('AETHER_REQUIRE_CLOUDFLARE_ACCESS')
    monkeypatch.setenv('ENVIRONMENT', 'Preview')
    assert client.get('/api/operator/capabilities').status_code == 403
