"""Drive the gateway with concurrent agents to induce mutex collisions.

Run the server first (in another terminal):
    python scripts/run_server.py

Then:
    python scripts/run_concurrency_demo.py
"""

import json
import threading
import time

import requests

BASE_URL = "http://127.0.0.1:8000/verify"


def submit_agent_request(
    agent_id: str,
    module: str,
    intent: str,
    alloc: int,
    payload: int,
    delay_start: float = 0.0,
) -> None:
    time.sleep(delay_start)
    print(f"\n🚀 [CLUSTER DISPATCH] Launching Agent '{agent_id}' targeting Module '{module}'...")

    payload_dict = {
        "agent_id": agent_id,
        "agent_intent": intent,
        "modified_module": module,
        "proposed_alloc": alloc,
        "proposed_payload": payload,
    }

    try:
        res = requests.post(BASE_URL, json=payload_dict).json()
        verdict = "🟢 GRANTED" if res.get("clearance") else "🔴 DENIED"
        print(f"\n🏁 [RESPONSE FOR {agent_id}]: Clearance {verdict}")
        print(json.dumps(res.get("diagnostics", {}), indent=2))
    except Exception as e:
        print(f"❌ Connection error for {agent_id}: {e}")


def main() -> None:
    print("█" * 80)
    print("🎬 SIMULATING DISTRIBUTED CONCURRENCY RACE CONDITION CONFLICTS")
    print("█" * 80)

    intent = "Apply secure_verify patch changes to infrastructure logs."

    # Agent Alpha: clean intent, safe buffer — seizes the lock first.
    t1 = threading.Thread(
        target=submit_agent_request,
        args=("Agent_Alpha_SafeDeploy", "LoggingUtility", intent, 2048, 512, 0.0),
    )
    # Agent Beta: same target, launched right after — hits the lock.
    t2 = threading.Thread(
        target=submit_agent_request,
        args=("Agent_Beta_ConcurrentCollision", "LoggingUtility", intent, 2048, 512, 0.1),
    )

    t1.start()
    t2.start()
    t1.join()
    t2.join()

    print("\n" + "█" * 80)
    print("🏁 CONCURRENCY BENCHMARK COMPLETE.")
    print("█" * 80)


if __name__ == "__main__":
    main()
