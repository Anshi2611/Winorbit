from pathlib import Path
import json

from models.container import Container
from models.priority import Priority
from models.policy import Policy


BASE_DIR = Path(__file__).resolve().parent.parent
CONFIG_DIR = BASE_DIR / "config"


class ConfigLoader:

    @staticmethod
    def load_containers():

        with open(
            CONFIG_DIR / "containers.json",
            "r",
            encoding="utf-8"
        ) as f:
            data = json.load(f)

        containers = []

        for item in data["containers"]:

            container = Container(
                name=item["name"],
                priority=Priority(
                    item["priority"].upper()
                ),
                auto_pause=item.get(
                    "auto_pause",
                    False
                ),
                auto_resume=item.get(
                    "auto_resume",
                    False
                ),
                enabled=item.get(
                    "enabled",
                    True
                )
            )

            containers.append(container)

        return containers

    @staticmethod
    def load_policies():

        with open(
            CONFIG_DIR / "policies.json",
            "r",
            encoding="utf-8"
        ) as f:
            data = json.load(f)

        policies = []

        for item in data["policies"]:

            # Convert JSON priority strings
            # into Priority Enum objects
            target_priorities = [
                Priority(priority.upper())
                for priority in item.get(
                    "target_priorities",
                    []
                )
            ]

            policy = Policy(
                name=item["name"],
                event=item["event"].upper(),
                action=item["action"].upper(),
                target_priorities=target_priorities,
                enabled=item.get(
                    "enabled",
                    True
                )
            )

            policies.append(policy)

        return policies