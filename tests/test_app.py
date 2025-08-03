import pytest
from app import create_app, db
from app.models import URL
import json

@pytest.fixture
def client():
    app = create_app()
    app.config['TESTING'] = True
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'  # In-memory DB for testing
    with app.test_client() as client:
        with app.app_context():
            db.create_all()
        yield client

def extract_code_from_url(short_url):
    return short_url.rsplit('/', 1)[-1]

def test_shorten_valid_url(client):
    response = client.post('/api/shorten', json={'url': 'https://example.com'})
    data = response.get_json()
    assert response.status_code == 201
    assert 'short_url' in data
    assert data['original_url'] == 'https://example.com'

def test_shorten_invalid_url(client):
    response = client.post('/api/shorten', json={'url': 'not-a-valid-url'})
    data = response.get_json()
    assert response.status_code == 400
    assert 'error' in data

def test_redirect_valid_code(client):
    # Shorten a URL first
    res = client.post('/api/shorten', json={'url': 'https://example.com'})
    data = res.get_json()
    code = extract_code_from_url(data['short_url'])

    # Try redirecting
    redirect_res = client.get(f'/{code}', follow_redirects=False)
    assert redirect_res.status_code == 302
    assert 'Location' in redirect_res.headers

def test_redirect_invalid_code(client):
    res = client.get('/nonexistent', follow_redirects=False)
    assert res.status_code == 404
    assert 'error' in res.get_json()

def test_stats_endpoint(client):
    # Shorten a URL
    res = client.post('/api/shorten', json={'url': 'https://example.com'})
    data = res.get_json()
    code = extract_code_from_url(data['short_url'])

    # Trigger one redirect
    client.get(f'/{code}')

    # Check stats
    stats_res = client.get(f'/api/stats/{code}')
    data = stats_res.get_json()
    assert stats_res.status_code == 200
    assert data['url'] == 'https://example.com'
    assert data['clicks'] == 1
    assert 'created_at' in data
