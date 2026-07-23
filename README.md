# WinOrbit

**Event-Driven Windows Resource & Docker Container Management Engine**

WinOrbit is a Windows-native system automation project that reacts to
operating-system and resource events in real time and applies policies
to Docker containers. Instead of continuously polling for every action,
the system combines Windows session events, battery/resource monitoring,
a policy engine, constraint tracking, Docker control, persistent state,
and Prometheus/Grafana observability.

## What WinOrbit Does

WinOrbit can react to events such as:

-   Windows screen lock and unlock
-   High CPU usage and CPU recovery
-   High memory usage and memory recovery
-   Battery state changes
-   AC power connection and disconnection

Events are passed through an event dispatcher to the policy engine. The
policy engine decides whether a managed container should be paused or
resumed. A multi-constraint action tracker prevents a container from
being resumed while another active condition still requires it to remain
paused.

## Architecture

``` text
Windows Events / Host Telemetry
          |
          v
+-----------------------+
|   Event Listeners     |
| Win32 / Battery / CPU |
|        / Memory       |
+-----------+-----------+
            |
            v
+-----------------------+
|   Event Dispatcher    |
+-----------+-----------+
            |
            v
+-----------------------+
|     Policy Engine     |
+-----------+-----------+
            |
            v
+-----------------------+
|  Constraint Tracker   |
+-----------+-----------+
            |
            v
+-----------------------+
|    Docker Manager     |
|   Pause / Resume      |
+-----------------------+

WinOrbit Metrics (:8001)
          |
          v
     Prometheus
          |
          v
       Grafana
```

## Core Features

-   Event-driven Windows session monitoring using Win32 session
    notifications
-   Automatic Docker container pause/resume
-   CPU and memory pressure detection
-   Battery and AC-power event monitoring
-   Policy-based action execution
-   Multi-constraint state tracking for safe resume decisions
-   Action latency measurement
-   SQLite-backed application state
-   Prometheus metrics endpoint
-   Grafana-based observability dashboard
-   Dockerized Prometheus and Grafana services

## Runtime Proof

### WinOrbit startup and policy registration

The engine connects to Docker, initializes the action tracker and SQLite
database, loads the configured policies, registers event handlers, and
starts the Windows event listener.

![WinOrbit startup logs](docs/winorbit-startup.png)

### Host monitoring and Windows event listener

The battery and resource monitors run alongside the Windows session
listener. In this run, WinOrbit detected the host battery state, started
CPU/RAM monitoring, registered for Windows session notifications, and
discovered the managed Docker containers.

![WinOrbit monitoring logs](docs/winorbit-monitors.png)

### Memory pressure -\> automatic container pause

When host memory crossed the configured **85% threshold**, WinOrbit
generated a `MEMORY_HIGH` event. The policy engine evaluated the event,
added a `MEMORY_HIGH` pause constraint, and automatically paused
`winorbit-test`.

The captured execution also records action latency, demonstrating that
the decision is not merely logged---the Docker operation is actually
executed.

![Memory pressure pause](docs/memory-pressure-pause.png)

### Recovery -\> safe container resume

When memory usage dropped below the threshold, WinOrbit emitted
`MEMORY_NORMAL`. The corresponding constraint was removed, the engine
verified that all pause constraints had cleared, and the container was
safely resumed.

The captured run shows approximately **49.61 ms pause latency** and
**35.05 ms resume latency** for one pressure/recovery cycle.

![Memory recovery and resume](docs/memory-pressure-recovery.png)

## Observability

WinOrbit exposes runtime telemetry in Prometheus format on port `8001`.
Prometheus scrapes these metrics and Grafana visualizes them.

Example metrics include:

``` text
winorbit_cpu_usage_percent
winorbit_memory_usage_percent
winorbit_battery_percent
winorbit_battery_charging
winorbit_containers_managed
winorbit_action_latency_ms
```

The Grafana dashboard can be exported and stored in the repository so
the monitoring setup can be reproduced locally.

## Why WinOrbit Is Not Publicly Deployed

WinOrbit is intentionally **not deployed as a conventional public web
application**.

Its core agent must run on the Windows host that it manages because it
depends on local operating-system and machine state, including:

-   Win32 session lock/unlock notifications
-   Host CPU and memory utilization
-   Laptop battery and AC-power state
-   Access to the local Docker Engine
-   Direct pause/resume control of local containers

Deploying the WinOrbit agent to a generic cloud server would cause it to
observe the cloud machine rather than the user's Windows laptop and
would therefore defeat the purpose of the project.

The intended deployment model is consequently:

``` text
Windows Host
    |
    +-- WinOrbit native agent
    |
    +-- Docker Engine
          |
          +-- Prometheus
          +-- Grafana
          +-- Managed containers
```

Prometheus and Grafana are containerized, while the WinOrbit control
agent remains Windows-native by design. The screenshots in this
repository provide execution evidence from the actual host environment.

## Running Locally

Install the Python dependencies and make sure Docker Desktop is running.

``` powershell
python app.py
```

The Prometheus metrics endpoint is then exposed locally on port `8001`.

Start the observability services using the repository's Docker Compose
configuration when applicable:

``` powershell
docker compose up -d
```

Typical local services:

``` text
WinOrbit metrics   -> 127.0.0.1:8001
Prometheus         -> localhost:9090
Grafana            -> localhost:3000
```

## Example Policy Flow

``` text
Memory >= 85%
      |
      v
MEMORY_HIGH
      |
      v
Policy Engine
      |
      v
Add MEMORY_HIGH constraint
      |
      v
Pause managed container

Memory recovers
      |
      v
MEMORY_NORMAL
      |
      v
Remove MEMORY_HIGH constraint
      |
      v
Any constraints remaining?
   /        \
 Yes        No
  |          |
Keep       Resume
paused     container
```

This constraint model is important when multiple events overlap. For
example, a screen unlock should not resume a container if a
memory-pressure constraint is still active.

## Tech Stack

**Core:** Python, Windows APIs (`pywin32`), psutil\
**Container Runtime:** Docker / Docker Engine\
**Monitoring:** Prometheus, Grafana\
**Storage:** SQLite\
**Architecture:** Event-driven dispatcher, policy engine,
constraint-based state management

## Project Status

WinOrbit currently demonstrates the complete local control loop:

**detect event -\> dispatch event -\> evaluate policy -\> track
constraints -\> control Docker container -\> export telemetry -\>
visualize system state**

The project is designed as a Windows host automation/SRE system rather
than a hosted web service.
