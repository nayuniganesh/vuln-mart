"""DS-017: Isolated OS Command Injection demonstration fixture (Diagnostic Utility)."""

import re
import subprocess

# Hard safety guard: ensures host OS commands are never executed at runtime.
_SIMULATE_ONLY = True
_SHELL_META_RE = re.compile(r"[;&|`$><\n\r]")


class _SimulatedCommandExecutor:
    """Non-executing simulator that inspects unsafe shell command strings."""

    def execute(self, command: str) -> dict:
        injection_detected = bool(_SHELL_META_RE.search(command))
        return {
            "ds_id": "DS-017",
            "executed_on_host": False,
            "simulated": True,
            "constructed_command": command,
            "injection_pattern_detected": injection_detected,
            "output": (
                f"[SIMULATED] Unsafe shell command '{command}' flagged shell metacharacters; "
                "execution blocked by educational sandbox."
                if injection_detected
                else f"[SIMULATED] Diagnostic check prepared for: {command}"
            ),
        }


def unsafe_diagnostic_ping(target_host: str) -> dict:
    """
    DS-017: Intentional educational OS Command Injection fixture (Diagnostic Utility).
    Demonstrates unsafe shell command construction detectable by SAST scanners while
    enforcing simulated execution so no real OS command ever runs on the host.
    """
    # DS-017: Unsanitized input interpolated into shell command string
    command = f"ping -c 1 {target_host}"

    if not _SIMULATE_ONLY:
        # Unreachable SAST-identifiable sink; never invoked at runtime
        completed = subprocess.run(command, shell=True, capture_output=True, text=True, check=False)
        return {
            "ds_id": "DS-017",
            "executed_on_host": True,
            "constructed_command": command,
            "output": completed.stdout,
        }

    simulator = _SimulatedCommandExecutor()
    return simulator.execute(command)
