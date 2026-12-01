(() => {
  "use strict";

  const views = {
    confidence: {
      labels: ["Origin", "Observe", "Infer", "Test", "Reflect", "Verify"],
      values: [54, 61, 67, 64, 79, 72],
      states: ["Unverified", "Observed", "Inferred", "Observed", "Inferred", "Completed"],
      title: "Synthetic evidence confidence trend",
      unit: "confidence index",
      status: "Showing synthetic evidence-confidence checkpoints.",
    },
    workload: {
      labels: ["Queue", "Review", "Run", "Hash", "Return", "Verify"],
      values: [22, 34, 48, 66, 74, 88],
      states: ["Unverified", "Observed", "Observed", "Completed", "Observed", "Completed"],
      title: "Synthetic workload return trend",
      unit: "workflow index",
      status: "Showing a synthetic approved workload lifecycle; no live Archimedes job is queried.",
    },
    recovery: {
      labels: ["Snapshot", "Transfer", "Checksum", "Restore", "Test", "Proof"],
      values: [92, 48, 87, 73, 81, 95],
      states: ["Completed", "Unverified", "Completed", "Completed", "Observed", "Completed"],
      title: "Synthetic recovery proof trend",
      unit: "proof index",
      status: "Showing synthetic recovery evidence; transfer and restore are not live claims.",
    },
  };

  const header = document.querySelector(".site-header");
  const inner = document.querySelector(".header-inner");
  const menu = document.getElementById("site-menu");
  let wide = false;
  let resizeFrame = 0;

  function syncNavigation(force = false) {
    cancelAnimationFrame(resizeFrame);
    resizeFrame = requestAnimationFrame(() => {
      const wasWide = wide;
      header.classList.add("is-wide", "is-measuring");
      const fits = inner.scrollWidth <= inner.clientWidth;
      wide = fits;
      if (wide) {
        menu.removeAttribute("popover");
      } else {
        menu.setAttribute("popover", "auto");
      }
      header.classList.toggle("is-wide", wide);
      if (force || wasWide !== wide) {
        header.classList.remove("is-measuring");
      } else {
        requestAnimationFrame(() => header.classList.remove("is-measuring"));
      }
    });
  }

  const observer = new ResizeObserver(() => syncNavigation());
  observer.observe(inner);
  observer.observe(menu);
  syncNavigation(true);
  document.fonts?.ready.then(() => syncNavigation(true));

  const svgNamespace = "http://www.w3.org/2000/svg";
  const chart = document.getElementById("telemetry-chart");
  const chartGrid = chart.querySelector(".chart-grid");
  const path = document.getElementById("telemetry-path");
  const area = document.getElementById("telemetry-area");
  const points = document.getElementById("telemetry-points");
  const labels = document.getElementById("telemetry-labels");
  const tableBody = document.querySelector("#telemetry-table tbody");
  const current = document.getElementById("metric-current");
  const trend = document.getElementById("metric-trend");
  const metricState = document.getElementById("metric-state");
  const chartTitle = document.getElementById("chart-access-title");
  const chartDescription = document.getElementById("chart-access-desc");
  const chartStatus = document.getElementById("telemetry-status");

  const gridLines = [60, 120, 180, 240, 300].flatMap((y) => {
    const line = document.createElementNS(svgNamespace, "path");
    line.setAttribute("d", `M64 ${y}H700`);
    return line;
  });
  chartGrid.replaceChildren(...gridLines);

  function stateClass(state) {
    if (state === "Completed") return "state-verified";
    if (state === "Inferred") return "state-inferred";
    if (state === "Unverified") return "state-unverified";
    return "state-observed";
  }

  function draw(name) {
    const view = views[name];
    const x = view.values.map((_, index) => 64 + index * (636 / (view.values.length - 1)));
    const y = view.values.map((value) => 312 - value * 2.4);
    const line = x.map((value, index) => `${index === 0 ? "M" : "L"}${value} ${y[index]}`).join(" ");
    path.setAttribute("d", line);
    area.setAttribute("d", `${line} L${x.at(-1)} 312 L${x[0]} 312 Z`);
    points.replaceChildren(
      ...view.values.map((value, index) => {
        const point = document.createElementNS(svgNamespace, "circle");
        point.setAttribute("cx", String(x[index]));
        point.setAttribute("cy", String(y[index]));
        point.setAttribute("r", "6");
        point.setAttribute("aria-label", `${view.labels[index]}: ${value}, ${view.states[index]}`);
        return point;
      }),
    );
    labels.replaceChildren(
      ...view.labels.map((label, index) => {
        const text = document.createElementNS(svgNamespace, "text");
        text.setAttribute("x", String(x[index]));
        text.setAttribute("y", "346");
        text.setAttribute("text-anchor", index === 0 ? "start" : index === x.length - 1 ? "end" : "middle");
        text.textContent = label;
        return text;
      }),
    );
    tableBody.replaceChildren(
      ...view.values.map((value, index) => {
        const row = document.createElement("tr");
        const checkpoint = document.createElement("th");
        checkpoint.scope = "row";
        checkpoint.textContent = view.labels[index];
        const amount = document.createElement("td");
        amount.textContent = `${value} ${view.unit}`;
        const state = document.createElement("td");
        const badge = document.createElement("span");
        badge.className = `state ${stateClass(view.states[index])}`;
        badge.textContent = view.states[index];
        state.append(badge);
        row.append(checkpoint, amount, state);
        return row;
      }),
    );
    const difference = view.values.at(-1) - view.values[0];
    current.textContent = String(view.values.at(-1));
    trend.textContent = `${difference >= 0 ? "+" : ""}${difference}`;
    metricState.textContent = view.states.at(-1);
    chartTitle.textContent = view.title;
    chartDescription.textContent = `${view.labels.map((label, index) => `${label} ${view.values[index]}`).join(", ")}. ${view.status}`;
    chartStatus.textContent = view.status;
    document.getElementById("page-status").textContent = view.status;
  }

  document.querySelectorAll('input[name="telemetry-view"]').forEach((input) => {
    input.addEventListener("change", () => {
      if (input.checked) draw(input.value);
    });
  });
  draw("confidence");
})();
