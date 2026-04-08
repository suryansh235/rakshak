import { useState, useEffect } from "react";
import {
  apiFetch,
  getMyLocation,
  riskColor,
  riskBgColor,
  tagClass,
  fmtDistance,
  fmtTime,
} from "./utils";

function Login({ onLogin }) {
  const submit = (e) => {
    e.preventDefault();
    onLogin();
  };

  return (
    <div className="flex items-center justify-center min-h-screen bg-bg">
      <div className="bg-surface border border-border p-8 rounded-2xl w-full max-w-sm shadow-2xl relative overflow-hidden">
        <div className="absolute top-0 left-0 w-full h-1 bg-gradient-to-r from-accent to-critical"></div>
        <div className="text-4xl font-black tracking-tight text-center mb-1">
          Rakshak<span className="text-accent">AI</span>
        </div>
        <p className="text-muted text-center text-sm mb-8 font-medium">
          Central Security Dashboard
        </p>

        <form onSubmit={submit} className="mt-6">
          <button
            type="submit"
            className="w-full bg-accent hover:bg-indigo-500 text-white font-bold py-3 rounded-xl transition-all active:scale-95 shadow-lg shadow-accent/20"
          >
            Access System
          </button>
        </form>
      </div>
    </div>
  );
}

function AlertBanner({ msg, type = "info", onClose }) {
  if (!msg) return null;
  const colors = {
    info: "border-accent bg-accent/10 text-accent",
    success: "border-low bg-low/10 text-low",
    error: "border-critical bg-critical/10 text-critical",
    warn: "border-high bg-high/10 text-high",
  };
  return (
    <div
      className={`fixed top-20 left-1/2 -translate-x-1/2 z-50 px-4 py-3 rounded-lg border-l-4 font-semibold shadow-lg min-w-80 flex justify-between ${colors[type]}`}
    >
      <span>{msg}</span>
      <button onClick={onClose} className="ml-4 opacity-70 hover:opacity-100">
        ✕
      </button>
    </div>
  );
}

function Dashboard({ setPage, showAlert }) {
  const [data, setData] = useState(null);
  const [loc, setLoc] = useState(null);
  const [places, setPlaces] = useState([]);

  const refreshScore = async () => {
    try {
      const position = await getMyLocation();
      setLoc(position);
      const res = await apiFetch("/api/safety/risk-score", {
        latitude: position.lat,
        longitude: position.lon,
      });
      setData(res);
    } catch (e) {
      setLoc({ lat: 12.9716, lon: 77.5946, demo: true });
      try {
        const res = await apiFetch("/api/safety/risk-score", {
          latitude: 12.9716,
          longitude: 77.5946,
        });
        setData(res);
      } catch (err) {
        showAlert("Backend not reachable", "error");
      }
    }
  };

  const getPlaces = async () => {
    if (!loc) return;
    try {
      const res = await apiFetch("/api/emergency/nearby-safe-places", {
        latitude: loc.lat,
        longitude: loc.lon,
        place_types: ["police", "hospital"],
      });
      setPlaces(res);
    } catch (e) {
      showAlert(e.message, "error");
    }
  };

  useEffect(() => {
    refreshScore();
  }, []);

  const sendSilentAlert = async () => {
    try {
      await apiFetch("/api/emergency/silent-alert", {
        user_id: "demo-user",
        latitude: loc?.lat || 12.9716,
        longitude: loc?.lon || 77.5946,
      });
      showAlert("🔇 Silent alert sent. Location shared.", "info");
    } catch (e) {
      showAlert(e.message, "error");
    }
  };

  return (
    <div className="space-y-6">
      <div className="mb-8">
        <h1 className="text-3xl font-extrabold tracking-tight">
          Safety Dashboard
        </h1>
        <p className="text-muted">
          Real-time risk assessment for your current location.
        </p>
      </div>

      <div className="bg-surface border border-border p-6 rounded-2xl">
        <div className="flex flex-wrap justify-between items-start gap-4">
          <div>
            <div className="text-xs text-muted uppercase tracking-wider mb-2">
              Current Risk Score
            </div>
            <div
              className={`text-7xl font-black tracking-tighter leading-none ${data ? riskColor(data.level) : "text-muted"}`}
            >
              {data ? Math.round(data.score) : "—"}
            </div>
            <div
              className={`text-lg font-bold uppercase tracking-widest mt-2 ${data ? riskColor(data.level) : "text-muted"}`}
            >
              {data ? data.level : "—"}
            </div>
          </div>
          <div className="text-right">
            <button
              onClick={refreshScore}
              className="px-3 py-1 bg-transparent border border-border hover:border-accent text-muted hover:text-text rounded-md text-sm transition-colors"
            >
              ⟳ Refresh
            </button>
            <div className="text-sm text-muted mt-2">
              {loc
                ? loc.demo
                  ? "Demo: Bengaluru"
                  : `${loc.lat.toFixed(4)}, ${loc.lon.toFixed(4)}`
                : "Locating..."}
            </div>
          </div>
        </div>

        {data && (
          <>
            <div className="h-2 w-full bg-border rounded-full mt-6 overflow-hidden">
              <div
                className={`h-full rounded-full transition-all duration-700 ${riskBgColor(data.level)}`}
                style={{ width: `${data.score}%` }}
              />
            </div>
            <p className="text-sm text-muted mt-3">{data.recommendation}</p>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 mt-6">
              {data.factors.map((f) => {
                const pct = Math.round(f.value * 100);
                const col = pct > 70 ? "high" : pct > 40 ? "medium" : "low";
                return (
                  <div
                    key={f.name}
                    className="bg-bg border border-border p-4 rounded-xl"
                  >
                    <div className="text-xs text-muted font-bold uppercase tracking-wider">
                      {f.name}
                    </div>
                    <div
                      className={`text-2xl font-bold mt-1 ${riskColor(col)}`}
                    >
                      {pct}
                      <span className="text-sm font-normal text-muted">%</span>
                    </div>
                    <div className="text-xs text-muted mt-1">
                      {f.description}
                    </div>
                    <div className="h-1 w-full bg-border rounded-full mt-2 overflow-hidden">
                      <div
                        className={`h-full rounded-full ${riskBgColor(col)}`}
                        style={{ width: `${pct}%` }}
                      />
                    </div>
                  </div>
                );
              })}
            </div>
          </>
        )}
      </div>

      <div className="mt-8">
        <h3 className="text-lg font-bold mb-4">Quick Actions</h3>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <button
            onClick={() => setPage("emergency")}
            className="flex items-center gap-3 p-4 bg-surface border border-border hover:border-critical hover:bg-critical/10 rounded-xl transition-colors text-left group"
          >
            <span className="text-3xl">🚨</span>
            <div>
              <div className="font-semibold group-hover:text-critical">
                SOS Emergency
              </div>
              <div className="text-xs text-muted">Trigger alert</div>
            </div>
          </button>
          <button
            onClick={sendSilentAlert}
            className="flex items-center gap-3 p-4 bg-surface border border-border hover:border-high hover:bg-high/10 rounded-xl transition-colors text-left group"
          >
            <span className="text-3xl">🔇</span>
            <div>
              <div className="font-semibold group-hover:text-high">
                Silent Alert
              </div>
              <div className="text-xs text-muted">Discreet mode</div>
            </div>
          </button>
          <button
            onClick={() => setPage("route")}
            className="flex items-center gap-3 p-4 bg-surface border border-border hover:border-low hover:bg-low/10 rounded-xl transition-colors text-left group"
          >
            <span className="text-3xl">🗺️</span>
            <div>
              <div className="font-semibold group-hover:text-low">
                Safe Route
              </div>
              <div className="text-xs text-muted">Plan a journey</div>
            </div>
          </button>
          <button
            onClick={getPlaces}
            className="flex items-center gap-3 p-4 bg-surface border border-border hover:border-accent hover:bg-accent/10 rounded-xl transition-colors text-left group"
          >
            <span className="text-3xl">🏥</span>
            <div>
              <div className="font-semibold group-hover:text-accent">
                Safe Places
              </div>
              <div className="text-xs text-muted">Nearby help</div>
            </div>
          </button>
        </div>
      </div>

      {places.length > 0 && (
        <div className="bg-surface border border-border p-6 rounded-2xl mt-6">
          <h3 className="text-lg font-bold mb-4">Nearby Safe Places</h3>
          <div className="space-y-3">
            {places.map((p, i) => (
              <div
                key={i}
                className="flex items-center gap-4 py-2 border-b border-border last:border-0"
              >
                <span className="text-2xl">
                  {p.place_type.includes("police") ? "🚔" : "🏥"}
                </span>
                <div>
                  <div className="font-semibold">{p.name}</div>
                  <div className="text-xs text-muted capitalize">
                    {p.place_type.replace("_", " ")}
                  </div>
                </div>
                <div className="ml-auto text-sm font-semibold text-accent">
                  {fmtDistance(p.distance_meters)}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

function Emergency({ showAlert }) {
  const [loading, setLoading] = useState(false);
  const [resData, setResData] = useState(null);

  const triggerSOS = async () => {
    if (
      !window.confirm(
        "⚠️ Trigger SOS Emergency?\n\nThis will notify your contacts.",
      )
    )
      return;
    setLoading(true);
    try {
      const position = await getMyLocation().catch(() => ({
        lat: 12.9716,
        lon: 77.5946,
      }));
      const data = await apiFetch("/api/emergency/sos", {
        user_id: "demo-user",
        latitude: position.lat,
        longitude: position.lon,
        message: "SOS triggered via Rakshak Web",
      });
      setResData(data);
      showAlert("SOS Activated Successfully", "error");
    } catch (e) {
      showAlert(e.message, "error");
    }
    setLoading(false);
  };

  return (
    <div className="space-y-6">
      <div className="mb-8">
        <h1 className="text-3xl font-extrabold tracking-tight">Emergency</h1>
        <p className="text-muted">Use these only in real emergencies.</p>
      </div>

      <div className="py-8 flex flex-col items-center">
        <button
          onClick={triggerSOS}
          disabled={loading}
          className="w-48 h-48 rounded-full bg-critical text-white font-black text-3xl tracking-widest shadow-[0_0_0_8px_rgba(239,68,68,0.2)] hover:shadow-[0_0_0_12px_rgba(239,68,68,0.3)] active:scale-95 transition-all flex items-center justify-center animate-pulse"
        >
          {loading ? "..." : "SOS"}
        </button>
        <p className="text-sm text-muted mt-6">
          Press to notify contacts & find nearest safe place
        </p>
      </div>

      {resData && (
        <div className="bg-bg border border-border p-6 rounded-2xl">
          <div className="text-critical text-xl font-black mb-4">
            🚨 SOS ACTIVATED
          </div>
          <div className="grid gap-2 text-sm">
            <div>
              SOS ID: <span className="text-accent">{resData.sos_id}</span>
            </div>
            <div>
              Risk Check:{" "}
              <span
                className={`px-2 py-0.5 rounded-full font-bold ml-2 ${tagClass(resData.risk_level)}`}
              >
                {resData.risk_level} ({Math.round(resData.risk_score)})
              </span>
            </div>
            <div>
              Contacts Notified:{" "}
              <span className="font-bold">
                {resData.emergency_contacts_notified?.length || 0}
              </span>
            </div>
            <div className="text-muted mt-2">{resData.recommendation}</div>
          </div>
        </div>
      )}
    </div>
  );
}

function AlertsLog() {
  const [logs, setLogs] = useState([
    {
      time: new Date().toLocaleTimeString(),
      msg: "Monitoring ready...",
      type: "info",
    },
  ]);

  const addLog = (msg, type = "info") =>
    setLogs((p) => [
      ...p,
      { time: new Date().toLocaleTimeString(), msg, type },
    ]);

  const simAnomaly = async () => {
    addLog("Simulating anomaly (Panic running)...", "warn");
    try {
      const res = await apiFetch("/api/users/location", {
        user_id: "demo-user",
        latitude: 12.9716,
        longitude: 77.5946,
        speed_ms: 12.5,
        accelerometer_magnitude: 25.0,
        timestamp: new Date().toISOString(),
      });
      if (res.movement_analysis?.anomaly_detected) {
        addLog(
          `[ANOMALY] Detected! Speed: ${res.movement_analysis.speed_ms}m/s`,
          "error",
        );
        fetch("http://localhost:4000/api/alerts/simulation", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            type: "Anomaly",
            message: "Panic running or extreme motion anomaly detected.",
            details: `User's speed dynamically spiked to ${res.movement_analysis.speed_ms}m/s and breached safety baselines.`,
          }),
        }).catch((e) => console.error(e));
        addLog("🚨 Email alert dispatched to admin.", "error");
      } else {
        addLog("Location logged safely.", "info");
      }
    } catch (e) {
      addLog(e.message, "error");
    }
  };

  const simZone = async () => {
    addLog("Simulating entry into high risk zone...", "info");
    try {
      const res = await apiFetch("/api/alerts/zone-entry", {
        user_id: "demo-user",
        latitude: 12.98,
        longitude: 77.6,
      });
      if (res.alert_triggered) {
        addLog(
          `[ALERT] Zone crossed! Risk: ${Math.round(res.alert.risk_score)} - ${res.alert.message.substring(0, 30)}...`,
          "error",
        );
        fetch("http://localhost:4000/api/alerts/simulation", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            type: "Zone Violation",
            message: "User directly entered a critically high-risk zone.",
            details: `Risk Score dynamically assessed as: ${Math.round(res.alert.risk_score)}. Python API Message: ${res.alert.message}`,
          }),
        }).catch((e) => console.error(e));
        addLog("🚨 Environment alert dispatched to admin.", "error");
      } else {
        addLog("Zone safe.", "info");
      }
    } catch (e) {
      addLog(e.message, "error");
    }
  };

  return (
    <div>
      <div className="mb-6">
        <h1 className="text-3xl font-extrabold tracking-tight">
          Alerts & Logs
        </h1>
        <p className="text-muted">
          Simulate and monitor proactive background safety checks.
        </p>
      </div>
      <div className="grid grid-cols-2 gap-4 mb-6">
        <button
          onClick={simZone}
          className="p-3 bg-surface border border-high/50 hover:bg-high/10 rounded-lg text-sm font-semibold"
        >
          🚧 Sim Zone Entry
        </button>
        <button
          onClick={simAnomaly}
          className="p-3 bg-surface border border-critical/50 hover:bg-critical/10 rounded-lg text-sm font-semibold"
        >
          🏃 Sim Anomaly
        </button>
      </div>
      <div className="bg-black border border-border rounded-xl p-4 h-[400px] overflow-y-auto font-mono text-sm space-y-2">
        {logs.map((L, i) => (
          <div
            key={i}
            className={`border-b border-white/5 pb-2 ${L.type === "error" ? "text-critical" : L.type === "warn" ? "text-high" : "text-indigo-300"}`}
          >
            <span className="text-muted mr-2">[{L.time}]</span> {L.msg}
          </div>
        ))}
      </div>
    </div>
  );
}

function Routing({ showAlert }) {
  const [data, setData] = useState(null),
    [loading, setLoading] = useState(false);
  const [origin, setOrigin] = useState("Silk Board Junction");
  const [destination, setDestination] = useState("Whitefield");

  const getRoute = async () => {
    if (!origin || !destination)
      return showAlert("Please enter origin and destination", "warn");
    setLoading(true);

    // 1. Post to Express Backend for Density and Alerting
    try {
      const expressRes = await fetch(
        "http://localhost:4000/api/alerts/route-density",
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ origin, destination }),
        },
      );
      if (expressRes.ok) {
        const expressData = await expressRes.json();
        if (expressData.alert_fired) {
          showAlert(
            `🚨 High Density Route! Alert sent to email. Score: ${expressData.data.routeDensityScore}`,
            "error",
          );
        } else {
          showAlert(
            `✅ Density checked. Score: ${expressData.data.routeDensityScore}. Route covers safe limits.`,
            "success",
          );
        }
      }
    } catch (e) {
      console.log("Express backend not reachable", e);
    }

    // 2. Fetch routing from the FastAPI Backend
    try {
      const res = await apiFetch("/api/routes/safe-route", {
        origin_lat: 12.9716,
        origin_lon: 77.5946,
        destination_lat: 12.9352,
        destination_lon: 77.6245,
        mode: "walking",
      });
      setData(res);
    } catch (e) {
      showAlert("Python Routing API failed: " + e.message, "error");
    }
    setLoading(false);
  };

  return (
    <div>
      <div className="mb-6">
        <h1 className="text-3xl font-extrabold tracking-tight">
          Safe Route (Bangalore Dataset)
        </h1>
        <p className="text-muted">
          Proactively checks the custom Express density alert system.
        </p>
      </div>
      <div className="bg-surface p-6 rounded-2xl border border-border space-y-4">
        <div>
          <label className="text-xs text-muted font-bold uppercase">
            Origin
          </label>
          <input
            className="w-full bg-bg border border-border focus:border-accent rounded-lg px-3 py-2 text-sm mt-1 outline-none"
            value={origin}
            onChange={(e) => setOrigin(e.target.value)}
          />
        </div>
        <div>
          <label className="text-xs text-muted font-bold uppercase">
            Destination
          </label>
          <input
            className="w-full bg-bg border border-border focus:border-accent rounded-lg px-3 py-2 text-sm mt-1 outline-none"
            value={destination}
            onChange={(e) => setDestination(e.target.value)}
          />
        </div>
        <button
          onClick={getRoute}
          disabled={loading}
          className="w-full py-3 bg-accent hover:bg-indigo-600 text-white font-bold rounded-xl transition-colors"
        >
          {loading ? "Planning..." : "Get Safest Route"}
        </button>
      </div>
      {data && (
        <div className="mt-6 bg-bg border border-border p-6 rounded-2xl">
          {/* Live Google Maps Integration Overlay */}
          <div className="w-full h-[350px] mb-6 rounded-xl overflow-hidden border border-border shadow-lg">
             <iframe 
                width="100%" 
                height="100%" 
                frameBorder="0" 
                style={{ border: 0 }} 
                src={`https://maps.google.com/maps?saddr=${encodeURIComponent(origin)}&daddr=${encodeURIComponent(destination)}&output=embed`} 
                title="Google Maps Route"
                allowFullScreen
             />
          </div>

          <div className="flex gap-8 mb-6">
            <div>
              <div className="text-xs text-muted">DISTANCE</div>
              <div className="text-2xl font-bold">
                {fmtDistance(data.total_distance_meters)}
              </div>
            </div>
            <div>
              <div className="text-xs text-muted">TIME</div>
              <div className="text-2xl font-bold">
                {fmtTime(data.total_duration_seconds)}
              </div>
            </div>
            <div>
              <div className="text-xs text-muted">RISK</div>
              <div
                className={`mt-1 font-bold ${tagClass(data.risk_level)} px-2 py-1 rounded-full text-xs`}
              >
                {data.risk_level} ({Math.round(data.average_risk_score)})
              </div>
            </div>
          </div>
          <div className="space-y-3">
            {data.steps.map((s, i) => (
              <div
                key={i}
                className="flex gap-4 border-b border-border pb-3 text-sm"
              >
                <div className="w-6 h-6 bg-accent text-white rounded-full flex items-center justify-center flex-shrink-0 text-xs font-bold">
                  {i + 1}
                </div>
                <div className="flex-1">
                  {s.instruction}{" "}
                  <span className="text-muted text-xs block">
                    {fmtDistance(s.distance_meters)}
                  </span>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

export default function App() {
  const [isLoggedIn, setIsLoggedIn] = useState(false);
  const [page, setPage] = useState("dashboard");
  const [alert, setAlert] = useState(null);

  const showAlert = (msg, type) => {
    setAlert({ msg, type });
    setTimeout(() => setAlert(null), 5000);
  };

  if (!isLoggedIn) {
    return <Login onLogin={() => setIsLoggedIn(true)} />;
  }

  const tabs = [
    { id: "dashboard", label: "Dashboard" },
    { id: "route", label: "Route" },
    { id: "emergency", label: "Emergency" },
    { id: "alerts", label: "Logs & Alerts" },
  ];

  return (
    <>
      <AlertBanner {...alert} onClose={() => setAlert(null)} />
      <nav className="sticky top-0 z-40 bg-surface border-b border-border px-6 py-4 flex items-center justify-between">
        <div className="text-xl font-bold tracking-tight">
          Rakshak<span className="text-accent">AI</span>
        </div>
        <div className="flex gap-2 overflow-x-auto">
          {tabs.map((t) => (
            <button
              key={t.id}
              onClick={() => setPage(t.id)}
              className={`px-4 py-1.5 rounded-lg text-sm font-semibold transition-colors ${page === t.id ? "bg-accent/10 border-accent text-accent" : "border-transparent text-muted hover:text-text"} border`}
            >
              {t.label}
            </button>
          ))}
        </div>
      </nav>

      <main className="max-w-3xl mx-auto p-6 md:p-12 mb-20">
        {page === "dashboard" && (
          <Dashboard setPage={setPage} showAlert={showAlert} />
        )}
        {page === "emergency" && <Emergency showAlert={showAlert} />}
        {page === "alerts" && <AlertsLog />}
        {page === "route" && <Routing showAlert={showAlert} />}
      </main>
    </>
  );
}
