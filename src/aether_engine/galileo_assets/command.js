(() => {
  "use strict";

  const panel = document.getElementById("command-panel");
  if (!panel) return;
  const $ = (id) => document.getElementById(id);

  const statusLine = $("command-status");
  const refreshButton = $("command-refresh");

  function cell(text) {
    const element = document.createElement("td");
    element.textContent = text;
    return element;
  }

  function fillRows(tableBody, rows) {
    tableBody.replaceChildren(
      ...rows.map((columns) => {
        const row = document.createElement("tr");
        row.append(...columns.map(cell));
        const badge = row.querySelector("td:nth-child(2)");
        if (badge) badge.dataset.state = columns[1];
        return row;
      })
    );
  }

  async function refresh() {
    refreshButton.disabled = true;
    statusLine.textContent = "Scanning all stations…";
    try {
      const response = await fetch("/api/command/center", {
        credentials: "same-origin",
      });
      const report = await response.json();
      if (!response.ok) {
        throw new Error(report.detail || `Command scan failed (${response.status}).`);
      }

      fillRows(
        $("command-doctor-rows"),
        report.doctor.length
          ? report.doctor.map((item) => [item.name, item.status, item.detail])
          : [["System doctor", "N/A", "No linked project database on this surface."]]
      );

      const engine = report.engine;
      $("command-engine-state").textContent = engine.state;
      $("command-engine-state").dataset.state =
        engine.state === "ready" ? "OK" : "WARN";
      fillRows($("command-engine-rows"), [
        ["Capabilities registered", String(engine.capabilities.length), engine.capabilities.join(", ")],
        ["Inference active / queued", `${engine.inference.active} / ${engine.inference.queued}`, `Capacity ${engine.inference.capacity}`],
        ["Providers", engine.providers.join(", ") || "none", ""],
      ]);

      const ai = report.local_ai;
      fillRows(
        $("command-ai-rows"),
        ai.models.length
          ? ai.models.map((model) => [model.name, "INSTALLED", model.capabilities.join(", ")])
          : [["Local models", ai.available ? "NONE" : "UNAVAILABLE", ai.detail]]
      );
      $("command-ai-summary").textContent = ai.available
        ? `Local AI online: ${ai.model_count} model(s).`
        : `Local AI offline: ${ai.detail}`;

      fillRows(
        $("command-bays-rows"),
        report.bays.map((bay) => [bay.bay, bay.status, bay.detail])
      );

      $("command-backup").textContent = report.backups.detail;
      $("command-darma").textContent =
        `Hypothesis ${report.darma.status}; inner experience ${report.darma.inner_experience}.`;
      statusLine.textContent =
        `All stations reported at ${new Date(report.generated_utc).toLocaleTimeString()}. ` +
        "Software status only; this deck does not monitor or control physical hardware.";
    } catch (error) {
      statusLine.textContent = `Command scan failed: ${error.message}`;
    } finally {
      refreshButton.disabled = false;
    }
  }

  refreshButton.addEventListener("click", () => void refresh());
  window.addEventListener("galileo-command-open", () => void refresh());

  // --- Ears: local microphone level monitor. Explicit start, local only. ---
  let stream = null;
  let audioContext = null;
  let frame = 0;
  const meter = $("ears-meter");
  const earsStatus = $("ears-status");
  const startButton = $("ears-start");
  const stopButton = $("ears-stop");

  function stopEars(message = "Ears off.") {
    cancelAnimationFrame(frame);
    frame = 0;
    if (stream) stream.getTracks().forEach((track) => track.stop());
    stream = null;
    if (audioContext) void audioContext.close().catch(() => {});
    audioContext = null;
    meter.value = 0;
    earsStatus.textContent = message;
    startButton.disabled = false;
    stopButton.disabled = true;
  }

  async function startEars() {
    if (!navigator.mediaDevices?.getUserMedia) {
      earsStatus.textContent =
        "Microphone access is not available in this webview. Try the browser preview.";
      return;
    }
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: true, video: false });
      audioContext = new AudioContext();
      const source = audioContext.createMediaStreamSource(stream);
      const analyser = audioContext.createAnalyser();
      analyser.fftSize = 2048;
      source.connect(analyser);
      const samples = new Uint8Array(analyser.fftSize);
      const tick = () => {
        analyser.getByteTimeDomainData(samples);
        let peak = 0;
        for (const value of samples) peak = Math.max(peak, Math.abs(value - 128));
        meter.value = Math.round((peak / 128) * 100);
        frame = requestAnimationFrame(tick);
      };
      tick();
      earsStatus.textContent =
        "Ears on. Sound level is measured locally; audio is never recorded, saved, or sent anywhere.";
      startButton.disabled = true;
      stopButton.disabled = false;
    } catch (error) {
      stopEars(`Microphone could not start: ${error.message}`);
    }
  }

  startButton.addEventListener("click", () => void startEars());
  stopButton.addEventListener("click", () => stopEars());
  window.addEventListener("galileo-ears-stop", () => stopEars());
  window.addEventListener("pagehide", () => stopEars());

  // --- Round Table: twelve equal seats deliberate; nothing is executed. ---
  const tableForm = $("round-table-form");
  const tableStatus = $("round-table-status");
  const tableSummary = $("round-table-summary");
  const tableSeats = $("round-table-seats");
  const convene = $("round-table-convene");
  const tableQuestion = $("round-table-question");
  const openAgenda = $("round-table-open-agenda");
  const balancedMode = $("round-table-balanced");

  function syncAgendaMode() {
    tableQuestion.required = !openAgenda.checked;
    tableQuestion.setAttribute(
      "aria-label",
      openAgenda.checked ? "Optional context for seat topic nominations" : "Question for the table",
    );
  }

  openAgenda.addEventListener("change", syncAgendaMode);
  syncAgendaMode();

  function seatBlock(seat, balanced) {
    const block = document.createElement("article");
    block.className = "round-table-seat";
    const title = document.createElement("h4");
    const status = balanced
      ? seat.balanced_review.complete
        ? "all sections present"
        : "sections missing"
      : seat.conscience.honest
        ? "honest seat"
        : "incomplete seat";
    title.textContent = `${seat.name} — ${status}`;
    block.append(title);
    const sections = balanced
      ? [
          ["Proposition", seat.proposition],
          ["Strongest case for", seat.for_case],
          ["Supporting evidence", seat.for_evidence],
          ["Uncertainty for", seat.for_uncertainty],
          ["Strongest case against", seat.against_case],
          ["Opposing evidence", seat.against_evidence],
          ["Uncertainty against", seat.against_uncertainty],
          ["Assessment", seat.assessment],
          ["What would change this view", seat.what_would_change],
        ]
      : [
          ["Position", seat.position],
          ["Counterpoint", seat.counterpoint],
          ["Uncertainty", seat.uncertainty],
        ];
    if (seat.topic) sections.unshift(["Topic nomination", seat.topic]);
    for (const [label, text] of sections) {
      const line = document.createElement("p");
      const strong = document.createElement("strong");
      strong.textContent = `${label}: `;
      line.append(strong, document.createTextNode(text || "(not provided)"));
      block.append(line);
    }
    if (balanced && seat.balanced_review.missing_sections.length) {
      const missing = document.createElement("p");
      missing.textContent = `Missing sections: ${seat.balanced_review.missing_sections.join(", ")}.`;
      block.append(missing);
    }
    return block;
  }

  tableForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    convene.disabled = true;
    tableStatus.textContent = "The table is deliberating — twelve equal seats…";
    tableSummary.textContent = "";
    tableSeats.replaceChildren();
    try {
      const response = await fetch("/api/round-table/convene", {
        method: "POST",
        credentials: "same-origin",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          question: tableQuestion.value,
          model: $("round-table-model").value.trim(),
          open_agenda: openAgenda.checked,
          balanced: balancedMode.checked,
        }),
      });
      const report = await response.json();
      if (!response.ok) {
        throw new Error(report.detail || `The table could not convene (${response.status}).`);
      }
      tableSeats.replaceChildren(
        ...report.seats.map((seat) => seatBlock(seat, report.balanced)),
      );
      const reviewStatus = report.balanced
        ? report.all_seats_balanced
          ? "All seats supplied every required section; evidence and fairness still need human review."
          : "Some seats omitted required sections; inspect the missing parts below."
        : report.all_seats_honest
          ? "All seats offered counterpoints and disclosed uncertainty."
          : "Some seats were incomplete; read them with care.";
      tableSummary.textContent =
        (report.shared_themes.length
          ? `Shared themes across seats: ${report.shared_themes.join(", ")}. `
          : "No lexical themes shared by three or more seats. ") +
        reviewStatus;
      tableStatus.textContent =
        "Deliberation recorded. Themes are a lexical measure, not semantic proof; the table decides nothing.";
    } catch (error) {
      tableStatus.textContent = `Round table failed: ${error.message}`;
    } finally {
      convene.disabled = false;
    }
  });

  // --- 100-Year QED screen: real self-checks under decorative lore. ---
  const qedCanvas = $("qed-canvas");
  const qedContext = qedCanvas ? qedCanvas.getContext("2d") : null;
  let qedFrame = 0;
  let qedTime = 0;

  function drawQed() {
    const { width, height } = qedCanvas;
    qedContext.clearRect(0, 0, width, height);
    qedContext.strokeStyle = "rgba(240, 140, 40, 0.5)";
    qedContext.lineWidth = 1;
    const nodes = [];
    for (let i = 0; i <= 8; i += 1) {
      nodes.push([
        (i / 8) * width,
        height / 2 + Math.sin(i * 2.1 + 1) * height * 0.32,
      ]);
    }
    for (let i = 0; i < nodes.length; i += 1) {
      for (let j = i + 1; j < Math.min(i + 3, nodes.length); j += 1) {
        qedContext.beginPath();
        qedContext.moveTo(nodes[i][0], nodes[i][1]);
        qedContext.lineTo(nodes[j][0], height - nodes[j][1]);
        qedContext.stroke();
      }
    }
    for (const stream of [0, 1, 2]) {
      qedContext.strokeStyle = `rgba(80, 220, 210, ${0.8 - stream * 0.25})`;
      qedContext.lineWidth = 2 - stream * 0.5;
      qedContext.beginPath();
      for (let x = 0; x <= width; x += 4) {
        const y =
          height / 2 +
          Math.sin(x * 0.02 + qedTime + stream * 1.4) * height * 0.22 +
          Math.sin(x * 0.045 - qedTime * 1.3 + stream) * height * 0.1;
        if (x === 0) qedContext.moveTo(x, y);
        else qedContext.lineTo(x, y);
      }
      qedContext.stroke();
    }
    qedTime += 0.02;
    qedFrame = requestAnimationFrame(drawQed);
  }

  function stopQedScreen() {
    cancelAnimationFrame(qedFrame);
    qedFrame = 0;
  }

  async function postFormula(path, body) {
    const response = await fetch(path, {
      method: "POST",
      credentials: "same-origin",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    const value = await response.json();
    if (!response.ok) throw new Error(value.detail || `${path} failed.`);
    return value;
  }

  async function runQedBattery() {
    $("qed-run").disabled = true;
    $("qed-status").textContent = "Running the local verification battery…";
    try {
      const battery = await Promise.all([
        postFormula("/api/formulas/qed/g-factor", { loops: 5 }),
        postFormula("/api/formulas/qed/compton", {}),
        postFormula("/api/formulas/physics/heat", {}),
        postFormula("/api/formulas/physics/double-slit", {}),
      ]);
      const gFactor = battery[0];
      const passed = battery.filter(
        (result) => result.verification.passed
      ).length;
      $("qed-xi").textContent = (gFactor.g_factor / 2).toFixed(12);
      $("qed-residual").textContent =
        gFactor.verification.residual.toExponential(2);
      $("qed-stewardship").textContent =
        `${((passed / battery.length) * 100).toFixed(2)} (${passed}/${battery.length} checks)`;
      $("qed-status").textContent =
        "Battery complete. These are software self-checks of mathematical models, not ecosystem or hardware telemetry.";
    } catch (error) {
      $("qed-status").textContent = `Battery failed: ${error.message}`;
    } finally {
      $("qed-run").disabled = false;
    }
  }

  if (qedContext) {
    $("qed-run").addEventListener("click", () => void runQedBattery());
    window.addEventListener("galileo-command-open", () => {
      if (!qedFrame) drawQed();
    });
    window.addEventListener("galileo-ears-stop", stopQedScreen);
    window.addEventListener("pagehide", stopQedScreen);
  }
})();
