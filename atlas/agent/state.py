import json
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


@dataclass
class SourceState:
    high_water: str | None = None      # last moment we have notices up to
    last_ok: str | None = None         # last run that fetched this source successfully
    last_error: str | None = None
    stale: bool = False
    last_count: int = 0


@dataclass
class AgentState:
    sources: dict[str, SourceState] = field(default_factory=lambda: {"fts": SourceState(), "cf": SourceState()})
    last_run: str | None = None
    last_success: str | None = None

    @classmethod
    def load(cls, path: Path) -> "AgentState":
        if not path.exists():
            return cls()
        raw = json.loads(path.read_text())
        return cls(sources={k: SourceState(**v) for k, v in raw.get("sources", {}).items()},
                   last_run=raw.get("last_run"), last_success=raw.get("last_success"))

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"sources": {k: asdict(v) for k, v in self.sources.items()},
                                    "last_run": self.last_run, "last_success": self.last_success}, indent=2))
