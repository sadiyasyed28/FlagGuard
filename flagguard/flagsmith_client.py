"""Flagsmith CLI-first client with verified Admin API fallback."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field

DEFAULT_API_URL = "https://api.flagsmith.com"
DEFAULT_TIMEOUT_SECONDS = 20

_SECRET_PATTERNS = [
    re.compile(r"(Api-Key\s+)([^\s\"']+)", re.IGNORECASE),
    re.compile(r"(Bearer\s+)([^\s\"']+)", re.IGNORECASE),
    re.compile(r"(FLAGSMITH_API_KEY\s*=\s*)([^\s\"']+)", re.IGNORECASE),
    re.compile(r'("api_key"\s*:\s*")([^"]+)(")', re.IGNORECASE),
]


def redact_secrets(text: str, extra_secrets: list[str] | None = None) -> str:
    """Redact API keys, tokens, and environment SDK keys from text."""
    if not text:
        return text
    sanitized = text
    for pattern in _SECRET_PATTERNS:
        if pattern.groups == 3:
            sanitized = pattern.sub(r"\1[REDACTED]\3", sanitized)
        else:
            sanitized = pattern.sub(r"\1[REDACTED]", sanitized)
    for secret in extra_secrets or []:
        if secret and len(secret) >= 6:
            sanitized = sanitized.replace(secret, "[REDACTED]")
    env_key = os.getenv("FLAGSMITH_API_KEY", "")
    if env_key and len(env_key) >= 6:
        sanitized = sanitized.replace(env_key, "[REDACTED]")
    return sanitized


class FlagsmithError(Exception):
    """Base error for Flagsmith client operations."""


class FlagsmithAuthError(FlagsmithError):
    """Raised when Flagsmith authentication fails or is missing."""


class FlagsmithTimeoutError(FlagsmithError):
    """Raised when a Flagsmith CLI or API call times out."""


class FlagsmithNotFoundError(FlagsmithError):
    """Raised when a requested project or feature does not exist."""


class InvalidEnvironmentError(FlagsmithError):
    """Raised when a requested environment does not exist in the project."""


class ProjectInfo(BaseModel):
    id: int
    name: str
    organisation: int | None = None


class EnvironmentInfo(BaseModel):
    id: int
    name: str
    api_key: str = Field(repr=False)
    project: int | None = None

    def to_safe_dict(self) -> dict[str, Any]:
        return {"id": self.id, "name": self.name, "project": self.project}


class VariantOption(BaseModel):
    id: int | None = None
    key: str
    value: Any
    weight: float


class FlagState(BaseModel):
    feature: str
    feature_id: int | None = None
    environment: str
    exists: bool = True
    type: str | None = None
    description: str | None = None
    enabled: bool | None = None
    value: Any = None
    variants: list[VariantOption] = Field(default_factory=list)
    raw_bytes: int = 0


class ExperimentResult(BaseModel):
    feature: str
    environment: str
    available: bool
    status: str  # RUNNING | COMPLETED | NO_DATA | UNAVAILABLE
    winner: str | None = None
    chance_to_win: dict[str, float] = Field(default_factory=dict)
    p_value: float | None = None
    significant: bool | None = None
    recommendation: str | None = None
    note: str | None = None


class WriteExecutionResult(BaseModel):
    attempted: bool = False
    success: bool = False
    verified: bool = False
    operation: str | None = None
    flag: str | None = None
    environment: str | None = None
    previous_state: FlagState | None = None
    post_write_state: FlagState | None = None
    cli_output: str | None = None
    error: str | None = None


class FlagsmithClient:
    """Flagsmith client (CLI primary, Admin API fallback)."""

    def __init__(
        self,
        project: str | int | None = None,
        api_key: str | None = None,
        api_url: str | None = None,
        cli_path: str | None = None,
        timeout: int = DEFAULT_TIMEOUT_SECONDS,
        env_aliases: dict[str, str] | None = None,
    ) -> None:
        self.project = str(project) if project is not None else os.getenv("FLAGSMITH_PROJECT")
        self._api_key = api_key if api_key is not None else os.getenv("FLAGSMITH_API_KEY")
        self.api_url = (api_url or os.getenv("FLAGSMITH_API_URL") or DEFAULT_API_URL).rstrip("/")
        self.cli_path = cli_path or self._discover_cli()
        self.timeout = timeout
        self.env_aliases = {k.lower(): v.lower() for k, v in (env_aliases or {}).items()}
        self._known_secrets: list[str] = [self._api_key] if self._api_key else []

    @staticmethod
    def _discover_cli() -> str:
        env_cli = os.getenv("FLAGSMITH_CLI_PATH")
        if env_cli:
            return env_cli
        found = shutil.which("flagsmith")
        if found:
            return found
        windows_default = Path.home() / ".local" / "bin" / "flagsmith.exe"
        if windows_default.exists():
            return str(windows_default)
        return "flagsmith"

    def _run_cli(self, args: list[str]) -> str:
        """Execute a Flagsmith CLI command and return stdout."""
        cmd = [self.cli_path, *args]
        try:
            proc = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=self.timeout,
                check=False,
            )
        except subprocess.TimeoutExpired as exc:
            raise FlagsmithTimeoutError(
                f"Flagsmith CLI timed out after {self.timeout}s."
            ) from exc
        except FileNotFoundError as exc:
            raise FlagsmithError(
                "Flagsmith CLI binary not found. Install flagsmith CLI or set FLAGSMITH_CLI_PATH."
            ) from exc

        stdout = proc.stdout.strip()
        stderr = proc.stderr.strip()
        combined = f"{stdout}\n{stderr}".strip()
        lower = combined.lower()

        if proc.returncode != 0:
            safe_msg = redact_secrets(combined, self._known_secrets)
            if "not logged in" in lower or "401" in lower or "unauthorized" in lower:
                raise FlagsmithAuthError(f"Flagsmith authentication failed: {safe_msg}")
            if "404" in lower or "not found" in lower:
                raise FlagsmithNotFoundError(safe_msg)
            raise FlagsmithError(f"Flagsmith CLI error (exit {proc.returncode}): {safe_msg}")

        return stdout

    def _api_get(self, path: str) -> Any:
        """Fallback HTTP GET against Flagsmith Admin API using FLAGSMITH_API_KEY."""
        if not self._api_key:
            raise FlagsmithAuthError(
                "Flagsmith API fallback requested, but FLAGSMITH_API_KEY is not set."
            )
        url = f"{self.api_url}/{path.lstrip('/')}"
        req = urllib.request.Request(
            url,
            method="GET",
            headers={
                "Authorization": f"Api-Key {self._api_key}",
                "Accept": "application/json",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace")
            safe_body = redact_secrets(body, self._known_secrets)
            if exc.code in (401, 403):
                raise FlagsmithAuthError(f"Flagsmith API auth failed ({exc.code}): {safe_body}") from exc
            if exc.code == 404:
                raise FlagsmithNotFoundError(f"Flagsmith API resource not found: {safe_body}") from exc
            raise FlagsmithError(f"Flagsmith API error ({exc.code}): {safe_body}") from exc
        except TimeoutError as exc:
            raise FlagsmithTimeoutError(f"Flagsmith API timed out after {self.timeout}s.") from exc
        except urllib.error.URLError as exc:
            safe_err = redact_secrets(str(exc.reason), self._known_secrets)
            raise FlagsmithError(f"Flagsmith API connection error: {safe_err}") from exc

    def _resolve_project(self, project: str | int | None) -> str:
        proj = str(project) if project is not None else self.project
        if not proj:
            raise FlagsmithError("Flagsmith project is required (pass project or set FLAGSMITH_PROJECT).")
        return proj

    def list_projects(self) -> list[ProjectInfo]:
        try:
            raw = self._run_cli(["project", "list", "--json"])
            data = json.loads(raw)
        except FlagsmithError:
            if not self._api_key:
                raise
            data = self._api_get("api/v1/projects/")
        if isinstance(data, dict) and "results" in data:
            data = data["results"]
        return [ProjectInfo(id=p["id"], name=p["name"], organisation=p.get("organisation")) for p in data]

    def list_environments(self, project: str | int | None = None) -> list[EnvironmentInfo]:
        proj = self._resolve_project(project)
        try:
            raw = self._run_cli(["environment", "list", "-p", proj, "--json"])
            data = json.loads(raw)
        except FlagsmithError:
            if not self._api_key:
                raise
            data = self._api_get(f"api/v1/environments/?project={proj}")
        if isinstance(data, dict) and "results" in data:
            data = data["results"]
        envs: list[EnvironmentInfo] = []
        for item in data:
            api_key = item.get("api_key", "")
            if api_key:
                self._known_secrets.append(api_key)
            envs.append(
                EnvironmentInfo(
                    id=item["id"],
                    name=item["name"],
                    api_key=api_key,
                    project=item.get("project"),
                )
            )
        return envs

    def resolve_environment(
        self,
        environment_name: str,
        project: str | int | None = None,
    ) -> EnvironmentInfo:
        envs = self.list_environments(project)
        target = environment_name.strip().lower()
        target = self.env_aliases.get(target, target)
        for env in envs:
            if env.name.strip().lower() == target:
                return env
        available = ", ".join(env.name for env in envs)
        raise InvalidEnvironmentError(
            f"Environment '{environment_name}' not found. Available environments: {available or 'none'}."
        )

    def _get_feature_id(self, feature_name: str, project: str) -> int | None:
        raw = self._run_cli(["feature", "get", feature_name, "-p", project, "--jq", "{id, name}"])
        data = json.loads(raw)
        return data.get("id")

    def get_flag_state(
        self,
        feature_name: str,
        environment_name: str,
        project: str | int | None = None,
    ) -> FlagState:
        proj = self._resolve_project(project)
        env = self.resolve_environment(environment_name, proj)
        try:
            raw = self._run_cli(
                [
                    "flag",
                    "get",
                    feature_name,
                    "-p",
                    proj,
                    "-e",
                    env.api_key,
                    "--jq",
                    "{feature, type, description, enabled, value, variants}",
                ]
            )
        except FlagsmithNotFoundError:
            raise
        except FlagsmithError as exc:
            if "not found" in str(exc).lower() or "404" in str(exc).lower():
                raise FlagsmithNotFoundError(
                    f"Flag '{feature_name}' not found in environment '{env.name}'."
                ) from exc
            raise

        data = json.loads(raw)
        variants = [
            VariantOption(
                id=v.get("id"),
                key=str(v.get("key") or v.get("value") or ""),
                value=v.get("value"),
                weight=float(v.get("weight", 0.0)),
            )
            for v in (data.get("variants") or [])
        ]

        feature_id: int | None = None
        try:
            feature_id = self._get_feature_id(feature_name, proj)
        except FlagsmithError:
            feature_id = None

        return FlagState(
            feature=data.get("feature", feature_name),
            feature_id=feature_id,
            environment=env.name,
            exists=True,
            type=data.get("type"),
            description=data.get("description"),
            enabled=data.get("enabled"),
            value=data.get("value"),
            variants=variants,
            raw_bytes=len(raw.encode("utf-8")),
        )

    def get_experiment_results(
        self,
        feature_name: str,
        environment_name: str,
        project: str | int | None = None,
        feature_id: int | None = None,
    ) -> ExperimentResult:
        proj = self._resolve_project(project)
        env = self.resolve_environment(environment_name, proj)

        resolved_id = feature_id
        if resolved_id is None:
            try:
                resolved_id = self._get_feature_id(feature_name, proj)
            except FlagsmithError as exc:
                return ExperimentResult(
                    feature=feature_name,
                    environment=env.name,
                    available=False,
                    status="UNAVAILABLE",
                    note=f"Could not resolve feature ID for experiment lookup: {exc}",
                )

        if resolved_id is None:
            return ExperimentResult(
                feature=feature_name,
                environment=env.name,
                available=False,
                status="UNAVAILABLE",
                note="Feature ID unavailable for experiment lookup.",
            )

        endpoint = f"api/v1/environments/{env.api_key}/experiments/results/?feature={resolved_id}"
        try:
            raw = self._run_cli(["api", endpoint, "--json"])
            data = json.loads(raw)
        except FlagsmithError:
            if not self._api_key:
                return ExperimentResult(
                    feature=feature_name,
                    environment=env.name,
                    available=False,
                    status="UNAVAILABLE",
                    note="Experiment results endpoint unavailable via CLI and FLAGSMITH_API_KEY is unset.",
                )
            try:
                data = self._api_get(endpoint)
            except FlagsmithError as exc:
                return ExperimentResult(
                    feature=feature_name,
                    environment=env.name,
                    available=False,
                    status="UNAVAILABLE",
                    note=f"Experiment results API unavailable: {exc}",
                )

        stats = data.get("statistics") or {}
        variants_data = data.get("variants") or []
        winner = stats.get("winner")
        recommendation = stats.get("recommendation")
        chance_to_win = stats.get("chance_to_win") or {}
        significant = stats.get("significant")
        p_value = stats.get("p_value")

        has_data = bool(variants_data) or bool(chance_to_win) or winner is not None
        if not has_data:
            return ExperimentResult(
                feature=feature_name,
                environment=env.name,
                available=False,
                status="NO_DATA",
                winner=None,
                chance_to_win={},
                p_value=p_value,
                significant=significant,
                recommendation=recommendation,
                note=recommendation or "No experiment data found in Flagsmith.",
            )

        status = "COMPLETED" if (significant or winner is not None) else "RUNNING"
        return ExperimentResult(
            feature=feature_name,
            environment=env.name,
            available=True,
            status=status,
            winner=winner,
            chance_to_win={str(k): float(v) for k, v in chance_to_win.items()},
            p_value=float(p_value) if p_value is not None else None,
            significant=bool(significant) if significant is not None else None,
            recommendation=recommendation,
            note=None,
        )


    def _execute_write_cli(self, args: list[str]) -> str:
        """Execute a verified write CLI command without automatic retries."""
        return self._run_cli(args)

    def enable_flag(
        self,
        feature_name: str,
        environment_name: str,
        project: str | int | None = None,
    ) -> str:
        proj = self._resolve_project(project)
        env = self.resolve_environment(environment_name, proj)
        return self._execute_write_cli(
            ["flag", "enable", feature_name, "-p", proj, "-e", env.api_key, "--yes", "--json"]
        )

    def disable_flag(
        self,
        feature_name: str,
        environment_name: str,
        project: str | int | None = None,
    ) -> str:
        proj = self._resolve_project(project)
        env = self.resolve_environment(environment_name, proj)
        return self._execute_write_cli(
            ["flag", "disable", feature_name, "-p", proj, "-e", env.api_key, "--yes", "--json"]
        )

    def update_flag(
        self,
        feature_name: str,
        environment_name: str,
        project: str | int | None = None,
        enabled: bool | None = None,
        value: str | None = None,
        weights: dict[str, float] | None = None,
    ) -> str:
        proj = self._resolve_project(project)
        env = self.resolve_environment(environment_name, proj)
        args = ["flag", "update", feature_name, "-p", proj, "-e", env.api_key]
        if enabled is True:
            args.append("--enable")
        elif enabled is False:
            args.append("--disable")
        if value is not None:
            args.extend(["--value", str(value)])
        if weights:
            for key, weight in weights.items():
                args.extend(["--weight", f"{key}={weight}"])
        args.extend(["--yes", "--json"])
        return self._execute_write_cli(args)
