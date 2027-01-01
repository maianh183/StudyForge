from fastapi.testclient import TestClient

from app.main import app


def test_provider_status_distinguishes_operational_state():
    response = TestClient(app).get('/api/ai/providers')
    assert response.status_code == 200
    providers = {item['provider']: item for item in response.json()}
    assert providers['mock']['registered'] is True
    assert providers['mock']['implemented'] is True
    assert providers['mock']['operational'] is True
    assert providers['openai']['registered'] is True
    assert providers['openai']['implemented'] is False
    assert providers['openai']['operational'] is False


def test_health_response_shape():
    response = TestClient(app).get('/api/health')
    assert response.status_code == 200
    assert response.json() == {'status': 'ok', 'service': 'studyforge-api'}
