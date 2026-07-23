from dataclasses import dataclass
from typing import List

from models.priority import Priority


@dataclass
class Policy:
    name: str
    event: str
    action: str
    target_priorities: List[Priority]
    enabled: bool = True