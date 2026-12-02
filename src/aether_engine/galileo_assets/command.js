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

  // --- Round Table: four equal seats deliberate; nothing is executed. ---
  const tableForm = $("round-table-form");
  const tableStatus = $("round-table-status");
  const tableSummary = $("round-table-summary");
  const tableSeats = $("round-table-seats");
  const convene = $("round-table-convene");

  function seatBlock(seat) {
    const block = document.createElement("article");
    block.className = "round-table-seat";
    const title = document.createElement("h4");
    title.textContent = `${seat.name} — ${seat.conscience.honest ? "honest seat" : "incomplete seat"}`;
    block.append(title);
    for (const [label, text] of [
      ["Position", seat.position],
      ["Counterpoint", seat.counterpoint],
      ["Uncertainty", seat.uncertainty],
    ]) {
      const line = document.createElement("p");
      const strong = document.createElement("strong");
      strong.textContent = `${label}: `;
      line.append(strong, document.createTextNode(text || "(not provided)"));
      block.append(line);
    }
    return block;
  }

  tableForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    convene.disabled = true;
    tableStatus.textContent = "The table is deliberating — four independent seats…";
    tableSummary.textContent = "";
    tableSeats.replaceChildren();
    try {
      const response = await fetch("/api/round-table/convene", {
        method: "POST",
        credentials: "same-origin",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          question: $("round-table-question").value,
          model: $("round-table-model").value.trim(),
        }),
      });
      const report = await response.json();
      if (!response.ok) {
        throw new Error(report.detail || `The table could not convene (${response.status}).`);
      }
      tableSeats.replaceChildren(...report.seats.map(seatBlock));
      tableSummary.textContent =
        (report.shared_themes.length
          ? `Shared themes across seats: ${report.shared_themes.join(", ")}. `
          : "No lexical themes shared by three or more seats. ") +
        (report.all_seats_honest
          ? "All seats offered counterpoints and disclosed uncertainty."
          : "Some seats were incomplete; read them with care.");
      tableStatus.textContent =
        "Deliberation recorded. Themes are a lexical measure, not semantic proof; the table decides nothing.";
    } catch (error) {
      tableStatus.textContent = `Round table failed: ${error.message}`;
    } finally {
      convene.disabled = false;
    }
  });
})();
