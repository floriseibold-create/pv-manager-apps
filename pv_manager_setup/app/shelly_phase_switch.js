// PV Manager owned Shelly EM Gen4 phase-switch script; versioned release.
let PV_SCRIPT_VERSION = "1.0.0";
let CFG = {
  INSTALLATION_NAME: "PV Wallbox",
  INSTALLATION_KEY: "pv_phase",
  SWITCH_ID: 0,
  METER_ID: 0,
  THREE_PHASE_OUTPUT_ON: true,
  MAX_SWITCH_CURRENT_A: 0.50,
  MAX_SWITCH_POWER_W: 100,
  ZERO_LOAD_HOLD_MS: 5000,
  MIN_SWITCH_INTERVAL_MS: 180000,
  COMMS_FAILSAFE_ENABLED: true,
  COMMS_FAILSAFE_MODE: "3p",
  COMMS_FAILSAFE_DELAY_MS: 60000,
  SWITCH_SETTLE_MS: 3000,
  SWITCH_TIMEOUT_MS: 30000,
  POLL_MS: 250,
  MQTT_ENABLED: false
};
let S = {
  requested_mode: null,
  tx_mode: null,
  pending_mode: null,
  actual_mode: "unknown",
  ready: false,
  fault: false,
  last_error: "",
  l1_power_w: null,
  l1_current_a: null,
  measurement_ok: false,
  measurement_error: "",
  contactor_output: null,
  phase_confirmation: "output_only",
  busy: false,
  stage: "idle",
  started_ms: 0,
  zero_since_ms: 0,
  settle_until_ms: 0,
  last_switch_uptime_ms: -1000000000,
  last_switch_timestamp: 0,
  last_seen_output: null,
  command_in_progress: false,
  last_control_contact_ms: 0,
  last_control_channel: "boot",
  comms_failsafe_pending: false,
  tx_reason: null
};
function log(msg) {
  console.log("[PV phase " + CFG.INSTALLATION_KEY + "] " + msg);
}
function uptimeMs() {
  let sys = Shelly.getComponentStatus("sys");
  if (sys && typeof sys.uptime === "number") return Math.floor(sys.uptime * 1000);
  return 0;
}
function unixTime() {
  let sys = Shelly.getComponentStatus("sys");
  if (sys && typeof sys.unixtime === "number") return sys.unixtime;
  return 0;
}
function noteControlContact(channel) {
  S.last_control_contact_ms = uptimeMs();
  S.last_control_channel = channel || "unknown";
  S.comms_failsafe_pending = false;
}
function outputToMode(output) {
  if (typeof output !== "boolean") return null;
  let is3p = CFG.THREE_PHASE_OUTPUT_ON ? output : !output;
  return is3p ? "3p" : "1p";
}
function modeToOutput(mode) {
  let want3p = mode === "3p";
  return CFG.THREE_PHASE_OUTPUT_ON ? want3p : !want3p;
}
function readOutputMode() {
  let sw = Shelly.getComponentStatus("switch", CFG.SWITCH_ID);
  if (!sw || typeof sw.output !== "boolean") {
    S.contactor_output = null;
    return null;
  }
  S.contactor_output = sw.output;
  return outputToMode(sw.output);
}
function readL1() {
  let em = Shelly.getComponentStatus("em1", CFG.METER_ID);
  S.measurement_ok = false;
  S.measurement_error = "";
  if (!em) {
    S.l1_current_a = null;
    S.l1_power_w = null;
    S.measurement_error = "em1_unavailable";
    return false;
  }
  if (em.errors && em.errors.length > 0) {
    S.l1_current_a = null;
    S.l1_power_w = null;
    S.measurement_error = "em1_error:" + em.errors.join(",");
    return false;
  }
  if (typeof em.current !== "number" || typeof em.act_power !== "number") {
    S.l1_current_a = null;
    S.l1_power_w = null;
    S.measurement_error = "em1_invalid_values";
    return false;
  }
  S.l1_current_a = Math.abs(em.current);
  S.l1_power_w = Math.abs(em.act_power);
  S.measurement_ok = true;
  return true;
}
function loadIsSafeForSwitching() {
  if (!readL1()) return false;
  return S.l1_current_a <= CFG.MAX_SWITCH_CURRENT_A &&
         S.l1_power_w <= CFG.MAX_SWITCH_POWER_W;
}
function cooldownRemainingMs() {
  let elapsed = uptimeMs() - S.last_switch_uptime_ms;
  return Math.max(0, CFG.MIN_SWITCH_INTERVAL_MS - elapsed);
}
function publishStatus() {}
function enterFault(reason) {
  S.busy = false;
  S.tx_mode = null;
  S.tx_reason = null;
  S.pending_mode = null;
  S.stage = "fault";
  S.fault = true;
  S.ready = false;
  S.actual_mode = "fault";
  S.last_error = reason;
  S.zero_since_ms = 0;
  S.command_in_progress = false;
  log("FAULT: " + reason);
  publishStatus();
}
function startTransaction(mode, reason) {
  S.busy = true;
  S.tx_mode = mode;
  S.tx_reason = reason || "external";
  S.ready = false;
  S.fault = false;
  S.last_error = "";
  S.actual_mode = "switching";
  S.stage = "wait_zero";
  S.started_ms = uptimeMs();
  S.zero_since_ms = 0;
  S.settle_until_ms = 0;
  log("Switch transaction started: " + mode);
  publishStatus();
}
function requestMode(mode, reason) {
  mode = String(mode || "").toLowerCase();
  if (mode !== "1p" && mode !== "3p") {
    S.last_error = "invalid_mode";
    publishStatus();
    return false;
  }
  if (S.fault) {
    S.last_error = "fault_latched";
    publishStatus();
    return false;
  }
  S.requested_mode = mode;
  if (S.busy) {
    S.pending_mode = mode;
    log("Busy; queued latest request: " + mode);
    publishStatus();
    return true;
  }
  let current = readOutputMode();
  if (current === null) {
    enterFault("switch_status_unavailable");
    return false;
  }
  if (current === mode) {
    S.actual_mode = mode;
    S.ready = true;
    S.last_error = "";
    S.pending_mode = null;
    publishStatus();
    return true;
  }
  if (cooldownRemainingMs() > 0) {
    S.last_error = "minimum_switch_interval";
    log("Rejected by local cooldown: " + Math.ceil(cooldownRemainingMs() / 1000) + " s remaining");
    publishStatus();
    return false;
  }
  startTransaction(mode, reason || "external");
  return true;
}
function applyOutput(mode) {
  if (!S.busy || S.tx_mode !== mode) {
    enterFault("transaction_target_lost");
    return;
  }
  let on = modeToOutput(mode);
  S.stage = "commanding";
  S.command_in_progress = true;
  log("Switch.Set -> " + mode + " (output " + (on ? "ON" : "OFF") + ")");
  publishStatus();
  Shelly.call("Switch.Set", {id: CFG.SWITCH_ID, on: on}, function(result, code, message) {
    S.command_in_progress = false;
    if (code !== 0) {
      enterFault("Switch.Set_failed:" + code + ":" + message);
      return;
    }
    let readback = readOutputMode();
    if (readback !== mode) {
      enterFault("output_readback_mismatch");
      return;
    }
    S.last_seen_output = S.contactor_output;
    S.stage = "settling";
    S.settle_until_ms = uptimeMs() + CFG.SWITCH_SETTLE_MS;
    publishStatus();
  });
}
function finishSwitch(mode) {
  if (!S.busy || S.tx_mode !== mode) {
    enterFault("transaction_target_changed");
    return;
  }
  let readback = readOutputMode();
  if (readback !== mode) {
    enterFault("output_readback_mismatch");
    return;
  }
  S.actual_mode = mode;
  S.ready = true;
  S.fault = false;
  S.last_error = "";
  S.busy = false;
  S.stage = "idle";
  S.last_switch_uptime_ms = uptimeMs();
  S.last_switch_timestamp = unixTime();
  S.phase_confirmation = "output_only";
  S.last_seen_output = S.contactor_output;
  S.tx_mode = null;
  S.tx_reason = null;
  log("Output stable: " + mode + " (output_only)");
  publishStatus();
  if (S.pending_mode !== null) {
    let p = S.pending_mode;
    S.pending_mode = null;
    if (p !== S.actual_mode) requestMode(p, "queued_external");
  }
}
function resetFault() {
  let mode = readOutputMode();
  if (mode === null) return false;
  if (!loadIsSafeForSwitching()) return false;
  S.fault = false;
  S.last_error = "";
  S.actual_mode = mode;
  S.requested_mode = mode;
  S.tx_mode = null;
  S.tx_reason = null;
  S.pending_mode = null;
  S.ready = true;
  S.stage = "idle";
  S.zero_since_ms = 0;
  S.last_seen_output = S.contactor_output;
  publishStatus();
  return true;
}
function detectExternalOutputChange() {
  if (S.busy || S.command_in_progress || S.fault) return;
  let mode = readOutputMode();
  if (mode === null) return;
  if (S.last_seen_output === null) {
    S.last_seen_output = S.contactor_output;
    return;
  }
  if (S.contactor_output !== S.last_seen_output) {
    enterFault("external_raw_output_change_detected");
  }
}
function maintainCommsFailsafe(now) {
  if (!CFG.COMMS_FAILSAFE_ENABLED) return;
  if (S.last_control_contact_ms === 0) S.last_control_contact_ms = now;
  if (now - S.last_control_contact_ms < CFG.COMMS_FAILSAFE_DELAY_MS) {
    S.comms_failsafe_pending = false;
    return;
  }
  let mode = readOutputMode();
  if (mode === CFG.COMMS_FAILSAFE_MODE) {
    S.comms_failsafe_pending = false;
    return;
  }
  S.comms_failsafe_pending = true;
  if (S.busy || S.fault) return;
  if (!S.measurement_ok || !loadIsSafeForSwitching()) return;
  if (cooldownRemainingMs() > 0) return;
  log("PV Manager heartbeat missing; requesting local fail-safe " + CFG.COMMS_FAILSAFE_MODE);
  requestMode(CFG.COMMS_FAILSAFE_MODE, "comms_failsafe");
}
function tick() {
  let now = uptimeMs();
  readL1();
  detectExternalOutputChange();
  maintainCommsFailsafe(now);
  if (!S.busy) return;
  if (now - S.started_ms > CFG.SWITCH_TIMEOUT_MS) {
    enterFault("switch_timeout");
    return;
  }
  if (S.stage === "wait_zero") {
    if (!S.measurement_ok) {
      S.zero_since_ms = 0;
      S.last_error = S.measurement_error || "invalid_l1_measurement";
      return;
    }
    if (S.l1_current_a > CFG.MAX_SWITCH_CURRENT_A || S.l1_power_w > CFG.MAX_SWITCH_POWER_W) {
      if (S.zero_since_ms !== 0) log("Zero-load hold aborted: load returned");
      S.zero_since_ms = 0;
      S.last_error = "waiting_for_zero_load";
      return;
    }
    S.last_error = "";
    if (S.zero_since_ms === 0) {
      S.zero_since_ms = now;
      log("Zero-load hold started");
      return;
    }
    if (now - S.zero_since_ms >= CFG.ZERO_LOAD_HOLD_MS) {
      applyOutput(S.tx_mode);
    }
    return;
  }
  if (S.stage === "settling" && now >= S.settle_until_ms) {
    finishSwitch(S.tx_mode);
  }
}
function initialize() {
  S.last_control_contact_ms = uptimeMs();
  let mode = readOutputMode();
  readL1();
  if (mode === null) {
    S.actual_mode = "unknown";
    S.ready = false;
    S.last_error = "switch_status_unavailable";
  } else {
    S.actual_mode = mode;
    S.requested_mode = mode;
    S.ready = true;
    S.last_seen_output = S.contactor_output;
  }
  S.phase_confirmation = "output_only";
  log("Boot output: " + S.actual_mode + " (output_only)");
  publishStatus();
}
if (typeof Script.addRpcHandler === "function") {
  Script.addRpcHandler("SetPhaseMode", function(request, params) {
    noteControlContact("rpc_set");
    let mode = params && params.mode ? params.mode : "";
    let accepted = requestMode(mode);
    request.result({
      accepted: accepted,
      requested_mode: S.requested_mode,
      transaction_mode: S.tx_mode,
      actual_mode: S.actual_mode,
      ready: S.ready,
      fault: S.fault,
      error: S.last_error
    });
  });
  Script.addRpcHandler("PhaseStatus", function(request, params) {
    noteControlContact("rpc_status");
    request.result({
      api_version: 3,
      installation_name: CFG.INSTALLATION_NAME,
      installation_key: CFG.INSTALLATION_KEY,
      requested_mode: S.requested_mode,
      transaction_mode: S.tx_mode,
      pending_mode: S.pending_mode,
      actual_mode: S.actual_mode,
      stage: S.stage,
      ready: S.ready,
      fault: S.fault,
      last_error: S.last_error,
      last_switch_timestamp: S.last_switch_timestamp,
      cooldown_remaining_s: Math.ceil(cooldownRemainingMs() / 1000),
      l1_power_w: S.l1_power_w,
      l1_current_a: S.l1_current_a,
      measurement_ok: S.measurement_ok,
      measurement_error: S.measurement_error,
      contactor_output: S.contactor_output,
      phase_confirmation: S.phase_confirmation,
      comms_failsafe_pending: S.comms_failsafe_pending,
      last_control_channel: S.last_control_channel,
      control_contact_age_s: Math.max(0, Math.floor((uptimeMs() - S.last_control_contact_ms) / 1000)),
      transaction_reason: S.tx_reason
    });
  });
  Script.addRpcHandler("ResetPhaseFault", function(request, params) {
    noteControlContact("rpc_reset");
    let ok = resetFault();
    if (ok) request.result({ok: true, actual_mode: S.actual_mode});
    else request.error(-1, "Cannot reset fault: output/L1 measurement unavailable or load not below switch threshold");
  });
}
Timer.set(CFG.POLL_MS, true, tick);
initialize();
