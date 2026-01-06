#!/bin/bash
set -e

echo "=== Hayes Macro Monitor Setup ==="

# Check for .env file
if [ ! -f .env ]; then
    echo "Creating .env from template..."
    cp .env.example .env

    # Generate secure values
    INFLUX_PASS=$(openssl rand -base64 24 | tr -dc 'a-zA-Z0-9' | head -c 32)
    INFLUX_TOKEN=$(openssl rand -hex 32)
    GRAFANA_PASS=$(openssl rand -base64 24 | tr -dc 'a-zA-Z0-9' | head -c 32)

    # Replace placeholders
    sed -i "s/INFLUXDB_ADMIN_PASSWORD=changeme/INFLUXDB_ADMIN_PASSWORD=$INFLUX_PASS/" .env
    sed -i "s/INFLUXDB_ADMIN_TOKEN=changeme/INFLUXDB_ADMIN_TOKEN=$INFLUX_TOKEN/" .env
    sed -i "s/GF_SECURITY_ADMIN_PASSWORD=changeme/GF_SECURITY_ADMIN_PASSWORD=$GRAFANA_PASS/" .env

    echo ""
    echo "Generated credentials (save these!):"
    echo "  InfluxDB Password: $INFLUX_PASS"
    echo "  InfluxDB Token: $INFLUX_TOKEN"
    echo "  Grafana Password: $GRAFANA_PASS"
    echo ""
fi

# Build and start services
echo "Building and starting services..."
docker compose up -d --build

# Wait for services
echo "Waiting for services to start..."
sleep 15

# Health check
echo "Checking service health..."
curl -s http://localhost:8086/health | jq .
curl -s http://localhost:3000/api/health | jq .

echo ""
echo "=== Setup Complete ==="
echo "Grafana: http://10.10.10.5:3000"
echo "InfluxDB: http://10.10.10.5:8086"
echo ""
echo "Default Grafana login: admin / (see .env for password)"
