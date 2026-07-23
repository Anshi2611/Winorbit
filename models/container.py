from dataclasses import dataclass

from models.priority import Priority


@dataclass
class Container:
    name: str
    priority: Priority
    auto_pause: bool
    auto_resume: bool
    enabled: bool