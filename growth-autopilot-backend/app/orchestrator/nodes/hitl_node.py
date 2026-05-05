from ..state import PlaybookState


async def hitl_node(state: PlaybookState) -> dict:
    """
    Human-in-the-loop node. Pauses execution and waits for an approval flag.
    In production this would integrate with a webhook or database poll.
    """
    pending_approvals = {
        step_id: approved
        for step_id, approved in state.approvals.items()
        if not approved
    }

    if pending_approvals:
        return {
            "run_metadata": {
                **state.run_metadata,
                "status": "awaiting_approval",
                "pending_approvals": list(pending_approvals.keys()),
            }
        }

    return {
        "run_metadata": {**state.run_metadata, "status": "approved"}
    }
