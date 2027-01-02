import math
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

InstanceSize = Literal["small", "medium", "large", "xlarge"]
NodeId = Annotated[str, Field(pattern=r"^[A-Za-z0-9_-]{1,64}$")]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Position(Strict):
    x: float = Field(ge=-100_000, le=100_000)
    y: float = Field(ge=-100_000, le=100_000)


class ApiGatewayConfig(Strict):
    rate_limit_rps: int | None = Field(default=None, ge=1, le=10_000_000)


class LoadBalancerConfig(Strict):
    algorithm: Literal["round_robin", "least_connections"] = "round_robin"


class ComputeConfig(Strict):
    instance_size: InstanceSize = "medium"
    replicas: int = Field(default=2, ge=1, le=1000)


class ServerlessConfig(Strict):
    memory_mb: Literal[128, 256, 512, 1024, 2048] = 512
    avg_duration_ms: int = Field(default=100, ge=1, le=900_000)
    reserved_concurrency: int | None = Field(default=None, ge=1, le=100_000)


class PostgresConfig(Strict):
    instance_size: InstanceSize = "medium"
    read_replicas: int = Field(default=0, ge=0, le=15)
    multi_az: bool = False
    storage_gb: int = Field(default=100, ge=1, le=65_536)


class NoSqlConfig(Strict):
    capacity_mode: Literal["on_demand", "provisioned"] = "on_demand"
    provisioned_rcu: int | None = Field(default=None, ge=1, le=10_000_000)
    provisioned_wcu: int | None = Field(default=None, ge=1, le=10_000_000)

    @model_validator(mode="after")
    def _provisioned_needs_units(self):
        if self.capacity_mode == "provisioned" and (
            self.provisioned_rcu is None or self.provisioned_wcu is None
        ):
            raise ValueError(
                "provisioned mode requires provisioned_rcu and provisioned_wcu"
            )
        return self


class RedisConfig(Strict):
    instance_size: InstanceSize = "medium"
    nodes: int = Field(default=1, ge=1, le=15)


class QueueConfig(Strict):
    consumers: int = Field(default=2, ge=1, le=1000)


class NodeBase(Strict):
    id: NodeId
    label: str = Field(min_length=1, max_length=120)
    position: Position


class ApiGatewayNode(NodeBase):
    type: Literal["api_gateway"]
    config: ApiGatewayConfig = Field(default_factory=ApiGatewayConfig)


class LoadBalancerNode(NodeBase):
    type: Literal["load_balancer"]
    config: LoadBalancerConfig = Field(default_factory=LoadBalancerConfig)


class ComputeNode(NodeBase):
    type: Literal["compute"]
    config: ComputeConfig = Field(default_factory=ComputeConfig)


class ServerlessNode(NodeBase):
    type: Literal["serverless"]
    config: ServerlessConfig = Field(default_factory=ServerlessConfig)


class PostgresNode(NodeBase):
    type: Literal["postgresql"]
    config: PostgresConfig = Field(default_factory=PostgresConfig)


class NoSqlNode(NodeBase):
    type: Literal["nosql_db"]
    config: NoSqlConfig = Field(default_factory=NoSqlConfig)


class RedisNode(NodeBase):
    type: Literal["redis_cache"]
    config: RedisConfig = Field(default_factory=RedisConfig)


class QueueNode(NodeBase):
    type: Literal["message_queue"]
    config: QueueConfig = Field(default_factory=QueueConfig)


Node = Annotated[
    ApiGatewayNode
    | LoadBalancerNode
    | ComputeNode
    | ServerlessNode
    | PostgresNode
    | NoSqlNode
    | RedisNode
    | QueueNode,
    Field(discriminator="type"),
]


class Edge(Strict):
    id: NodeId
    source: NodeId
    target: NodeId
    flow_type: Literal["sync", "async"] = "sync"


class Workload(Strict):
    requests_per_second: float = Field(default=100, ge=0, le=100_000_000)
    read_percentage: float = Field(default=80, ge=0, le=100)
    write_percentage: float = Field(default=20, ge=0, le=100)
    average_payload_kb: float = Field(default=10, gt=0, le=102_400)
    cache_hit_ratio: float = Field(default=0, ge=0, le=100)

    @model_validator(mode="after")
    def _split_totals_100(self):
        if not math.isclose(
            self.read_percentage + self.write_percentage, 100, abs_tol=1e-6
        ):
            raise ValueError("read_percentage + write_percentage must equal 100")
        return self


class Constraints(Strict):
    monthly_budget: float | None = Field(default=None, ge=0, le=1_000_000_000)
    max_latency_ms: float | None = Field(default=None, gt=0, le=600_000)


class ArchitectureGraph(Strict):
    schema_version: Literal["1.0"] = "1.0"
    nodes: list[Node] = Field(default_factory=list, max_length=200)
    edges: list[Edge] = Field(default_factory=list, max_length=500)
    workload: Workload = Field(default_factory=Workload)
    constraints: Constraints = Field(default_factory=Constraints)
