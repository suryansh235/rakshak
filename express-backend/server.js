require('dotenv').config();
const express = require('express');
const cors = require('cors');

const { analyzeRouteDensity } = require('./mapService');
const { sendDensityAlert, sendSimulationAlert } = require('./alertService');

const app = express();
const PORT = process.env.PORT || 4000;

app.use(cors());
app.use(express.json());

app.get('/api/health', (req, res) => {
    res.json({ status: 'OK', service: 'Rakshak Express Alert Backend' });
});

// Main Endpoint: POST /api/alerts/route-density
app.post('/api/alerts/route-density', async (req, res) => {
    const { origin, destination } = req.body;

    if (!origin || !destination) {
        return res.status(400).json({ error: 'Please provide both origin and destination' });
    }

    // 1. Map and Compute Route Density Metric
    const routeSnapshot = analyzeRouteDensity(origin, destination);
    console.log(`\nAnalyzing Route: ${origin} ➔ ${destination} | Density: ${routeSnapshot.routeDensityScore}`);

    let alertResult = null;

    // 2. Dispatch Alert immediately if threshold is triggered
    if (routeSnapshot.isHighDensity) {
        console.log(`⚠️ Density Threshold Exceeded! Dispatching alerting protocol...`);
        alertResult = await sendDensityAlert(routeSnapshot);
    }

    // 3. Return Payload
    res.json({
        route_evaluated: true,
        data: routeSnapshot,
        alert_fired: routeSnapshot.isHighDensity,
        alert_status: alertResult
    });
});

// Simulation Endpoint: POST /api/alerts/simulation
app.post('/api/alerts/simulation', async (req, res) => {
    const { type, message, details } = req.body;

    if (!type || !message) {
        return res.status(400).json({ error: 'Please provide alert simulation type and message' });
    }

    console.log(`\nSimulation Alert Triggered: ${type} | ${message}`);
    
    // Dispatch the Nodemailer specific layout for simulations
    const alertResult = await sendSimulationAlert(type, message, details || "No extended details provided.");

    res.json({
        simulation_processed: true,
        alert_dispatched: alertResult.success,
        alert_status: alertResult
    });
});

app.listen(PORT, () => {
    console.log(`[Express Backend] Alert Service spinning on http://localhost:${PORT}`);
    console.log(`[Config] Nodemailer target recipient configured as: gdevtripathi@gmail.com`);
});
