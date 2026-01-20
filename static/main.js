let lastItinerary = null;

function getFormData() {
  return {
    destination: document.getElementById("destination").value.trim(),
    start_date: document.getElementById("start_date").value,
    end_date: document.getElementById("end_date").value,
    people: parseInt(document.getElementById("people").value || "3", 10),
    budget: document.getElementById("budget").value
  };
}

function showAlerts(msgs) {
  const box = document.getElementById("alertsBox");
  if (!msgs || msgs.length === 0) {
    box.classList.add("d-none");
    box.innerText = "";
    return;
  }
  box.classList.remove("d-none");
  box.innerText = msgs.join("\n");
}

document.getElementById("btnPlan").addEventListener("click", async () => {
  const payload = getFormData();
  document.getElementById("itineraryOut").textContent = "Generating itinerary...";
  showAlerts([]);

  const res = await fetch("/api/itinerary", {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify(payload)
  });

  const data = await res.json();
  lastItinerary = data;

  document.getElementById("itineraryOut").textContent = JSON.stringify(data, null, 2);
  document.getElementById("btnBlog").disabled = false;
});

document.getElementById("btnWeather").addEventListener("click", async () => {
  const payload = getFormData();
  document.getElementById("weatherOut").textContent = "Checking weather...";
  showAlerts([]);

  const res = await fetch("/api/weather", {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify({ destination: payload.destination })
  });

  const data = await res.json();
  document.getElementById("weatherOut").textContent = JSON.stringify(data, null, 2);
  showAlerts(data.alerts || []);
});

document.getElementById("btnBlog").addEventListener("click", async () => {
  const payload = getFormData();
  document.getElementById("blogOut").textContent = "Writing blog...";

  const res = await fetch("/api/blog", {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify({ destination: payload.destination, itinerary: lastItinerary || {} })
  });

  const data = await res.json();
  document.getElementById("blogOut").textContent = data.blog || JSON.stringify(data, null, 2);
});
