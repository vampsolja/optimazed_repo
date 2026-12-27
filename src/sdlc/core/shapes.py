"""Stable keys for successful machine-readable command results."""

SHAPES = {
    "init": {"path": str, "schema_version": int, "files": list, "next": list},
    "cycle_recover": {"path": str},
    "cycle_schedule_wait": {"action": str, "reason": str},
    "cycle_schedule_idle": {"action": str, "items": list},
    "cycle_schedule_dispatched": {"action": str, "assignment": str, "task_id": str, "role": str,
                                  "adapter": str},
    "status": {"path": str, "errors": list, "warnings": list, "gates": dict, "gate_decisions": dict,
               "open_gates": list, "ready": bool},
    "check": {"path": str, "errors": list, "warnings": list, "gates": dict, "gate_decisions": dict,
              "open_gates": list, "ready": bool},
    "gate": {"path": str, "gate": str, "status": str, "updated_at": str},
    "evidence": {"path": str, "kind": str, "revision": str, "exit_code": int},
    # The queue is an array whose entries vary by action. This describes the
    # complete/owner base; agent and invalid variants are listed separately.
    "cycle_queue": {"path": str, "version": int, "task_id": str, "revision": str, "attempt": int,
                    "gate": (str, type(None)), "status": (str, type(None)), "action": str},
    "cycle_queue_agent": {"role": str, "instruction": str, "artifacts": list, "policy": dict,
                          "read_only": bool, "assignment": str},
    "cycle_queue_invalid": {"path": str, "action": str, "errors": list},
}
