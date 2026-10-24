"""Local-only server for reproducible UI tests against real JSON snapshots."""
from server.app import create_app
from server.provider import ESPNProvider
from tests.test_api import FixtureClient

if __name__ == '__main__':
    create_app(ESPNProvider(FixtureClient())).run(host='127.0.0.1', port=5002, debug=False)
