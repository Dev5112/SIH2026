# SportIQ-OS

**Decentralized Intelligence for Equitable Play, Smart Energy & Zero-Overcrowd Sports Infrastructure.**

SportIQ-OS is a production-grade master platform designed to intelligently manage community sports facilities. It leverages data and advanced analytics to optimize facility utilization, ensure safety, allocate resources fairly, and minimize energy consumption.

## Features

- **Demand Forecasting & No-Show Prediction:** Forecasts 7-day hourly court demand and calculates real-time no-show risk to activate standby waitlists dynamically.
- **Fairness Engine (Gini Allocation):** Uses the Gini coefficient to promote equitable access among different demographic groups (e.g., students, women, PWDs, seniors).
- **Safety Engine (Sensor Fusion):** Fuses data from QR, CCTV, and WiFi sensors to monitor real-time headcount and compute Crowd Safety Index (CSI).
- **Energy Engine (JouleSaver):** Calculates and limits power draw based on court occupancy, weather (ambient lux), and time of day, maximizing energy savings.
- **Weather Engine:** Evaluates court safety based on real-time weather conditions, generating rerouting proposals for indoor facilities during thunderstorms or heavy rains.
- **Real-Time Telemetry:** Provides a live WebSocket stream of the entire system state (occupancy, safety, weather, energy, equity) to frontend dashboards.

## Technology Stack

- **Backend:** Python, FastAPI, WebSockets
- **Deployment:** Docker, Google Cloud Run

## Setup & Running Locally

1. **Install Dependencies:**
   Make sure you have Python 3.9+ installed.
   ```bash
   python3 -m pip install -r requirements.txt
   ```

2. **Run the Master Server:**
   ```bash
   python3 run_server.py
   ```
   The server will start at `http://127.0.0.1:8000`.

3. **Endpoints:**
   - Web Dashboard: `http://127.0.0.1:8000/`
   - WebSocket Feed: `ws://127.0.0.1:8000/ws/telemetry`
   - OpenAPI Specs (Swagger): `http://127.0.0.1:8000/docs`

## Docker Setup

Build and run the container locally:

```bash
docker build -t sportiq-os .
docker run -p 8000:8000 --env PORT=8000 sportiq-os
```

## Deployment to Google Cloud Run

We have provided a streamlined shell script (`deploy_gcp.sh`) to automate deployments to Google Cloud Run. 

1. Ensure the Google Cloud SDK (`gcloud`) is installed and authenticated.
2. Set your Google Cloud project: `gcloud config set project [YOUR_PROJECT_ID]`
3. Run the script:
   ```bash
   ./deploy_gcp.sh
   ```

## API Testing

You can use the built-in test suite to verify that all REST endpoints and WebSockets are functioning correctly:

```bash
python3 test_endpoints.py --url http://127.0.0.1:8000
```
