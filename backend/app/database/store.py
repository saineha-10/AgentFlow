"""Small repository abstraction. Every user-owned read/mutation uses owner_id."""
from copy import deepcopy
from datetime import datetime, timezone
from threading import RLock
from uuid import uuid4
from pymongo import MongoClient, ASCENDING, DESCENDING
from pymongo.errors import DuplicateKeyError

def new_id():
    return uuid4().hex

def now():
    return datetime.now(timezone.utc).isoformat()

class Conflict(Exception):
    pass

class MemoryStore:
    """Ephemeral storage, only used by explicit demo mode and automated tests."""
    def __init__(self):
        self.data = {}
        self.lock = RLock()

    def insert(self, collection, item):
        with self.lock:
            table = self.data.setdefault(collection, {})
            if item["_id"] in table or (collection == "users" and any(v["email"] == item["email"] for v in table.values())):
                raise Conflict("Record already exists")
            table[item["_id"]] = deepcopy(item)
        return deepcopy(item)

    def get(self, collection, filters):
        rows = self.list(collection, filters, limit=1)
        return rows[0] if rows else None

    def list(self, collection, filters=None, limit=200, sort="created_at", descending=True):
        filters = filters or {}
        with self.lock:
            rows = [deepcopy(v) for v in self.data.get(collection, {}).values() if all(v.get(k)==val for k,val in filters.items())]
        return sorted(rows, key=lambda v: v.get(sort) or "", reverse=descending)[:limit]

    def update(self, collection, filters, values):
        with self.lock:
            row = next((v for v in self.data.get(collection, {}).values() if all(v.get(k)==val for k,val in filters.items())), None)
            if row is None: return False
            row.update(deepcopy(values))
            return True

    def delete(self, collection, filters):
        with self.lock:
            table = self.data.get(collection, {})
            keys = [k for k,v in table.items() if all(v.get(a)==b for a,b in filters.items())]
            for k in keys: del table[k]
            return len(keys)

    def close(self): pass
    def ping(self): return True

class MongoStore:
    def __init__(self, uri, database):
        self.client = MongoClient(uri, serverSelectionTimeoutMS=6000, connectTimeoutMS=6000)
        self.db = self.client[database]
        self.client.admin.command("ping")
        self.db.users.create_index("email", unique=True)
        for name in ("workflows", "documents", "conversations", "messages", "events"):
            self.db[name].create_index([("owner_id", ASCENDING), ("created_at", DESCENDING)])
        self.db.messages.create_index([("owner_id", ASCENDING), ("conversation_id", ASCENDING), ("created_at", ASCENDING)])
        self.db.events.create_index([("owner_id", ASCENDING), ("workflow_id", ASCENDING), ("created_at", ASCENDING)])

    def insert(self, collection, item):
        try:
            self.db[collection].insert_one(deepcopy(item))
        except DuplicateKeyError as exc:
            raise Conflict("Record already exists") from exc
        return item

    def get(self, collection, filters): return self.db[collection].find_one(filters)
    def list(self, collection, filters=None, limit=200, sort="created_at", descending=True):
        return list(self.db[collection].find(filters or {}).sort(sort, DESCENDING if descending else ASCENDING).limit(limit))
    def update(self, collection, filters, values):
        return bool(self.db[collection].update_one(filters, {"$set": values}).matched_count)
    def delete(self, collection, filters): return self.db[collection].delete_many(filters).deleted_count
    def ping(self): return self.client.admin.command("ping").get("ok")==1
    def close(self): self.client.close()
