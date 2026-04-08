"""
SafeSpace AI — Firebase Integration
Provides Firebase Admin SDK initialization and Firestore CRUD helpers.
Falls back to an in-memory store when Firebase credentials are unavailable.
"""

import logging
from typing import Any, Optional

from app.config import settings

logger = logging.getLogger(__name__)

# ── Firebase Initialization ──────────────────────────
_firestore_client = None
_using_memory_store = False

# In-memory fallback store (dict of collections → docs)
_memory_store: dict[str, dict[str, dict]] = {}


def _init_firebase():
    """Initialize Firebase Admin SDK if credentials are available."""
    global _firestore_client, _using_memory_store

    if not settings.has_firebase:
        logger.warning(
            "Firebase credentials not configured. Using in-memory store. "
            "Set FIREBASE_CREDENTIALS_PATH and FIREBASE_PROJECT_ID in .env"
        )
        _using_memory_store = True
        return

    try:
        import firebase_admin
        from firebase_admin import credentials, firestore

        if not firebase_admin._apps:
            cred = credentials.Certificate(settings.firebase_credentials_path)
            firebase_admin.initialize_app(cred, {
                "projectId": settings.firebase_project_id,
            })

        _firestore_client = firestore.client()
        _using_memory_store = False
        logger.info("Firebase Firestore initialized successfully.")

    except Exception as e:
        logger.warning(f"Firebase init failed ({e}). Falling back to in-memory store.")
        _using_memory_store = True


# Initialize on import
_init_firebase()


# ── CRUD Helpers ─────────────────────────────────────

def get_collection(collection_name: str):
    """Get a Firestore collection reference or the in-memory dict."""
    if _using_memory_store:
        if collection_name not in _memory_store:
            _memory_store[collection_name] = {}
        return _memory_store[collection_name]
    return _firestore_client.collection(collection_name)


async def create_document(
    collection: str, doc_id: str, data: dict[str, Any]
) -> dict[str, Any]:
    """Create or overwrite a document."""
    if _using_memory_store:
        _memory_store.setdefault(collection, {})
        _memory_store[collection][doc_id] = data
        return {"id": doc_id, **data}

    doc_ref = _firestore_client.collection(collection).document(doc_id)
    doc_ref.set(data)
    return {"id": doc_id, **data}


async def get_document(
    collection: str, doc_id: str
) -> Optional[dict[str, Any]]:
    """Retrieve a single document by ID."""
    if _using_memory_store:
        store = _memory_store.get(collection, {})
        doc = store.get(doc_id)
        if doc:
            return {"id": doc_id, **doc}
        return None

    doc_ref = _firestore_client.collection(collection).document(doc_id)
    doc = doc_ref.get()
    if doc.exists:
        return {"id": doc_id, **doc.to_dict()}
    return None


async def update_document(
    collection: str, doc_id: str, data: dict[str, Any]
) -> Optional[dict[str, Any]]:
    """Update fields of an existing document."""
    if _using_memory_store:
        store = _memory_store.get(collection, {})
        if doc_id not in store:
            return None
        store[doc_id].update(data)
        return {"id": doc_id, **store[doc_id]}

    doc_ref = _firestore_client.collection(collection).document(doc_id)
    doc = doc_ref.get()
    if not doc.exists:
        return None
    doc_ref.update(data)
    updated = doc_ref.get()
    return {"id": doc_id, **updated.to_dict()}


async def delete_document(collection: str, doc_id: str) -> bool:
    """Delete a document. Returns True if successful."""
    if _using_memory_store:
        store = _memory_store.get(collection, {})
        if doc_id in store:
            del store[doc_id]
            return True
        return False

    doc_ref = _firestore_client.collection(collection).document(doc_id)
    doc = doc_ref.get()
    if doc.exists:
        doc_ref.delete()
        return True
    return False


async def query_documents(
    collection: str,
    field: str,
    operator: str,
    value: Any,
    limit: int = 50,
) -> list[dict[str, Any]]:
    """Query documents by a field condition."""
    if _using_memory_store:
        store = _memory_store.get(collection, {})
        results = []
        for doc_id, doc_data in store.items():
            doc_val = doc_data.get(field)
            if _memory_compare(doc_val, operator, value):
                results.append({"id": doc_id, **doc_data})
                if len(results) >= limit:
                    break
        return results

    ref = _firestore_client.collection(collection)
    query = ref.where(field, operator, value).limit(limit)
    docs = query.stream()
    return [{"id": doc.id, **doc.to_dict()} for doc in docs]


async def get_all_documents(collection: str, limit: int = 100) -> list[dict[str, Any]]:
    """Retrieve all documents from a collection."""
    if _using_memory_store:
        store = _memory_store.get(collection, {})
        return [{"id": k, **v} for k, v in list(store.items())[:limit]]

    ref = _firestore_client.collection(collection).limit(limit)
    docs = ref.stream()
    return [{"id": doc.id, **doc.to_dict()} for doc in docs]


def _memory_compare(doc_val: Any, operator: str, value: Any) -> bool:
    """In-memory comparison for query operations."""
    if doc_val is None:
        return False
    ops = {
        "==": lambda a, b: a == b,
        "!=": lambda a, b: a != b,
        "<": lambda a, b: a < b,
        "<=": lambda a, b: a <= b,
        ">": lambda a, b: a > b,
        ">=": lambda a, b: a >= b,
        "in": lambda a, b: a in b,
        "array_contains": lambda a, b: b in a if isinstance(a, list) else False,
    }
    fn = ops.get(operator)
    if fn:
        try:
            return fn(doc_val, value)
        except (TypeError, ValueError):
            return False
    return False
