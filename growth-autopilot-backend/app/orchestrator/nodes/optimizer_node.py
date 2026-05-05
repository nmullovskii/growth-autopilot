import random
from ..state import PlaybookState

EPSILON = 0.15


def optimizer_node(state: PlaybookState) -> dict:
    """
    Epsilon-greedy multi-armed bandit budget reallocation.
    Explores with probability epsilon, otherwise shifts budget toward lowest-CAC agent.
    """
    agent_ids = list(state.budget_allocated_per_agent.keys())
    if not agent_ids:
        return {}

    if random.random() < EPSILON:
        return {}

    installs_per_agent: dict[str, int] = {aid: 0 for aid in agent_ids}
    spend_per_agent: dict[str, float] = dict(state.budget_spent_per_agent)

    for event in state.events_log:
        if event.type == "install" and event.agent_id in installs_per_agent:
            installs_per_agent[event.agent_id] += 1

    def cac(aid: str) -> float:
        spent = spend_per_agent.get(aid, 0.0)
        inst = installs_per_agent.get(aid, 0)
        return spent / max(inst, 1)

    best = min(agent_ids, key=cac)
    total = sum(state.budget_allocated_per_agent.values())
    n = len(agent_ids)

    base_share = 0.2 / max(n - 1, 1) if n > 1 else 0.0
    new_alloc = {aid: total * base_share for aid in agent_ids}
    new_alloc[best] = total * (1.0 - base_share * (n - 1))

    return {"budget_allocated_per_agent": new_alloc}
