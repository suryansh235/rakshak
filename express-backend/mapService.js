/**
 * mapService.js
 * Simulates fetching route data from Google Maps API within Bangalore limits
 * and calculating the traffic/route density score.
 */

// Bangalore default bounds
const BANGALORE_DATA = {
    city: "Bangalore",
    hotspots: [
        { name: "Silk Board Junction", baseDensity: 85 },
        { name: "MG Road", baseDensity: 65 },
        { name: "Koramangala", baseDensity: 55 },
        { name: "Whitefield", baseDensity: 80 },
        { name: "Indiranagar", baseDensity: 60 },
        { name: "Electronic City Phase 1", baseDensity: 75 }
    ]
};

/**
 * Calculates current route density given an origin and destination in Bangalore
 */
function analyzeRouteDensity(origin, destination) {
    // Determine overlapping hotspots based on names or coords
    const originHotspot = BANGALORE_DATA.hotspots.find(h => origin.toLowerCase().includes(h.name.toLowerCase()));
    const destHotspot = BANGALORE_DATA.hotspots.find(h => destination.toLowerCase().includes(h.name.toLowerCase()));

    // Base mock calculation
    let maxDensityScore = 40; // Default average traffic in Bangalore
    
    if (originHotspot) maxDensityScore = Math.max(maxDensityScore, originHotspot.baseDensity);
    if (destHotspot) maxDensityScore = Math.max(maxDensityScore, destHotspot.baseDensity);

    // Apply a randomness factor simulating live traffic flux (-10 to +15)
    let liveDensity = maxDensityScore + (Math.floor(Math.random() * 25) - 10);
    
    // Cap strictly at 100
    liveDensity = Math.min(100, Math.max(0, liveDensity));

    const isHighDensity = liveDensity > 75;

    return {
        origin,
        destination,
        routeDensityScore: liveDensity,
        isHighDensity,
        timestamp: new Date().toISOString()
    };
}

module.exports = { analyzeRouteDensity };
