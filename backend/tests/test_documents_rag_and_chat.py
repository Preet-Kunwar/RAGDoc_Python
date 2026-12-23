from types import SimpleNamespace
import uuid

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.user import User
from app.models.vector_chunk import VectorChunk
from app.services.embedding_service import embedding_service
from app.services.rag_service import RagService
from tests.test_auth_and_rbac import register_and_login
from tests.test_document_parsing_and_chunking import create_sample_pdf_bytes


def deterministic_embedding(text: str) -> list[float]:
    """Create a deterministic 8-dim normalized-like vector based on keywords for tests."""
    lower = text.lower()
    return [
        float("payment" in lower or "invoice" in lower or "30 days" in lower),
        float("termination" in lower or "notice" in lower),
        float("warranty" in lower or "defect" in lower),
        float("python" in lower or "fastapi" in lower),
        1.0,
        0.5,
        0.25,
        0.125,
    ]


class FakeGenAIModels:
    """Minimal deterministic stand-in for google.genai client.models in offline tests."""

    def __init__(self) -> None:
        self.last_contents = None
        self.last_config = None

    def generate_content(self, model: str, contents, config):
        self.last_contents = contents
        self.last_config = config
        return SimpleNamespace(
            text="Based on contract.pdf (Page 1), payment is due within 30 days."
        )

    def generate_content_stream(self, model: str, contents, config):
        self.last_contents = contents
        self.last_config = config
        return [
            SimpleNamespace(text="Payment is due "),
            SimpleNamespace(text="within 30 days.\nLine 2"),
        ]


class FakeGenAIClient:
    def __init__(self) -> None:
        self.models = FakeGenAIModels()


def test_document_upload_isolation_search_and_delete(
    client: TestClient, db_session: Session, monkeypatch
) -> None:
    monkeypatch.setattr(
        embedding_service,
        "generate_embeddings",
        lambda texts: [deterministic_embedding(t) for t in texts],
    )
    monkeypatch.setattr(
        embedding_service,
        "generate_embedding",
        lambda text: deterministic_embedding(text),
    )

    _, token_a = register_and_login(client, "usera", "usera@example.com", "password123")
    _, token_b = register_and_login(client, "userb", "userb@example.com", "password123")
    headers_a = {"Authorization": f"Bearer {token_a}"}
    headers_b = {"Authorization": f"Bearer {token_b}"}

    pdf_bytes = create_sample_pdf_bytes(
        ["Payment terms: all invoices must be settled within 30 days of receipt."]
    )

    # 1. User A uploads a PDF
    upload_res = client.post(
        "/api/v1/documents/upload",
        files={"file": ("contract.pdf", pdf_bytes, "application/pdf")},
        headers=headers_a,
    )
    assert upload_res.status_code == 201
    upload_body = upload_res.json()
    assert upload_body["success"] is True
    doc_id = upload_body["data"]["id"]
    assert upload_body["data"]["fileName"] == "contract.pdf"
    assert upload_body["data"]["status"] == "INDEXED"
    assert upload_body["data"]["chunksCreated"] >= 1

    # 2. User A sees document, User B does not
    list_a = client.get("/api/v1/documents/user", headers=headers_a).json()["data"]
    list_b = client.get("/api/v1/documents/user", headers=headers_b).json()["data"]
    assert len(list_a) == 1
    assert list_a[0]["filename"] == "contract.pdf"
    assert len(list_b) == 0

    # 3. User B cannot access or delete User A's document
    assert client.get(f"/api/v1/documents/{doc_id}", headers=headers_b).status_code == 403
    assert client.delete(f"/api/v1/documents/{doc_id}", headers=headers_b).status_code == 403

    # 4. Similarity search returns match for User A, empty for User B
    search_a = client.post(
        "/api/v1/chat/search/similarity",
        json={"query": "payment invoice", "topK": 5, "similaritySearch": 0.1},
        headers=headers_a,
    )
    assert search_a.status_code == 200
    assert search_a.json()["data"]["totalMatches"] >= 1
    assert search_a.json()["data"]["matches"][0]["fileName"] == "contract.pdf"

    search_b = client.post(
        "/api/v1/chat/search/similarity",
        json={"query": "payment invoice", "topK": 5, "similaritySearch": 0.1},
        headers=headers_b,
    )
    assert search_b.status_code == 200
    assert search_b.json()["data"]["totalMatches"] == 0

    # 5. User A deletes document -> metadata and vectors purged
    del_res = client.delete(f"/api/v1/documents/{doc_id}", headers=headers_a)
    assert del_res.status_code == 200
    remaining_vectors = list(db_session.scalars(select(VectorChunk)).all())
    assert len(remaining_vectors) == 0


def test_rag_query_stream_and_conversation_history(
    client: TestClient, monkeypatch
) -> None:
    monkeypatch.setattr(
        embedding_service,
        "generate_embeddings",
        lambda texts: [deterministic_embedding(t) for t in texts],
    )
    monkeypatch.setattr(
        embedding_service,
        "generate_embedding",
        lambda text: deterministic_embedding(text),
    )

    fake_client = FakeGenAIClient()
    monkeypatch.setattr(RagService, "get_genai_client", lambda self: fake_client)

    _, token_a = register_and_login(client, "chata", "chata@example.com", "password123")
    _, token_b = register_and_login(client, "chatb", "chatb@example.com", "password123")
    headers_a = {"Authorization": f"Bearer {token_a}"}
    headers_b = {"Authorization": f"Bearer {token_b}"}

    # Upload a document for User A
    client.post(
        "/api/v1/documents/upload",
        files={"file": ("policy.txt", b"Payment is due within 30 days.", "text/plain")},
        headers=headers_a,
    )

    conv_id = str(uuid.uuid4())

    # 1. Normal /chat/query
    query_res = client.post(
        "/api/v1/chat/query",
        json={"question": "When is payment due?", "conversationId": conv_id, "topK": 5},
        headers=headers_a,
    )
    assert query_res.status_code == 200
    query_data = query_res.json()["data"]
    assert "30 days" in query_data["answer"]
    assert query_data["conversationId"] == conv_id
    assert len(query_data["citations"]) >= 1

    # 2. Streaming /chat/stream in the same conversation
    stream_res = client.post(
        "/api/v1/chat/stream",
        json={"question": "Repeat the payment terms", "conversationId": conv_id},
        headers=headers_a,
    )
    assert stream_res.status_code == 200
    assert "text/event-stream" in stream_res.headers["content-type"]
    raw_sse = stream_res.text
    assert "data:Payment is due \n\n" in raw_sse
    assert "data:within 30 days.\ndata:Line 2\n\n" in raw_sse
    assert "data:[DONE]\n\n" in raw_sse

    # Verify history was passed to GenAI on second turn
    assert len(fake_client.models.last_contents) >= 3

    # 3. Conversation listing and messages
    conv_list_res = client.get("/api/v1/conversations", headers=headers_a)
    assert conv_list_res.status_code == 200
    convs = conv_list_res.json()["data"]
    assert len(convs) == 1
    assert convs[0]["id"] == conv_id

    msgs_res = client.get(f"/api/v1/conversations/{conv_id}/messages", headers=headers_a)
    assert msgs_res.status_code == 200
    msgs = msgs_res.json()["data"]
    assert len(msgs) == 4
    assert [m["messageType"] for m in msgs] == ["USER", "ASSISTANT", "USER", "ASSISTANT"]

    # 4. User B cannot access or delete User A's conversation
    assert (
        client.get(f"/api/v1/conversations/{conv_id}/messages", headers=headers_b).status_code
        == 404
    )
    assert (
        client.delete(f"/api/v1/conversations/{conv_id}", headers=headers_b).status_code == 404
    )

    # 5. User A deletes conversation
    del_conv = client.delete(f"/api/v1/conversations/{conv_id}", headers=headers_a)
    assert del_conv.status_code == 200
    assert client.get("/api/v1/conversations", headers=headers_a).json()["data"] == []


def test_admin_can_list_and_delete_any_users_document(
    client: TestClient, db_session: Session, admin_user: User, monkeypatch
) -> None:
    monkeypatch.setattr(
        embedding_service,
        "generate_embeddings",
        lambda texts: [deterministic_embedding(t) for t in texts],
    )

    _, user_token = register_and_login(
        client, "normaluser", "normal@example.com", "password123"
    )
    user_headers = {"Authorization": f"Bearer {user_token}"}

    upload_res = client.post(
        "/api/v1/documents/upload",
        files={"file": ("user_doc.txt", b"Uploaded by a normal user.", "text/plain")},
        headers=user_headers,
    )
    assert upload_res.status_code == 201
    doc_id = upload_res.json()["data"]["id"]

    # Normal user cannot call admin endpoints
    assert client.get("/api/v1/admin/documents", headers=user_headers).status_code == 403
    assert (
        client.delete(f"/api/v1/admin/documents/{doc_id}", headers=user_headers).status_code
        == 403
    )

    # Admin logs in
    admin_login = client.post(
        "/api/v1/auth/login",
        json={"username": admin_user.username, "password": "adminpass123"},
    )
    assert admin_login.status_code == 200
    admin_headers = {"Authorization": f"Bearer {admin_login.json()['accessToken']}"}

    # Admin can view all documents with owner metadata
    admin_docs_res = client.get("/api/v1/admin/documents", headers=admin_headers)
    assert admin_docs_res.status_code == 200
    docs = admin_docs_res.json()["data"]
    assert len(docs) == 1
    assert docs[0]["id"] == doc_id
    assert docs[0]["ownerUsername"] == "normaluser"
    assert docs[0]["ownerEmail"] == "normal@example.com"

    # Admin can delete normal user's document and purge vectors
    del_res = client.delete(f"/api/v1/admin/documents/{doc_id}", headers=admin_headers)
    assert del_res.status_code == 200
    assert client.get("/api/v1/admin/documents", headers=admin_headers).json()["data"] == []
    assert list(db_session.scalars(select(VectorChunk)).all()) == []

