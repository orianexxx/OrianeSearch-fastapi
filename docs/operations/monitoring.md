# Monitoring and Observability

This document covers monitoring and observability for the OrianeSearch application.

## Metrics

OrianeSearch utilizes **Prometheus** to collect metrics and **Grafana** to visualize them. This section outlines how to configure and use these tools.

### Prometheus Configuration

Prometheus scrapes metrics from various components including the FastAPI application, databases, and background services.

Configuration File: `config/prometheus.yml`

```yaml
global:
  scrape_interval: 15s

scrape_configs:
  - job_name: 'fastapi-app'
    static_configs:
      - targets: ['api:8000']
    metrics_path: '/metrics'

  - job_name: 'postgresql'
    static_configs:
      - targets: ['postgres_exporter:9187']

  - job_name: 'redis'
    static_configs:
      - targets: ['redis_exporter:9121']

  - job_name: 'qdrant'
    static_configs:
      - targets: ['qdrant:6333']
    metrics_path: '/metrics'

  - job_name: 'minio'
    static_configs:
      - targets: ['minio:9000']
    metrics_path: '/minio/v2/metrics/cluster'
```

### Exporters

Ensure the following exporters are configured and running for monitoring:

- **PostgreSQL Exporter**: Captures metrics from PostgreSQL databases.
  - Deploy using `docker-compose` or Kubernetes manifest.

- **Redis Exporter**: Collects metrics from Redis instances.
  - Deploy using `docker-compose` or Kubernetes manifest.

- **Qdrant Exporter**: Exposes metrics from Qdrant vector database.

### Grafana Dashboard

Grafana is used to visualize the data collected by Prometheus.

- **Dashboard URL**: `http://grafana.local/dashboard` (accessible internally)

- **Default Login**: User: `admin`, Password: `admin` (change upon first login)

## Logging

OrianeSearch uses structured JSON logging to capture log data across all services. Logs can be forwarded to logging systems like **ELK** or **Splunk**.

## Health Checks

Health checks ensure that all services are running optimally. FastAPI provides `/health` and `/ready` endpoints for this purpose.

```bash
# Basic health check
curl https://api.orianesearch.example.com/health

# Detailed readiness check
curl https://api.orianesearch.example.com/ready
```

## Alerting

Integrate Prometheus alertmanager with Slack or email to receive critical alerts.

### Sample Rule:

```yaml
alert: HighErrorRate
expr: sum(increase(fastapi_request_errors_total[5m])) by (endpoint) > 10
for: 10m
labels:
  severity: "critical"
annotations:
  summary: "High error rate detected in API requests."
```

## Performance Monitoring

Performance metrics are available in Grafana, with key performance indicators (KPIs) to monitor response times, error rates, and request counts.

## Error Tracking

Implement error tracking using **Sentry** or **New Relic** to capture and analyze application errors.

## Dashboard Configuration

Configure Grafana to include the following dashboards:

1. **Application Metrics Dashboard**
2. **Database Performance Dashboard**
3. **Cache Usage Dashboard**

## Troubleshooting Monitoring Issues

### Common Issues

1. **Prometheus not scraping:** Ensure Prometheus server is running and targets are reachable.
2. **Metrics not visible in Grafana:** Verify datasource configuration in Grafana.
3. **High memory/cpu usage:** Review and optimize your application functions and database queries.

### Resolution Steps

- Restart Prometheus service: `systemctl restart prometheus`
- Restart Grafana service: `systemctl restart grafana-server`
- Check logs for errors related to prometheus, exporters, and scraped targets: `journalctl -u prometheus` and `journalctl -u grafana-server`.
