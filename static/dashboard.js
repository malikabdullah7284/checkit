// Checkit dashboard.
//
// Every 2 seconds this script asks the server for the latest camera
// statuses (/api/cameras) and history (/api/history), then redraws
// the page. Buttons on each card call /api/simulate to change that
// camera's simulated scene — that is the demo control.

"use strict";

var REFRESH_MS = 2000;

// Buttons shown on every camera card: [scene, label]
var SCENE_BUTTONS = [
  ["healthy", "Healthy"],
  ["covered", "Cover"],
  ["frozen", "Freeze"],
  ["blurry", "Blur"],
  ["dark", "Dark"],
  ["bright", "Bright"],
  ["offline", "Offline"]
];

var demoEnabled = true;

function el(id) {
  return document.getElementById(id);
}

function timeAgo(isoString) {
  if (!isoString) return "";
  var seconds = Math.max(0, Math.floor((Date.now() - new Date(isoString).getTime()) / 1000));
  if (seconds < 5) return "just now";
  if (seconds < 60) return seconds + " seconds ago";
  var minutes = Math.floor(seconds / 60);
  if (minutes < 60) return minutes + (minutes === 1 ? " minute ago" : " minutes ago");
  var hours = Math.floor(minutes / 60);
  if (hours < 24) return hours + (hours === 1 ? " hour ago" : " hours ago");
  var days = Math.floor(hours / 24);
  return days + (days === 1 ? " day ago" : " days ago");
}

function clockTime(isoString) {
  if (!isoString) return "";
  return new Date(isoString).toLocaleTimeString([], {
    hour: "numeric",
    minute: "2-digit",
    second: "2-digit"
  });
}

function problemLabel(camera) {
  if (!camera.problem) return "Healthy";
  var labels = {
    offline: "Offline",
    covered: "Covered",
    frozen: "Frozen",
    blurry: "Blurry",
    dark: "Too dark",
    bright: "Too bright"
  };
  return labels[camera.problem] || camera.problem;
}

// Draw a grayscale thumbnail (list of rows of 0-255) onto a canvas.
function drawThumbnail(canvas, thumbnail) {
  var height = thumbnail.length;
  var width = thumbnail[0].length;
  canvas.width = width;
  canvas.height = height;
  var ctx = canvas.getContext("2d");
  var image = ctx.createImageData(width, height);
  for (var y = 0; y < height; y++) {
    for (var x = 0; x < width; x++) {
      var value = thumbnail[y][x];
      var index = (y * width + x) * 4;
      image.data[index] = value;       // red
      image.data[index + 1] = value;   // green
      image.data[index + 2] = value;   // blue
      image.data[index + 3] = 255;     // fully visible
    }
  }
  ctx.putImageData(image, 0, 0);
}

function scoreText(scores) {
  var parts = [];
  if (scores.brightness !== undefined) parts.push("Brightness " + scores.brightness);
  if (scores.detail !== undefined) parts.push("Detail " + scores.detail);
  if (scores.sharpness !== undefined) parts.push("Sharpness " + scores.sharpness);
  if (scores.frame_change !== undefined) parts.push("Frame change " + scores.frame_change);
  return parts.join("  ·  ");
}

function cameraCard(camera) {
  var card = document.createElement("article");
  card.className = "camera-card " + camera.status;

  var head = document.createElement("div");
  head.className = "camera-head";

  var titleWrap = document.createElement("div");
  var name = document.createElement("h3");
  name.className = "camera-name";
  name.textContent = camera.name;
  var location = document.createElement("p");
  location.className = "camera-location";
  location.textContent = camera.location;
  titleWrap.appendChild(name);
  titleWrap.appendChild(location);

  var pill = document.createElement("span");
  pill.className = "status-pill " + camera.status;
  pill.textContent = problemLabel(camera);

  head.appendChild(titleWrap);
  head.appendChild(pill);
  card.appendChild(head);

  var view = document.createElement("div");
  view.className = "camera-view";
  if (camera.thumbnail) {
    var canvas = document.createElement("canvas");
    drawThumbnail(canvas, camera.thumbnail);
    view.appendChild(canvas);
  } else {
    var noSignal = document.createElement("span");
    noSignal.className = "no-signal";
    noSignal.textContent = "No signal";
    view.appendChild(noSignal);
  }
  card.appendChild(view);

  var message = document.createElement("p");
  message.className = "camera-message";
  message.textContent = camera.message;
  card.appendChild(message);

  var since = document.createElement("p");
  since.className = "camera-since";
  since.textContent =
    (camera.status === "healthy" ? "Healthy since " : "Problem since ") +
    clockTime(camera.since) + " (" + timeAgo(camera.since) + ")";
  card.appendChild(since);

  var scores = scoreText(camera.scores || {});
  if (scores) {
    var scoreLine = document.createElement("p");
    scoreLine.className = "camera-scores";
    scoreLine.textContent = scores;
    card.appendChild(scoreLine);
  }

  // Simulate buttons (demo control).
  var row = document.createElement("div");
  row.className = "simulate-row";
  var label = document.createElement("span");
  label.className = "simulate-label";
  label.textContent = "Simulate";
  row.appendChild(label);

  SCENE_BUTTONS.forEach(function (pair) {
    var scene = pair[0];
    var button = document.createElement("button");
    button.type = "button";
    button.className = "simulate-btn" + (camera.scene === scene ? " active" : "");
    button.textContent = pair[1];
    button.addEventListener("click", function () {
      simulate(camera.id, scene);
    });
    row.appendChild(button);
  });
  card.appendChild(row);

  return card;
}

function renderCameras(data) {
  el("summary-total").textContent = data.summary.total;
  el("summary-healthy").textContent = data.summary.healthy;
  el("summary-warning").textContent = data.summary.warning;
  el("summary-problem").textContent = data.summary.problem;

  demoEnabled = data.demo_enabled;
  el("demo-toggle").textContent = "Auto demo: " + (demoEnabled ? "On" : "Off");

  var grid = el("camera-grid");
  grid.innerHTML = "";
  data.cameras.forEach(function (camera) {
    grid.appendChild(cameraCard(camera));
  });
}

function renderHistory(history) {
  var list = el("history-list");
  list.innerHTML = "";
  el("history-empty").hidden = history.length > 0;

  history.forEach(function (entry) {
    var item = document.createElement("li");

    var dot = document.createElement("span");
    dot.className = "history-dot " + entry.new_status;
    item.appendChild(dot);

    var main = document.createElement("span");
    main.className = "history-main";
    var title = document.createElement("strong");
    title.textContent = entry.camera_name + " — ";
    main.appendChild(title);
    main.appendChild(
      document.createTextNode(
        entry.problem ? problemLabel(entry) : "Back to healthy"
      )
    );
    if (entry.message) {
      var detail = document.createElement("span");
      detail.className = "history-message";
      detail.textContent = "  " + entry.message;
      main.appendChild(detail);
    }
    item.appendChild(main);

    var time = document.createElement("span");
    time.className = "history-time";
    time.textContent = clockTime(entry.created_at) + " · " + timeAgo(entry.created_at);
    item.appendChild(time);

    list.appendChild(item);
  });
}

function simulate(cameraId, scene) {
  fetch("/api/simulate", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ camera_id: cameraId, scene: scene })
  })
    .then(function () { refresh(); })
    .catch(function () { /* next refresh will show the error state */ });
}

function refresh() {
  fetch("/api/cameras")
    .then(function (response) { return response.json(); })
    .then(function (data) {
      el("load-error").hidden = true;
      renderCameras(data);
    })
    .catch(function () {
      el("load-error").hidden = false;
    });

  fetch("/api/history?limit=20")
    .then(function (response) { return response.json(); })
    .then(function (data) { renderHistory(data.history); })
    .catch(function () { /* history is secondary; ignore one failure */ });
}

el("demo-toggle").addEventListener("click", function () {
  fetch("/api/demo", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ enabled: !demoEnabled })
  })
    .then(function () { refresh(); })
    .catch(function () {});
});

refresh();
setInterval(refresh, REFRESH_MS);
