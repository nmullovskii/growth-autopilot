from datetime import datetime
from ..state import PlaybookState


async def load_context_node(state: PlaybookState) -> dict:
    return {
        "run_metadata": {
            **state.run_metadata,
            "started_at": datetime.utcnow().isoformat(),
            "status": "running",
        }
    }
