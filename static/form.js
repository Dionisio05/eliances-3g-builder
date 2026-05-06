const REQUIRED_FIELDS = {
  1: ["got_name_role", "got_who", "got_result"],
  2: ["give_offer", "give_who"],
  3: ["get_who", "get_how"],
};

function validateStep(stepNum) {
  const fields = REQUIRED_FIELDS[stepNum] || [];
  let valid = true;

  // Clear previous errors
  fields.forEach(id => {
    const el = document.getElementById(id);
    el.classList.remove("invalid");
    const prev = el.parentNode.querySelector(".field-error");
    if (prev) prev.remove();
  });

  fields.forEach(id => {
    const el = document.getElementById(id);
    if (!el.value.trim()) {
      el.classList.add("invalid");
      const err = document.createElement("p");
      err.className = "field-error";
      err.textContent = "This field is required.";
      el.parentNode.appendChild(err);
      valid = false;
    }
  });

  return valid;
}

function setStepIndicator(activeStep) {
  const steps = document.querySelectorAll(".step");
  const lines = document.querySelectorAll(".step-line");

  steps.forEach(s => {
    const n = parseInt(s.dataset.step);
    s.classList.remove("done", "active", "pending");
    if (n < activeStep) {
      s.classList.add("done");
      s.querySelector(".step-dot").textContent = "✓";
    } else if (n === activeStep) {
      s.classList.add("active");
      s.querySelector(".step-dot").textContent = String(n);
    } else {
      s.classList.add("pending");
      s.querySelector(".step-dot").textContent = String(n);
    }
  });

  lines.forEach((line, i) => {
    line.classList.toggle("done", i < activeStep - 1);
  });
}

function showStep(n) {
  document.querySelectorAll(".form-step").forEach(s => s.classList.add("hidden"));
  document.getElementById("step-" + n).classList.remove("hidden");
  setStepIndicator(n);
  window.scrollTo({ top: 0, behavior: "smooth" });
}

function nextStep(currentStep) {
  if (!validateStep(currentStep)) return;
  showStep(currentStep + 1);
}

function prevStep(currentStep) {
  showStep(currentStep - 1);
}

function collectFormData() {
  const ids = [
    "got_name_role", "got_who", "got_result", "got_cred",
    "give_offer", "give_who",
    "get_who", "get_how"
  ];
  const data = {};
  ids.forEach(id => {
    const el = document.getElementById(id);
    data[id] = el ? el.value.trim() : "";
  });
  return data;
}

async function generateThreeG() {
  if (!validateStep(3)) return;

  const btn = document.getElementById("generate-btn");
  btn.disabled = true;

  // Show generating step
  showStep(4);

  const data = collectFormData();

  try {
    const resp = await fetch("/generate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(data),
    });

    const json = await resp.json();

    if (!resp.ok || json.error) {
      showError(json.error || "Something went wrong. Please try again.");
      return;
    }

    // Store result and redirect to output page
    sessionStorage.setItem("threeg_result", json.result);
    window.location.href = "/result";
  } catch (err) {
    showError("Network error. Check your connection and try again.");
  }
}

function showError(msg) {
  // Go back to step 3 and show an error
  showStep(3);
  const btn = document.getElementById("generate-btn");
  btn.disabled = false;

  // Remove any existing error banner
  const existing = document.getElementById("gen-error");
  if (existing) existing.remove();

  const banner = document.createElement("p");
  banner.id = "gen-error";
  banner.className = "field-error";
  banner.style.cssText = "margin-top: 16px; text-align: center; font-size: 14px;";
  banner.textContent = msg;
  document.querySelector("#step-3 .actions").after(banner);
}
