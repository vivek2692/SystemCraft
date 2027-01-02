from dataclasses import dataclass
from typing import Literal, get_args

from pydantic import BaseModel

from systemcraft.domain.architecture import (
    ApiGatewayConfig,
    ComputeConfig,
    LoadBalancerConfig,
    Node,
    NoSqlConfig,
    PostgresConfig,
    QueueConfig,
    RedisConfig,
    ServerlessConfig,
)

CATALOG_VERSION = "1.0"

Category = Literal["edge", "compute", "data", "messaging"]


@dataclass(frozen=True)
class ComponentSpec:
    type: str
    display_name: str
    category: Category
    description: str
    config_model: type[BaseModel]

    def default_config(self) -> dict:
        return self.config_model().model_dump(mode="json")


_SPECS = [
    ComponentSpec(
        "api_gateway",
        "API Gateway",
        "edge",
        "Managed entry point that routes and rate-limits client requests.",
        ApiGatewayConfig,
    ),
    ComponentSpec(
        "load_balancer",
        "Load Balancer",
        "edge",
        "Distributes incoming traffic across multiple targets.",
        LoadBalancerConfig,
    ),
    ComponentSpec(
        "compute",
        "Compute Cluster",
        "compute",
        "Containers or VMs running application code.",
        ComputeConfig,
    ),
    ComponentSpec(
        "serverless",
        "Serverless Function",
        "compute",
        "Event-driven functions billed per invocation and duration.",
        ServerlessConfig,
    ),
    ComponentSpec(
        "postgresql",
        "PostgreSQL",
        "data",
        "Relational database with optional read replicas and Multi-AZ.",
        PostgresConfig,
    ),
    ComponentSpec(
        "nosql_db",
        "NoSQL Database",
        "data",
        "DynamoDB-style key-value and document database.",
        NoSqlConfig,
    ),
    ComponentSpec(
        "redis_cache",
        "Redis Cache",
        "data",
        "In-memory cache that absorbs repeated reads.",
        RedisConfig,
    ),
    ComponentSpec(
        "message_queue",
        "Message Queue",
        "messaging",
        "Kafka or SQS-style queue for asynchronous processing.",
        QueueConfig,
    ),
]

CATALOG: dict[str, ComponentSpec] = {spec.type: spec for spec in _SPECS}


def _node_type_names() -> set[str]:
    union = get_args(Node)[0]
    return {get_args(cls.model_fields["type"].annotation)[0] for cls in get_args(union)}


if set(CATALOG) != _node_type_names():
    raise RuntimeError("Component catalog and node schemas are out of sync")
