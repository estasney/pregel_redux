from collections.abc import Callable, Collection, Mapping
from dataclasses import dataclass
from typing import Any, Concatenate, Literal, Never, Protocol, assert_never, get_args, overload, runtime_checkable

from pydantic import TypeAdapter

from pregel_redux.channels import build_channels, merge_channels
from pregel_redux.checkpoints import Checkpointer
from pregel_redux.commands import Endpoint, read_declared_targets
from pregel_redux.configs import RunTarget
from pregel_redux.dependencies import CallPlan, NodeValue, Scope, Supplied, plan_call
from pregel_redux.graph.compiled import Breakpoints, CompiledGraph, CompiledNode
from pregel_redux.graph.persistent import PersistentGraph
from pregel_redux.messages import MessageSchema
from pregel_redux.pregel import BranchKey, JoinKey
from pregel_redux.shutdown import ShutdownSignal
from pregel_redux.streams import StreamWriter
from pregel_redux.task_refs import StartRef

type Node[InputT] = Callable[Concatenate[InputT, ...], object]


@runtime_checkable
class GraphBuilder(Protocol):
    @property
    def input_schema(self) -> type[object]: ...
    @property
    def dependencies(self) -> frozenset[Callable[..., object]]: ...
    def compile_graph(
        self,
        dependency_overrides: Mapping[Callable[..., object], Callable[..., object]] | None,
        supplied: Mapping[Supplied, Scope],
    ) -> CompiledGraph[object, Never, object]: ...


@dataclass(frozen=True)
class Edge:
    source: str | Literal[Endpoint.start]
    target: str | Literal[Endpoint.end]


@dataclass(frozen=True)
class Join:
    sources: frozenset[str]
    target: str | Literal[Endpoint.end]


class StateGraph[StateT, InputT, OutputT]:
    """Define a graph of nodes that share one state.

    A node is a Python function. It reads the state and returns the keys it changes.
    Edges set the order of the nodes. Call `compile` to get a graph you can run.

    The graph runs in steps. In each step all ready nodes run at the same time.
    Their writes go into the state at the end of the step.

    The three type parameters are the state type, the input type and the output type.
    A type checker uses them to check the nodes, the input of `invoke` and its result.
    """

    @overload
    def __init__[S](self: "StateGraph[S, S, S]", state_schema: type[S]) -> None: ...
    @overload
    def __init__[S, I](self: "StateGraph[S, I, S]", state_schema: type[S], *, input_schema: type[I]) -> None: ...
    @overload
    def __init__[S, O](self: "StateGraph[S, S, O]", state_schema: type[S], *, output_schema: type[O]) -> None: ...
    @overload
    def __init__[S, I, O](
        self: "StateGraph[S, I, O]", state_schema: type[S], *, input_schema: type[I], output_schema: type[O]
    ) -> None: ...
    def __init__(self, state_schema: Any, *, input_schema: Any | None = None, output_schema: Any | None = None) -> None:  # pyright: ignore[reportExplicitAny]
        """Make an empty graph.

        The input type and the output type are the state type if you do not give them.

        Args:
            state_schema: Type of the state. Use a `TypedDict`, a dataclass or a Pydantic model.
                Each key holds one value. Add a `Reducer` to a key to merge many writes into it.
            input_schema: Type of the input of `invoke`. Use it when the caller gives fewer keys than the state has.
            output_schema: Type of the result of `invoke`. The result holds only the keys of this type.
        """
        self.state_schema: type[StateT] = state_schema
        self.input_schema: type[InputT] = state_schema if input_schema is None else input_schema
        self.output_schema: type[OutputT] = state_schema if output_schema is None else output_schema
        self.nodes: dict[str, Callable[..., object]] = {}
        self.node_input_schemas: dict[str, type[object]] = {}
        self.child_graphs: dict[str, GraphBuilder] = {}
        self.edges: set[Edge] = set()
        self.joins: set[Join] = set()
        self.deferred: set[str] = set()

    @overload
    def add_node(self, name: str, node: Node[StateT], *, defer: bool = False) -> None: ...
    @overload
    def add_node[NodeInputT](
        self, name: str, node: Node[NodeInputT], *, input_schema: type[NodeInputT], defer: bool = False
    ) -> None: ...
    @overload
    def add_node[ChildStateT, ChildInputT, ChildOutputT](
        self, name: str, node: "StateGraph[ChildStateT, ChildInputT, ChildOutputT]", *, defer: bool = False
    ) -> None: ...
    def add_node(
        self,
        name: str,
        node: Callable[..., object] | GraphBuilder,
        *,
        input_schema: type[object] | None = None,
        defer: bool = False,
    ) -> None:
        """Add a node to the graph.

        A node is a function or a child `StateGraph`. The function can be sync or async.
        Its first parameter gets the state. Its return value holds the keys it changes.
        It can also return a `Command` to change keys and pick the next node.

        Other parameters get their values from the graph.
        Mark them with `Depends`, `StateDep` or `Received`.
        A parameter of type `StreamWriter` also gets a value.
        In a `PersistentGraph` a parameter of type `RunTarget` or `ShutdownSignal` gets a value too.

        Args:
            name: Name of the node. Edges and `Command.goto` use this name.
            node: The function or the child graph.
            input_schema: Type of the first parameter if it is not the state type.
                The graph builds this value from the state keys with the same names.
                A `Send` gives its own value of this type.
            defer: If true the node waits until no other node is ready.
                Use it for a node that must see the writes of all other branches.

        Raises:
            ValueError: The name is already in the graph or contains `|` or `:`.
        """
        if name in self.nodes or name in self.child_graphs:
            raise ValueError(f"node {name!r} is already in this graph")
        if name == StartRef().name:
            raise ValueError(f"node name {name!r} is the name of the start task in a state snapshot")
        reserved = sorted(set(name) & {"|", ":"})
        if reserved:
            raise ValueError(f"node name {name!r} has {reserved!r}, which separate the parts of a checkpoint namespace")
        if defer:
            self.deferred.add(name)
        match node:
            case GraphBuilder():
                self.child_graphs[name] = node
            case _:
                self.nodes[name] = node
                if input_schema is not None:
                    self.node_input_schemas[name] = input_schema

    def add_edge(
        self,
        source: str | Literal[Endpoint.start] | tuple[str, str, *tuple[str, ...]],
        target: str | Literal[Endpoint.end],
    ) -> None:
        """Add an edge from one node to another.

        When the source node finishes the target node runs in the next step.
        An edge from `Endpoint.start` marks a node that runs first.
        An edge to `Endpoint.end` lets the run stop after the source node.

        Give a tuple of source names to make a join.
        The target then waits until all sources have finished.

        Args:
            source: Name of a node, `Endpoint.start` or a tuple of two or more node names.
            target: Name of a node or `Endpoint.end`.
        """
        match source:
            case tuple():
                self.joins.add(Join(frozenset(source), target))
            case _:
                self.edges.add(Edge(source, target))

    @property
    def dependencies(self) -> frozenset[Callable[..., object]]:
        plans = [plan_call(node, {}, list_supplied(persistent=True)) for node in self.nodes.values()]
        return frozenset(
            item.request.dependency for plan in plans for item in (*plan.run_providers, *plan.node_providers)
        ).union(*(child.dependencies for child in self.child_graphs.values()))

    @overload
    def compile[ProviderT: Callable[..., object]](
        self, dependency_overrides: Mapping[ProviderT, Callable[..., object]] | None = None
    ) -> CompiledGraph[StateT, InputT, OutputT]: ...
    @overload
    def compile[ProviderT: Callable[..., object]](
        self,
        dependency_overrides: Mapping[ProviderT, Callable[..., object]] | None = None,
        *,
        checkpointer: Checkpointer,
        interrupt_before: Collection[str] | Literal["*"] = (),
        interrupt_after: Collection[str] | Literal["*"] = (),
    ) -> PersistentGraph[StateT, InputT, OutputT]: ...
    def compile[ProviderT: Callable[..., object]](
        self,
        dependency_overrides: Mapping[ProviderT, Callable[..., object]] | None = None,
        *,
        checkpointer: Checkpointer | None = None,
        interrupt_before: Collection[str] | Literal["*"] = (),
        interrupt_after: Collection[str] | Literal["*"] = (),
    ) -> CompiledGraph[StateT, InputT, OutputT] | PersistentGraph[StateT, InputT, OutputT]:
        """Check the graph and return a graph you can run.

        Without a checkpointer you get a `CompiledGraph`. It runs from start to end in one call.
        With a checkpointer you get a `PersistentGraph`. It saves the state after each step.
        A saved run can stop and continue later.

        Args:
            dependency_overrides: Map from a provider to a replacement provider.
                Each `Depends` on the provider then calls the replacement. Use it in tests.
            checkpointer: Storage for the saved state, for example `InMemoryCheckpointer`.
            interrupt_before: Names of nodes. The run stops before these nodes run. `"*"` means all nodes.
            interrupt_after: Names of nodes. The run stops after these nodes run. `"*"` means all nodes.

        Raises:
            ValueError: An edge or a `Command[Literal[...]]` names a node that is not in the graph.
            ValueError: No edge starts at `Endpoint.start`.
            ValueError: A node has a `Received` parameter and there is no checkpointer.
            ValueError: A deferred node has a `Received` parameter.
            ValueError: An interrupt names a node that is not in the graph.
        """
        graph = self.compile_graph(dependency_overrides, list_supplied(persistent=checkpointer is not None))
        if checkpointer is None:
            receivers = graph.find_receivers()
            if receivers:
                raise ValueError(
                    f"the nodes {receivers!r} receive a message, and only a graph with a checkpointer can wait for one"
                )
            return graph
        names = frozenset(graph.nodes)
        before = parse_breakpoints(interrupt_before, names)
        after = parse_breakpoints(interrupt_after, names)
        unknown = sorted((before | after) - names)
        if unknown:
            raise ValueError(f"interrupt_before or interrupt_after refer to {unknown!r}, which are not nodes")
        return PersistentGraph(graph, checkpointer, Breakpoints(before, after))

    def compile_graph[ProviderT: Callable[..., object]](
        self,
        dependency_overrides: Mapping[ProviderT, Callable[..., object]] | None,
        supplied: Mapping[Supplied, Scope],
    ) -> CompiledGraph[StateT, InputT, OutputT]:
        overrides: dict[Callable[..., object], Callable[..., object]] = (
            {} if dependency_overrides is None else dict(dependency_overrides.items())
        )
        endpoints = {
            *(endpoint for edge in self.edges for endpoint in (edge.source, edge.target) if isinstance(endpoint, str)),
            *(
                endpoint
                for join in self.joins
                for endpoint in (*join.sources, join.target)
                if isinstance(endpoint, str)
            ),
        }
        declared = {target for node in self.nodes.values() for target in read_declared_targets(node)}
        unknown = sorted((endpoints | declared) - self.nodes.keys() - self.child_graphs.keys())
        if unknown:
            raise ValueError(f"edges or declared targets refer to {unknown!r}, which are not nodes of this graph")
        entry_nodes = frozenset(
            edge.target for edge in self.edges if edge.source is Endpoint.start and isinstance(edge.target, str)
        )
        if not entry_nodes:
            raise ValueError("the graph has no edge from Endpoint.start to a node")
        input_schemas: dict[str, type[object]] = {
            **{name: self.node_input_schemas.get(name, self.state_schema) for name in self.nodes},
            **{name: child.input_schema for name, child in self.child_graphs.items()},
        }
        actions: dict[str, CallPlan | CompiledGraph[object, Never, object]] = {
            **{name: plan_call(node, overrides, supplied) for name, node in self.nodes.items()},
            **{name: child.compile_graph(overrides, supplied) for name, child in self.child_graphs.items()},
        }
        waiting_deferred = sorted(
            name
            for name, action in actions.items()
            if name in self.deferred and isinstance(action, CallPlan) and action.received is not None
        )
        if waiting_deferred:
            raise ValueError(
                f"the nodes {waiting_deferred!r} receive a message and are deferred, "
                f"and a deferred node runs only when no other node waits"
            )
        join_keys = sorted(
            (JoinKey(join.sources, join.target) for join in self.joins if isinstance(join.target, str)),
            key=lambda key: sorted(key.sources),
        )
        return CompiledGraph(
            output_schema=self.output_schema,
            channels=merge_channels(
                [self.state_schema, self.input_schema, self.output_schema, *input_schemas.values()]
            ),
            output_fields=frozenset(build_channels(self.output_schema)),
            nodes={
                name: CompiledNode(
                    action=action,
                    input_schema=input_schemas[name],
                    input_fields=frozenset(build_channels(input_schemas[name])),
                    targets=frozenset(
                        edge.target for edge in self.edges if edge.source == name and isinstance(edge.target, str)
                    ),
                    joins=frozenset(key for key in join_keys if name in key.sources),
                    defer=name in self.deferred,
                    triggers=(BranchKey(name), *(key for key in join_keys if key.target == name)),
                    message=read_message_schema(action),
                )
                for name, action in actions.items()
            },
            entry_nodes=entry_nodes,
        )


def read_message_schema(action: CallPlan | CompiledGraph[object, Never, object]) -> MessageSchema | None:
    match action:
        case CompiledGraph():
            return None
        case CallPlan():
            annotation = action.received
            return None if annotation is None else MessageSchema(get_args(annotation)[0], TypeAdapter(annotation))
        case _:
            assert_never(action)


def parse_breakpoints(nodes: Collection[str] | Literal["*"], names: frozenset[str]) -> frozenset[str]:
    match nodes:
        case "*":
            return names
        case str():
            raise TypeError(
                f"interrupt_before and interrupt_after take '*' or a collection of node names, got {nodes!r}"
            )
        case Collection():
            return frozenset(nodes)
        case _:
            assert_never(nodes)


def list_supplied(*, persistent: bool) -> Mapping[Supplied, Scope]:
    supplied: dict[Supplied, Scope] = {
        NodeValue.state: Scope.node,
        NodeValue.received: Scope.node,
        StreamWriter: Scope.node,
    }
    if persistent:
        supplied |= {RunTarget: Scope.run, ShutdownSignal: Scope.run}
    return supplied
