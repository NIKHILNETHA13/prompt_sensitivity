def test_health_and_info():
    from fastapi.testclient import TestClient
    from backend.app.main import app
    c = TestClient(app)
    r = c.get('/api/health')
    assert r.status_code == 200 and r.json()['status'] == 'ok'
    r = c.get('/api/info')
    assert r.status_code == 200 and 'datasets' in r.json()['modules']


def test_datasets_registry():
    from fastapi.testclient import TestClient
    from backend.app.main import app
    c = TestClient(app)
    r = c.get('/api/datasets')
    assert r.status_code == 200
    data = r.json()
    keys = {d['key'] for d in data['datasets']}
    assert {'gsm8k', 'mmlu_pro', 'arc_challenge', 'ifeval'} <= keys
    for d in data['datasets']:
        assert d.get('hf_path') and d.get('task_type') and d.get('answer_format')
