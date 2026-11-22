"""Seed list loading."""

from __future__ import annotations

import pathlib
from dataclasses import dataclass

import yaml


@dataclass(frozen=True)
class Seed:
    host: str
    category: str
    priority: int


@dataclass
class SeedList:
    seeds: list[Seed]
    blocked: list[str]

    def by_priority(self) -> list[Seed]:
        return sorted(self.seeds, key=lambda s: s.priority)


def load(path: str | pathlib.Path) -> SeedList:
    data = yaml.safe_load(pathlib.Path(path).read_text(encoding="utf-8"))
    seeds: list[Seed] = []
    for category, block in data.items():
        if not isinstance(block, dict) or "hosts" not in block:
            continue
        priority = int(block.get("priority", 2))
        for host in block["hosts"]:
            seeds.append(Seed(host=str(host).strip(), category=category, priority=priority))
    blocked = [str(h).lower() for h in data.get("blocked", [])]
    return SeedList(seeds=seeds, blocked=blocked)
