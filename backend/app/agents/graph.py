"""Multi-agent orchestration graph powered by LangGraph StateGraph."""
from __future__ import annotations

import logging
from typing import Any, Callable, Coroutine, Optional, TypedDict

from app.agents.baggage import run_baggage_agent
from app.agents.coordinator import run_coordinator_agent
from app.agents.crew_mgmt import run_crew_agent
from app.agents.flight_ops import run_flight_ops_agent
from app.agents.gate_mgmt import run_gate_agent
from app.agents.passenger_comm import run_passenger_comm_agent
from app.agents.weather import run_weather_agent

logger = logging.getLogger("aeronexus.graph")


class DisruptionGraphState(TypedDict, total=False):
    run_id: str
    disruption: dict[str, Any]
    flights: list[dict[str, Any]]
    gates: list[dict[str, Any]]
    crew: list[dict[str, Any]]
    baggage: list[dict[str, Any]]
    weather: dict[str, Any]
    force_demo: bool
    findings: dict[str, dict[str, Any]]
    notifications_drafted: list[dict[str, Any]]
    recovery_plan: dict[str, Any]
    coordinator_result: dict[str, Any]


EventHook = Callable[[str, str, dict[str, Any]], Coroutine[Any, Any, None]]


async def execute_multi_agent_graph(
    initial_state: DisruptionGraphState,
    on_agent_start: Optional[EventHook] = None,
    on_agent_complete: Optional[EventHook] = None,
) -> DisruptionGraphState:
    """Executes the 7-agent workflow via LangGraph StateGraph with live hooks."""

    async def node_flight_ops(state: DisruptionGraphState) -> DisruptionGraphState:
        fn = state["disruption"].get("flight_number", "")
        if on_agent_start:
            await on_agent_start("flight_ops", "Flight Operations Agent", {"task": f"Analyzing schedule & dependencies for {fn}"})
        res = await run_flight_ops_agent(state["disruption"], state["flights"], state.get("force_demo", False))
        findings = dict(state.get("findings", {}))
        findings["flight_ops"] = res
        if on_agent_complete:
            await on_agent_complete("flight_ops", "Flight Operations Agent", res)
        return {"findings": findings}

    async def node_weather(state: DisruptionGraphState) -> DisruptionGraphState:
        fn = state["disruption"].get("flight_number", "")
        if on_agent_start:
            await on_agent_start("weather", "Weather Analysis Agent", {"task": f"Evaluating meteorological & runway risks for {fn}"})
        res = await run_weather_agent(state["disruption"], state["weather"], state.get("force_demo", False))
        findings = dict(state.get("findings", {}))
        findings["weather"] = res
        if on_agent_complete:
            await on_agent_complete("weather", "Weather Analysis Agent", res)
        return {"findings": findings}

    async def node_gate(state: DisruptionGraphState) -> DisruptionGraphState:
        fn = state["disruption"].get("flight_number", "")
        if on_agent_start:
            await on_agent_start("gate_mgmt", "Gate Management Agent", {"task": f"Validating gate compatibility & conflicts for {fn}"})
        res = await run_gate_agent(state["disruption"], state["flights"], state["gates"], state.get("force_demo", False))
        findings = dict(state.get("findings", {}))
        findings["gate_mgmt"] = res
        if on_agent_complete:
            await on_agent_complete("gate_mgmt", "Gate Management Agent", res)
        return {"findings": findings}

    async def node_crew(state: DisruptionGraphState) -> DisruptionGraphState:
        fn = state["disruption"].get("flight_number", "")
        if on_agent_start:
            await on_agent_start("crew_mgmt", "Crew Management Agent", {"task": f"Checking duty-time & rest limits for {fn}"})
        res = await run_crew_agent(state["disruption"], state["crew"], state.get("force_demo", False))
        findings = dict(state.get("findings", {}))
        findings["crew_mgmt"] = res
        if on_agent_complete:
            await on_agent_complete("crew_mgmt", "Crew Management Agent", res)
        return {"findings": findings}

    async def node_baggage(state: DisruptionGraphState) -> DisruptionGraphState:
        fn = state["disruption"].get("flight_number", "")
        if on_agent_start:
            await on_agent_start("baggage", "Baggage Management Agent", {"task": f"Assessing baggage delays & transfers for {fn}"})
        res = await run_baggage_agent(state["disruption"], state["baggage"], state.get("force_demo", False))
        findings = dict(state.get("findings", {}))
        findings["baggage"] = res
        if on_agent_complete:
            await on_agent_complete("baggage", "Baggage Management Agent", res)
        return {"findings": findings}

    async def node_passenger_comm(state: DisruptionGraphState) -> DisruptionGraphState:
        fn = state["disruption"].get("flight_number", "")
        if on_agent_start:
            await on_agent_start("passenger_comm", "Passenger Communication Agent", {"task": f"Drafting passenger advisories for {fn}"})
        gate_finding = state.get("findings", {}).get("gate_mgmt", {})
        res = await run_passenger_comm_agent(
            state["disruption"], state["flights"], gate_finding, state.get("force_demo", False)
        )
        findings = dict(state.get("findings", {}))
        findings["passenger_comm"] = res
        drafts = (res.get("details") or {}).get("drafts", [])
        if on_agent_complete:
            await on_agent_complete("passenger_comm", "Passenger Communication Agent", res)
        return {"findings": findings, "notifications_drafted": drafts}

    async def node_coordinator(state: DisruptionGraphState) -> DisruptionGraphState:
        fn = state["disruption"].get("flight_number", "")
        if on_agent_start:
            await on_agent_start("coordinator", "Central Coordinator Agent", {"task": f"Synthesizing all findings & building recovery plan for {fn}"})
        coord_res, plan = await run_coordinator_agent(
            state["disruption"], state.get("findings", {}), state.get("force_demo", False)
        )
        findings = dict(state.get("findings", {}))
        findings["coordinator"] = coord_res
        if on_agent_complete:
            await on_agent_complete("coordinator", "Central Coordinator Agent", coord_res)
        return {"findings": findings, "recovery_plan": plan, "coordinator_result": coord_res}

    # Build and compile the real LangGraph StateGraph
    try:
        from langgraph.graph import END, START, StateGraph

        builder = StateGraph(DisruptionGraphState)
        builder.add_node("flight_ops", node_flight_ops)
        builder.add_node("weather", node_weather)
        builder.add_node("gate_mgmt", node_gate)
        builder.add_node("crew_mgmt", node_crew)
        builder.add_node("baggage", node_baggage)
        builder.add_node("passenger_comm", node_passenger_comm)
        builder.add_node("coordinator", node_coordinator)

        builder.add_edge(START, "flight_ops")
        builder.add_edge("flight_ops", "weather")
        builder.add_edge("weather", "gate_mgmt")
        builder.add_edge("gate_mgmt", "crew_mgmt")
        builder.add_edge("crew_mgmt", "baggage")
        builder.add_edge("baggage", "passenger_comm")
        builder.add_edge("passenger_comm", "coordinator")
        builder.add_edge("coordinator", END)

        graph = builder.compile()
        final_state = await graph.ainvoke(initial_state)
        return final_state
    except Exception as exc:
        logger.warning("LangGraph execution fallback (%s); running sequential DAG directly.", exc)
        state = dict(initial_state)
        for step in (
            node_flight_ops,
            node_weather,
            node_gate,
            node_crew,
            node_baggage,
            node_passenger_comm,
            node_coordinator,
        ):
            state.update(await step(state))  # type: ignore[arg-type]
        return state  # type: ignore[return-value]
