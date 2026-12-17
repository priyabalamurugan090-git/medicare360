function openTab(tabId, btn) {
  document.querySelectorAll('.tab-content').forEach(el => el.classList.remove('active'));
  document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
  document.getElementById(tabId).classList.add('active');
  btn.classList.add('active');
}

let glasses = parseInt(localStorage.getItem("waterGlasses") || "0");
document.addEventListener("DOMContentLoaded", () => {
  const wc = document.getElementById("waterCount");
  if (wc) wc.innerText = glasses;
});

function drinkWater() {
  if (glasses < 8) {
    glasses++;
    localStorage.setItem("waterGlasses", glasses);
    document.getElementById("waterCount").innerText = glasses;
  } else {
    alert("Daily 8-glass water goal completed!");
  }
}

function resetWater() {
  glasses = 0;
  localStorage.setItem("waterGlasses", 0);
  document.getElementById("waterCount").innerText = 0;
}

function triggerCall(name, number) {
  document.getElementById("callTarget").innerText = "Connecting to " + name + "...";
  document.getElementById("callNumber").innerText = number;
  document.getElementById("telLink").href = "tel:" + number;
  document.getElementById("callModal").style.display = "flex";
  if ('speechSynthesis' in window) {
    window.speechSynthesis.speak(new SpeechSynthesisUtterance("Emergency alert! Calling " + name));
  }
}

function closeCall() {
  document.getElementById("callModal").style.display = "none";
}

function testAlarm(title) {
  if ('speechSynthesis' in window) {
    window.speechSynthesis.speak(new SpeechSynthesisUtterance("Health Reminder! Time for " + title));
  }
  alert("REMINDER ALARM: Time for " + title + "!");
}

setInterval(() => {
  const clock = document.getElementById("liveClock");
  if (clock) clock.innerText = "Live Time: " + new Date().toLocaleTimeString();
}, 1000);
