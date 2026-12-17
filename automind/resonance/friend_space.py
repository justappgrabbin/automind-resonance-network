"""Friend Space resident social workflows; local-only, not production authentication."""
from contextlib import contextmanager
from datetime import datetime, timezone
from uuid import uuid4
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field
from typing import Literal

def timestamp():
    return datetime.now(timezone.utc).isoformat()

class Peer(BaseModel):
    peer_id: str

class Reply(BaseModel):
    decision: Literal["accepted", "declined"]

class Message(BaseModel):
    peer_id: str
    message: str = Field(min_length=1, max_length=4000)

class FriendSpace:
    def __init__(self, store):
        self.store = store
        with self.db() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS friend_space_invites (
                id TEXT PRIMARY KEY, sender TEXT NOT NULL REFERENCES residents(id),
                recipient TEXT NOT NULL REFERENCES residents(id),
                status TEXT NOT NULL CHECK(status IN ('pending','accepted','declined')),
                created_at TEXT NOT NULL, resolved_at TEXT,
                CHECK(sender <> recipient))""")
            db.execute("""CREATE UNIQUE INDEX IF NOT EXISTS friend_space_pair
                ON friend_space_invites(min(sender,recipient),max(sender,recipient))
                WHERE status IN ('pending','accepted')""")
            db.execute("""CREATE TABLE IF NOT EXISTS friend_space_messages (
                id TEXT PRIMARY KEY, sender TEXT NOT NULL REFERENCES residents(id),
                recipient TEXT NOT NULL REFERENCES residents(id),
                message TEXT NOT NULL, created_at TEXT NOT NULL,
                CHECK(sender <> recipient))""")
            db.execute("""CREATE INDEX IF NOT EXISTS friend_space_message_pair
                ON friend_space_messages(sender,recipient,created_at)""")

    @contextmanager
    def db(self, write=False):
        db = self.store.connect()
        try:
            with db:
                if write:
                    db.execute("BEGIN IMMEDIATE")
                yield db
        finally:
            db.close()

    @staticmethod
    def resident(db, actor):
        if not db.execute("SELECT 1 FROM residents WHERE id=?", (actor,)).fetchone():
            raise HTTPException(404, "Resident not found")

    def pair(self, db, actor, peer):
        self.resident(db, actor)
        self.resident(db, peer)
        if actor == peer:
            raise HTTPException(400, "Select another resident")

    @staticmethod
    def friends(db, actor, peer):
        return db.execute("""SELECT 1 FROM friend_space_invites
            WHERE status='accepted' AND ((sender=? AND recipient=?) OR
            (sender=? AND recipient=?))""", (actor, peer, peer, actor)).fetchone()

    def overview(self, actor):
        with self.db() as db:
            self.resident(db, actor)
            residents = [dict(r) for r in db.execute(
                "SELECT id,name FROM residents WHERE id<>? ORDER BY name,id", (actor,))]
            invitations = [dict(r) for r in db.execute(
                """SELECT * FROM friend_space_invites WHERE sender=? OR recipient=?
                ORDER BY created_at DESC,id DESC""", (actor,actor))]
            friends = [r["recipient"] if r["sender"] == actor else r["sender"]
                       for r in invitations if r["status"] == "accepted"]
            return {"residents": residents, "invitations": invitations, "friends": friends}

    def invite(self, actor, peer):
        with self.db(True) as db:
            self.pair(db, actor, peer)
            previous = db.execute("""SELECT * FROM friend_space_invites
                WHERE status IN ('pending','accepted') AND ((sender=? AND recipient=?)
                OR (sender=? AND recipient=?))""", (actor,peer,peer,actor)).fetchone()
            if previous:
                raise HTTPException(409, "An invitation or friendship already exists")
            ident = str(uuid4())
            db.execute("INSERT INTO friend_space_invites VALUES (?,?,?,'pending',?,NULL)",
                       (ident, actor, peer, timestamp()))
            return {"id": ident, "status": "pending"}

    def reply(self, actor, ident, decision):
        if decision not in ("accepted", "declined"):
            raise HTTPException(400, "Invalid decision")
        with self.db(True) as db:
            self.resident(db, actor)
            result = db.execute("""UPDATE friend_space_invites SET status=?,resolved_at=?
                WHERE id=? AND recipient=? AND status='pending'""",
                (decision,timestamp(),ident,actor))
            if result.rowcount != 1:
                raise HTTPException(404, "Pending incoming invitation not found")
            return {"id": ident, "status": decision}

    def history(self, actor, peer):
        with self.db() as db:
            self.pair(db, actor, peer)
            if not self.friends(db, actor, peer):
                raise HTTPException(403, "Friendship must be accepted first")
            rows = db.execute("""SELECT * FROM friend_space_messages
                WHERE (sender=? AND recipient=?) OR (sender=? AND recipient=?)
                ORDER BY created_at DESC,id DESC LIMIT 200""", (actor,peer,peer,actor))
            return {"messages": list(reversed([dict(r) for r in rows])),
                    "limit": 200}

    def send(self, actor, peer, message):
        message = message.strip()
        if not 1 <= len(message) <= 4000:
            raise HTTPException(400, "Message must contain 1–4000 characters")
        with self.db(True) as db:
            self.pair(db, actor, peer)
            if not self.friends(db, actor, peer):
                raise HTTPException(403, "Friendship must be accepted first")
            ident = str(uuid4())
            created = timestamp()
            db.execute("INSERT INTO friend_space_messages VALUES (?,?,?,?,?)",
                       (ident,actor,peer,message,created))
            return {"id":ident,"sender":actor,"recipient":peer,"message":message,"created_at":created}

def router_for(store):
    service = FriendSpace(store)
    router = APIRouter(prefix="/api/friend-space", tags=["Friend Space"])

    def local(request: Request):
        # Resident selection is not authentication. Restrict to a trusted local browser.
        if not request.client or request.client.host not in ("127.0.0.1", "::1"):
            raise HTTPException(403, "Friend Space is local-only until resident authentication is implemented")
        host = request.url.hostname
        if host not in ("localhost", "127.0.0.1", "::1"):
            raise HTTPException(403, "Local host required")
        origin = request.headers.get("origin")
        if origin and origin != str(request.base_url).rstrip("/"):
            raise HTTPException(403, "Cross-origin requests are not allowed")
        if request.method != "GET" and request.headers.get("x-friend-space") != "local":
            raise HTTPException(403, "Local action header required")

    @router.get("/{actor}")
    def overview(actor: str, request: Request):
        local(request)
        return service.overview(actor)

    @router.post("/{actor}/invitations", status_code=201)
    def invite(actor: str, data: Peer, request: Request):
        local(request)
        return service.invite(actor, data.peer_id)

    @router.post("/{actor}/invitations/{ident}")
    def reply(actor: str, ident: str, data: Reply, request: Request):
        local(request)
        return service.reply(actor, ident, data.decision)

    @router.get("/{actor}/messages/{peer}")
    def messages(actor: str, peer: str, request: Request):
        local(request)
        return service.history(actor, peer)

    @router.post("/{actor}/messages", status_code=201)
    def send(actor: str, data: Message, request: Request):
        local(request)
        return service.send(actor, data.peer_id, data.message)

    return router
