#!/bin/bash
set -e

BACKUP_DIR="./backups/$(date +%Y%m%d_%H%M%S)"
mkdir -p "$BACKUP_DIR"

echo "Backing up to $BACKUP_DIR..."

# InfluxDB backup
# Clean up any previous temporary backup
docker exec hayes_influxdb rm -rf /tmp/backup 2>/dev/null || true
docker exec hayes_influxdb influx backup /tmp/backup
docker cp hayes_influxdb:/tmp/backup "$BACKUP_DIR/influxdb"
# Clean up container temporary files
docker exec hayes_influxdb rm -rf /tmp/backup

# Grafana backup (dashboards, etc.)
docker cp hayes_grafana:/var/lib/grafana "$BACKUP_DIR/grafana"

echo "Backup complete: $BACKUP_DIR"
