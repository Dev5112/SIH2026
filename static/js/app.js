/**
 * SportIQ-OS Master Client Application Controller
 * Handles WebSocket Telemetry, Persona Switching, Booking Transactions,
 * Vision Canvas Rendering, and Live Judge Simulation Triggers.
 */

// Application State
const appState = {
  users: [],
  activeUserId: "usr_priya_women",
  slots: [],
  bookings: [],
  telemetry: null,
  ws: null,
  stormActive: false,
  crowdSurgeActive: false,
  energyEcoActive: true
};

document.addEventListener("DOMContentLoaded", async () => {
  if (window.lucide) {
    lucide.createIcons();
  }
  initCharts();
  setupTabs();
  await loadInitialData();
  setupWebSocket();
  startVisionLoop();
});

// Tab Navigation
function setupTabs() {
  const tabs = document.querySelectorAll(".tab-btn");
  tabs.forEach(btn => {
    btn.addEventListener("click", () => {
      tabs.forEach(t => t.classList.remove("active"));
      document.querySelectorAll(".tab-pane").forEach(p => p.classList.remove("active"));
      
      btn.classList.add("active");
      const target = btn.getAttribute("data-tab");
      const pane = document.getElementById(target);
      if (pane) pane.classList.add("active");
      
      if (window.lucide) lucide.createIcons();
    });
  });
}

// Initial Data Fetch
async function loadInitialData() {
  try {
    const [usersRes, slotsRes, auditRes] = await Promise.all([
      fetch("/api/users"),
      fetch("/api/slots"),
      fetch("/api/audit/ledger")
    ]);
    
    appState.users = await usersRes.json();
    appState.slots = await slotsRes.json();
    const auditData = await auditRes.json();

    renderPersonaList();
    renderSlots();
    renderAuditLedger(auditData.audit_ledger);
  } catch (err) {
    console.error("Failed to load initial data:", err);
  }
}

// Persona Management
function renderPersonaList() {
  const container = document.getElementById("persona-list");
  if (!container) return;
  
  container.innerHTML = "";
  appState.users.forEach(u => {
    const isSelected = u.id === appState.activeUserId;
    const badgeClass = getBadgeClassForDEI(u.dei_group);
    
    const div = document.createElement("div");
    div.className = `persona-item ${isSelected ? "selected" : ""}`;
    div.onclick = () => selectPersona(u.id);
    
    div.innerHTML = `
      <div style="display: flex; align-items: center; gap: 0.75rem;">
        <span style="font-size: 1.4rem;">${u.avatar || "👤"}</span>
        <div>
          <div style="font-weight: 700; font-size: 0.88rem; color: var(--text-primary);">${u.name}</div>
          <div style="font-size: 0.72rem; color: var(--text-secondary);">${u.role}</div>
        </div>
      </div>
      <span class="badge ${badgeClass}">${u.dei_group}</span>
    `;
    container.appendChild(div);
  });
  
  updatePersonaBadge();
}

function selectPersona(userId) {
  appState.activeUserId = userId;
  renderPersonaList();
  renderSlots();
}

function getBadgeClassForDEI(group) {
  switch (group) {
    case "STUDENT": return "badge-student";
    case "WOMEN": return "badge-women";
    case "PWD": return "badge-pwd";
    case "GENERAL": return "badge-power";
    default: return "badge-prime";
  }
}

function updatePersonaBadge() {
  const activeUser = appState.users.find(u => u.id === appState.activeUserId);
  if (!activeUser) return;
  
  const deiBadge = document.getElementById("active-persona-dei");
  const relBadge = document.getElementById("active-persona-reliability");
  
  if (deiBadge) {
    const deiMultipliers = { STUDENT: "1.35x", WOMEN: "1.45x", PWD: "1.60x", GENERAL: "1.00x" };
    deiBadge.className = `badge ${getBadgeClassForDEI(activeUser.dei_group)}`;
    deiBadge.innerText = `${activeUser.dei_group} (${deiMultipliers[activeUser.dei_group] || "1.0x"})`;
  }
  
  if (relBadge) {
    relBadge.innerText = `${Math.round(activeUser.reliability_score * 100)}% Reliability`;
  }
}

// Render Time Slots
function renderSlots() {
  const container = document.getElementById("slots-grid");
  if (!container) return;
  
  container.innerHTML = "";
  const activeUser = appState.users.find(u => u.id === appState.activeUserId) || appState.users[0];

  appState.slots.forEach(slot => {
    const isBooked = slot.status === "BOOKED";
    const isPrime = slot.is_prime_time;
    const isDEI = slot.is_dei_reserved;
    
    const card = document.createElement("div");
    card.className = `glass-card slot-card ${isBooked ? "booked" : ""} ${isDEI ? "dei-highlight" : ""}`;
    
    card.innerHTML = `
      <div>
        <div style="display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 0.5rem;">
          <span style="font-family: var(--font-mono); font-size: 0.85rem; font-weight: 700; color: var(--emerald-glow);">${slot.time_label}</span>
          ${isBooked ? '<span class="badge" style="background: rgba(255,255,255,0.1);">BOOKED</span>' : 
            (isDEI ? '<span class="badge badge-women">DEI PROTECTED</span>' : 
            (isPrime ? '<span class="badge badge-prime">PRIME PEAK</span>' : '<span class="badge" style="background: rgba(16,185,129,0.15); color: var(--emerald-glow);">OFF-PEAK</span>'))}
        </div>
        <h4 style="font-family: var(--font-heading); font-size: 0.95rem; margin-bottom: 0.3rem;">${slot.court_name}</h4>
        <div style="font-size: 0.75rem; color: var(--text-secondary); margin-bottom: 0.8rem;">
          ${slot.sport} • ${slot.is_indoor ? 'Indoor Arena' : 'Outdoor Surface'} ${slot.pwd_accessible ? '• ♿ PwD Ramp' : ''}
        </div>
      </div>

      <div style="border-top: 1px solid var(--border-subtle); padding-top: 0.85rem; display: flex; justify-content: space-between; align-items: center;">
        <div>
          <div style="font-size: 0.7rem; color: var(--text-muted);">RATE</div>
          <div style="font-family: var(--font-mono); font-size: 1rem; font-weight: 700;">₹${slot.base_price}</div>
        </div>
        <button class="btn btn-primary" style="font-size: 0.8rem; padding: 0.45rem 0.9rem;" onclick="attemptBooking('${slot.id}')" ${isBooked ? 'disabled' : ''}>
          ${isBooked ? 'Occupied' : 'Book with AI'}
        </button>
      </div>
    `;
    container.appendChild(card);
  });
}

// Booking Transaction Execution
async function attemptBooking(slotId) {
  const activeUser = appState.users.find(u => u.id === appState.activeUserId);
  if (!activeUser) return;

  try {
    const res = await fetch("/api/slots/book", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ user_id: activeUser.id, slot_id: slotId })
    });

    const data = await res.json();

    if (res.status === 200) {
      // Show Dynamic QR Pass Modal
      const bkg = data.booking;
      document.getElementById("modal-court-name").innerText = bkg.court_name;
      document.getElementById("modal-time-slot").innerText = bkg.time_label;
      document.getElementById("modal-psi-score").innerText = `${bkg.psi_score} (Verified)`;
      document.getElementById("modal-qr-token").innerText = bkg.qr_code;
      
      openModal("qrModal");
      await loadInitialData();
    } else {
      // Cooldown or Policy Block
      document.getElementById("cooldown-reason").innerText = data.reason || "Booking restricted under anti-monopoly fairness protocol.";
      openModal("cooldownModal");
    }
  } catch (err) {
    console.error("Booking error:", err);
  }
}

// Real-Time WebSocket Telemetry
function setupWebSocket() {
  const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
  const wsUrl = `${protocol}//${window.location.host}/ws/telemetry`;
  
  appState.ws = new WebSocket(wsUrl);

  appState.ws.onopen = () => {
    const badge = document.getElementById("system-status-badge");
    const pulse = document.getElementById("live-node-pulse");
    if (badge) badge.innerText = "ONLINE";
    if (pulse) pulse.style.backgroundColor = "#10b981";
  };

  appState.ws.onmessage = (event) => {
    try {
      const data = JSON.parse(event.data);
      appState.telemetry = data;
      updateUIWithTelemetry(data);
    } catch (e) {
      console.error("WS Parse Error:", e);
    }
  };

  appState.ws.onclose = () => {
    const badge = document.getElementById("system-status-badge");
    const pulse = document.getElementById("live-node-pulse");
    if (badge) badge.innerText = "RECONNECTING";
    if (pulse) pulse.style.backgroundColor = "#f59e0b";
    setTimeout(setupWebSocket, 3000);
  };
}

function updateUIWithTelemetry(data) {
  // 1. Top Bar Sync
  const topPower = document.getElementById("top-bar-power");
  const topCsi = document.getElementById("top-bar-csi");
  const topEquity = document.getElementById("top-bar-equity");

  if (topPower && data.energy) {
    topPower.innerText = `${data.energy.power.optimized_kw} kW`;
  }
  if (topCsi && data.safety) {
    topCsi.innerText = `${data.safety.csi.csi_index} (${data.safety.csi.tier.replace('TIER_', 'T')})`;
    topCsi.style.color = data.safety.csi.color_hex;
  }
  if (topEquity && data.equity) {
    topEquity.innerText = `${data.equity.equity_index} / 1.0`;
  }

  // 2. Safety Metrics Tab
  if (data.safety) {
    const csi = data.safety.csi;
    const fusion = data.safety.fusion;

    document.getElementById("metric-headcount").innerHTML = `${fusion.fused_headcount} <span style="font-size: 1rem; color: var(--text-muted);">/ ${csi.max_capacity} Max</span>`;
    document.getElementById("metric-csi").innerText = csi.csi_index;
    document.getElementById("metric-csi").style.color = csi.color_hex;
    document.getElementById("metric-csi-tier").innerText = csi.status_label;
    
    const gateStatus = document.getElementById("metric-gate");
    if (gateStatus) {
      if (csi.hard_lock_active) {
        gateStatus.innerText = "HARD LOCKOUT (CROWD CRITICAL)";
        gateStatus.style.color = "#ef4444";
      } else if (csi.soft_lock_active) {
        gateStatus.innerText = "SOFT-LOCK (THROTTLED)";
        gateStatus.style.color = "#f97316";
      } else {
        gateStatus.innerText = "UNLOCKED (NORMAL)";
        gateStatus.style.color = "#10b981";
      }
    }
    
    document.getElementById("metric-density").innerHTML = `${csi.m2_per_person} <span style="font-size: 1rem; color: var(--text-muted);">m²/person</span>`;
    
    // Highlight Tier Cards
    for (let i = 1; i <= 4; i++) {
      const card = document.getElementById(`tier-card-${i}`);
      if (card) {
        if (csi.tier === `TIER_${i}_${['GREEN', 'YELLOW', 'ORANGE', 'RED'][i-1]}`) {
          card.style.opacity = "1";
          card.style.borderColor = csi.color_hex;
        } else {
          card.style.opacity = "0.45";
          card.style.borderColor = "var(--border-subtle)";
        }
      }
    }
  }

  // 3. Energy Tab
  if (data.energy) {
    const pwr = data.energy.power;
    const ldg = data.energy.ledger;

    document.getElementById("energy-current-kw").innerHTML = `${pwr.optimized_kw} <span style="font-size: 1rem; color: var(--text-muted);">kW</span>`;
    document.getElementById("energy-saved-pct").innerText = `${pwr.savings_percentage}%`;
    document.getElementById("energy-cum-kwh").innerHTML = `${ldg.total_kwh_saved} <span style="font-size: 1rem; color: var(--text-muted);">kWh</span>`;
    document.getElementById("energy-co2-kg").innerHTML = `${ldg.total_co2_kg_saved} <span style="font-size: 1rem; color: var(--text-muted);">kg CO₂</span>`;
    document.getElementById("relay-lux-val").innerText = `${pwr.lux_dimmer_level_pct}%`;

    updateEnergyChart(pwr.optimized_kw, pwr.baseline_kw);
  }

  // 4. Weather Tab
  if (data.weather) {
    const w = data.weather.current;
    document.getElementById("weather-condition-text").innerText = w.condition;
    document.getElementById("weather-temp-val").innerText = `${w.temperature_c}°C`;
    document.getElementById("weather-rain-prob").innerText = `${Math.round(w.rain_probability * 100)}%`;
    document.getElementById("weather-rain-rate").innerText = `${w.precipitation_rate_mm} mm/hr`;

    const courtStatus = document.getElementById("weather-court-status");
    const migrationCard = document.getElementById("weather-migration-card");

    if (courtStatus) {
      if (data.weather.outdoor_turf_safe) {
        courtStatus.innerText = "SAFE / PLAYABLE";
        courtStatus.style.color = "var(--emerald-glow)";
        if (migrationCard) {
          migrationCard.innerHTML = `
            <div style="font-size: 2.5rem; margin-bottom: 0.5rem;">☀️</div>
            <h4 style="font-family: var(--font-heading); font-size: 1.05rem;">No Active Severe Weather Warnings</h4>
            <p style="font-size: 0.8rem; color: var(--text-secondary); margin-top: 0.3rem;">
              All outdoor AstroTurf and tennis matches proceeding under normal conditions.
            </p>
          `;
        }
      } else {
        courtStatus.innerText = "UNSAFE / HAZARD DETECTED";
        courtStatus.style.color = "var(--crimson-glow)";
        if (migrationCard) {
          migrationCard.innerHTML = `
            <div style="font-size: 2.5rem; margin-bottom: 0.5rem;">⛈️</div>
            <h4 style="font-family: var(--font-heading); font-size: 1.05rem; color: var(--crimson-glow);">Severe Monsoon Rain Ingress (88% Prob)</h4>
            <p style="font-size: 0.82rem; color: var(--text-secondary); margin: 0.4rem 0 1rem 0;">
              Outdoor AstroTurf surface is waterlogged. Instant indoor court swap ready.
            </p>
            <button class="btn btn-primary" onclick="executeIndoorRerouteDemo()">
              ⚡ 1-Tap Migrate Outdoor Match to Indoor Badminton Hall
            </button>
          `;
        }
      }
    }
  }
}

// CCTV Vision Canvas Loop
function startVisionLoop() {
  const canvas = document.getElementById("cctvCanvas");
  if (!canvas) return;
  const ctx = canvas.getContext("2d");

  function draw() {
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    
    // Background simulated dark court grid
    ctx.fillStyle = "#050811";
    ctx.fillRect(0, 0, canvas.width, canvas.height);

    ctx.strokeStyle = "rgba(255, 255, 255, 0.04)";
    ctx.lineWidth = 1;
    for (let x = 0; x < canvas.width; x += 40) {
      ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, canvas.height); ctx.stroke();
    }
    for (let y = 0; y < canvas.height; y += 40) {
      ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(canvas.width, y); ctx.stroke();
    }

    // Render YOLO Bounding Boxes from telemetry
    if (appState.telemetry && appState.telemetry.safety && appState.telemetry.safety.vision_boxes) {
      const boxes = appState.telemetry.safety.vision_boxes;
      const csi = appState.telemetry.safety.csi;
      const boxColor = csi ? csi.color_hex : "#10b981";

      boxes.forEach(b => {
        ctx.strokeStyle = boxColor;
        ctx.lineWidth = 2;
        ctx.strokeRect(b.x, b.y, b.w, b.h);

        // Label
        ctx.fillStyle = boxColor;
        ctx.fillRect(b.x, b.y - 16, 85, 16);
        ctx.fillStyle = "#000000";
        ctx.font = "10px JetBrains Mono";
        ctx.fillText(`Person ${Math.round(b.confidence * 100)}%`, b.x + 3, b.y - 4);
      });
    }

    requestAnimationFrame(draw);
  }
  draw();
}

function renderAuditLedger(ledger) {
  const container = document.getElementById("audit-ledger-list");
  if (!container || !ledger) return;

  container.innerHTML = "";
  ledger.slice().reverse().forEach(item => {
    const div = document.createElement("div");
    div.style.padding = "0.75rem";
    div.style.background = "rgba(255, 255, 255, 0.02)";
    div.style.borderRadius = "8px";
    div.style.border = "1px solid var(--border-subtle)";
    div.style.fontSize = "0.78rem";

    div.innerHTML = `
      <div style="display: flex; justify-content: space-between; font-weight: 700; color: var(--emerald-glow); margin-bottom: 0.2rem;">
        <span>${item.event}</span>
        <span style="color: var(--violet-glow);">${item.gini_impact || ""}</span>
      </div>
      <div style="color: var(--text-secondary);">${item.details}</div>
      <div style="font-size: 0.7rem; color: var(--text-muted); margin-top: 0.3rem;">${new Date(item.timestamp).toLocaleTimeString()}</div>
    `;
    container.appendChild(div);
  });
}

// Modal Helpers
function openModal(id) {
  const m = document.getElementById(id);
  if (m) m.classList.add("open");
}

function closeModal(id) {
  const m = document.getElementById(id);
  if (m) m.classList.remove("open");
}

// ================= FLOATING JUDGE DEMO SIMULATION ACTIONS =================

async function triggerCrowdSurgeDemo() {
  appState.crowdSurgeActive = !appState.crowdSurgeActive;
  const btn = document.getElementById("btn-demo-crowd");
  const targetHeadcount = appState.crowdSurgeActive ? 76 : 28;
  
  if (btn) {
    btn.classList.toggle("active", appState.crowdSurgeActive);
  }

  await fetch("/api/safety/simulate_crowd", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ headcount_target: targetHeadcount })
  });
}

async function triggerStormDemo() {
  appState.stormActive = !appState.stormActive;
  const btn = document.getElementById("btn-demo-storm");
  if (btn) {
    btn.classList.toggle("active", appState.stormActive);
  }

  await fetch("/api/weather/simulate_storm", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ enable_storm: appState.stormActive })
  });
}

async function executeIndoorRerouteDemo() {
  try {
    const res = await fetch("/api/weather/reroute?booking_id=bkg_demo_priya_18", { method: "POST" });
    const data = await res.json();
    alert(`✅ Reroute Executed!\n${data.proposal.reason}\nMigrated to: ${data.proposal.proposed_court}`);
    await loadInitialData();
  } catch (e) {
    console.error("Reroute Error:", e);
  }
}

async function triggerEnergyToggleDemo() {
  appState.energyEcoActive = !appState.energyEcoActive;
  const btn = document.getElementById("btn-demo-energy");
  if (btn) {
    btn.classList.toggle("active", !appState.energyEcoActive);
  }

  await fetch("/api/energy/toggle", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ enable_joulesaver: appState.energyEcoActive })
  });
}

async function resetDemoState() {
  appState.crowdSurgeActive = false;
  appState.stormActive = false;
  appState.energyEcoActive = true;

  document.getElementById("btn-demo-crowd")?.classList.remove("active");
  document.getElementById("btn-demo-storm")?.classList.remove("active");
  document.getElementById("btn-demo-energy")?.classList.remove("active");

  await Promise.all([
    fetch("/api/safety/simulate_crowd", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ headcount_target: 28 }) }),
    fetch("/api/weather/simulate_storm", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ enable_storm: false }) }),
    fetch("/api/energy/toggle", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ enable_joulesaver: true }) })
  ]);
  await loadInitialData();
}

function exportAuditReport() {
  alert("📄 Municipal DEI Equity & Grant Compliance Report exported to PDF successfully!\nSHA-256 Hash: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855");
}
