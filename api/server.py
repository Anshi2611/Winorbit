from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import Response
from fastapi.middleware.cors import CORSMiddleware

from docker.errors import NotFound

from prometheus_client import generate_latest, CONTENT_TYPE_LATEST

from docker_engine.docker_manager import DockerManager
from storage.database import DatabaseManager
from sre.sli_engine import SLIEngine

# IMPORTANT:
# Importing this module registers all WinOrbit
# Prometheus metrics with prometheus_client.
from monitoring.prometheus_metrics import PrometheusMetrics


# ============================================================
# FASTAPI APPLICATION
# ============================================================

app = FastAPI(
    title="WinOrbit API",
    description=(
        "Backend API for WinOrbit - "
        "Intelligent Windows Container Orchestrator"
    ),
    version="1.0.0"
)


# ============================================================
# CORS
# ============================================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["GET"],
    allow_headers=["*"],
)


# ============================================================
# SERVICES
# ============================================================

docker_manager = DockerManager()

database = DatabaseManager()

sli_engine = SLIEngine()

prometheus = PrometheusMetrics()


# ============================================================
# ROOT
# ============================================================

@app.get("/")
def root():

    return {
        "service": "WinOrbit API",
        "status": "running",
        "version": "1.0.0"
    }


# ============================================================
# HEALTH CHECK
# ============================================================

@app.get("/health")
def health():

    docker_available = docker_manager.is_available()

    return {
        "status": (
            "healthy"
            if docker_available
            else "degraded"
        ),

        "docker": (
            "connected"
            if docker_available
            else "disconnected"
        ),

        "database": "connected",

        "prometheus": "enabled"
    }


# ============================================================
# GET ALL CONTAINERS
# ============================================================

@app.get("/containers")
def get_containers():

    if not docker_manager.is_available():

        raise HTTPException(
            status_code=503,
            detail="Docker Engine unavailable"
        )

    try:

        containers = (
            docker_manager.client.containers.list(
                all=True
            )
        )

        result = []

        # Update Prometheus managed-container gauge
        prometheus.set_managed_containers(
            len(containers)
        )

        for container in containers:

            container.reload()

            state = container.attrs.get(
                "State",
                {}
            )

            running = state.get(
                "Running",
                False
            )

            paused = state.get(
                "Paused",
                False
            )

            restarting = state.get(
                "Restarting",
                False
            )

            image_name = "unknown"

            if container.image.tags:

                image_name = (
                    container.image.tags[0]
                )

            # ----------------------------------------
            # Update Prometheus container metrics
            # ----------------------------------------

            prometheus.set_container_state(
                container=container.name,
                running=running,
                paused=paused
            )

            result.append(
                {
                    "id":
                        container.short_id,

                    "name":
                        container.name,

                    "image":
                        image_name,

                    "status":
                        container.status,

                    "running":
                        running,

                    "paused":
                        paused,

                    "restarting":
                        restarting,

                    "started_at":
                        state.get(
                            "StartedAt"
                        )
                }
            )

        return {
            "count": len(result),
            "containers": result
        }

    except Exception as e:

        raise HTTPException(
            status_code=500,
            detail=(
                f"Failed to fetch "
                f"containers: {e}"
            )
        )


# ============================================================
# GET SINGLE CONTAINER
# ============================================================

@app.get("/containers/{container_name}")
def get_container(
    container_name: str
):

    if not docker_manager.is_available():

        raise HTTPException(
            status_code=503,
            detail="Docker Engine unavailable"
        )

    try:

        container = (
            docker_manager
            .client
            .containers
            .get(
                container_name
            )
        )

        container.reload()

        state = container.attrs.get(
            "State",
            {}
        )

        running = state.get(
            "Running",
            False
        )

        paused = state.get(
            "Paused",
            False
        )

        restarting = state.get(
            "Restarting",
            False
        )

        image_name = "unknown"

        if container.image.tags:

            image_name = (
                container.image.tags[0]
            )

        # ----------------------------------------
        # Update Prometheus
        # ----------------------------------------

        prometheus.set_container_state(
            container=container.name,
            running=running,
            paused=paused
        )

        return {

            "id":
                container.short_id,

            "name":
                container.name,

            "image":
                image_name,

            "status":
                container.status,

            "running":
                running,

            "paused":
                paused,

            "restarting":
                restarting,

            "started_at":
                state.get(
                    "StartedAt"
                ),

            "finished_at":
                state.get(
                    "FinishedAt"
                )
        }

    except NotFound:

        raise HTTPException(
            status_code=404,
            detail=(
                f"Container "
                f"'{container_name}' "
                f"not found"
            )
        )

    except Exception as e:

        raise HTTPException(
            status_code=500,
            detail=(
                f"Failed to inspect "
                f"container: {e}"
            )
        )


# ============================================================
# EVENT HISTORY
# ============================================================

@app.get("/events")
def get_events(
    limit: int = Query(
        default=50,
        ge=1,
        le=500
    )
):

    try:

        rows = (
            database.get_recent_events(
                limit
            )
        )

        events = []

        for row in rows:

            events.append(
                {
                    "id":
                        row[0],

                    "timestamp":
                        row[1],

                    "event_name":
                        row[2],

                    "container_name":
                        row[3],

                    "action":
                        row[4],

                    "status":
                        row[5],

                    "latency_ms":
                        row[6],

                    "details":
                        row[7]
                }
            )

        return {
            "count": len(events),
            "events": events
        }

    except Exception as e:

        raise HTTPException(
            status_code=500,
            detail=(
                f"Failed to fetch "
                f"events: {e}"
            )
        )


# ============================================================
# EVENT COUNT
# ============================================================

@app.get("/events/count")
def get_event_count():

    try:

        count = (
            database.get_event_count()
        )

        return {
            "total_events": count
        }

    except Exception as e:

        raise HTTPException(
            status_code=500,
            detail=(
                f"Failed to count "
                f"events: {e}"
            )
        )


# ============================================================
# WINORBIT SLI METRICS
#
# This endpoint returns JSON metrics for humans/dashboard/API.
# This is NOT the Prometheus scrape endpoint.
# ============================================================

@app.get("/metrics")
def get_metrics():

    try:

        summary = (
            sli_engine.get_summary()
        )

        return {
            "status": "success",
            "metrics": summary
        }

    except Exception as e:

        raise HTTPException(
            status_code=500,
            detail=(
                f"Failed to calculate "
                f"SLI metrics: {e}"
            )
        )


# ============================================================
# PROMETHEUS SCRAPE ENDPOINT
#
# Prometheus will scrape THIS endpoint.
# ============================================================

@app.get("/prometheus")
def prometheus_metrics():

    try:

        metrics_data = (
            generate_latest()
        )

        return Response(
            content=metrics_data,
            media_type=CONTENT_TYPE_LATEST
        )

    except Exception as e:

        raise HTTPException(
            status_code=500,
            detail=(
                f"Failed to generate "
                f"Prometheus metrics: {e}"
            )
        )