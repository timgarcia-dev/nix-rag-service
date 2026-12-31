from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient

from app import app, chunk_text

client = TestClient(app)

def test_health_check():
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"

def test_chunk_text_splits_with_overlap():
    text = "a" * 1000
    chunks = chunk_text(text, size=400, overlap=100)
    assert len(chunks) == 4
    assert len(chunks[0]) == 400

def test_index_missing_directory_returns_404():
    res = client.post("/index", json={"folder": "/nonexistent/path/xyz"})
    assert res.status_code == 404

@patch("app.get_collection")
@patch("app.ollama.chat")
@patch("app.ollama.embed")
def test_ask_endpoint_returns_cited_answer(mock_embed, mock_chat, mock_get_collection):
    mock_embed.return_value = {"embeddings": [[0.1, 0.2, 0.3]]}
    mock_chat.return_value = {"message": {"content": "Use Ghostty terminfo."}}

    mock_col = MagicMock()
    mock_col.query.return_value = {
        "documents": [["Install ghostty.terminfo to fix ncurses."]],
        "metadatas": [[{"source": "notes/nixos.md"}]],
    }
    mock_get_collection.return_value = mock_col

    res = client.post("/ask", json={"question": "How do I fix ncurses?"})
    assert res.status_code == 200
    body = res.json()
    assert body["answer"] == "Use Ghostty terminfo."
    assert body["sources"] == ["notes/nixos.md"]
