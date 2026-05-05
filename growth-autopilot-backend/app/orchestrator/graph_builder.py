from langgraph.graph import StateGraph, END
from .state import PlaybookState
from .nodes.load_context import load_context_node
from .nodes.agent_node import make_agent_node
from .nodes.optimizer_node import optimizer_node


class PlaybookGraphBuilder:
    def build(self, playbook, slots, agent_assignments: dict):
        """
        Build a compiled LangGraph graph for a playbook run.

        Args:
            playbook: Playbook ORM object
            slots: ordered list of Slot ORM objects
            agent_assignments: {str(slot.id): AgentSpec ORM object}

        Returns:
            compiled LangGraph graph
        """
        graph: StateGraph = StateGraph(PlaybookState)
        graph.add_node("load_context", load_context_node)
        graph.set_entry_point("load_context")

        prev_node = "load_context"
        for slot in sorted(slots, key=lambda s: s.position):
            agent_spec = agent_assignments.get(str(slot.id))
            if not agent_spec:
                continue
            node_name = f"agent_{slot.type}"
            graph.add_node(node_name, make_agent_node(slot, agent_spec))
            graph.add_edge(prev_node, node_name)
            prev_node = node_name

        graph.add_node("optimizer", optimizer_node)
        graph.add_edge(prev_node, "optimizer")
        graph.add_edge("optimizer", END)

        return graph.compile()
