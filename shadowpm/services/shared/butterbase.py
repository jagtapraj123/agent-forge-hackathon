"""Butterbase REST client — tickets table, file storage, schema migrations."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Optional
from uuid import UUID

import httpx
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

from schemas import Patch, ReproArtifact, ReproPlan, Ticket


class ButterbaseSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", extra="ignore", populate_by_name=True
    )

    butterbase_project_id: str = Field(
        default="", validation_alias="BUTTERBASE_PROJECT_ID"
    )
    butterbase_api_key: str = Field(
        default="", validation_alias="BUTTERBASE_API_KEY"
    )
    butterbase_endpoint: str = Field(
        default="https://api.butterbase.ai",
        validation_alias="BUTTERBASE_ENDPOINT",
    )

    @property
    def app_id(self) -> str:
        return self.butterbase_project_id


class ButterbaseError(RuntimeError):
    pass


def ticket_to_row(ticket: Ticket, *, embedding: Optional[list[float]] = None) -> dict[str, Any]:
    """Map Ticket → Butterbase tickets row."""
    row: dict[str, Any] = {
        "id": str(ticket.id),
        "source": ticket.source,
        "raw_text": ticket.raw_text,
        "author_id": ticket.author_id,
        "source_channel_id": ticket.source_channel_id,
        "source_thread_id": ticket.source_thread_id,
        "source_message_id": ticket.source_message_id,
        "classification": ticket.classification,
        "repro_plan": ticket.repro_plan.model_dump(mode="json")
        if ticket.repro_plan
        else None,
        "repro_artifact": ticket.repro_artifact.model_dump(mode="json")
        if ticket.repro_artifact
        else None,
        "patch": ticket.patch.model_dump(mode="json") if ticket.patch else None,
        "deploy_url": ticket.deploy_url,
        "status": ticket.status,
        "dedupe_similar_to": str(ticket.dedupe_similar_to)
        if ticket.dedupe_similar_to
        else None,
        "repro_attempts": ticket.repro_attempts,
        "failure_reason": ticket.failure_reason,
        "created_at": ticket.created_at.isoformat(),
        "updated_at": ticket.updated_at.isoformat(),
    }
    emb = embedding if embedding is not None else ticket.embedding
    if emb is not None:
        row["embedding"] = emb
    return row


def row_to_ticket(row: dict[str, Any]) -> Ticket:
    """Map Butterbase tickets row → Ticket."""
    repro_plan = row.get("repro_plan")
    repro_artifact = row.get("repro_artifact")
    patch = row.get("patch")
    dedupe = row.get("dedupe_similar_to")

    raw_embedding = row.get("embedding")
    embedding: list[float] | None = None
    if raw_embedding is not None:
        if isinstance(raw_embedding, str):
            embedding = json.loads(raw_embedding)
        else:
            embedding = list(raw_embedding)

    return Ticket(
        id=UUID(str(row["id"])),
        source=row["source"],
        raw_text=row["raw_text"],
        author_id=row["author_id"],
        source_channel_id=row.get("source_channel_id"),
        source_thread_id=row.get("source_thread_id"),
        source_message_id=row.get("source_message_id"),
        classification=row.get("classification"),
        repro_plan=ReproPlan.model_validate(repro_plan) if repro_plan else None,
        repro_artifact=ReproArtifact.model_validate(repro_artifact)
        if repro_artifact
        else None,
        patch=Patch.model_validate(patch) if patch else None,
        deploy_url=row.get("deploy_url"),
        status=row["status"],
        dedupe_similar_to=UUID(str(dedupe)) if dedupe else None,
        repro_attempts=int(row.get("repro_attempts") or 0),
        failure_reason=row.get("failure_reason"),
        embedding=embedding,
        created_at=row["created_at"],
        updated_at=row["updated_at"],
    )


def butterbase_configured(settings: ButterbaseSettings | None = None) -> bool:
    s = settings or ButterbaseSettings()
    return bool(s.butterbase_project_id and s.butterbase_api_key)


class ButterbaseClient:
    """Async Butterbase client (service key / butterbase_service role)."""

    def __init__(self, settings: ButterbaseSettings | None = None) -> None:
        self._settings = settings or ButterbaseSettings()

    @property
    def configured(self) -> bool:
        return butterbase_configured(self._settings)

    def _require_config(self) -> None:
        if not self._settings.app_id or not self._settings.butterbase_api_key:
            raise ButterbaseError(
                "BUTTERBASE_PROJECT_ID and BUTTERBASE_API_KEY must be set"
            )

    @property
    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self._settings.butterbase_api_key}",
            "Content-Type": "application/json",
        }

    def _client(self) -> httpx.AsyncClient:
        return httpx.AsyncClient(
            base_url=self._settings.butterbase_endpoint.rstrip("/"),
            headers=self._headers,
            timeout=60.0,
        )

    async def apply_schema(
        self,
        schema_path: Path,
        *,
        dry_run: bool = False,
    ) -> dict[str, Any]:
        self._require_config()
        payload = json.loads(schema_path.read_text())
        payload["dry_run"] = dry_run
        async with self._client() as client:
            response = await client.post(
                f"/v1/{self._settings.app_id}/schema/apply",
                json=payload,
            )
            if response.status_code >= 400:
                raise ButterbaseError(
                    f"Schema apply failed ({response.status_code}): {response.text}"
                )
            return response.json()

    async def configure_storage_public_read(self, *, enabled: bool = True) -> dict[str, Any]:
        """Allow authenticated dashboard users to download repro screenshots."""
        self._require_config()
        async with self._client() as client:
            response = await client.patch(
                f"/v1/{self._settings.app_id}/config/storage",
                json={"publicReadEnabled": enabled},
            )
            if response.status_code >= 400:
                raise ButterbaseError(
                    f"Storage config failed ({response.status_code}): {response.text}"
                )
            return response.json()

    async def configure_realtime(self, tables: list[str]) -> dict[str, Any]:
        """Enable WebSocket change broadcasts on tables (dashboard subscriptions)."""
        self._require_config()
        async with self._client() as client:
            response = await client.post(
                f"/v1/{self._settings.app_id}/config/realtime",
                json={"tables": tables},
            )
            if response.status_code >= 400:
                raise ButterbaseError(
                    f"Realtime config failed ({response.status_code}): {response.text}"
                )
            return response.json()

    async def insert_ticket(self, ticket: Ticket) -> Ticket:
        self._require_config()
        row = ticket_to_row(ticket)
        async with self._client() as client:
            response = await client.post(
                f"/v1/{self._settings.app_id}/tickets",
                json=row,
            )
            if response.status_code >= 400:
                raise ButterbaseError(
                    f"Insert ticket failed ({response.status_code}): {response.text}"
                )
            data = response.json()
            record = data[0] if isinstance(data, list) else data
            return row_to_ticket(record)

    async def get_ticket(self, ticket_id: UUID) -> Optional[Ticket]:
        self._require_config()
        async with self._client() as client:
            response = await client.get(
                f"/v1/{self._settings.app_id}/tickets/{ticket_id}",
            )
            if response.status_code == 404:
                return None
            if response.status_code >= 400:
                raise ButterbaseError(
                    f"Get ticket failed ({response.status_code}): {response.text}"
                )
            return row_to_ticket(response.json())

    async def update_ticket(
        self,
        ticket_id: UUID,
        fields: dict[str, Any],
    ) -> Ticket:
        self._require_config()
        async with self._client() as client:
            response = await client.patch(
                f"/v1/{self._settings.app_id}/tickets/{ticket_id}",
                json=fields,
            )
            if response.status_code >= 400:
                raise ButterbaseError(
                    f"Update ticket failed ({response.status_code}): {response.text}"
                )
            return row_to_ticket(response.json())

    async def list_tickets(
        self,
        *,
        limit: int = 50,
        status: Optional[str] = None,
    ) -> list[Ticket]:
        self._require_config()
        params: dict[str, str] = {
            "order": "created_at.desc",
            "limit": str(limit),
        }
        if status:
            params["status"] = f"eq.{status}"

        async with self._client() as client:
            response = await client.get(
                f"/v1/{self._settings.app_id}/tickets",
                params=params,
            )
            if response.status_code >= 400:
                raise ButterbaseError(
                    f"List tickets failed ({response.status_code}): {response.text}"
                )
            rows = response.json()
            if isinstance(rows, dict) and "data" in rows:
                rows = rows["data"]
            return [row_to_ticket(row) for row in rows]

    async def request_upload(
        self,
        *,
        filename: str,
        content_type: str,
        size_bytes: int,
        public: bool = True,
    ) -> dict[str, Any]:
        """Presigned upload URL for repro artifacts (screenshots, traces)."""
        self._require_config()
        async with self._client() as client:
            response = await client.post(
                f"/storage/{self._settings.app_id}/upload",
                json={
                    "filename": filename,
                    "contentType": content_type,
                    "sizeBytes": size_bytes,
                    "public": public,
                },
            )
            if response.status_code >= 400:
                raise ButterbaseError(
                    f"Upload URL request failed ({response.status_code}): {response.text}"
                )
            return response.json()

    async def upload_bytes(
        self,
        *,
        filename: str,
        content: bytes,
        content_type: str = "image/png",
        public: bool = True,
    ) -> str:
        """Upload file to Butterbase storage; returns objectId."""
        meta = await self.request_upload(
            filename=filename,
            content_type=content_type,
            size_bytes=len(content),
            public=public,
        )
        async with httpx.AsyncClient(timeout=120.0) as client:
            put = await client.put(
                meta["uploadUrl"],
                content=content,
                headers={"Content-Type": content_type},
            )
            if put.status_code >= 400:
                raise ButterbaseError(
                    f"Storage PUT failed ({put.status_code}): {put.text}"
                )
        return str(meta["objectId"])

    async def get_download_url(self, object_id: str) -> str:
        self._require_config()
        async with self._client() as client:
            response = await client.get(
                f"/storage/{self._settings.app_id}/download/{object_id}",
            )
            if response.status_code >= 400:
                raise ButterbaseError(
                    f"Download URL failed ({response.status_code}): {response.text}"
                )
            return str(response.json()["downloadUrl"])

    async def delete_object(self, object_id: str) -> None:
        self._require_config()
        async with self._client() as client:
            response = await client.delete(
                f"/storage/{self._settings.app_id}/{object_id}",
            )
            if response.status_code >= 400:
                raise ButterbaseError(
                    f"Delete object failed ({response.status_code}): {response.text}"
                )
