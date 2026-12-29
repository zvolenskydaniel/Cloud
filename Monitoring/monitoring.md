# Monitoring

## Table of content
---
- [Goal](#goal)
- [Intro](#intro)
- [Project](#project)
  - [Action list](#action-list)
  - [Folder Structure](#folder-structure)
  - [List of Containers](#list-of-containers)
  - [List of URLs](#list-of-urls)
  - [Phase 1: Preparation](#phase-1-preparation)
    - [Step 1: Check your environment](#step-1-check-your-environment)
    - [Step 2: Project folder and Docker network](#step-2-project-folder-and-docker-network)
  - [Phase 2: Test container](#phase-2-test-container)
    - [Step 3: Build the test app](#step-3-build-the-test-app)
    - [Step 4: Run the test container and read its metrics](#step-4-run-the-test-container-and-read-its-metrics)
  - [Phase 3: Prometheus](#phase-3-prometheus)
    - [Step 5: Configure and run Prometheus](#step-5-configure-and-run-prometheus)
    - [Step 6: Check targets and run your first queries](#step-6-check-targets-and-run-your-first-queries)
  - [Phase 4: Exporters](#phase-4-exporters)
    - [Step 7: Add Node Exporter (VM metrics)](#step-7-add-node-exporter-vm-metrics)
    - [Step 8: Add cAdvisor (container metrics)](#step-8-add-cadvisor-container-metrics)
  - [Phase 5: Make it realistic](#phase-5-make-it-realistic)
    - [Step 9: Move everything into Docker Compose](#step-9-move-everything-into-docker-compose)
    - [Step 10: Generate load, break things and watch](#step-10-generate-load-break-things-and-watch)
    - [Step 11: PromQL basics and your first alerts](#step-11-promql-basics-and-your-first-alerts)
  - [Phase 6: Grafana](#phase-6-grafana)
    - [Step 12: Add Grafana and connect Prometheus](#step-12-add-grafana-and-connect-prometheus)
    - [Step 13: Dashboards](#step-13-dashboards)
  - [Phase 7: Alertmanager](#phase-7-alertmanager)
    - [Step 14: Run Alertmanager and connect Prometheus to it](#step-14-run-alertmanager-and-connect-prometheus-to-it)
    - [Step 15: Send notifications to a receiver](#step-15-send-notifications-to-a-receiver)
    - [Step 16: Grouping, silences and inhibition](#step-16-grouping-silences-and-inhibition)

## Goal
---
The goal is to understand VM/Container/Cloud monitoring. Therefore, let's create the guided project, which aim is to create 2 containers - `Testing container` and `Prometheus container`, where the `Prometheus container` is going to monitor our `Testing container`.

The environment  for this project is using laptop with pre-installed OS `Win11`, on top of it I run `WSL` with OS `Ubuntu` and `Docker` as containerization engine. Let's create or pull docker simple container image for `Test container`, pull docker image for `Prometheus container` and set up all requirements (*e.g. exporters*) to simulate on simple project the VM/container/cloud monitoring.

Once all is set up and clear, we can set up *Grafana* and add *Prometheus* to it.

Let's provide introduction to the monitoring, write down the list of actions and then create the clear step-by-step guide.

## Intro
---
The **LGTM Stack** is Grafana Labs' open-source observability setup — `Loki` (*logs*), `Grafana` (*dashboards and alerting*), `Tempo` (*traces*), and `Mimir` (*long-term metrics*) — built to correlate all three telemetry signals in one place without vendor lock-in. 

> 💡 In the following project, we are going to use `Prometheus` instead of `Mimir`.

| What you monitor | Typical source in production |
| ---------------- | ---------------------------- |
| Linux VM or bare metal | `Node Exporter` as a system service (*Windows: windows_exporter*) |
| Containers on a Docker host	| `cAdvisor` |
| Kubernetes / OpenShift | `cAdvisor` built into the `kubelet`, `kube-state-metrics` for object state, `Node Exporter` as a `DaemonSet` |
| Your own applications	| A `Prometheus` client library or `OpenTelemetry`, as in below test app |
| Databases, web servers | Dedicated exporters |
| Network devices, external endpoints |	`SNMP Exporter`, `Blackbox Exporter` |
| OpenStack |	`OpenStack exporter` for service and cloud state, `libvirt` exporter on hypervisors for per-VM usage |

A VM or container doesn't expose `/metrics` by itself; something has to provide it. In production you would also protect these endpoints (*TLS, authentication, firewall rules*) and use service discovery instead of static target lists.

- *Collection:* `Prometheus` pulls from the `exporters` and `/metrics` endpoints and stores the data. Local retention is 15 days by default, so long-term storage often uses `Thanos` or `Mimir`.
- *Grafana:* it queries `Prometheus` when a dashboard or rule needs data, and doesn't keep its own copy of the metrics. It also has its own alerting.
- *Notifications:* `Prometheus` decides that an alert is firing, and `Alertmanager` delivers it, with routing, grouping and silencing.
- *Value:* alerts are central, but trends for capacity planning and troubleshooting after an incident matter too.

> 💡 A good alert is **actionable** and **urgent**. If nobody needs to do anything, put it on a dashboard instead, or people start ignoring alerts.

**Prometheus** pulls (*scrapes*) metrics over HTTP from endpoints, usually at `/metrics`. An `exporter` provides such an endpoint for something that doesn't have its own.

We'll monitor three layers, which map to what you'd monitor in real cloud environments:
| Layer | Question it answers |	Source of metrics |
| ----- | ------------------- | ----------------- |
| VM / host | Is the machine healthy? | `Node Exporter` (here, the `WSL VM`) |
| Container	| How much CPU and memory does each container use? | `cAdvisor` |
| Application | Is my service working well? | The app's own `/metrics` |

So besides the containers `Test` and `Prometheus`, we'll add two small exporter containers: `Node Exporter` and `cAdvisor`.

> 💡 **Prometheus** is an open-source systems monitoring and time-series database toolkit that *collects numeric metrics* (*e.g. health, resources, probes*) over HTTP, stores them locally with labels, and let's you query and alert on them with `PromQL`. 
> You need to install *Exporters* on VMs to be able to collect monitoring data and then the *Prometheus server* collects it. Then you connect it to *Grafana* as data source. *Grafana* graphically displays the metrics' content.

> 💡 **Node Exporter** reports `CPU`, `memory`, `disk` and `network` for the Linux machine, here the `WSL VM`, not `Windows` as a whole. **Node Exporter** is a lightweight Prometheus agent (*written in Go*) that reads hardware and kernel metrics from a Linux/Unix virtual machine and exposes them over HTTP for scraping.

> 💡 **cAdvisor (Container Advisor)** is an open-source daemon from Google that tracks resource usage for containers running inside a virtual machine, exposing them via a lightweight web UI, JSON API, and Prometheus-compatible `/metrics` endpoint (*typically on port `8080`*).

> 💡 **Grafana** is an open-source observability and visualization platform that *pulls metrics, logs, and traces* from external data sources into interactive dashboards and alerts.


## Project
---
### Action list
---
[**Phase 1: Preparation**](#phase-1-preparation)
- Check `WSL`, `Docker` and `Docker Compose`
- Create the project folder and a dedicated `Docker network`

[**Phase 2: Test container**](#phase-2-test-container)
- Build a small `Python` web app that exposes `/metrics`
- Run it and check the metrics by hand with `curl`

[**Phase 3: Prometheus**](#phase-3-prometheus)
- Write `prometheus.yml` and run `Prometheus`
- Confirm the test app shows as UP and try your first queries

[**Phase 4: Exporters**](#phase-4-exporters)
- Add `Node Exporter` (*VM metrics*)
- Add `cAdvisor` (*container metrics*). This one can be fussy on `WSL`, so we may need to troubleshoot.

[**Phase 5: Make it realistic**](#phase-5-make-it-realistic)
- Move everything into a single `docker-compose.yml`
- Generate load, stop the test container and watch what changes
- Learn basic `PromQL` and add a simple alert rule

[**Phase 6: Grafana**](#phase-6-grafana)
- Run `Grafana` and add `Prometheus` as a data source
- Import a ready-made dashboard, then build your own panel

[**Phase 7: Alertmanager**](#phase-7-alertmanager)
- Run `Alertmanager and connect `Prometheus` to it
- Send notifications to a receiver
- Grouping, silences and inhibition

### Folder Structure
---
```shell
$ tree monitoring-lab/
monitoring-lab/
├── alertmanager
│    └── alertmanager.yml
├── app
│    ├── Dockerfile
│    ├── app.py
│    └── requirements.txt
├── prometheus
│    ├── alerts.yml
│    └── prometheus.yml
├── webhook
│    └── webhook.py
└── docker-compose.yml
```

> 💡 To pause the lab, run `docker compose stop`; to resume, `docker compose start`.

### List of Containers
---
```shell
$ docker compose ps
NAME            IMAGE                            COMMAND                  SERVICE         CREATED          STATUS                 PORTS
alertmanager    prom/alertmanager                "/bin/alertmanager -…"   alertmanager    51 minutes ago   Up 7 minutes           127.0.0.1:9093->9093/tcp
cadvisor        ghcr.io/google/cadvisor:0.60.5   "/usr/bin/entrypoint…"   cadvisor        5 hours ago      Up 5 hours (healthy)   127.0.0.1:8080->8080/tcp
grafana         grafana/grafana                  "/run.sh"                grafana         4 hours ago      Up 4 hours             127.0.0.1:3000->3000/tcp
node-exporter   prom/node-exporter               "/bin/node_exporter …"   node-exporter   5 hours ago      Up 2 minutes
prometheus      prom/prometheus                  "/bin/prometheus --c…"   prometheus      5 hours ago      Up 50 minutes          127.0.0.1:9090->9090/tcp
test-app        test-app:1.0                     "python app.py"          test-app        5 hours ago      Up 11 minutes          127.0.0.1:8000->8000/tcp
webhook         test-app:1.0                     "python /webhook/web…"   webhook         26 minutes ago   Up 26 minutes          8000/tcp
```

### List of URLs
---
- *Prometheus*
  - http://localhost:9090/targets
  - http://localhost:9090/query
  - http://localhost:9090/alerts
- *Grafana*
  - http://localhost:3000
- *Alertmanager*
  - http://localhost:9093

### Phase 1: Preparation
---
#### Step 1: Check your environment
---
- in PowerShell (`Windows`)
```shell
$ wsl --list --verbose
```

> 💡 Your Ubuntu distribution should show `VERSION 2`.

- in the Ubuntu (`WSL`) terminal
```shell
$ docker version
$ docker compose version
$ docker info --format '{{.OperatingSystem}}'
$ docker run --rm hello-world
$ free -h && df -h /
```

What to look for:
| Command |	Expected result |
| ------- | --------------- |
| `docker version` | Both a Client and a Server section |
| `docker compose version` | A `v2` or newer version number |
| `docker info ...` | `Docker Desktop` or `Ubuntu` ... |
| `docker run ... hello-world` | `"Hello from Docker!"` |
| `free -h, df -h /` | Ideally at least `2 GB` available memory and `5 GB` free disk |

> 💡 The third command matters: with `Docker Desktop`, containers run in Docker's own VM, not inside your `Ubuntu`. That changes what `Node Exporter` and `cAdvisor` can see later.

#### Step 2: Project folder and Docker network
---
```shell
# create
$ mkdir -p ~/monitoring-lab/{app,prometheus}
$ cd ~/monitoring-lab
$ docker network create monitoring

# verify
$ ls -l ~/monitoring-lab
$ docker network ls
$ docker network inspect monitoring --format '{{.Driver}} {{range .IPAM.Config}}{{.Subnet}}{{end}}'
```

> 💡 You should see the `app` and `prometheus` folders, and a network called monitoring using the `bridge` driver.

### Phase 2: Test container
---
#### Step 3: Build the test app
---
A small `Python` web app with three endpoints you can trigger, plus `/metrics`. Paste each block into your `Ubuntu` terminal.

- the application
```shell
$ cd ~/monitoring-lab
$ cat > app/app.py <<'EOF'
import random
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest

REQUESTS = Counter("app_requests_total", "Total HTTP requests", ["path", "status"])
LATENCY = Histogram("app_request_duration_seconds", "Request duration", ["path"])


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/metrics":
            self.reply(200, generate_latest(), CONTENT_TYPE_LATEST)
            return

        start = time.time()
        path = self.path if self.path in ("/", "/slow", "/error") else "other"

        if path == "/":
            status, body = 200, b"OK\n"
        elif path == "/slow":
            time.sleep(random.uniform(0.5, 2.0))
            status, body = 200, b"Slow response\n"
        elif path == "/error":
            status, body = 500, b"Simulated error\n"
        else:
            status, body = 404, b"Not found\n"

        self.reply(status, body, "text/plain")
        REQUESTS.labels(path=path, status=str(status)).inc()
        LATENCY.labels(path=path).observe(time.time() - start)

    def reply(self, status, body, content_type):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.end_headers()
        self.wfile.write(body)


ThreadingHTTPServer(("0.0.0.0", 8000), Handler).serve_forever()
EOF
```

- dependencies and `Dockerfile`
```shell
$ echo "prometheus-client" > app/requirements.txt

$ cat > app/Dockerfile <<'EOF'
FROM python:3.13-slim
ENV PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app.py .
USER nobody
EXPOSE 8000
CMD ["python", "app.py"]
EOF
```

- build the image
```shell
$ docker build -t test-app:1.0 ./app
$ docker image ls test-app
```

> 💡 You should see `test-app` with tag `1.0`.

What the app measures:
- Counter (`app_requests_total`): only goes up (*it resets on restart*). You use it to calculate **request and error rates**.
- Histogram (`app_request_duration_seconds`): sorts request durations into buckets. You use it to **estimate latency percentiles**.

#### Step 4: Run the test container and read its metrics
---
- start the container
```shell
$ docker run -d --name test-app --network monitoring -p 127.0.0.1:8000:8000 test-app:1.0
$ docker ps --filter name=test-app
```

> 💡 The status should be `Up`.

> 💡 `-p 127.0.0.1:8000:8000` lets you reach the app from your laptop without exposing it to the rest of the network. Prometheus won't need this, as it will connect over the `monitoring` network.

- generate some traffic
```shell
$ curl http://localhost:8000/
$ curl http://localhost:8000/slow
$ curl -i http://localhost:8000/error
```

> 💡 You should get `OK`, then `Slow` response after a short delay, then an `HTTP 500`.

- read the metrics
```shell
$ curl -s http://localhost:8000/metrics | grep '^app_'
```

> 💡 You should see lines similar to these (*your values will differ*):
```shell
app_requests_total{path="/",status="200"} 1.0
app_requests_total{path="/slow",status="200"} 1.0
app_requests_total{path="/error",status="500"} 1.0

app_requests_created{path="/",status="200"} 1.7984554388576758e+09
app_requests_created{path="/slow",status="200"} 1.7984554449251196e+09
app_requests_created{path="/error",status="500"} 1.7984554495024152e+09

app_request_duration_seconds_bucket{le="1.0",path="/"} 1.0
app_request_duration_seconds_count{path="/"} 1.0
app_request_duration_seconds_sum{path="/"} 0.0015287399291992188


app_request_duration_seconds_bucket{le="1.0",path="/slow"} 0.0
app_request_duration_seconds_count{path="/slow"} 1.0
app_request_duration_seconds_sum{path="/slow"} 1.2386658191680908

app_request_duration_seconds_bucket{le="1.0",path="/error"} 1.0
app_request_duration_seconds_count{path="/error"} 1.0
app_request_duration_seconds_sum{path="/error"} 0.0013184547424316406

app_request_duration_seconds_created{path="/"} 1.798455438857998e+09
app_request_duration_seconds_created{path="/slow"} 1.7984554449252274e+09
app_request_duration_seconds_created{path="/error"} 1.7984554495026734e+09
```

How to read a line:
- `app_requests_total` is the metric name
- `{path="/",status="200"}` are labels, used to filter and group
- the number at the end is the current value
- a histogram bucket with `le="1.0"` counts requests that took 1 second or less; buckets are cumulative

Run `curl http://localhost:8000/` a few more times and read the metrics again. **The counter should increase.** 
```shell
app_requests_total{path="/",status="200"} 4.0
app_requests_created{path="/",status="200"} 1.7984554388576758e+09
app_request_duration_seconds_bucket{le="1.0",path="/"} 4.0
app_request_duration_seconds_count{path="/"} 4.0
app_request_duration_seconds_sum{path="/"} 0.0038013458251953125
app_request_duration_seconds_created{path="/"} 1.798455438857998e+09
```

> 💡 This is all `Prometheus` does: it reads this page at regular intervals and stores each value with a timestamp.

### Phase 3: Prometheus
---
#### Step 5: Configure and run Prometheus
---
- write the configuration
```shell
$ cd ~/monitoring-lab
$ cat > prometheus/prometheus.yml <<'EOF'
global:
  scrape_interval: 5s
  evaluation_interval: 5s

scrape_configs:
  - job_name: prometheus
    static_configs:
      - targets: ["localhost:9090"]

  - job_name: test-app
    static_configs:
      - targets: ["test-app:8000"]
EOF
```

- validate it before starting
```shell
$ docker run --rm -v "$PWD/prometheus:/etc/prometheus:ro" --entrypoint promtool prom/prometheus check config /etc/prometheus/prometheus.yml
```

> 💡 This also pulls the image. You should see `SUCCESS`.

- start `Prometheus`
```shell
$ docker run -d --name prometheus --network monitoring \
  -p 127.0.0.1:9090:9090 \
  -v "$PWD/prometheus:/etc/prometheus:ro" \
  -v prometheus-data:/prometheus \
  prom/prometheus
```

- check it
```shell
$ docker ps
$ docker logs prometheus 2>&1 | tail -n 15
$ curl http://localhost:9090/-/healthy
```

> 💡 Both containers should be `Up`, and the health check should report that the server is `healthy`.

What the configuration means:
| Setting |	Meaning |
| ------- | ------- |
| `scrape_interval` | How often metrics are collected (*5s suits a lab; 15s to 60s is more usual in production*) |
| `evaluation_interval` | How often alerting and recording rules are evaluated |
| `job_name` | A label for a group of similar targets |
| `targets`	| `host:port` to scrape; the path defaults to `/metrics` |

> `localhost:9090` is *Prometheus* monitoring itself, while `test-app:8000` uses the *Docker DNS name*. The prometheus-data volume keeps your metrics if the container is recreated.

#### Step 6: Check targets and run your first queries
---
- check the targets
- open http://localhost:9090/targets in your `Windows` browser. Both `prometheus` and `test-app` should show `UP`.

![image.png](images/url_targets.png)

- generate continuous traffic
- open a second `Ubuntu` terminal and leave this running (*stop it later with `Ctrl+C`*)
```shell
while true; do
  curl -s http://localhost:8000/ >/dev/null
  (( RANDOM % 5 == 0 )) && curl -s http://localhost:8000/slow >/dev/null
  (( RANDOM % 10 == 0 )) && curl -s http://localhost:8000/error >/dev/null
  sleep 0.5
done
```

- run queries
- go to http://localhost:9090/query, paste one query at a time, click `Execute`, and switch between the `Table` and `Graph` tabs.
- Is each target reachable? (`1 = yes`, `0 = no`)
```promql
up
```

![image.png](images/up.png)

- total requests so far
```promql
app_requests_total
```

> 💡 `app_requests_total` only climbs, so the raw value says little. `rate(...[1m])` turns it into a per-second average over the last minute.

![image.png](images/app_requests_total.png)

- requests per second, by path
```promql
sum by (path) (rate(app_requests_total[1m]))
```

- percentage of requests that fail
```promql
100 * sum(rate(app_requests_total{status=~"5.."}[1m])) / sum(rate(app_requests_total[1m]))
```

- 95th percentile latency, by path
```promql
histogram_quantile(0.95, sum by (le, path) (rate(app_request_duration_seconds_bucket[1m])))
```

> 💡 `/slow` should have a much higher latency than `/`

![image.png](images/histogram_quantile.png)


> 💡 Together these cover three of the four golden signals of monitoring: **traffic**, **errors** and **latency**. The fourth, **saturation** (*how full the resources are*), comes from the exporters.

### Phase 4: Exporters
---
#### Step 7: Add Node Exporter (VM metrics)
---
**Node Exporter** reports `CPU`, `memory`, `disk` and `network` for the Linux machine, here the `WSL VM`, not `Windows` as a whole.

- start *Node Exporter*
```shell
$ cd ~/monitoring-lab
$ docker run -d --name node-exporter \
  --network host --pid host \
  -v /:/host:ro \
  prom/node-exporter --path.rootfs=/host

$ curl -s http://localhost:9100/metrics | grep '^node_memory_MemAvailable'
```

> 💡 It uses the `host` network so that it sees the VM's real interfaces, not just a container's. It therefore listens on port `9100` of the VM without authentication, which is acceptable for this lab but should be restricted in production.

- add the scrape job
```shell
$ cat >> prometheus/prometheus.yml <<'EOF'

  - job_name: node
    static_configs:
      - targets: ["host.docker.internal:9100"]
EOF
```

- recreate *Prometheus*
```shell
$ docker rm -f prometheus
$ docker run -d --name prometheus --network monitoring \
  --add-host host.docker.internal:host-gateway \
  -p 127.0.0.1:9090:9090 \
  -v "$PWD/prometheus:/etc/prometheus:ro" \
  -v prometheus-data:/prometheus \
  prom/prometheus
```

> 💡 It needs a new option so that the name `host.docker.internal` points to your VM. Your collected data stays in the volume.

- verify and query
- on http://localhost:9090/targets, node should be `UP`

![image.png](images/node_prometheus_tstapp.png)

- CPU usage (`%`)
```promql
100 * (1 - avg(rate(node_cpu_seconds_total{mode="idle"}[1m])))
```

![image.png](images/cpu_usage.png)

- memory usage (`%`)
```promql
100 * (1 - node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes)
```

![image.png](images/memory_usage.png)

- root filesystem usage (`%`)
```promql
100 * (1 - node_filesystem_avail_bytes{mountpoint="/"} / node_filesystem_size_bytes{mountpoint="/"})
```

![image.png](images/rfs_usage.png)

- network traffic received (`bps`)
```promql
rate(node_network_receive_bytes_total{device!="lo"}[1m])
```

![image.png](images/ntr.png)

#### Step 8: Add cAdvisor (container metrics)
---
- start `cAdvisor`
```shell
$ cd ~/monitoring-lab
$ VERSION=0.60.5
$ docker run -d --name cadvisor --network monitoring \
  -p 127.0.0.1:8080:8080 \
  -v /:/rootfs:ro \
  -v /var/run:/var/run:ro \
  -v /sys:/sys:ro \
  -v /var/lib/docker/:/var/lib/docker:ro \
  -v /dev/disk/:/dev/disk:ro \
  --privileged --device=/dev/kmsg \
  ghcr.io/google/cadvisor:$VERSION --docker_only=true
```

> 💡 `--privileged` and these mounts give `cAdvisor` broad access to the VM. That's fine for a local lab, but review it before using this anywhere shared.

- check that it sees your containers by name
- wait about `30 seconds`, then
```shell
$ docker ps --filter name=cadvisor
$ curl -s http://localhost:8080/metrics | grep '^container_memory_working_set_bytes' | grep 'name="test-app"'
```

> 💡 You should get one line for `test-app`.

- add the scrape job (*run once*)
```shell
$ cat >> prometheus/prometheus.yml <<'EOF'

  - job_name: cadvisor
    static_configs:
      - targets: ["cadvisor:8080"]
EOF

$ docker restart prometheus
```

- query (*keep your traffic loop running*)
- open a second `Ubuntu` terminal and leave this running (*stop it later with `Ctrl+C`*)
```shell
while true; do
  curl -s http://localhost:8000/ >/dev/null
  (( RANDOM % 5 == 0 )) && curl -s http://localhost:8000/slow >/dev/null
  (( RANDOM % 10 == 0 )) && curl -s http://localhost:8000/error >/dev/null
  sleep 0.5
done
```

- CPU per container (`%` of one core)
```promql
100 * sum by (name) (rate(container_cpu_usage_seconds_total{name!=""}[1m]))
```

![image.png](images/cpu_per_container.png)

- memory per container (`MiB`)
```promql
container_memory_working_set_bytes{name!=""} / 1024 / 1024
```

![image.png](images/memory_per_container.png)

- network received per container (`bps`)
```promql
sum by (name) (rate(container_network_receive_bytes_total{name!=""}[1m]))
```

![image.png](images/network_per_container.png)


### Phase 5: Make it realistic
---
#### Step 9: Move everything into Docker Compose
---
Instead of four long docker run commands, you'll describe the whole stack in one file.

- create the file
```shell
$ cd ~/monitoring-lab
$ cat > docker-compose.yml <<'EOF'
services:
  test-app:
    build: ./app
    image: test-app:1.0
    container_name: test-app
    ports:
      - "127.0.0.1:8000:8000"
    networks: [monitoring]
    restart: unless-stopped

  prometheus:
    image: prom/prometheus
    container_name: prometheus
    ports:
      - "127.0.0.1:9090:9090"
    volumes:
      - ./prometheus:/etc/prometheus:ro
      - prometheus-data:/prometheus
    extra_hosts:
      - "host.docker.internal:host-gateway"
    networks: [monitoring]
    restart: unless-stopped

  node-exporter:
    image: prom/node-exporter
    container_name: node-exporter
    network_mode: host
    pid: host
    volumes:
      - /:/host:ro
    command: ["--path.rootfs=/host"]
    restart: unless-stopped

  cadvisor:
    image: ghcr.io/google/cadvisor:0.60.5
    container_name: cadvisor
    ports:
      - "127.0.0.1:8080:8080"
    volumes:
      - /:/rootfs:ro
      - /var/run:/var/run:ro
      - /sys:/sys:ro
      - /var/lib/docker/:/var/lib/docker:ro
      - /dev/disk/:/dev/disk:ro
    privileged: true
    devices:
      - /dev/kmsg
    command: ["--docker_only=true"]
    networks: [monitoring]
    restart: unless-stopped

networks:
  monitoring:
    external: true

volumes:
  prometheus-data:
    external: true
EOF
```

> 💡 If you used a different `cAdvisor` version in `step 8`, change the tag. `external: true` tells `Docker Compose` to reuse your existing network and data volume.

- switch over
```shell
$ docker compose config --quiet && echo "Compose file OK"
$ docker rm -f test-app prometheus node-exporter cadvisor
$ docker compose up -d
$ docker compose ps
```

> 💡 All four services should be `UP`. Then check that all four targets are `UP` at http://localhost:9090/targets. Your earlier data should still be in the graphs, with a short gap.

**Everyday commands**

| Command |	Purpose |
| ------- | ------- |
| `docker compose up -d` |	Start the stack or apply changes |
| `docker compose logs -f prometheus` |	Follow the logs of one service |
| `docker compose restart prometheus`	| Reload after editing `prometheus.yml` |
| `docker compose stop`	| Stop without removing |
| `docker compose down`	| Remove the containers (*external network and volume stay*) |

#### Step 10: Generate load, break things and watch
---
Keep the traffic loop from `step 6` running. In *Prometheus*, use the `Graph` tab with a `15m` range, and wait `1` to `2 minutes` after each experiment.

- *Experiment 1:* traffic spike
```shell
$ timeout 90 sh -c 'while :; do seq 50 | xargs -P 10 -I{} curl -s -o /dev/null http://localhost:8000/; done'
```

```promql
sum by (path) (rate(app_requests_total[1m]))
```

> 💡 Expect a clear jump for path `/`.

![image.png](images/experiment1.png)

- *Experiment 2:* CPU saturation
```shell
$ docker compose exec -T test-app timeout 90 sh -c 'while :; do :; done'
```

```promql
100 * sum by (name) (rate(container_cpu_usage_seconds_total{name="test-app"}[1m]))
```

> 💡 The container should climb towards `100%` of one core. Compare it with the VM CPU query from `step 7`, which rises much less if you have several cores.

![image.png](images/experiment2.png)

- *Experiment 3:* memory usage
```shell
$ docker compose exec -T test-app python -c "import time; x = bytearray(300*1024*1024); time.sleep(90)"
```

```promql
container_memory_working_set_bytes{name="test-app"} / 1024 / 1024
```

> 💡 Expect a step up of about `300 MiB`, then a drop when the command ends.

![image.png](images/experiment3.png)

- *Experiment 4:* outage
```shell
$ docker compose stop test-app
```

```promql
up{job="test-app"}
```

> 💡 It should show `0`. After about `2 minutes`, bring the `test-app` back:
```shell
$ docker compose start test-app
```

![image.png](images/experiment4.png)

> 💡 What to notice:
> - `timeout` ending a command with exit code `124` is expected
> -  During the outage, `app_*` metrics have a gap: no data is not the same as zero. `up` is what tells you the target is gone.
> - After the restart, the raw counters begin again at zero, and `rate()` handles that reset for you.
> - The same symptom can look different per layer: the CPU loop is obvious in the container metrics, while the application may barely show it.

#### Step 11: PromQL basics and your first alerts
---
- `PromQL` essentials

| Concept |	Example |	Meaning |
| ------- | ------- | ------- |
| Instant vector | `app_requests_total` |	Latest value of each series |
| Label filter | `{status=~"5.."}` | Regex match; also `=`, `!=`, `!~` |
| Range vector | `app_requests_total[1m]` | All samples from the last minute |
| Rate | `rate(...[1m])` | Per-second increase, for counters |
| Aggregation	| `sum by (path) (...)` |	Combine series, keeping `path` |

> 💡 For counters, apply `rate()` first and `sum()` afterwards.

- create the alert rules
```shell
$ cd ~/monitoring-lab
$ cat > prometheus/alerts.yml <<'EOF'
groups:
  - name: lab-alerts
    rules:
      - alert: TargetDown
        expr: up == 0
        for: 30s
        labels:
          severity: critical
        annotations:
          summary: "Target {{ $labels.job }} is down"

      - alert: HighErrorRate
        expr: sum(rate(app_requests_total{status=~"5.."}[1m])) / sum(rate(app_requests_total[1m])) > 0.2
        for: 30s
        labels:
          severity: warning
        annotations:
          summary: "More than 20% of requests are failing"
EOF
```

- load the rules (*run the first command once*)
```shell
$ cat >> prometheus/prometheus.yml <<'EOF'

rule_files:
  - /etc/prometheus/alerts.yml
EOF

$ docker compose exec prometheus promtool check config /etc/prometheus/prometheus.yml
$ docker compose restart prometheus
```

> 💡 The check should report success and find `2` rules.

- trigger them
- Open http://localhost:9090/alerts. Both alerts should be Inactive.

![image.png](images/lab_alerts.png)

- to cause an outage
```shell
docker compose stop test-app
```

> 💡 Watch `TargetDown` to go over 3 stages: `Inactive` → `Pending` → `Firing`. Then run `docker compose start test-app`.

![image.png](images/TargetDown.png)

- to cause errors
```shell
$ timeout 120 sh -c 'while :; do curl -s -o /dev/null http://localhost:8000/error; sleep 0.1; done'
```

> 💡 `HighErrorRate` should fire after about a minute or less.

![image.png](images/HighErrorRate1.png)

![image.png](images/HighErrorRate2.png)

> 💡 *Prometheus* only evaluates alerts. Sending email or chat notifications needs **Alertmanager**, which we can add later as an optional step.

### Phase 6: Grafana
---
#### Step 12: Add Grafana and connect Prometheus
---
`Docker Compose` automatically merges a file named `docker-compose.override.yml` with your main file, so you don't need to edit the original.

```shell
$ cd ~/monitoring-lab
$ cat > docker-compose.override.yml <<'EOF'
services:
  grafana:
    image: grafana/grafana
    container_name: grafana
    ports:
      - "127.0.0.1:3000:3000"
    volumes:
      - grafana-data:/var/lib/grafana
    networks: [monitoring]
    restart: unless-stopped

volumes:
  grafana-data:
EOF

$ docker compose up -d
$ docker compose ps
```

- log in to *Grafana*
- Open http://localhost:3000 and sign in with `admin` / `admin`. Set a new password when prompted. Allow a minute on the first start.

> 💡 New password is `admin123`

![image.png](images/grafana_intro.png)

- add the data source
  - Go to `Connections` → `Data sources` → `Add data source`.
  - Choose `Prometheus`.
  - Set the server URL to `http://prometheus:9090`.
  - Set `Scrape interval` to `5s`, to match your configuration.
  - Click `Save & test`. You should get a success message.

> 💡 Use `prometheus`, not `localhost:` inside the Grafana container, `localhost` means Grafana itself.

- quick test
- open `Explore`, select the `Prometheus` data source, switch to `Code` mode and run:
```promql
sum by (path) (rate(app_requests_total[1m]))
```

![image.png](images/grafana_prometheus.png)

> 💡 The `grafana-data volume` keeps your password, data source and dashboards when the container is recreated.

#### Step 13: Dashboards
---
- import ready-made dashboards
- go to `Dashboards` → `New` → `Import`, enter an `ID`, click `Load`, select your `Prometheus` data source, then click `Import`. Button names can differ slightly between Grafana versions.

| ID | Dashboard | Shows |
| -- | --------- | ----- |
| 1860 | Node Exporter Full | Your WSL VM |
| 14282 |	cAdvisor exporter | Your containers |

> 💡 Community dashboards don't always match every setup, so a few empty panels are normal. If a whole dashboard is empty, check the variables at the top and the time range.

![image.png](images/grafana_dashboard_1860.png)

![image.png](images/grafana_dashboard_14282.png)

- build your own dashboard
- go to `Dashboards` → `New` → `New dashboard`, add a panel, choose `Prometheus` and switch to `Code mode`. Create these four:

| Panel |	Query	Unit | Visualization |
| ----- | ---------- | ------------- |
| Traffic |	`sum by (path) (rate(app_requests_total[1m]))` | requests/sec	| Time series |
| Error ratio	| `sum(rate(app_requests_total{status=~"5.."}[1m])) / sum(rate(app_requests_total[1m]))` | Percent (`0.0-1.0`) | Stat |
| p95 latency | `histogram_quantile(0.95, sum by (le, path) (rate(app_request_duration_seconds_bucket[1m])))` |	seconds	| Time series |
| Container memory | `container_memory_working_set_bytes{name!=""}`	| bytes (IEC) |	Time series |

> 💡 For readable legends, set `Options` → `Legend` → `Custom` to `{{path}}` or `{{name}}`.

Save it as **Monitoring Lab**, set the time range to `Last 15 minutes` and auto-refresh to `5s`. Then repeat an experiment from `step 10` and watch it on your dashboard.

![image.png](images/grafana_dashboard_custom.png)

**What you've built**

The `app`, `Node Exporter` and `cAdvisor` expose metrics, *Prometheus* collects them and evaluates alerts, and *Grafana* visualises them. The same model is widely used in real environments, including *OpenShift*, whose built-in monitoring is based on *Prometheus*.

Possible next steps:
- *Alertmanager:* send alert notifications.
- *Grafana provisioning:* define data sources and dashboards as files.
- *Kubernetes:* run the same lab on a local cluster and try service discovery.

> 💡 To pause the lab, run `docker compose stop`; to resume, `docker compose start`.

### Phase 7: Alertmanager
---
#### Step 14: Run Alertmanager and connect Prometheus to it
---
- create the *Alertmanager* configuration
```shell
$ cd ~/monitoring-lab
$ mkdir -p alertmanager
$ cat > alertmanager/alertmanager.yml <<'EOF'
route:
  receiver: default
  group_by: ["alertname"]
  group_wait: 10s
  group_interval: 30s
  repeat_interval: 1h

receivers:
  - name: default
EOF
```

> 💡 The default receiver sends nothing yet. We'll add a destination in `step 15`.

- add *Alertmanager* to the stack
```shell
$ cat > docker-compose.override.yml <<'EOF'
services:
  grafana:
    image: grafana/grafana
    container_name: grafana
    ports:
      - "127.0.0.1:3000:3000"
    volumes:
      - grafana-data:/var/lib/grafana
    networks: [monitoring]
    restart: unless-stopped

  alertmanager:
    image: prom/alertmanager
    container_name: alertmanager
    ports:
      - "127.0.0.1:9093:9093"
    volumes:
      - ./alertmanager:/etc/alertmanager:ro
      - alertmanager-data:/alertmanager
    networks: [monitoring]
    restart: unless-stopped

volumes:
  grafana-data:
  alertmanager-data:
EOF

$ docker compose up -d
$ docker compose ps alertmanager
```

- point *Prometheus* to *Alertmanager* (*run the first command once*)
```shell
$ cat >> prometheus/prometheus.yml <<'EOF'

alerting:
  alertmanagers:
    - static_configs:
        - targets: ["alertmanager:9093"]
EOF

$ docker compose exec prometheus promtool check config /etc/prometheus/prometheus.yml
$ docker compose restart prometheus
```

- test the chain
```shell
$ docker compose stop test-app
```

After about a minute, `TargetDown` should be `Firing` at http://localhost:9090/alerts and also appear at http://localhost:9093. 

![image.png](images/Alertmanager_TargetDown.png)

![image.png](images/Alertmanager.png)

Then restore the app:
```shell
docker compose start test-app
```

> 💡 The alert should disappear from *Alertmanager* shortly afterwards.

**How the work is split**

| Component |	Responsibility |
| --------- | -------------- |
| *Prometheus* | Evaluates rules and decides when an alert fires |
| *Alertmanager* | Decides who is told, how and how often |

#### Step 15: Send notifications to a receiver
---
We'll use a small local `webhook` receiver that prints each notification. It needs no accounts or passwords and shows exactly what *Alertmanager* sends.

- create the receiver
```shell
$ cd ~/monitoring-lab
$ mkdir -p webhook
$ cat > webhook/webhook.py <<'EOF'
import json
from http.server import BaseHTTPRequestHandler, HTTPServer


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        data = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        for alert in data["alerts"]:
            print(
                f'[{alert["status"].upper()}] {alert["labels"]["alertname"]} '
                f'({alert["labels"].get("severity", "-")}): '
                f'{alert["annotations"].get("summary", "")}'
            )
        self.send_response(200)
        self.end_headers()


HTTPServer(("0.0.0.0", 5001), Handler).serve_forever()
EOF
```

- add it to the stack (*reuses your Python image*)
```shell
$ cat > docker-compose.override.yml <<'EOF'
services:
  grafana:
    image: grafana/grafana
    container_name: grafana
    ports:
      - "127.0.0.1:3000:3000"
    volumes:
      - grafana-data:/var/lib/grafana
    networks: [monitoring]
    restart: unless-stopped

  alertmanager:
    image: prom/alertmanager
    container_name: alertmanager
    ports:
      - "127.0.0.1:9093:9093"
    volumes:
      - ./alertmanager:/etc/alertmanager:ro
      - alertmanager-data:/alertmanager
    networks: [monitoring]
    restart: unless-stopped

  webhook:
    image: test-app:1.0
    container_name: webhook
    volumes:
      - ./webhook:/webhook:ro
    command: ["python", "/webhook/webhook.py"]
    networks: [monitoring]
    restart: unless-stopped

volumes:
  grafana-data:
  alertmanager-data:
EOF

$ docker compose up -d
```

- point *Alertmanager* to it
```shell
$ cat > alertmanager/alertmanager.yml <<'EOF'
route:
  receiver: default
  group_by: ["alertname"]
  group_wait: 10s
  group_interval: 30s
  repeat_interval: 1h

receivers:
  - name: default
    webhook_configs:
      - url: http://webhook:5001/
        send_resolved: true
EOF

$ docker compose exec alertmanager amtool check-config /etc/alertmanager/alertmanager.yml
$ docker compose restart alertmanager
```

- test it in a separate terminal
```shell
$ cd ~/monitoring-lab && docker compose logs -f webhook
```

- then in your main terminal
```shell
docker compose stop test-app
```

After about a minute, you should see a `[FIRING] TargetDown` line. Run `docker compose start test-app`, and a `[RESOLVED]` line should follow within a minute or so.

```shell
$ cd ~/monitoring-lab && docker compose logs -f webhook
webhook  | [FIRING] TargetDown (critical): Target test-app is down
webhook  | 172.20.0.6 - - [28/Dec/2026 19:50:06] "POST / HTTP/1.1" 200 -
webhook  | [RESOLVED] TargetDown (critical): Target test-app is down
webhook  | 172.20.0.6 - - [28/Dec/2026 19:50:36] "POST / HTTP/1.1" 200 -
```

> 💡 In production, this receiver would be `email`, `Slack`, `Microsoft Teams` or an on-call tool such as `PagerDuty`. Keep those credentials out of Git.

#### Step 16: Grouping, silences and inhibition
---
These three features reduce alert noise. Keep `docker compose logs -f webhook` running in a separate terminal.

- **Grouping:** related alerts in one notification
```shell
$ cd ~/monitoring-lab
$ docker compose stop test-app node-exporter
```

After about a minute, two `TargetDown` lines should arrive together, because of `group_by: ["alertname"]`. Restore both and wait for the `[RESOLVED]` messages:
```shell
$ cd ~/monitoring-lab && docker compose logs -f webhook
webhook  | 172.20.0.6 - - [28/Dec/2026 19:54:46] "POST / HTTP/1.1" 200 -
webhook  | [FIRING] TargetDown (critical): Target node is down
webhook  | [FIRING] TargetDown (critical): Target test-app is down
webhook  | [RESOLVED] TargetDown (critical): Target node is down
webhook  | [RESOLVED] TargetDown (critical): Target test-app is down
webhook  | 172.20.0.6 - - [28/Dec/2026 19:55:45] "POST / HTTP/1.1" 200 -
```

- **Silences:** mute during planned maintenance
```shell
$ docker compose exec alertmanager amtool silence add alertname=TargetDown job=test-app \
  --duration=10m --author=daniel --comment="Planned maintenance" \
  --alertmanager.url=http://localhost:9093
$ docker compose stop test-app
```

The alert fires in *Prometheus*, but no notification arrives. At http://localhost:9093, tick `Silenced` to see it. 

![image.png](images/Prometheus_silenced.png)

![image.png](images/Alertmanager_silenced.png)

> 💡 The `webhook` does not display any silenced logs, which is expected.

Then clean up:
```shell
$ docker compose start test-app
$ docker compose exec alertmanager sh -c 'amtool --alertmanager.url=http://localhost:9093 silence expire $(amtool --alertmanager.url=http://localhost:9093 silence query -q)'
```

- **Inhibition:** one alert suppresses another
- this rule says: while the host's exporter is down, don't notify about warnings
```shell
$ cat >> alertmanager/alertmanager.yml <<'EOF'

inhibit_rules:
  - source_matchers: ['alertname="TargetDown"', 'job="node"']
    target_matchers: ['severity="warning"']
EOF

$ docker compose restart alertmanager
$ docker compose stop node-exporter
```

- wait for `[FIRING] TargetDown`
```shell
$ cd ~/monitoring-lab && docker compose logs -f webhook
webhook  | [FIRING] TargetDown (critical): Target node is down
webhook  | [RESOLVED] TargetDown (critical): Target test-app is down
webhook  | 172.20.0.6 - - [28/Dec/2026 20:07:11] "POST / HTTP/1.1" 200 -
```

- then generate errors
```shell
$ timeout 180 sh -c 'while :; do curl -s -o /dev/null http://localhost:8000/error; sleep 0.1; done'
```

- `HighErrorRate` fires in *Prometheus* but should not reach the `webhook`. In *Alertmanager*, tick `Inhibited` to see it. 

![image.png](images/Prometheus_inhibition.png)

![image.png](images/Alertmanager_inhibition.png)

Afterwards:
```shell
$ docker compose start node-exporter
```

- output from the `webhook`
```shell
$ cd ~/monitoring-lab && docker compose logs -f webhook
webhook  | [FIRING] TargetDown (critical): Target node is down
webhook  | [RESOLVED] TargetDown (critical): Target test-app is down
webhook  | 172.20.0.6 - - [28/Dec/2026 20:07:11] "POST / HTTP/1.1" 200 -
webhook  | [FIRING] HighErrorRate (warning): More than 20% of requests are failing
webhook  | 172.20.0.6 - - [28/Dec/2026 20:11:50] "POST / HTTP/1.1" 200 -
webhook  | [RESOLVED] TargetDown (critical): Target node is down
webhook  | 172.20.0.6 - - [28/Dec/2026 20:12:05] "POST / HTTP/1.1" 200 -
webhook  | 172.20.0.6 - - [28/Dec/2026 20:12:20] "POST / HTTP/1.1" 200 -
webhook  | [RESOLVED] HighErrorRate (warning): More than 20% of requests are failing
```

> 💡 This rule is simplified for the lab. In production, add `equal: ["instance"]` or a similar shared label, so that one failed host doesn't mute warnings from all the others. Both alerts need to carry that label.


