import copy
import json
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi import HTTPException
from app import database as db
from app import collaboration as collab
from app.auth import CurrentUser

A = CurrentUser('operator-a', 'A', 'a@example.test', 'admin')
B = CurrentUser('operator-b', 'B', 'b@example.test', 'viewer')
O = CurrentUser('operator-o', 'Erdinç Operatör', 'o@example.test', 'operator')


@pytest.mark.parametrize('protection', ['route', 'both'])
@pytest.mark.parametrize('difference', ['reorder', 'missing', 'quantity'])
def test_draft_pub07_allows_publishing_route_committed_changes_and_still_guards_official_orders(factory, protection, difference):
    seed = copy.deepcopy(factory['seed'])
    batch = dict(id='pub07-charge', machineId='C-04', product='R902745116', workOrder='PUB-07', quantity=100,
        start=46266, end=46267, status='planned', planColumn=13, sequence=1,
        locked=protection != 'route', routeCommitted=True, diameter='10', setupHours=0)
    follower = dict(id='pub07-follower', machineId='C-04', product='R902745116', workOrder='PUB-07-NEXT', quantity=100,
        start=46267, end=46268, status='planned', planColumn=14, sequence=2,
        locked=False, routeCommitted=False, diameter='10', setupHours=0)
    seed['manualBatches'] = [batch, follower] if difference == 'reorder' else [batch]
    world = db.save_planning_state(seed, db.planning_state()['updatedAt'], mode='operational', can_manage_settings=True,
        flow_settings_version=1, route_placement_version=1, production_split_version=1, process_wait_settings_version=1)
    world = db.planning_state()
    proposal = copy.deepcopy(world['seed'])
    proposal['planNeedsRecalculation'] = False
    if difference == 'missing':
        proposal['manualBatches'] = []
    elif difference == 'quantity':
        proposal['manualBatches'] = [{**batch, 'quantity': 101}]
    else:
        proposal['manualBatches'] = [{**follower, 'planColumn': 13}, {**batch, 'planColumn': 14}]
    draft = collab.save_scenario({**scenario(proposal), 'worldRevision': world['updatedAt']}, A)

    tampered = copy.deepcopy(proposal)
    tampered['orders'][0]['quantity'] += 1
    bad_draft = collab.save_scenario({**scenario(tampered), 'id': 'plan-bad-order', 'worldRevision': world['updatedAt']}, A)
    with pytest.raises(HTTPException) as rejected:
        collab.publication_preview(bad_draft['id'], dict(revision=bad_draft['revision'], worldRevision=world['updatedAt'], previousId=None), A)
    assert rejected.value.status_code == 422
    assert db.planning_state() == world

    preview = collab.publication_preview(draft['id'], dict(revision=draft['revision'], worldRevision=world['updatedAt'], previousId=None), A)
    assert db.planning_state() == world
    published = collab.publish_scenario(draft['id'], preview, A)
    after = db.planning_state()['seed']
    assert published['replayed'] is False
    for field in ('wipLots', 'productionHistory', 'processCurrentJobs', 'orders'):
        assert after.get(field) == world['seed'].get(field)
    if difference == 'missing':
        assert after['manualBatches'] == []
    elif difference == 'quantity':
        assert after['manualBatches'][0]['quantity'] == 101
    else:
        assert sorted(
            [(row['id'], row['planColumn']) for row in after['manualBatches']],
            key=lambda item: item[1],
        ) == [
            ('pub07-follower', 13),
            ('pub07-charge', 14),
        ]

@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    monkeypatch.setattr(db, 'settings', SimpleNamespace(database_path=tmp_path / 'collaboration.sqlite', upload_dir=tmp_path / 'uploads'))
    db.init_database()

@pytest.fixture
def factory():
    value = json.loads((Path(__file__).parent / 'fixtures' / 'collaboration.json').read_text())
    state = db.save_planning_state(value['seed'], can_manage_settings=True, flow_settings_version=1, route_placement_version=1, production_split_version=1, process_wait_settings_version=1)
    # Use the canonical stored opening state for command fingerprints.
    assert state['seed'] == value['seed']
    return value


def scenario(seed=None):
    return dict(id='plan-a', name='My plan', createdAt='2026-10-21T09:00:00Z', notes='', seed=seed or {'orders': [], 'machines': []}, result={'summary': {'plannedBatchCount': 0}})


@pytest.mark.parametrize("has_open_work", [False, True])
def test_saved_direct_gkm_route_is_migrated_at_startup_when_safe(factory, has_open_work):
    code = "R902719812"
    seed = copy.deepcopy(factory["seed"])
    seed["orders"][0]["product"] = code
    if has_open_work:
        seed["wipLots"][0].update(product=code, stage="drilling-queue")
        seed["wipLots"][0].pop("nextProcess", None)
    with db.connection() as conn:
        conn.execute("UPDATE planning_state SET seed_json=? WHERE state_key='default'", (json.dumps(seed),))

    before = db.planning_state()
    db.migrate_saved_direct_gkm_route()
    after = db.planning_state()
    if has_open_work:
        assert after == before
        return

    def product(seed):
        return next(row for row in seed["processMasterData"]["products"] if row["product"] == code)

    assert product(after["seed"])["route"] == ["turning", "gkm"]
    assert product(after["seed"])["processes"] == [{
        **product(before["seed"])["processes"][-1], "sequence": 1, "waitWorkdaysBefore": 0,
    }]
    assert after["seed"]["planNeedsRecalculation"] is True
    changed_fields = {key for key in before["seed"] | after["seed"] if before["seed"].get(key) != after["seed"].get(key)}
    assert changed_fields == {"processMasterData", "planNeedsRecalculation"}
    assert after["updatedAt"] != before["updatedAt"]
    db.migrate_saved_direct_gkm_route()
    assert db.planning_state() == after


def test_col01_private_save_cannot_write_orders_or_factory():
    baseline = db.save_planning_state({'orders': [{'id': 'official', 'dueDate': '2026-10-30'}], 'machines': []}, can_manage_settings=True)
    baseline = db.planning_state()
    saved = collab.save_scenario(scenario({'orders': [{'id': 'hypothesis'}], 'machines': [], 'productionHistory': [{'id': 'invented'}]}), A)
    assert saved['ownerId'] == A.id and saved['revision'] == 1
    assert saved['seed']['productionHistory'] == []
    assert db.planning_state() == baseline
    assert db.order_details()[0]['id'] == 'official'
    assert collab.list_scenarios(B) == []
    with pytest.raises(HTTPException) as e: collab.get_scenario(saved['id'], B)
    assert e.value.status_code == 404


def test_col02_owner_cas_share_fork_and_revoke():
    saved = collab.save_scenario(scenario(), A)
    with pytest.raises(HTTPException): collab.save_scenario({**saved, 'name': 'Takeover'}, B)
    updated = collab.save_scenario({**saved, 'name': 'Reviewed'}, A)
    with pytest.raises(HTTPException) as e: collab.save_scenario(saved, A)
    assert e.value.status_code == 409
    shared = collab.share_scenario(saved['id'], updated['revision'], True, A)
    fork = collab.fork_scenario(saved['id'], B)
    assert fork['ownerId'] == B.id and fork['sourceRevision'] == shared['revision']
    assert fork['id'] != saved['id'] and fork['shared'] is False
    with pytest.raises(HTTPException): collab.delete_scenario(saved['id'], shared['revision'], B)
    collab.share_scenario(saved['id'], shared['revision'], False, A)
    with pytest.raises(HTTPException): collab.get_scenario(saved['id'], B)
    assert collab.get_scenario(fork['id'], B)['name'].endswith('kopya')


def test_col03_legacy_is_visible_but_cannot_be_claimed():
    with db.connection() as conn:
        conn.execute('INSERT INTO scenarios VALUES(?,?,?,?,?,?)', ('legacy', 'Legacy', '2026-10-01', '', '{"orders":[],"machines":[]}', '{"summary":{}}'))
    legacy = collab.get_scenario('legacy', A)
    assert legacy['legacy'] and not legacy['canEdit']
    with pytest.raises(HTTPException): collab.save_scenario(legacy, A)
    with pytest.raises(HTTPException): collab.delete_scenario('legacy', 0, A)
    assert collab.fork_scenario('legacy', A)['sourceId'] == 'legacy'


def test_col04_competing_deliveries_have_one_winner_and_retry_is_idempotent(factory):
    request = factory['commands'][0]
    first = collab.production_command(request, A)
    retry = collab.production_command(request, A)
    assert retry['replayed'] and retry['appliedRevision'] == first['appliedRevision']
    with pytest.raises(HTTPException) as e:
        collab.production_command({**request, 'requestId': 'competing-delivery'}, B)
    assert e.value.status_code == 409
    lot = next(row for row in db.planning_state()['seed']['wipLots'] if row['id'] == 'lot-a')
    assert lot['availableQuantity'] == 20 and lot['deliveredQuantity'] == 80
    assert next(row for row in db.planning_state()['seed']['productionHistory'] if row['id'] == 'void-79')['inventoryStatus'] == 'voided'
    with db.connection() as conn:
        assert conn.execute('SELECT COUNT(*) FROM production_commands').fetchone()[0] == 1
        opening = conn.execute('SELECT seed_json FROM production_opening').fetchone()[0]
        assert json.loads(opening)['wipLots'][0]['availableQuantity'] == 100


def test_col05_independent_lots_do_not_conflict(factory):
    collab.production_command(factory['commands'][0], A)
    collab.production_command(factory['commands'][1], B)
    assert [lot['availableQuantity'] for lot in db.planning_state()['seed']['wipLots']] == [20, 20]


def test_col06_failure_rolls_back_all_records_and_receipt(factory, monkeypatch):
    original = db.planning_state()
    with db.connection() as conn:
        conn.execute("CREATE TRIGGER fail_command BEFORE INSERT ON production_commands BEGIN SELECT RAISE(ABORT, 'injected failure'); END")
    with pytest.raises(Exception, match='injected failure'):
        collab.production_command(factory['commands'][0], A)
    assert db.planning_state() == original
    with db.connection() as conn:
        assert conn.execute('SELECT COUNT(*) FROM production_commands').fetchone()[0] == 0
        assert conn.execute('SELECT COUNT(*) FROM production_opening').fetchone()[0] == 0


def test_col07_publication_requires_admin_and_reviewed_world(factory):
    saved = collab.save_scenario(scenario(factory['seed']), A)
    status = collab.collaboration_status()
    request = dict(revision=saved['revision'], worldRevision=status['worldRevision'], previousId=None)
    original = db.planning_state()
    with pytest.raises(HTTPException) as e: collab.publication_preview(saved['id'], request, B)
    assert e.value.status_code == 403
    with pytest.raises(HTTPException) as e: collab.publish_scenario(saved['id'], request, B)
    assert e.value.status_code == 403
    assert db.planning_state() == original
    with db.connection() as conn:
        assert conn.execute('SELECT COUNT(*) FROM publication_previews').fetchone()[0] == 0
        assert conn.execute('SELECT COUNT(*) FROM published_plans').fetchone()[0] == 0
    collab.production_command(factory['commands'][0], A)
    with pytest.raises(HTTPException) as e: collab.publish_scenario(saved['id'], request, A)
    assert e.value.status_code == 409
    assert collab.collaboration_status()['publicationId'] is None


def test_col07b_operator_can_publish_own_and_shared_drafts_without_admin_settings_rights(factory):
    original = db.planning_state()
    own = collab.save_scenario({**scenario(factory['seed']), 'name': 'Erdinç planı', 'worldRevision': original['updatedAt']}, O)
    preview = collab.publication_preview(own['id'], dict(revision=own['revision'], worldRevision=original['updatedAt'], previousId=None), O)
    published = collab.publish_scenario(own['id'], preview, O)
    assert published['activePublication']['approvedBy'] == {'id': O.id, 'name': O.name}
    assert published['activePublication']['scenarioName'] == 'Erdinç planı'
    assert db.planning_state()['seed'].get('setupSettings') == original['seed'].get('setupSettings')
    for field in collab.FACTS:
        assert db.planning_state()['seed'].get(field) == original['seed'].get(field)

    world_after_own = db.planning_state()
    berkay_draft = collab.save_scenario({**scenario(world_after_own['seed']), 'id': 'berkay-draft', 'name': 'Berkay önerisi', 'worldRevision': world_after_own['updatedAt']}, B)
    berkay_draft = collab.share_scenario(berkay_draft['id'], berkay_draft['revision'], True, B)
    with pytest.raises(HTTPException) as denied:
        collab.publication_preview(berkay_draft['id'], dict(revision=berkay_draft['revision'], worldRevision=world_after_own['updatedAt'], previousId=published['publicationId']), B)
    assert denied.value.status_code == 403

    forked = collab.fork_scenario(berkay_draft['id'], O)
    fork_preview = collab.publication_preview(forked['id'], dict(revision=forked['revision'], worldRevision=world_after_own['updatedAt'], previousId=published['publicationId']), O)
    fork_published = collab.publish_scenario(forked['id'], fork_preview, O)
    assert fork_published['activePublication']['approvedBy'] == {'id': O.id, 'name': O.name}
    assert fork_published['activePublication']['scenarioId'] == forked['id']
    assert collab.collaboration_status()['publicationId'] == fork_published['publicationId']


def test_col08_reviewed_publication_preserves_facts_and_is_idempotent(factory):
    original = db.planning_state()
    saved = collab.save_scenario({**scenario(factory['seed']), 'worldRevision': original['updatedAt']}, A)
    preview = collab.publication_preview(saved['id'], dict(revision=saved['revision'], worldRevision=original['updatedAt'], previousId=None), A)
    published = collab.publish_scenario(saved['id'], preview, A)
    retry = collab.publish_scenario(saved['id'], preview, A)
    assert retry['replayed'] and retry['publicationId'] == published['publicationId']
    assert collab.collaboration_status()['publicationId'] == published['publicationId']
    for field in collab.FACTS:
        assert db.planning_state()['seed'].get(field) == original['seed'].get(field)
    with db.connection() as conn:
        assert conn.execute('SELECT COUNT(*) FROM published_plans').fetchone()[0] == 1


def test_col09_change_after_preview_rejects_publication(factory):
    original = db.planning_state()
    saved = collab.save_scenario({**scenario(factory['seed']), 'worldRevision': original['updatedAt']}, A)
    preview = collab.publication_preview(saved['id'], dict(revision=saved['revision'], worldRevision=original['updatedAt'], previousId=None), A)
    collab.production_command(factory['commands'][0], B)
    with pytest.raises(HTTPException) as e: collab.publish_scenario(saved['id'], preview, A)
    assert e.value.status_code == 409
    assert collab.collaboration_status()['publicationId'] is None
    assert db.planning_state()['seed']['wipLots'][0]['availableQuantity'] == 20


def test_col10_private_delta_receipt_and_stale_draft_preserve_all_shared_data(factory):
    original = db.planning_state()
    saved = collab.save_scenario({**scenario(factory['seed']), 'worldRevision': original['updatedAt']}, A)
    value = dict(requestId='draft-write', revision=saved['revision'], worldRevision=original['updatedAt'], delta={'set': {'source': 'private hypothesis'}, 'arrays': {}, 'remove': []})
    accepted = collab.patch_scenario(saved['id'], value, A)
    assert accepted['scenario']['revision'] == 2
    assert collab.patch_scenario(saved['id'], value, A)['replayed']
    with pytest.raises(HTTPException) as e: collab.patch_scenario(saved['id'], {**value, 'requestId': 'other-tab'}, A)
    assert e.value.status_code == 409
    assert db.planning_state() == original
    assert collab.request_status('draft-write', 'draft', B) == {'committed': False}
    assert collab.request_status('draft-write', 'draft', A)['committed']


def test_col11_simultaneous_delivery_transactions_have_one_winner(factory):
    from concurrent.futures import ThreadPoolExecutor
    def deliver(user):
        try:
            return collab.production_command({**factory['commands'][0], 'requestId': user.id}, user)
        except HTTPException as error:
            return error.status_code
    with ThreadPoolExecutor(max_workers=2) as workers:
        results = list(workers.map(deliver, [A, B]))
    assert sum(isinstance(result, dict) for result in results) == 1
    assert results.count(409) == 1
    assert db.planning_state()['seed']['wipLots'][0]['availableQuantity'] == 20


def test_col12_http_actor_scope_and_retired_writers(factory):
    from fastapi.testclient import TestClient
    from app.main import app
    from app.auth import current_user
    app.dependency_overrides[current_user] = lambda: B
    try:
        client = TestClient(app)
        first = client.post('/api/production/commands', json=factory['commands'][0])
        assert first.status_code == 200, first.text
        original = db.planning_state()
        assert client.put('/api/orders', json=[]).status_code == 409
        assert client.put('/api/planning-state', json={'seed': factory['seed'], 'expectedUpdatedAt': original['updatedAt'], 'mode': 'operational'}).status_code == 403
        assert client.post('/api/production/commands', json={**factory['commands'][0], 'actor_id': A.id}).status_code == 422
        assert db.planning_state() == original
        with db.connection() as conn:
            assert conn.execute('SELECT actor_id FROM production_commands').fetchone()[0] == B.id
    finally:
        app.dependency_overrides.pop(current_user, None)


def test_col13_private_plans_are_not_in_shared_snapshot(factory):
    saved = collab.save_scenario(scenario(factory['seed']), A)
    assert all(item['id'] != saved['id'] for item in db.scenarios())
    collab.share_scenario(saved['id'], saved['revision'], True, A)
    assert any(item['id'] == saved['id'] for item in db.scenarios())


def test_col14_official_revision_allows_user_and_does_not_publish_a_queue(factory):
    original = db.planning_state()
    changed = collab.production_command(factory['revisionCommand'], B)['current']
    assert changed['seed']['orders'][0]['quantity'] == 120
    assert changed['seed']['manualBatches'] == original['seed']['manualBatches']
    for field in collab.FACTS:
        if field != 'planningEvents': assert changed['seed'].get(field) == original['seed'].get(field)
    assert len(db.revisions()) == 1
    assert db.revisions()[0]['requested']['quantity'] == 120
    collab.production_command(factory['revisionCommand'], B)
    assert len(db.revisions()) == 1


def test_col15_share_fork_publish_and_deliver_keep_facts_and_record_actual_approver(factory):
    original = db.planning_state()
    original_orders = db.order_details()
    source = collab.save_scenario({**scenario(factory['seed']), 'worldRevision': original['updatedAt']}, A)
    source = collab.share_scenario(source['id'], source['revision'], True, A)
    fork = collab.fork_scenario(source['id'], B)
    fork = collab.save_scenario({**fork, 'name': 'B proposal', 'notes': 'Private draft note'}, B)
    assert collab.get_scenario(source['id'], A)['name'] == 'My plan'
    assert fork['sourceId'] == source['id'] and fork['sourceRevision'] == source['revision']
    assert db.planning_state() == original
    assert db.order_details() == original_orders
    fork = collab.share_scenario(fork['id'], fork['revision'], True, B)
    reviewer = CurrentUser('reviewer-c', 'Onaylayan Yönetici', 'c@example.test', 'admin')
    preview = collab.publication_preview(fork['id'], dict(revision=fork['revision'], worldRevision=original['updatedAt'], previousId=None), reviewer)
    result = collab.publish_scenario(fork['id'], {**preview, 'approvedBy': {'id': A.id, 'name': 'Forged name'}}, reviewer)
    approved = result['activePublication']
    assert approved['approvedBy'] == {'id': reviewer.id, 'name': reviewer.name}
    assert approved['scenarioName'] == 'B proposal' and approved['scenarioRevision'] == fork['revision']
    assert approved['approvedAt'] and approved['id'] == result['publicationId']
    assert set(approved) == {'id', 'scope', 'scenarioId', 'scenarioRevision', 'scenarioName', 'approvedBy', 'approvedAt'}
    for field in collab.FACTS:
        assert db.planning_state()['seed'].get(field) == original['seed'].get(field)
    collab.save_scenario({**fork, 'name': 'Changed later'}, B)
    assert collab.collaboration_status()['activePublication'] == approved
    assert collab.request_status(result['publicationId'], 'publication', reviewer)['activePublication'] == approved
    collab.production_command(factory['commands'][0], A)
    assert collab.collaboration_status()['activePublication'] == approved
    assert db.planning_state()['seed']['wipLots'][0]['deliveredQuantity'] == 80
    assert db.planning_state()['seed']['wipLots'][0]['availableQuantity'] == 20
    assert next(row for row in db.planning_state()['seed']['productionHistory'] if row['id'] == 'void-79')['inventoryStatus'] == 'voided'


def test_col16_old_publication_migration_does_not_invent_an_approver_name(factory):
    with db.connection() as conn:
        conn.execute('ALTER TABLE published_plans DROP COLUMN actor_name')
        conn.execute('ALTER TABLE published_plans DROP COLUMN scenario_name')
        conn.execute('INSERT INTO published_plans VALUES(?,?,?,?,?,?,?,?,?)', ('old-publication', 'torna', 'removed-private-plan', 7, 'historical-admin', '2026-10-20T06:00:00Z', None, 'old-world', '{"seed":{"private":"never expose"}}'))
        conn.execute('INSERT INTO active_plans VALUES(?,?)', ('torna', 'old-publication'))
    original = db.planning_state()
    db.init_database()
    db.init_database()
    approved = collab.collaboration_status()['activePublication']
    assert approved['approvedBy'] == {'id': 'historical-admin', 'name': None}
    assert approved['scenarioName'] is None
    assert approved['approvedAt'] == '2026-10-20T06:00:00Z'
    assert approved['scenarioRevision'] == 7
    assert 'seed' not in approved and 'never expose' not in json.dumps(approved)
    assert db.planning_state() == original


def test_col17_no_publication_has_no_assumed_approver(factory):
    assert collab.collaboration_status()['activePublication'] is None


def test_col18_failed_publication_cannot_change_world_or_approval(factory):
    original = db.planning_state()
    saved = collab.save_scenario({**scenario(factory['seed']), 'worldRevision': original['updatedAt']}, A)
    preview = collab.publication_preview(saved['id'], dict(revision=saved['revision'], worldRevision=original['updatedAt'], previousId=None), A)
    with db.connection() as conn:
        conn.execute("CREATE TRIGGER fail_publication BEFORE INSERT ON published_plans BEGIN SELECT RAISE(ABORT, 'injected publication failure'); END")
    with pytest.raises(Exception, match='injected publication failure'):
        collab.publish_scenario(saved['id'], preview, A)
    assert db.planning_state() == original
    assert collab.collaboration_status()['activePublication'] is None
    with db.connection() as conn:
        assert conn.execute('SELECT COUNT(*) FROM published_plans').fetchone()[0] == 0


def test_draft_lock04_shared_unlock_is_durable_scoped_and_retry_safe(factory):
    from app.planning_delta import state_hash
    seed = copy.deepcopy(factory['seed'])
    seed['manualBatches'] = [dict(id='lock-a', machineId='C-04', product='R902745116', workOrder='LOCK-A', quantity=100,
        start=46266, end=46267, status='planned', planColumn=13, sequence=1, locked=True, diameter='10', setupHours=0),
        dict(id='lock-b', machineId='C-05', product='R902745116', workOrder='LOCK-B', quantity=100,
        start=46266, end=46267, status='planned', planColumn=13, sequence=2, locked=True, diameter='10', setupHours=0)]
    world = db.save_planning_state(seed, db.planning_state()['updatedAt'], mode='operational', can_manage_settings=True,
        flow_settings_version=1, route_placement_version=1, production_split_version=1, process_wait_settings_version=1)
    request = dict(requestId='shared-unlock', expectedBasis=state_hash({**world['seed'], 'chargeJourneyNotes': [], 'planningEvents': []}),
        command=dict(kind='setMachineQueueLock', args=['C-04', None]))
    saved = collab.production_command(request, B)
    expected = copy.deepcopy(world['seed']['manualBatches']); expected[0]['locked'] = False
    assert saved['current']['seed']['manualBatches'] == expected
    assert db.planning_state()['seed']['manualBatches'] == expected
    for field in set(collab.FACTS) - {'planningEvents'}:
        assert saved['current']['seed'].get(field) == world['seed'].get(field)
    assert collab.production_command(request, B)['replayed']
    with pytest.raises(HTTPException) as error:
        collab.production_command({**request, 'requestId': 'stale-unlock'}, B)
    assert error.value.status_code == 409
    before = db.planning_state()
    invalid = dict(requestId='missing-machine', expectedBasis=state_hash({**before['seed'], 'chargeJourneyNotes': [], 'planningEvents': []}),
        command=dict(kind='setMachineQueueLock', args=['MISSING', None]))
    with pytest.raises(HTTPException): collab.production_command(invalid, B)
    assert db.planning_state() == before
    with db.connection() as conn:
        assert conn.execute('SELECT COUNT(*) FROM production_commands').fetchone()[0] == 1


def test_draft_ops04_completion_keeps_private_manual_charge_and_rejects_stale_repeat(factory):
    from app.planning_delta import state_hash
    seed = copy.deepcopy(factory['seed'])
    machine = next(m for m in seed['machines'] if m['id'] == 'C-04')
    machine['currentJob'].update(batchId='actual-100', workOrder='ACTUAL-100', product='R902745116',
        quantity=100, originalQuantity=100, remainingQuantity=100, start=46266, end=46267)
    seed['manualBatches'] = [dict(id='shared-200', machineId='C-04', product='R902745116', workOrder='SHARED-200', quantity=200,
        start=46268, end=46269, status='planned', planColumn=13, sequence=1, locked=False, diameter='10', setupHours=0)]
    world = db.save_planning_state(seed, db.planning_state()['updatedAt'], mode='operational', can_manage_settings=True,
        flow_settings_version=1, route_placement_version=1, production_split_version=1, process_wait_settings_version=1)
    draft_seed = copy.deepcopy(world['seed'])
    draft_seed['manualBatches'] = [{**seed['manualBatches'][0], 'id': 'personal-700', 'workOrder': 'PERSONAL-700', 'quantity': 700}]
    draft = collab.save_scenario(scenario(draft_seed), B)
    before_lots = sum(lot['availableQuantity'] for lot in world['seed'].get('wipLots', []))
    request = dict(requestId='draft-completion', expectedBasis=state_hash({**world['seed'], 'chargeJourneyNotes': [], 'planningEvents': []}),
        command=dict(kind='completeCurrentJob', args=['C-04', 46268, 100]))
    saved = collab.production_command(request, B)
    actual = saved['current']['seed']
    assert next(m for m in actual['machines'] if m['id'] == 'C-04')['currentJob']['batchId'] == 'shared-200'
    assert sum(lot['availableQuantity'] for lot in actual['wipLots']) == before_lots + 100
    assert not any(b['id'] == 'personal-700' for b in actual['manualBatches'])
    assert collab.get_scenario(draft['id'], B) == draft
    assert collab.production_command(request, B)['replayed']
    with pytest.raises(HTTPException) as error:
        collab.production_command({**request, 'requestId': 'duplicate-completion'}, B)
    assert error.value.status_code == 409
    assert collab.get_scenario(draft['id'], B) == draft


def test_ops_snapshot03_old_browser_reordered_queue_commits_once_and_keeps_conflict_checks(factory):
    from app.planning_delta import state_hash
    seed = copy.deepcopy(factory['seed'])
    machine = next(m for m in seed['machines'] if m['id'] == 'C-04')
    machine['currentJob'].update(batchId='actual-switch-100', workOrder='ACTUAL-100', product='R902745116',
        quantity=100, originalQuantity=100, remainingQuantity=100, start=46266, end=46267)
    batch = dict(id='shared-switch-200', machineId='C-04', product='R902745116', workOrder='SHARED-200', quantity=200,
        start=46268, end=46269, status='planned', planColumn=13, sequence=1, locked=False, diameter='10', setupHours=0)
    seed['manualBatches'] = [batch, {**batch, 'id': 'shared-switch-300', 'workOrder': 'SHARED-300', 'quantity': 300, 'planColumn': 14, 'sequence': 2}]
    world = db.save_planning_state(seed, db.planning_state()['updatedAt'], mode='operational', can_manage_settings=True,
        flow_settings_version=1, route_placement_version=1, production_split_version=1, process_wait_settings_version=1)
    actual = world['seed']
    # Exact legacy JSON protocol from an already-open browser, including a
    # different storage order. Each charge keeps its actual queue position.
    fields = ['machines', 'processCurrentJobs', 'wipLots', 'productionInterruptions', 'processOperationOverrides',
              'processMasterData', 'calendarEvents', 'products', 'holidays', 'setupSettings']
    snapshot = [actual.get(k, [] if k in fields[1:5] else None) for k in fields]
    signature = json.dumps([*snapshot, list(reversed(actual['manualBatches']))])
    request = dict(requestId='old-browser-switch', expectedBasis=state_hash({**actual, 'chargeJourneyNotes': [], 'planningEvents': []}),
        command=dict(kind='replaceTurningJob', args=['C-04', batch['id'], dict(produced=False, expectedSignature=signature)]))
    stale_signature = json.loads(signature); stale_signature[-1][0]['quantity'] += 1
    invalid = copy.deepcopy(request); invalid['requestId'] = 'changed-queue'; invalid['command']['args'][2]['expectedSignature'] = json.dumps(stale_signature)
    before = db.planning_state()
    with pytest.raises(HTTPException) as error: collab.production_command(invalid, B)
    assert error.value.status_code == 422
    assert db.planning_state() == before
    saved = collab.production_command(request, B)
    after = saved['current']['seed']
    assert next(m for m in after['machines'] if m['id'] == 'C-04')['currentJob']['batchId'] == batch['id']
    assert next(b for b in after['manualBatches'] if b['id'] == 'actual-switch-100')['quantity'] == 100
    assert after.get('productionHistory') == actual.get('productionHistory')
    assert after.get('wipLots') == actual.get('wipLots')
    assert collab.production_command(request, B)['replayed']
    with pytest.raises(HTTPException) as error: collab.production_command({**request, 'requestId': 'stale-repeat'}, B)
    assert error.value.status_code == 409
    with db.connection() as conn:
        assert conn.execute('SELECT COUNT(*) FROM production_commands').fetchone()[0] == 1


def turning_scrap_world(factory):
    seed = copy.deepcopy(factory['seed'])
    seed.update(productionHistory=[], wipLots=[], wipMovements=[], productionInterruptions=[], manualBatches=[], processCurrentJobs=[], processOperationOverrides=[])
    machine = next(m for m in seed['machines'] if m['id'] == 'C-04')
    machine['currentJob'].update(batchId='scrap-1950', workOrder='SCRAP-1950', product='R902745116',
        quantity=1950, originalQuantity=1950, remainingQuantity=1950, start=46266, end=46267)
    db.save_planning_state(seed, db.planning_state()['updatedAt'], mode='operational', can_manage_settings=True,
        flow_settings_version=1, route_placement_version=1, production_split_version=1, process_wait_settings_version=1)
    return db.planning_state()


def test_ops_ts08_turning_scrap_commits_balances_once_and_rejects_stale_second_browser(factory):
    from app.planning_delta import state_hash
    world = turning_scrap_world(factory)
    draft = collab.save_scenario(scenario(world['seed']), B)
    request = dict(requestId='turning-scrap-1950', expectedBasis=state_hash({**world['seed'], 'chargeJourneyNotes': [], 'planningEvents': []}),
        command=dict(kind='completeCurrentJob', args=['C-04', 46268, 1948, 'scrap']))
    saved = collab.production_command(request, B)
    actual = saved['current']['seed']
    assert sum(l['availableQuantity'] for l in actual['wipLots']) == 1948
    assert sum(l['scrappedQuantity'] for l in actual['wipLots']) == 2
    assert sum(h['completedQuantity'] for h in actual['productionHistory'] if h['inventoryStatus'] == 'scrapped') == 2
    assert next(m for m in actual['machines'] if m['id'] == 'C-04')['currentJob']['quantity'] == 0
    assert not actual['manualBatches']
    assert not actual['productionInterruptions']
    assert collab.production_command(request, B)['replayed'] is True
    assert db.planning_state()['seed'] == actual
    assert collab.get_scenario(draft['id'], B) == draft
    with pytest.raises(HTTPException) as error:
        collab.production_command({**request, 'requestId': 'stale-other-browser'}, A)
    assert error.value.status_code == 409
    assert db.planning_state()['seed'] == actual
    with db.connection() as conn:
        rows = conn.execute('SELECT command_json FROM production_commands').fetchall()
        assert len(rows) == 1
        assert json.loads(rows[0]['command_json'])['args'][3] == 'scrap'


@pytest.mark.parametrize('extra', [[], [None], [''], ['invalid']])
def test_ops_ts09_old_or_invalid_partial_completion_does_not_write(factory, extra):
    from app.planning_delta import state_hash
    world = turning_scrap_world(factory)
    request = dict(requestId='old-browser-partial', expectedBasis=state_hash({**world['seed'], 'chargeJourneyNotes': [], 'planningEvents': []}),
        command=dict(kind='completeCurrentJob', args=['C-04', 46268, 1948, *extra]))
    with pytest.raises(HTTPException) as error:
        collab.production_command(request, B)
    assert error.value.status_code == 422
    assert 'kalan miktar' in error.value.detail.lower()
    if not extra or extra == [None]:
        assert 'Yedekle ve beklemeden çıkar' in error.value.detail
    assert db.planning_state() == world
    with db.connection() as conn:
        assert conn.execute('SELECT COUNT(*) FROM production_commands').fetchone()[0] == 0


def test_draft_pub06_lock_and_note_chain_allows_preview_but_physical_output_requires_review(factory):
    from app.planning_delta import state_hash
    seed = copy.deepcopy(factory['seed'])
    seed['manualBatches'] = [dict(id='lock-preview', machineId='C-04', product='R902745116', workOrder='LOCK-PREVIEW', quantity=100,
        start=46266, end=46267, status='planned', planColumn=13, sequence=1, locked=True, diameter='10', setupHours=0)]
    world = db.save_planning_state(seed, db.planning_state()['updatedAt'], mode='operational', can_manage_settings=True,
        flow_settings_version=1, route_placement_version=1, production_split_version=1, process_wait_settings_version=1)
    draft = collab.save_scenario({**scenario(world['seed']), 'worldRevision': world['updatedAt']}, A)
    unlock = dict(requestId='preview-unlock', expectedBasis=state_hash({**world['seed'], 'chargeJourneyNotes': [], 'planningEvents': []}),
        command=dict(kind='setMachineQueueLock', args=['C-04', None]))
    collab.production_command(unlock, B)
    note = dict(chargeKey='lock-preview', segmentId='delay-test', kind='delay', process='turning', start=46266, end=46267, note='Reviewed test note')
    collab.production_command(dict(requestId='preview-note', expectedBasis=state_hash([]), command=dict(kind='saveJourneyNote', args=[note])), B)
    current = db.planning_state()
    preview = collab.publication_preview(draft['id'], dict(revision=draft['revision'], worldRevision=current['updatedAt'], previousId=None), A)
    assert preview['previewId']
    assert db.planning_state() == current
    assert collab.collaboration_status()['publicationId'] is None
    delivery = copy.deepcopy(factory['commands'][0])
    basis = copy.deepcopy(current['seed'])
    lot = next(row for row in basis['wipLots'] if row['id'] == 'lot-a')
    ids = {value for value in [lot['id'], lot.get('sourceHistoryEntryId'), lot.get('sourceBatchId'), lot.get('parentLotId')] if value}
    for field in ['wipLots', 'wipMovements', 'productionHistory']:
        basis[field] = [row for row in basis.get(field, []) if any(isinstance(value, str) and value in ids for value in row.values())]
    basis.update(chargeJourneyNotes=[], planningEvents=[], planNeedsRecalculation=False, lastAutomaticPlan=None, planRunSequence=None)
    delivery['expectedBasis'] = state_hash(basis)
    collab.production_command(delivery, A)
    physical = db.planning_state()
    with pytest.raises(HTTPException) as error:
        collab.publication_preview(draft['id'], dict(revision=draft['revision'], worldRevision=physical['updatedAt'], previousId=None), A)
    assert error.value.status_code == 409
    assert 'Bu sırayla yeniden hesapla' in error.value.detail
    assert db.planning_state() == physical
    assert collab.collaboration_status()['publicationId'] is None


@pytest.mark.parametrize('process,resource,next_processes', [
    ('drilling', 'D-01', ['deburring', 'gkm']),
    ('deburring', 'B-01-S1', ['gkm']),
    ('gkm', 'V-01', []),
])
def test_draft_reset11_saved_reset_publishes_future_choices_only(factory, process, resource, next_processes):
    seed = copy.deepcopy(factory['seed'])
    lot = seed['wipLots'][0]
    lot.update(nextProcess=process, stage=f'{process}-queue')
    lot['completedSteps'] = lot['completedSteps'][:1]
    for prior in (['drilling'] if process == 'deburring' else ['drilling', 'deburring'] if process == 'gkm' else []):
        lot['completedSteps'].append(dict(lot['completedSteps'][0], process=prior, resourceId='D-01' if prior == 'drilling' else 'B-01-S1'))
    current = dict(resourceId=resource, resourceName=process, process=process, batchId=lot['id'],
        operationId=f"{lot['id']}:{process}", wipLotId=lot['id'], workOrder=lot['workOrder'],
        product=lot['product'], family=lot['family'], originalQuantity=100, remainingQuantity=100,
        readyAt=46279, start=46279, end=46280, setupKey=lot['product'], unitsPerShift=100,
        setupHours=0, updatedAt='2026-09-15T00:00:00Z')
    seed['processCurrentJobs'] = [current]
    running_choice = dict(batchId=lot['id'], process=process, resourceId=resource,
        requestedStart=46279, routeMode='manual', updatedAt='2026-09-15T00:00:00Z')
    seed['processOperationOverrides'] = [running_choice] + [dict(running_choice, process=p, requestedStart=46300) for p in next_processes]
    locked = dict(id='reset-locked', machineId='C-04', product=lot['product'], workOrder='RESET-11', quantity=100,
        start=46280, end=46281, status='planned', planColumn=13, sequence=1,
        locked=True, routeCommitted=True, routeTargetDate='2026-10-31', diameter='10', setupHours=0)
    seed['manualBatches'] = [locked, dict(locked, id='reset-route-only', locked=False, planColumn=14, sequence=2)]
    db.save_planning_state(seed, db.planning_state()['updatedAt'], mode='operational', can_manage_settings=True,
        flow_settings_version=1, route_placement_version=1, production_split_version=1, process_wait_settings_version=1)
    world = db.planning_state()
    saved = collab.save_scenario({**scenario(world['seed']), 'worldRevision': world['updatedAt']}, A)
    cleared_lock = {k: v for k, v in locked.items() if k not in ['routeCommitted', 'routeTargetDate']}
    change = dict(requestId=f'reset-{process}', revision=saved['revision'], worldRevision=world['updatedAt'],
        delta={'set': {'planningResetVersion': 1, 'planNeedsRecalculation': False,
            'manualBatches': [cleared_lock], 'processOperationOverrides': [running_choice]}, 'arrays': {}, 'remove': []})
    accepted = collab.patch_scenario(saved['id'], change, A)['scenario']
    loaded = collab.get_scenario(saved['id'], A)
    assert loaded['seed']['planningResetVersion'] == 1
    assert db.planning_state() == world
    with pytest.raises(HTTPException) as stale:
        collab.patch_scenario(saved['id'], {**change, 'requestId': 'old-tab'}, A)
    assert stale.value.status_code == 409
    preview = collab.publication_preview(saved['id'], dict(revision=accepted['revision'], worldRevision=world['updatedAt'], previousId=None), A)
    assert db.planning_state() == world
    published = collab.publish_scenario(saved['id'], preview, A)
    after = db.planning_state()['seed']
    assert 'planningResetVersion' not in after
    assert after['processOperationOverrides'] == [running_choice]
    for field in ['processCurrentJobs', 'wipLots', 'productionHistory', 'productionInterruptions', 'machines']:
        assert after.get(field) == world['seed'].get(field)
    assert len(after['manualBatches']) == 1
    for key in ['id', 'machineId', 'product', 'workOrder', 'quantity', 'planColumn', 'locked']:
        assert after['manualBatches'][0][key] == locked[key]
    assert not after['manualBatches'][0].get('routeCommitted')
    assert collab.publish_scenario(saved['id'], preview, A)['publicationId'] == published['publicationId']


@pytest.mark.parametrize('change', ['remove', 'null', 'replacement', 'import'])
def test_draft_reset13_ordinary_save_cannot_erase_recorded_clear(factory, change):
    world = db.planning_state()
    saved = collab.save_scenario({**scenario({**factory['seed'], 'planningResetVersion': 1}),
        'worldRevision': world['updatedAt']}, A)
    with db.connection() as conn:
        versions_before = conn.execute('SELECT COUNT(*) FROM scenario_versions').fetchone()[0]
        receipts_before = conn.execute('SELECT COUNT(*) FROM scenario_requests').fetchone()[0]
    # An older client's world merge omits the field; the generic delta then removes it.
    with pytest.raises(HTTPException) as rejected:
        if change in ('replacement', 'import'):
            seed = copy.deepcopy(saved['seed'])
            del seed['planningResetVersion']
            collab.save_scenario({**saved, 'seed': seed}, A, imported=change == 'import')
        else:
            delta = {'set': {'planningResetVersion': None} if change == 'null' else {},
                     'remove': ['planningResetVersion'] if change == 'remove' else [], 'arrays': {}}
            collab.patch_scenario(saved['id'], dict(requestId='lost-reset', revision=saved['revision'],
                worldRevision=world['updatedAt'], delta=delta), A)
    assert rejected.value.status_code == 422
    assert 'Planı Temizle' in rejected.value.detail
    assert 'yenileyin' in rejected.value.detail
    assert collab.get_scenario(saved['id'], A) == saved
    assert db.planning_state() == world
    with db.connection() as conn:
        assert conn.execute('SELECT COUNT(*) FROM scenario_versions').fetchone()[0] == versions_before
        assert conn.execute('SELECT COUNT(*) FROM scenario_requests').fetchone()[0] == receipts_before


def test_draft_reset14_explicit_history_restore_keeps_cas_and_receipt(factory):
    world = db.planning_state()
    saved = collab.save_scenario({**scenario({**factory['seed'], 'planningResetVersion': 1}),
        'worldRevision': world['updatedAt']}, A)
    request = dict(requestId='undo-clear', revision=saved['revision'], worldRevision=world['updatedAt'],
        resetAction='history-restore', delta={'set': {}, 'remove': ['planningResetVersion'], 'arrays': {}})
    with pytest.raises(HTTPException) as denied:
        collab.patch_scenario(saved['id'], request, B)
    assert denied.value.status_code == 404
    from app.main import ScenarioDeltaRequest
    request = ScenarioDeltaRequest.model_validate(request).model_dump()
    accepted = collab.patch_scenario(saved['id'], request, A)
    assert 'planningResetVersion' not in accepted['scenario']['seed']
    assert collab.patch_scenario(saved['id'], request, A)['replayed'] is True
    with pytest.raises(HTTPException) as conflict:
        collab.patch_scenario(saved['id'], {**request, 'requestId': 'stale-undo'}, A)
    assert conflict.value.status_code == 409
    assert db.planning_state() == world


def test_draft_reset17_optional_history_field_preserves_old_receipt_identity(factory):
    world = db.planning_state()
    saved = collab.save_scenario({**scenario({**factory['seed'], 'planningResetVersion': 1}),
        'worldRevision': world['updatedAt']}, A)
    request = dict(requestId='old-request', revision=saved['revision'], worldRevision=world['updatedAt'],
        delta={'set': {}, 'remove': [], 'arrays': {}})
    accepted = collab.patch_scenario(saved['id'], request, A)
    repeated = collab.patch_scenario(saved['id'], {**request, 'resetAction': None}, A)
    assert repeated['replayed'] is True
    assert repeated['appliedRevision'] == accepted['appliedRevision']
    assert repeated['scenario']['seed']['planningResetVersion'] == 1
    with pytest.raises(HTTPException) as changed:
        collab.patch_scenario(saved['id'], {**request, 'resetAction': 'history-restore'}, A)
    assert changed.value.status_code == 409


def test_fb_lock03_all_queue_locks_are_atomic_retry_safe_and_plan_neutral(factory):
    from app.planning_delta import state_hash
    seed = copy.deepcopy(factory['seed'])
    seed['manualBatches'] = [dict(id=f'bulk-{i}', machineId=machine, product='R902745116', workOrder=f'BULK-{i}', quantity=100,
        start=46266, end=46267, status='planned', planColumn=13, sequence=i+1, locked=bool(i), diameter='10', setupHours=0)
        for i, machine in enumerate(['C-04', 'C-05'])]
    db.save_planning_state(seed, db.planning_state()['updatedAt'], mode='operational', can_manage_settings=True,
        flow_settings_version=1, route_placement_version=1, production_split_version=1, process_wait_settings_version=1)
    for locked in [True, False]:
        before = db.planning_state()
        request = dict(requestId=f'bulk-{locked}', expectedBasis=state_hash({**before['seed'], 'chargeJourneyNotes': [], 'planningEvents': []}),
            command=dict(kind='setAllMachineQueueLocks', args=[locked]))
        saved = collab.production_command(request, B)
        expected = [{**row, 'locked': locked} for row in before['seed']['manualBatches']]
        assert saved['current']['seed']['manualBatches'] == expected
        assert db.planning_state()['seed']['manualBatches'] == expected
        for field in set(before['seed']) - {'manualBatches', 'planningEvents'}:
            assert saved['current']['seed'].get(field) == before['seed'].get(field), field
        assert collab.production_command(request, B)['replayed']
        with pytest.raises(HTTPException) as error:
            collab.production_command({**request, 'requestId': f'stale-{locked}'}, B)
        assert error.value.status_code == 409
    before = db.planning_state()
    request = dict(requestId='invalid-bulk', expectedBasis=state_hash({**before['seed'], 'chargeJourneyNotes': [], 'planningEvents': []}),
        command=dict(kind='setAllMachineQueueLocks', args=['false']))
    with pytest.raises(HTTPException): collab.production_command(request, B)
    assert db.planning_state() == before
    with db.connection() as conn:
        conn.execute("CREATE TRIGGER fail_bulk_receipt BEFORE INSERT ON production_commands BEGIN SELECT RAISE(ABORT, 'injected bulk failure'); END")
    with pytest.raises(Exception, match='injected bulk failure'):
        collab.production_command({**request, 'requestId': 'rollback-bulk', 'command': dict(kind='setAllMachineQueueLocks', args=[True])}, B)
    assert db.planning_state() == before

@pytest.mark.parametrize('outcome', ['approve', 'conflict', 'rollback'])
def test_draft_lock08_shared_locks_change_only_on_reviewed_admin_publication(factory, outcome):
    seed = copy.deepcopy(factory['seed'])
    batch = dict(id='draft-lock-kept', machineId='C-04', product='R902745116', workOrder='LOCK-08-A', quantity=100,
        start=46266, end=46267, status='planned', planColumn=13, sequence=1, locked=True, diameter='10', setupHours=0)
    seed['manualBatches'] = [batch, dict(batch, id='draft-lock-removed', workOrder='LOCK-08-B', planColumn=14, sequence=2)]
    db.save_planning_state(seed, db.planning_state()['updatedAt'], mode='operational', can_manage_settings=True,
        flow_settings_version=1, route_placement_version=1, production_split_version=1, process_wait_settings_version=1)
    world = db.planning_state()
    proposal = copy.deepcopy(world['seed'])
    proposal['manualBatches'] = [{**batch, 'locked': False}]
    proposal['planNeedsRecalculation'] = False
    saved = collab.save_scenario({**scenario(proposal), 'worldRevision': world['updatedAt']}, B)
    assert [(row['id'], row['locked']) for row in saved['seed']['manualBatches']] == [('draft-lock-kept', False)]
    assert db.planning_state() == world
    saved = collab.share_scenario(saved['id'], saved['revision'], True, B)
    reloaded = collab.get_scenario(saved['id'], A)
    assert reloaded['seed']['manualBatches'] == saved['seed']['manualBatches']
    request = dict(revision=saved['revision'], worldRevision=world['updatedAt'], previousId=None)
    with pytest.raises(HTTPException) as denied:
        collab.publication_preview(saved['id'], request, B)
    assert denied.value.status_code == 403
    preview = collab.publication_preview(saved['id'], request, A)
    changes = {row['id']: row for row in preview['changes']}
    assert changes['draft-lock-kept']['before']['locked'] is True
    assert changes['draft-lock-kept']['after']['locked'] is False
    assert changes['draft-lock-removed']['after'] is None
    assert db.planning_state() == world, 'Neither sharing nor review may unlock shared work.'
    with pytest.raises(HTTPException) as denied:
        collab.publish_scenario(saved['id'], preview, B)
    assert denied.value.status_code == 403
    if outcome == 'conflict':
        updated = copy.deepcopy(world['seed'])
        updated['planNeedsRecalculation'] = not updated.get('planNeedsRecalculation', False)
        db.save_planning_state(updated, world['updatedAt'], can_manage_settings=True)
        changed_world = db.planning_state()
        with pytest.raises(HTTPException) as stale:
            collab.publish_scenario(saved['id'], preview, A)
        assert stale.value.status_code == 409
        assert db.planning_state() == changed_world
        assert all(row['locked'] for row in changed_world['seed']['manualBatches'])
        return
    if outcome == 'rollback':
        with db.connection() as conn:
            conn.execute("CREATE TRIGGER reject_lock_publication BEFORE INSERT ON published_plans BEGIN SELECT RAISE(ABORT, 'injected lock approval failure'); END")
        with pytest.raises(Exception, match='injected lock approval failure'):
            collab.publish_scenario(saved['id'], preview, A)
        assert db.planning_state() == world
        assert collab.collaboration_status()['publicationId'] is None
        return
    published = collab.publish_scenario(saved['id'], preview, A)
    after = db.planning_state()['seed']
    assert [(row['id'], row['locked']) for row in after['manualBatches']] == [('draft-lock-kept', False)]
    for field in collab.FACTS:
        assert after.get(field) == world['seed'].get(field)
    assert [row['currentJob'] for row in after['machines']] == [row['currentJob'] for row in world['seed']['machines']]
    assert after['orders'] == world['seed']['orders']
    assert published['activePublication']['approvedBy']['id'] == A.id
    assert collab.publish_scenario(saved['id'], preview, A)['replayed'] is True


def test_step08_stage_scope_survives_save_reload_and_reviewed_publication(factory):
    original = db.planning_state()
    proposal = copy.deepcopy(factory['seed'])
    proposal['plannedThroughProcess'] = 'drilling'
    proposal['initialProcessPlanComplete'] = False
    proposal['planNeedsRecalculation'] = False
    saved = collab.save_scenario({**scenario(proposal), 'worldRevision': original['updatedAt']}, A)
    assert saved['seed']['plannedThroughProcess'] == 'drilling'
    assert collab.get_scenario(saved['id'], A)['seed']['plannedThroughProcess'] == 'drilling'
    assert db.planning_state() == original
    preview = collab.publication_preview(saved['id'], dict(revision=saved['revision'], worldRevision=original['updatedAt'], previousId=None), A)
    collab.publish_scenario(saved['id'], preview, A)
    published = db.planning_state()['seed']
    assert published['plannedThroughProcess'] == 'drilling'
    assert published['initialProcessPlanComplete'] is False
    for field in collab.FACTS:
        assert published.get(field) == original['seed'].get(field)


def test_past08_downstream_plan_floor_survives_save_reload_and_reviewed_publication(factory):
    from app.production_merge import OPERATIONS, REFRESH_GROUPS

    assert 'downstreamPlanFloorAt' in OPERATIONS
    assert 'downstreamPlanFloorAt' in REFRESH_GROUPS['physical']['fields']

    original = db.planning_state()
    proposal = copy.deepcopy(factory['seed'])
    proposal['downstreamPlanFloorAt'] = '2026-12-09'
    proposal['planNeedsRecalculation'] = False
    saved = collab.save_scenario({**scenario(proposal), 'worldRevision': original['updatedAt']}, A)
    assert saved['seed']['downstreamPlanFloorAt'] == '2026-12-09'
    assert collab.get_scenario(saved['id'], A)['seed']['downstreamPlanFloorAt'] == '2026-12-09'
    preview = collab.publication_preview(saved['id'], dict(revision=saved['revision'], worldRevision=original['updatedAt'], previousId=None), A)
    collab.publish_scenario(saved['id'], preview, A)
    published = db.planning_state()['seed']
    assert published['downstreamPlanFloorAt'] == '2026-12-09'
    for field in collab.FACTS:
        assert published.get(field) == original['seed'].get(field)


def test_step09_invalid_area_stage_rejects_without_any_write(factory):
    original = db.planning_state()
    proposal = copy.deepcopy(factory['seed'])
    proposal['plannedThroughProcess'] = 'gtm'
    with pytest.raises(HTTPException) as error:
        collab.save_scenario({**scenario(proposal), 'worldRevision': original['updatedAt']}, A)
    assert error.value.status_code == 422
    assert db.planning_state() == original
    with db.connection() as conn:
        assert conn.execute('SELECT COUNT(*) FROM published_plans').fetchone()[0] == 0


@pytest.mark.parametrize('field', ['plannedThroughProcess', 'initialProcessPlanComplete'])
def test_step13_old_save_cannot_remove_initial_plan_state(factory, field):
    proposal = copy.deepcopy(factory['seed'])
    proposal.update(plannedThroughProcess='drilling', initialProcessPlanComplete=False)
    saved = collab.save_scenario(scenario(proposal), A)
    old_client = copy.deepcopy(saved)
    del old_client['seed'][field]
    with pytest.raises(HTTPException) as error:
        collab.save_scenario(old_client, A)
    assert error.value.status_code == 422
    assert collab.get_scenario(saved['id'], A) == saved


def _drilling_queue_world(factory):
    seed = copy.deepcopy(factory['seed'])
    seed['planNeedsRecalculation'] = False
    seed['processCurrentJobs'] = []
    seed['manualBatches'] = [
        dict(
            id='torna-stable-1', machineId='C-04', product='R902745116', workOrder='TORNA-STABLE-1',
            quantity=600, orderQuantity=600, batchSize=600, dailyRate=1000, availableStart=46290, planEnd=46320,
            start=46290, end=46291, status='planned', planColumn=13, sequence=1, locked=False,
            diameter='10', setupHours=0, runHours=24, existingQuantity=0, reason='', explanation='',
        ),
    ]
    # Prepare 3 drilling-queue WIP lots on D-01 with legacy bystander requestedStart pins.
    base_lot = copy.deepcopy(seed['wipLots'][0])
    base_hist = copy.deepcopy(seed['productionHistory'][0])
    lots = []
    histories = []
    for idx, suffix in enumerate(['l1', 'l2', 'l3'], start=1):
        h = copy.deepcopy(base_hist)
        h.update(id=f'de-hist-{suffix}', workOrder=f'DE-{suffix.upper()}', originalQuantity=100, completedQuantity=100, inventoryStatus='semi-finished', completedAt=46275)
        histories.append(h)
        l = copy.deepcopy(base_lot)
        l.update(
            id=f'de-lot-{suffix}',
            sourceHistoryEntryId=h['id'],
            sourceBatchId=h['id'],
            workOrder=h['workOrder'],
            stage='drilling-queue',
            nextProcess='drilling',
            availableQuantity=100,
            originalQuantity=100,
            deliveredQuantity=0,
            scrappedQuantity=0,
            readyAt=46276,
            completedSteps=[base_lot['completedSteps'][0]],
        )
        lots.append(l)
    seed['productionHistory'] = histories
    seed['wipLots'] = lots
    seed['processOperationOverrides'] = [
        dict(batchId='de-lot-l1', process='drilling', resourceId='D-01', requestedStart=46280, queueOrder=0, updatedAt='2026-09-15T00:00:00Z'),
        dict(batchId='de-lot-l2', process='drilling', resourceId='D-01', requestedStart=46281, queueOrder=1, routeMode='manual', updatedAt='2026-09-15T00:00:00Z'),
        dict(batchId='de-lot-l3', process='drilling', resourceId='D-01', requestedStart=46282, queueOrder=2, updatedAt='2026-09-15T00:00:00Z'),
    ]
    db.save_planning_state(
        seed, db.planning_state()['updatedAt'], mode='operational', can_manage_settings=True,
        flow_settings_version=1, route_placement_version=1, production_split_version=1, process_wait_settings_version=1,
    )
    return db.planning_state()


def test_collab_data_entry_01_normal_wip_finish_compacts_overrides_and_keeps_plan_clean(factory):
    from app.planning_delta import state_hash
    world = _drilling_queue_world(factory)
    before_batches = copy.deepcopy(world['seed']['manualBatches'])
    request = dict(
        requestId='collab-de-01-normal-finish',
        expectedBasis=state_hash({**world['seed'], 'chargeJourneyNotes': [], 'planningEvents': []}),
        command=dict(
            kind='finishWipOperation',
            args=[dict(
                lotId='de-lot-l2', process='drilling', resourceId='D-01', resourceName='Delme',
                quantity=100, startedAt=46276, completedAt=46276.25,
            )],
        ),
    )
    saved = collab.production_command(request, O)
    actual = saved['current']['seed']
    assert actual['planNeedsRecalculation'] is False
    assert actual['manualBatches'] == before_batches
    overrides = actual.get('processOperationOverrides', [])
    assert not any(o['batchId'] == 'de-lot-l2' and o['process'] == 'drilling' for o in overrides)
    l3_override = next(o for o in overrides if o['batchId'] == 'de-lot-l3' and o['process'] == 'drilling')
    assert l3_override['routeMode'] == 'priority'
    assert l3_override['requestedStart'] == 0
    assert l3_override['queueOrder'] == 1


def test_collab_data_entry_02_scrap_wip_finish_marks_plan_needs_recalculation(factory):
    from app.planning_delta import state_hash
    world = _drilling_queue_world(factory)
    request = dict(
        requestId='collab-de-02-scrap-finish',
        expectedBasis=state_hash({**world['seed'], 'chargeJourneyNotes': [], 'planningEvents': []}),
        command=dict(
            kind='finishWipOperation',
            args=[dict(
                lotId='de-lot-l2', process='drilling', resourceId='D-01', resourceName='Delme',
                quantity=80, remainderAction='scrap', startedAt=46276, completedAt=46276.25,
            )],
        ),
    )
    saved = collab.production_command(request, O)
    assert saved['current']['seed']['planNeedsRecalculation'] is True


def test_collab_data_entry_03_deliver_journey_wip_preserves_manual_batches_and_marks_recalc(factory):
    from app.planning_delta import state_hash
    seed = copy.deepcopy(factory['seed'])
    seed['planNeedsRecalculation'] = False
    # Shift C-04 availableStart far into the future so any unintended Torna recalculation would shift manualBatches.
    c04 = next(m for m in seed['machines'] if m['id'] == 'C-04')
    c04['availableStart'] = 46320
    c04['currentJob'] = {**c04['currentJob'], 'product': '', 'workOrder': '', 'quantity': 0, 'originalQuantity': 0, 'remainingQuantity': 0, 'start': 0, 'end': 0}
    seed['manualBatches'] = [
        dict(
            id='deliver-stable-batch', machineId='C-04', product='R902745116', workOrder='DELIVER-STABLE',
            quantity=400, orderQuantity=400, batchSize=400, dailyRate=1000, availableStart=46290, planEnd=46320,
            start=46290, end=46291, status='planned', planColumn=13, sequence=1, locked=False,
            diameter='10', setupHours=0, runHours=24, existingQuantity=0, reason='', explanation='',
        ),
    ]
    db.save_planning_state(
        seed, db.planning_state()['updatedAt'], mode='operational', can_manage_settings=True,
        flow_settings_version=1, route_placement_version=1, production_split_version=1, process_wait_settings_version=1,
    )
    world = db.planning_state()
    before_batches = copy.deepcopy(world['seed']['manualBatches'])

    delivery = copy.deepcopy(factory['commands'][0])
    delivery['requestId'] = 'collab-de-03-deliver'
    basis = copy.deepcopy(world['seed'])
    lot = next(row for row in basis['wipLots'] if row['id'] == 'lot-a')
    ids = {value for value in [lot['id'], lot.get('sourceHistoryEntryId'), lot.get('sourceBatchId'), lot.get('parentLotId')] if value}
    for field in ['wipLots', 'wipMovements', 'productionHistory']:
        basis[field] = [row for row in basis.get(field, []) if any(isinstance(value, str) and value in ids for value in row.values())]
    basis.update(chargeJourneyNotes=[], planningEvents=[], planNeedsRecalculation=False, lastAutomaticPlan=None, planRunSequence=None)
    delivery['expectedBasis'] = state_hash(basis)

    saved = collab.production_command(delivery, A)
    actual = saved['current']['seed']
    assert actual['manualBatches'] == before_batches
    assert actual['planNeedsRecalculation'] is True


def test_collab_data_entry_04_routine_downstream_progress_allows_draft_preview_while_scrap_blocks(factory):
    from fastapi import HTTPException
    from app.planning_delta import state_hash
    world = _drilling_queue_world(factory)
    draft = collab.save_scenario(
        {**scenario(copy.deepcopy(world['seed'])), 'id': 'routine-preview-draft', 'name': 'Routine Preview Draft', 'worldRevision': world['updatedAt']},
        A,
    )

    # 1) Routine non-scrap finishWipOperation on shared world -> draft publication_preview must succeed
    cmd_ok = dict(
        requestId='collab-de-04-routine',
        expectedBasis=state_hash({**world['seed'], 'chargeJourneyNotes': [], 'planningEvents': []}),
        command=dict(
            kind='finishWipOperation',
            args=[dict(
                lotId='de-lot-l2', process='drilling', resourceId='D-01', resourceName='Delme',
                quantity=100, startedAt=46276, completedAt=46276.25,
            )],
        ),
    )
    res_ok = collab.production_command(cmd_ok, O)
    assert res_ok['current']['seed']['planNeedsRecalculation'] is False
    preview = collab.publication_preview(draft['id'], {'revision': draft['revision'], 'worldRevision': res_ok['appliedRevision'], 'previousId': None}, A)
    assert preview['previewId']

    # 2) Scrap finishWipOperation on shared world -> draft publication_preview must reject with 409
    world2 = db.planning_state()
    cmd_scrap = dict(
        requestId='collab-de-04-scrap',
        expectedBasis=state_hash({**world2['seed'], 'chargeJourneyNotes': [], 'planningEvents': []}),
        command=dict(
            kind='finishWipOperation',
            args=[dict(
                lotId='de-lot-l3', process='drilling', resourceId='D-01', resourceName='Delme',
                quantity=80, remainderAction='scrap', startedAt=46276.3, completedAt=46276.5,
            )],
        ),
    )
    res_scrap = collab.production_command(cmd_scrap, O)
    assert res_scrap['current']['seed']['planNeedsRecalculation'] is True
    with pytest.raises(HTTPException) as err:
        collab.publication_preview(draft['id'], {'revision': draft['revision'], 'worldRevision': res_scrap['appliedRevision'], 'previousId': None}, A)
    assert err.value.status_code == 409
