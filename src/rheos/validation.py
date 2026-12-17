from __future__ import annotations

from collections.abc import Mapping  # noqa: TC003
from datetime import datetime  # noqa: TC003
from pathlib import Path  # noqa: TC003
from typing import Any

from pydantic import BaseModel, ConfigDict, PositiveInt, model_validator


class App(BaseModel):
    model_config = ConfigDict(extra="forbid")

    bindir: Path
    cycle_frequency: PositiveInt
    first_cycle: datetime
    last_cycle: datetime
    rundir: Path

    @model_validator(mode="after")
    def first_and_last_cycle(self) -> App:
        if self.last_cycle < self.first_cycle:
            msg = "last_cycle cannot precede first_cycle"
            raise ValueError(msg)
        return self


class Config(BaseModel):
    model_config = ConfigDict(extra="allow")

    app: App


def validate(config: Mapping[str, Any]) -> Config:
    return Config.model_validate(config)
