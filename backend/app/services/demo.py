from datetime import datetime, timezone

DEMO_CATEGORIES = [
    "network_timeout",
    "dependency_installation_failure",
    "build_compilation_failure",
    "docker_build_failure",
    "agent_unavailable",
    "authentication_failure",
    "kubernetes_deployment_failure",
]


def demo_summary() -> dict:
    return {
        "total_pipelines": 7,
        "successful_runs": 42,
        "failed_runs": 9,
        "running_pipelines": 2,
        "active_failures": 7,
        "ai_analyzed_failures": 7,
        "recovery_attempts": 3,
        "verified_recoveries": 2,
        "demo_mode": True,
        "session_scoped": True,
    }


def demo_trends() -> list[dict]:
    return [
        {"date": "Dec 23", "success": 5, "failure": 2, "running": 1},
        {"date": "Dec 24", "success": 8, "failure": 1, "running": 0},
        {"date": "Dec 25", "success": 6, "failure": 3, "running": 1},
        {"date": "Dec 26", "success": 9, "failure": 1, "running": 1},
        {"date": "Dec 27", "success": 7, "failure": 2, "running": 0},
        {"date": "Dec 28", "success": 7, "failure": 0, "running": 0},
    ]


def demo_pipelines() -> list[dict]:
    names = ["Payment API", "Web Frontend", "Data Ingestion", "Infra Deploy", "Worker Service", "Auth Gateway", "Terraform Plan"]
    return [
        {
            "id": index + 100,
            "name": name,
            "project": "Contoso",
            "folder": "\\",
            "branch": "main",
            "latest_run": 9000 + index,
            "status": "failed" if index in (0, 3, 5) else "succeeded",
            "duration": f"{4 + index}m {20 + index}s",
            "last_execution": datetime.now(timezone.utc).isoformat(),
            "failure_count": 2 if index in (0, 3, 5) else 0,
        }
        for index, name in enumerate(names)
    ]
