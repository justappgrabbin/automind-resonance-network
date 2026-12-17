"""Friend Space tests use an isolated SQLite fixture, never real resident data."""
import sqlite3
import pytest
from fastapi import HTTPException
from automind.resonance.friend_space import FriendSpace

class FixtureStore:
    def __init__(self, path):
        self.path = path
        with self.connect() as db:
            db.execute("CREATE TABLE residents(id TEXT PRIMARY KEY, name TEXT NOT NULL)")
            db.executemany("INSERT INTO residents VALUES (?,?)", [
                ("a","Alice"),("b","Bob"),("c","Charlie")])

    def connect(self):
        db = sqlite3.connect(self.path)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        return db

def test_consent_and_persistence(tmp_path):
    store = FixtureStore(tmp_path / "friend.db")
    service = FriendSpace(store)
    with pytest.raises(HTTPException) as err:
        service.send("a","b","before consent")
    assert err.value.status_code == 403
    invite = service.invite("a","b")
    with pytest.raises(HTTPException) as err:
        service.invite("b","a")
    assert err.value.status_code == 409
    for actor in ("a","c"):
        with pytest.raises(HTTPException) as err:
            service.reply(actor,invite["id"],"accepted")
        assert err.value.status_code == 404
    service.reply("b",invite["id"],"accepted")
    assert service.overview("a")["friends"] == ["b"]
    assert service.overview("b")["friends"] == ["a"]
    assert service.overview("c")["invitations"] == []
    first = service.send("a","b","Hello")
    second = service.send("b","a","Hi")
    reopened = FriendSpace(store)
    assert reopened.history("a","b")["messages"] == [first,second]
    assert reopened.history("b","a")["messages"] == [first,second]
    with pytest.raises(HTTPException) as err:
        reopened.history("c","a")
    assert err.value.status_code == 403

def test_decline_and_validation(tmp_path):
    service = FriendSpace(FixtureStore(tmp_path / "friend.db"))
    invite = service.invite("a","b")
    service.reply("b",invite["id"],"declined")
    assert service.overview("a")["friends"] == []
    with pytest.raises(HTTPException):
        service.send("a","b","no")
    new = service.invite("a","b")
    assert new["id"] != invite["id"]
    service.reply("b",new["id"],"accepted")
    for value in (" ", "x"*4001):
        with pytest.raises(HTTPException):
            service.send("a","b",value)
    for peer in ("a","unknown"):
        with pytest.raises(HTTPException):
            service.invite("a",peer)
    assert service.history("a","b")["messages"] == []
