/**
 * Ayarlar paneli — GET/PUT /api/settings (docs/05-UI_SPEC.md §2).
 *
 * Panelde sadece operatörün değiştirmesi mantıklı olan alanlar vardır: birim,
 * kamera kalitesi ve ölçüm (kare sayısı / adım önizleme). Makineye özgü değerler
 * (kamera cihazı, robot IP, lazer portu, host/port) ve ölçek `config.json`
 * üzerinden yönetilir — AGENTS.md Konfigürasyon Kuralı.
 *
 * CV parametresi (blur/eşikleme/morfoloji) ayarı **yoktur**: bu değerler artık
 * reçete modülünün içindedir.
 */

let cachedFullConfig = null;

function getByPath(obj, path) {
  return path.split(".").reduce((o, k) => (o == null ? undefined : o[k]), obj);
}

function setByPath(obj, path, value) {
  const parts = path.split(".");
  let cur = obj;
  for (let i = 0; i < parts.length - 1; i++) {
    const p = parts[i];
    if (cur[p] == null || typeof cur[p] !== "object") cur[p] = {};
    cur = cur[p];
  }
  cur[parts[parts.length - 1]] = value;
}

/** Bir <form> içindeki tüm [data-path] alanlarını config değerleriyle doldurur. */
function fillFormFromConfig(form, config) {
  if (!form || !config) return;
  form.querySelectorAll("[data-path]").forEach((el) => {
    const value = getByPath(config, el.getAttribute("data-path"));
    if (el.type === "checkbox") {
      el.checked = Boolean(value);
    } else if (value != null) {
      el.value = String(value);
    }
  });
}

/** Bir <form> içindeki [data-path] alanlarından iç içe bir patch nesnesi üretir. */
function collectFormPatch(form) {
  const patch = {};
  if (!form) return patch;
  form.querySelectorAll("[data-path]").forEach((el) => {
    let value;
    if (el.type === "checkbox") {
      value = el.checked;
    } else if (el.type === "number") {
      value = el.value === "" ? null : Number(el.value);
    } else {
      value = el.value;
    }
    setByPath(patch, el.getAttribute("data-path"), value);
  });
  return patch;
}

function applyConfigToAppState(config) {
  cachedFullConfig = config;
  if (config?.settings?.unit) state.unit = config.settings.unit;
  if (config?.manual_measure) state.manualMeasure = config.manual_measure;
}

/** Tam config alındığında formu ve app state'i senkronlar. */
function applyFullConfigEverywhere(config) {
  if (!config) return;
  applyConfigToAppState(config);
  fillFormFromConfig(document.getElementById("settings-form"), config);
}

function setSettingsStatus(text, isError = false) {
  const el = document.getElementById("settings-form-status");
  if (!el) return;
  el.textContent = text || "";
  el.classList.toggle("is-error", Boolean(isError));
}

async function loadSettingsIntoPanel() {
  try {
    const res = await fetch(`${API_BASE}/api/settings`);
    if (!res.ok) return;
    applyFullConfigEverywhere(await res.json());
  } catch (_) {
    /* backend yok */
  }
}

async function persistSettings(partial) {
  const res = await fetch(`${API_BASE}/api/settings`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(partial),
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const detail = data.details?.[0]?.msg || data.message || "Ayarlar kaydedilemedi";
    throw new Error(detail);
  }

  applyFullConfigEverywhere(data.config || data);

  if (data.camera_restarting) {
    setTimeout(() => setCameraStreamSources(), 800);
    showAppBanner("Kamera yeniden bağlanıyor — görüntü kısa süre kesilebilir.", "warn", {
      durationMs: 8000,
    });
  }
  if (data.restart_required?.length) {
    showAppBanner("Bu değişiklik için backend yeniden başlatılmalı.", "danger", {
      sticky: true,
    });
  }
  return data;
}

function initSettingsPanel() {
  document
    .getElementById("settings-panel-close")
    ?.addEventListener("click", () => closeSettingsPanel());

  document.getElementById("settings-form")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    setSettingsStatus("Kaydediliyor…");
    try {
      const result = await persistSettings(collectFormPatch(e.target));
      let msg = "Ayarlar kaydedildi.";
      if (result.camera_restarting) msg += " Kamera yeniden bağlanıyor…";
      if (result.restart_required?.length) {
        msg += ` Backend restart gerekli: ${result.restart_required.join(", ")}.`;
      }
      setSettingsStatus(msg);
      showToast(msg);
    } catch (err) {
      setSettingsStatus(err.message || "Kayıt başarısız", true);
      showToast(err.message || "Kayıt başarısız");
    }
  });

  document.getElementById("settings-reset")?.addEventListener("click", async () => {
    if (!window.confirm("Ayarlar varsayılana sıfırlansın mı? (Ölçek korunur)")) return;
    setSettingsStatus("Sıfırlanıyor…");
    try {
      const res = await fetch(`${API_BASE}/api/settings/reset`, { method: "POST" });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) throw new Error(data.message || "Sıfırlama başarısız");
      applyFullConfigEverywhere(data.config);
      setTimeout(() => setCameraStreamSources(), 800);
      if (data.camera_restarting) {
        showAppBanner("Kamera yeniden bağlanıyor…", "warn");
      }
      setSettingsStatus("Varsayılanlara sıfırlandı.");
      showToast("Varsayılanlara sıfırlandı");
    } catch (err) {
      setSettingsStatus(err.message || "Sıfırlama başarısız", true);
    }
  });
}

document.addEventListener("DOMContentLoaded", async () => {
  initSettingsPanel();
  await loadSettingsIntoPanel();
});
