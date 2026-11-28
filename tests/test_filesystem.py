"""Tests for Sandboxed File System Explorer and path traversal prevention."""

from __future__ import annotations


def test_filesystem_crud_inside_sandbox(auth_client):
    client, token = auth_client

    # Initial sandbox listing
    r_list = client.get("/api/files")
    assert r_list.status_code == 200
    assert any(e["name"] == "documents" for e in r_list.get_json()["entries"])

    # Create folder
    r_mkdir = client.post(
        "/api/files",
        headers={"X-CSRF-Token": token},
        json={"path": "", "name": "lab_notes", "type": "folder"},
    )
    assert r_mkdir.status_code == 201

    # Create file inside folder
    r_file = client.post(
        "/api/files",
        headers={"X-CSRF-Token": token},
        json={"path": "lab_notes", "name": "test.txt", "type": "file", "content": "hello nexus"},
    )
    assert r_file.status_code == 201

    # Preview file
    r_prev = client.get("/api/files/preview?path=lab_notes/test.txt")
    assert r_prev.status_code == 200
    assert r_prev.get_json()["content"] == "hello nexus"

    # Rename file
    r_ren = client.patch(
        "/api/files",
        headers={"X-CSRF-Token": token},
        json={"path": "lab_notes/test.txt", "new_name": "renamed.txt"},
    )
    assert r_ren.status_code == 200
    assert r_ren.get_json()["name"] == "renamed.txt"

    # Delete requires confirmation
    r_del_noconf = client.delete(
        "/api/files",
        headers={"X-CSRF-Token": token},
        json={"path": "lab_notes/renamed.txt"},
    )
    assert r_del_noconf.status_code == 400

    # Delete with confirmation succeeds
    r_del = client.delete(
        "/api/files",
        headers={"X-CSRF-Token": token},
        json={"path": "lab_notes/renamed.txt", "confirmed": True},
    )
    assert r_del.status_code == 200


def test_filesystem_blocks_path_traversal_and_root_delete(auth_client):
    client, token = auth_client

    assert client.get("/api/files?path=../../etc").status_code == 403
    assert client.get("/api/files/preview?path=../../../etc/passwd").status_code == 403

    r_create_escape = client.post(
        "/api/files",
        headers={"X-CSRF-Token": token},
        json={"path": "../..", "name": "pwn.txt", "type": "file", "content": "bad"},
    )
    assert r_create_escape.status_code == 403

    r_del_root = client.delete(
        "/api/files",
        headers={"X-CSRF-Token": token},
        json={"path": "", "confirmed": True},
    )
    assert r_del_root.status_code == 403
