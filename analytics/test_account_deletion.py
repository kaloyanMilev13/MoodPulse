import database
import importlib.util
import sys
from pathlib import Path
from copy import deepcopy


def test_clear_user_memory(monkeypatch):
    monkeypatch.setattr(database, "_memory_readings", [
        {"user_id": 1001, "value": 75},
        {"user_id": 1002, "value": 82},
    ])

    monkeypatch.setattr(database, "_memory_journal_entries", [
        {"user_id": 1001, "content": "Test journal A"},
        {"user_id": 1002, "content": "Test journal B"},
    ])

    database.clear_user_memory(1001)

    assert database._memory_readings == [
        {"user_id": 1002, "value": 82}
    ]

    assert database._memory_journal_entries == [
        {"user_id": 1002, "content": "Test journal B"}
    ]


def test_flask_user_state_cleanup(monkeypatch):
    # Prevent real database initialization.
    monkeypatch.setattr(database, "init", lambda: None)
    monkeypatch.setattr(database, "storage", lambda: "postgresql")

    monkeypatch.setattr(
        database,
        "key_vault_secret",
        lambda: "isolated-test-secret"
    )

    monkeypatch.setitem(sys.modules, "deepface.DeepFace", None)

    # Isolate temporary database memory.
    monkeypatch.setattr(database, "_memory_readings", [])
    monkeypatch.setattr(database, "_memory_journal_entries", [])

    # Locate the Flask application.
    app_path = (
        Path(__file__).resolve().parents[1]
        / "backend" / "app.py"
    )

    monkeypatch.syspath_prepend(str(app_path.parent))

    spec = importlib.util.spec_from_file_location(
        "moodpulse_test_app", app_path
    )

    module = importlib.util.module_from_spec(spec)

    monkeypatch.setitem(
        sys.modules, "moodpulse_test_app", module
    )

    spec.loader.exec_module(module)

    module.app.config["TESTING"] = True

    # Create two fictional users.
    user_a = 1001
    user_b = 1002

    module._user_state(user_a)["logs"].append("happy")
    module._user_state(user_b)["logs"].append("neutral")

    module._user_state(user_a)["sensor_session_active"] = True
    module._user_state(user_b)["sensor_session_active"] = True

    expected_user_b = deepcopy(module.user_states[user_b])

    # Simulate database operations.
    password = "TemporaryTestPassword!"
    password_hash = module.password_hasher.hash(password)

    monkeypatch.setattr(
        database,
        "user_by_id",
        lambda user_id: {"id": user_id}
    )

    monkeypatch.setattr(
        database,
        "user_password_hash",
        lambda user_id: password_hash
    )

    monkeypatch.setattr(
        database,
        "delete_user_account",
        lambda user_id, verified_hash: (
            user_id == user_a
            and verified_hash == password_hash
        )
    )

    # Create an authenticated Flask session.
    client = module.app.test_client()

    with client.session_transaction() as session:
        session["user_id"] = user_a

    # Call the account deletion endpoint.
    response = client.delete(
        "/api/auth/delete-account",
        json={"password": password},
        headers={"Origin": "http://localhost"}
    )

    # Verify successful deletion.
    assert response.status_code == 200

    # Verify temporary user state cleanup.
    assert user_a not in module.user_states
    assert module.user_states[user_b] == expected_user_b

    # Verify authentication session cleanup.
    with client.session_transaction() as session:
        assert "user_id" not in session

def test_concurrent_request_protection(monkeypatch):
    import threading

    monkeypatch.setattr(database, "init", lambda: None)
    monkeypatch.setattr(database, "storage", lambda: "postgresql")
    monkeypatch.setattr(
        database,
        "key_vault_secret",
        lambda: "isolated-test-secret"
    )

    monkeypatch.setitem(sys.modules, "deepface.DeepFace", None)

    app_path = (
        Path(__file__).resolve().parents[1]
        / "backend" / "app.py"
    )

    monkeypatch.syspath_prepend(str(app_path.parent))

    spec = importlib.util.spec_from_file_location(
        "moodpulse_concurrency_test", app_path
    )

    module = importlib.util.module_from_spec(spec)

    monkeypatch.setitem(
        sys.modules, "moodpulse_concurrency_test", module
    )

    spec.loader.exec_module(module)

    user_id = 1001

    monkeypatch.setattr(
        database,
        "user_by_id",
        lambda uid: {
            "id": uid,
            "name": "Concurrency Test User",
            "email": "concurrency@example.com",
            "age": 22,
            "gender": "male",
            "height_cm": 175,
            "weight_kg": 70,
            "data_processing_consent": True,
            "data_processing_consent_at": None,
            "data_processing_consent_version": "2026-11-24",
        }
    )

    lock = module.user_request_locks[
        user_id % len(module.user_request_locks)
    ]

    started = threading.Event()
    finished = threading.Event()
    results = []

    def send_request():
        try:
            client = module.app.test_client()

            with client.session_transaction() as session:
                session["user_id"] = user_id

            started.set()

            response = client.get("/api/auth/me")
            results.append(response.status_code)
        finally:
            finished.set()

    # Simulate another request holding the user's lock.
    lock.acquire()

    worker = threading.Thread(
        target=send_request,
        daemon=True
    )

    try:
        worker.start()

        assert started.wait(timeout=5)

        # The second request should wait.
        assert not finished.wait(timeout=0.5)

    finally:
        lock.release()

    # The waiting request should now complete.
    assert finished.wait(timeout=5)

    worker.join(timeout=5)

    assert results == [200]

    # Verify that Flask released the lock.
    assert not lock.locked()