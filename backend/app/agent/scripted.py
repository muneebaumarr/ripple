from json import dumps
from uuid import uuid4

from app.agent.provider import ToolCall


class ScriptedProvider:
    """Deterministic local demonstration and test fixture. Never a live provider."""

    mode = "scripted"

    async def tool_call(self, instructions, context, tools, exchanges, timeout):
        action = context.get("approved_action")
        if action:
            name = "send_approved_invitation" if action == "invite" else "apply_approved_action"
            return ToolCall(str(uuid4()), name, "{}")

        results = {item.call.name: item.result for item in exchanges}
        name, args = self.choose(context, results)
        return ToolCall(str(uuid4()), name, dumps(args))

    @staticmethod
    def choose(context, results):
        if "get_verified_request" not in results:
            return "get_verified_request", {}
        if "check_fulfillment" not in results:
            return "check_fulfillment", {}
        if results["check_fulfillment"].get("outstanding", 0) == 0:
            return "wait_for_update", {"on": "hospital"}

        if "get_donor_responses" not in results:
            return "get_donor_responses", {}
        responses = results["get_donor_responses"]
        if responses.get("active") == "pending":
            return "wait_for_update", {"on": "donor"}
        if responses.get("active") == "accepted":
            if responses.get("appointment_scheduled"):
                return "wait_for_update", {"on": "hospital"}
            return "propose_appointment", {"slot": "morning"}

        if "check_inventory" not in results:
            return "check_inventory", {}
        units = results["check_inventory"].get("options", [])
        if units:
            return "propose_reservation", {"units": units}
        if results["check_inventory"].get("available"):
            return "escalate", {"reason": "staff_review"}
        if "search_donors" not in results:
            return "search_donors", {}
        candidates = results["search_donors"].get("candidates", [])
        if candidates:
            return "request_outreach_approval", {"candidate": candidates[0]["ref"]}
        return "escalate", {"reason": "no_candidates"}
