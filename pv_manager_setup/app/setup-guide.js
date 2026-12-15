/* Guided setup. Navigation only reads state; writes have their own controls. */
'use strict';

const guideSteps = [
  { pane: 'system', next: 'Geräte auswählen' },
  { pane: 'devices', stage: 'discover', next: 'Anlage zusammenstellen' },
  { pane: 'devices', stage: 'plant', next: 'Anbindung prüfen' },
  { pane: 'devices', stage: 'configure', next: 'Zur Zusammenfassung' },
  { pane: 'finish' },
];
let guideStep = 0;
let modelReady = false;
let statusReady = false;
let publishing = false;
let finishState = '';
let revision = 0;
let savedRevision = 0;
let draftFlight = null;
let baseNeedsReload = false;

function setupText(value) {
  return globalThis.PVManagerI18n?.t(value) ?? value;
}

function isExistingPlant() {
  return Boolean(installationModel.configured?.base?.entry_id || status.pv_manager_configured);
}

function setDraftStatus(label, state = '', detail = '') {
  $('saveStatus').textContent = label;
  $('saveStatus').parentElement.dataset.state = state;
  $('draftError').textContent = detail;
  $('draftError').hidden = !detail;
  $('draftRetry').hidden = state !== 'error' || baseNeedsReload;
}

function showGuideStep(index, focus = true) {
  if (publishing || index < 0 || index >= guideSteps.length) return;
  guideStep = index;
  const step = guideSteps[index];
  for (const pane of document.querySelectorAll('.main-pane')) {
    pane.classList.toggle('active', pane.id === 'main-' + step.pane);
  }
  for (const pane of document.querySelectorAll('.device-stage')) {
    pane.classList.toggle('active', pane.id === 'device-' + step.stage);
  }
  if (step.stage === 'configure') checkDependencies();
  if (step.stage === 'discover') renderCandidates();
  $('progressText').textContent = (index + 1) + ' / ' + guideSteps.length;
  $('stepProgress').value = index + 1;
  updateGuideActions();
  if (focus) {
    const pane = $(step.stage ? 'device-' + step.stage : 'main-' + step.pane);
    pane.querySelector('h2').focus({preventScroll: true});
    window.scrollTo(0, 0);
  }
}

function updateGuideActions() {
  const atFinish = guideStep === guideSteps.length - 1;
  const firstHandoff = atFinish && finishState === 'planned' && !isExistingPlant();
  const done = atFinish && finishState === 'applied';
  $('guideBack').hidden = !guideStep;
  $('guideBack').disabled = publishing;
  $('guideNext').hidden = firstHandoff || done;
  $('guideNext').disabled = publishing || !modelReady || !statusReady || loading || baseNeedsReload;
  const resume = guideStep === 0 && modelReady ? resumeStep() : 0;
  $('guideNext').textContent = atFinish ? publishLabel() : resume === 4 ? 'Einrichtung abschließen' :
    resume === 2 ? 'Entwurf fortsetzen' : guideSteps[guideStep].next;
  $('handoff').hidden = !firstHandoff;
  $('device-plant').inert = baseNeedsReload;
  const problem = modelReady ? plantProblem() : null;
  $('plantRequirement').textContent = problem?.message || '';
  $('plantRequirement').hidden = !problem;
  if (!atFinish || !modelReady) return;
  renderPlanReview();
  if (firstHandoff) {
    const restart = status.pv_manager_flow_ready === false;
    $('handoffRestart').hidden = !restart;
    $('handoffOpen').hidden = restart;
    $('handoffHint').textContent = restart
      ? 'Starte Home Assistant neu. Sobald die Integration verfügbar ist, kannst du den Setup-Plan in Home Assistant bestätigen.'
      : 'Öffne den PV Manager in Home Assistant und bestätige dort den vorbereiteten Setup-Plan.';
  }
  if (problem && !firstHandoff && !done) {
    $('guideNext').disabled = true;
    $('finishEffect').textContent = problem.message;
  }
}

function resumeStep() {
  if (finishState === 'planned') return 4;
  return ['draft', 'pending_setup'].includes(installationModel.source) ? 2 : 1;
}

function plantProblem() {
  const devices = Array.from(deviceState.values()).filter(device => device.profile);
  if (!isExistingPlant()) {
    if (!$('skip_inverters').checked && !devices.some(device => device.kind === 'inverter')) {
      return {kind: 'inverter', message: 'Wähle unter WR einen Wechselrichter für die Anlage aus.'};
    }
    if (!$('skip_batteries').checked && !devices.some(device => device.kind === 'battery')) {
      return {kind: 'battery', message: 'Wähle unter Speicher einen Batteriespeicher für die Anlage aus.'};
    }
  }
  const unresolved = devices.find(device => device.ha?.device_id?.startsWith('mm:'));
  return unresolved ? {kind: unresolved.kind, message: 'Entferne das nicht zugeordnete Modbus-Gerät und wähle es in der Geräteauswahl erneut.'} : null;
}

function publishLabel() {
  if (isExistingPlant()) return 'In Home Assistant übernehmen';
  return status.pv_manager_files ? 'Setup-Plan speichern' : 'PV Manager installieren und Plan speichern';
}

function navigateGuide(direction) {
  if (publishing || (direction > 0 && (!modelReady || !statusReady || baseNeedsReload))) return;
  if (direction > 0 && guideStep === guideSteps.length - 1) {
    finishSetup();
    return;
  }
  if (direction > 0 && guideSteps[guideStep].stage === 'plant') {
    const problem = plantProblem();
    if (problem) {
      activateDeviceCategory(problem.kind);
      document.querySelector('[data-device-category="' + problem.kind + '"]').focus();
      updateGuideActions();
      return;
    }
    try { assertSelectionReadable(selected()); }
    catch (error) { setDraftStatus('Geräteauswahl prüfen', 'invalid', error.message); return; }
  }
  showGuideStep(guideStep === 0 && direction > 0 ? resumeStep() : guideStep + direction);
}

function modelLoadedStatus() {
  const labels = {
    empty: 'Neue Anlage',
    pv_manager_config: 'Aktive Konfiguration geladen',
    pending_setup: 'Setup-Plan geladen',
    draft: 'Gespeicherten Entwurf geladen',
  };
  setDraftStatus(finishState === 'planned' ? 'Setup-Plan gespeichert' : labels[installationModel.source] || 'Anlage geladen');
}

function setupLoadError(error) {
  $('setupLoadError').className = 'msg error';
  $('setupLoadError').textContent = error.message;
  $('setupLoadError').hidden = false;
  $('systemRetry').hidden = false;
}

async function reloadSetupData() {
  if (modelReady) { await refreshAll(); return; }
  loading = true;
  $('setupLoadError').hidden = true;
  try {
    await loadCatalog();
    modelReady = true;
    finishState = installationModel.plan_ready ? 'planned' : '';
    modelLoadedStatus();
    loadExistingHaSuggestions();
  } catch (error) {
    modelReady = false;
    setupLoadError(error);
    setDraftStatus('Anlagendaten fehlen', 'invalid');
  } finally {
    loading = false;
    await refreshAll();
    updateGuideActions();
  }
}

function queueDraft() {
  if (loading || !modelReady || baseNeedsReload) return;
  ++revision;
  finishState = '';
  $('finalMsg').textContent = '';
  $('finalMsg').className = '';
  setDraftStatus('Ungespeicherte Änderungen', 'pending');
  clearTimeout(draftTimer);
  draftTimer = setTimeout(flushDraft, 350);
  updateGuideActions();
}

// Each request owns a snapshot of the row identities. If rows are edited,
// reordered or removed while it is in flight, do not attach IDs by DOM index.
function draftRows() {
  const rows = {};
  for (const [id, state] of deviceState) {
    if (!state.profile) continue;
    const key = TARGET_BY_KIND[state.kind];
    (rows[key] ||= []).push({id, profile: state.profile, wallbox: state.wallbox_id});
  }
  return rows;
}

function acceptDraftIdentity(result, rows) {
  for (const [key, group] of Object.entries(rows)) {
    group.forEach((sent, index) => {
      const state = deviceState.get(sent.id);
      const saved = result[key]?.[index];
      if (!saved || !state || state.profile !== sent.profile || saved.profile !== sent.profile) return;
      if (!state.id) state.id = saved.id;
      for (const field of ['mappings', 'ha', 'verification']) {
        if (state[field] == null && saved[field] != null) state[field] = saved[field];
      }
      if (state.wallbox_id === sent.wallbox && saved.wallbox_id) state.wallbox_id = saved.wallbox_id;
    });
  }
  if (result.base) installationModel.active.base = result.base;
  refreshVehicleWallboxSelectors();
}

async function writeDraftChanges() {
  while (savedRevision < revision) {
    const sentRevision = revision;
    try {
      const selection = selected();
      if (selection._selection_meta.row_count > selection._selection_meta.selected_count) {
        setDraftStatus('Geräteprofil fehlt', 'pending', 'Wähle für jede Gerätezeile ein Profil oder entferne die leere Zeile.');
        return false;
      }
      const payload = assertSelectionReadable(selection);
      const rows = draftRows();
      setDraftStatus('Entwurf wird gespeichert …', 'saving');
      const response = await api('/api/draft', 'POST', payload);
      if (!response.result) throw new Error('Speichern wurde nicht bestätigt.');
      acceptDraftIdentity(response.result, rows);
      savedRevision = sentRevision;
      if (savedRevision === revision) setDraftStatus('Entwurf gespeichert', 'saved');
    } catch (error) {
      if (sentRevision < revision) continue;
      setDraftStatus('Entwurf nicht gespeichert', 'error', error.message);
      if (error.message.includes('während der Bearbeitung geändert')) $('refreshBase').hidden = false;
      return false;
    }
  }
  return true;
}

function flushDraft() {
  clearTimeout(draftTimer);
  if (!draftFlight) {
    draftFlight = writeDraftChanges().finally(() => { draftFlight = null; });
  }
  return draftFlight;
}

function retryDraft() {
  if (!publishing && modelReady && !baseNeedsReload) flushDraft();
}

function labelForProfile(profile) {
  return catalog.find(item => item.profile_id === profile)?.display_name || profile;
}

function changedFields(item, previous) {
  const fields = new Set();
  if (item.profile !== previous.profile) fields.add('Geräteprofil');
  if ((item.name || labelForProfile(item.profile)) !== (previous.name || labelForProfile(previous.profile))) fields.add('Name');
  if ((item.wallbox_id || '') !== (previous.wallbox_id || '')) fields.add('Wallbox-Zuordnung');
  for (const field of ['host', 'port', 'unit']) {
    if (String(item.connection?.[field] ?? '') !== String(previous.connection?.[field] ?? '')) fields.add('Verbindung');
  }
  for (const key of Object.keys(item)) {
    if (String(previous[key] ?? '') === String(item[key] ?? '')) continue;
    if (key.startsWith('managed_') || key.startsWith('temperature_')) {
      if (String(batteryState(previous)[key] ?? '') !== String(item[key] ?? '')) fields.add('Speichereinstellungen');
    }
    if (key.startsWith('phase_switch_') && (item.phase_switch_enabled || previous.phase_switch_enabled || key in previous)) fields.add('Phasenumschaltung');
  }
  if (item.phase_switch_enabled && !previous.phase_switch_enabled) fields.add('Phasenumschaltung');
  return [...fields];
}

function renderPlanReview() {
  const selection = selected();
  const configured = installationModel.configured || {};
  const rows = [];
  for (const [kind, key] of Object.entries(TARGET_BY_KIND)) {
    const existing = configured[key] || [];
    const group = selection[key];
    for (const device of group) {
      const previous = existing.find(item => item.id && item.id === device.id);
      const changes = previous ? changedFields(device, previous) : [];
      const name = device.name || labelForProfile(device.profile);
      const labels = previous ? (changes.length ? ['Geändert', ...changes] : ['Vorhanden']) : ['Neu'];
      rows.push(reviewRow(KIND_LABELS[kind], name, labels));
    }
    for (const device of existing) {
      if (removedDeviceIds.has(device.id) && !group.some(item => item.id === device.id)) {
        rows.push(reviewRow(KIND_LABELS[kind], device.name || labelForProfile(device.profile), ['Wird entfernt']));
      }
    }
  }
  const forecast = selection.forecast_profile === 'none' ? 'Keine Prognose' : labelForProfile(selection.forecast_profile);
  $('planReview').innerHTML = '<strong data-pm-no-i18n>' + esc(selection.installation_name) + '</strong>' +
    (rows.length ? '<ul>' + rows.join('') + '</ul>' : '<p>Keine Geräte ausgewählt.</p>') +
    '<p><span>Prognosequelle</span> · <span>' + esc(forecast) + '</span></p>';
  $('finishEffect').textContent = isExistingPlant()
    ? 'Prüfe die Auswahl. Nach deiner Bestätigung übernimmt Home Assistant die Geräte und Einstellungen in die bestehende Anlage und lädt den PV Manager neu.'
    : status.pv_manager_files
      ? 'Speichere zuerst den Setup-Plan. Deine Anlage wird aktiv, wenn du den Plan im Einrichtungsdialog von Home Assistant bestätigst.'
      : 'Installiere die Integrationsdateien und speichere den Setup-Plan. Danach führt dich der Assistent zur Bestätigung in Home Assistant.';
}

function reviewRow(kind, name, labels) {
  return '<li><span data-pm-no-i18n>' + esc(name) + '</span> · <span>' + esc(kind) +
    '</span> · <span class="change-label">' + labels.map(label => '<span>' + esc(label) + '</span>').join(' · ') + '</span></li>';
}

function lockPublication(locked) {
  publishing = locked;
  $('setupPages').inert = locked;
  $('setupExperts').inert = locked;
  $('setupPages').setAttribute('aria-busy', String(locked));
  updateGuideActions();
}

// HA can acknowledge the config flow before its storage snapshot is refreshed.
// Use the submitted identities and settings when checking that editing can resume.
function showsAppliedSelection(configured, selection) {
  if (!configured?.base?.fingerprint || configured.installation_name !== selection.installation_name ||
      configured.forecast_profile !== selection.forecast_profile) return false;
  for (const key of Object.values(TARGET_BY_KIND)) {
    const active = configured[key] || [];
    if (active.some(item => selection.removed_device_ids.includes(item.id))) return false;
    for (const wanted of selection[key]) {
      const actual = active.find(item => item.id === wanted.id);
      if (!actual || actual.profile !== wanted.profile ||
          actual.name !== (wanted.name || labelForProfile(wanted.profile))) return false;
      if (changedFields(wanted, actual).length) return false;
    }
  }
  return true;
}

async function publishPlan(planOnly) {
  const target = planOnly ? 'fileActionMsg' : 'finalMsg';
  if (publishing) return;
  if (!modelReady || !statusReady || baseNeedsReload) {
    msg(target, 'Lade zuerst die aktuelle Anlage aus Home Assistant.', 'error');
    return;
  }
  const existing = isExistingPlant();
  const installFiles = !planOnly && !existing && !status.pv_manager_files;
  let installed = false;
  try {
    const problem = plantProblem();
    if (problem) throw new Error(problem.message);
    assertSelectionReadable(selected());
    if (!planOnly) {
      const question = existing
        ? 'Geprüfte Auswahl jetzt in die aktive PV-Manager-Konfiguration übernehmen? Home Assistant lädt die Integration anschließend neu.'
        : installFiles ? 'PV Manager installieren und den Setup-Plan für Home Assistant speichern?' : 'Setup-Plan für die Einrichtung in Home Assistant speichern?';
      if (!confirm(setupText(question))) return;
    }
    lockPublication(true);
    if (!(await flushDraft())) throw new Error('Prüfe den Speicherhinweis zum Entwurf und versuche es erneut.');
    const selection = assertSelectionReadable(selected());
    if (installFiles) {
      msg(target, 'Integrationsdateien werden installiert …');
      await api('/api/install/pv-manager', 'POST', {});
      installed = true;
      status.pv_manager_files = true;
    }
    if (planOnly || !existing) {
      msg(target, 'Setup-Plan wird gespeichert …');
      const answer = await api('/api/plan', 'POST', selection);
      if (!answer.result) throw new Error('Speichern wurde nicht bestätigt.');
      finishState = 'planned';
      setDraftStatus('Setup-Plan gespeichert', 'saved');
      msg(target, 'Setup-Plan gespeichert. Die Auswahl ist für Home Assistant vorbereitet.', 'success');
    } else {
      msg(target, 'Home Assistant übernimmt die Konfiguration …');
      const answer = await api('/api/plan/commit', 'POST', selection);
      if (!answer.result?.committed) throw new Error('Die aktive Anlage konnte nicht bestätigt werden. Lade den aktuellen Stand erneut.');
      finishState = 'applied';
      setDraftStatus('In Home Assistant übernommen', 'saved');
      msg(target, 'Home Assistant hat die Übernahme bestätigt. Der PV Manager lädt die Konfiguration neu.', 'success');
      // HA now has a new fingerprint. Rebuild from its live entry before
      // accepting any further edits against the former base.
      baseNeedsReload = true;
      let model;
      for (const delay of [0, 450, 1500, 3000]) {
        if (delay) await new Promise(resolve => setTimeout(resolve, delay));
        model = await api('/api/installation');
        if (showsAppliedSelection(model.configured, selection)) break;
      }
      if (!showsAppliedSelection(model.configured, selection)) throw new Error('Aktuelle Konfiguration erneut laden.');
      loading = true;
      try { displayInstallation({...model, active: model.configured, source: 'pv_manager_config'}); }
      finally { loading = false; }
      baseNeedsReload = false;
    }
    await refreshAll();
  } catch (error) {
    if (baseNeedsReload) {
      setDraftStatus('Übernahme bestätigt. Ansicht neu laden.', 'invalid', error.message);
      $('refreshBase').hidden = false;
    } else {
      const prefix = installed ? 'Integrationsdateien installiert. ' : '';
      msg(target, prefix + error.message, 'error');
    }
  } finally {
    if (publishing) lockPublication(false);
  }
}

function savePlan() { return publishPlan(true); }
function finishSetup() { return publishPlan(false); }

async function activateSavedPlan() {
  const button = $('handoffOpen');
  button.disabled = true;
  try {
    await api('/api/plan/activate','POST',{});
    finishState = 'applied';
    msg('finalMsg', setupText('Dashboard wird geprüft.'));
    for (let attempt = 0; attempt < 30; attempt++) {
      await refreshAll();
      if (status.dashboard_url) {
        msg('finalMsg', setupText('Einrichtung abgeschlossen.'), 'success');
        return;
      }
      await new Promise(resolve => setTimeout(resolve, 2000));
    }
    msg('finalMsg', setupText('Dashboard noch nicht bestätigt. Lade den Status erneut und prüfe Geräte & Dienste.'), 'warn');
  } catch (error) {
    msg('finalMsg', error.message, 'error');
  } finally { button.disabled = false; updateGuideActions(); }
}

async function restartForSetup() {
  if (!confirm(setupText('Home Assistant Core jetzt neu starten?'))) return;
  const btn = $('handoffRestart');
  btn.disabled = true;
  try {
    await api('/api/restart-core', 'POST', {});
    msg('finalMsg', 'Neustart angefordert. Warte auf Home Assistant …');
    for (let attempt = 0; attempt < 45; attempt++) {
      await new Promise(resolve => setTimeout(resolve, 2000));
      await refreshAll();
      if (statusReady && status.pv_manager_flow_ready === true) {
        msg('finalMsg', 'Home Assistant ist bereit. Öffne jetzt die Einrichtung.', 'success');
        return;
      }
    }
    msg('finalMsg', 'Home Assistant startet noch. Wähle anschließend „Status neu laden“.');
  } catch (error) { msg('finalMsg', error.message, 'error'); }
  finally { btn.disabled = false; updateGuideActions(); }
}

function showRepositoryChoice(cid, result) {
  const box = $(cid);
  const store = result.store === 'hacs' ? 'HACS' : 'Home Assistant Marketplace';
  box.replaceChildren();
  const heading = document.createElement('p');
  heading.textContent = store + ' · ' + setupText('Dieses Repository fehlt im Katalog.');
  const address = document.createElement('code');
  address.textContent = result.repository;
  address.setAttribute('data-pm-no-i18n', '');
  const actions = document.createElement('div');
  actions.className = 'actions';
  const accept = document.createElement('button');
  accept.type = 'button';
  accept.textContent = setupText('Repository hinzufügen und installieren');
  const cancel = document.createElement('button');
  cancel.type = 'button';
  cancel.className = 'secondary';
  cancel.textContent = setupText('Abbrechen');
  accept.addEventListener('click', () => installAndConfigure(cid, result.approval_key));
  cancel.addEventListener('click', () => msg(cid, setupText('Einrichtung für dieses Gerät angehalten.')));
  actions.append(accept, cancel);
  box.append(heading, address, actions);
}

async function installAndConfigure(cid, approval = '') {
  const context = depContexts[cid];
  if (!context || context.installing) return;
  context.installing = true;
  try {
    msg(cid, setupText('Prüfe/Installiere Integration…'));
    const body = {profile_id: context.profile_id};
    if (approval) body.repository_approval = approval;
    const {result} = await api('/api/setup/prepare', 'POST', body);
    if (depContexts[cid] !== context) return;
    if (result.action === 'confirm_repository') {
      showRepositoryChoice(cid, result);
      return;
    }
    if (result.restart_required) {
      if (!confirm(setupText('Integration installiert. Home Assistant jetzt neu starten und die Einrichtung fortsetzen?'))) {
        msg(cid, setupText('Dateien installiert. Starte Home Assistant später neu und öffne die Einrichtung erneut.'));
        return;
      }
      msg(cid, setupText('Integration installiert. Home Assistant wird für die Aktivierung neu gestartet…'));
      await api('/api/restart-core', 'POST', {});
      await waitForCore();
    } else if (result.manual_required && !result.ready) {
      msg(cid, result.message || setupText('Für dieses Profil ist keine automatisch installierbare Integration hinterlegt. Bitte Integration in HA konfigurieren.'), 'error');
      return;
    }
    await startConfigFlow(cid);
  } catch (error) {
    if ($(cid)) msg(cid, error.message, 'error');
  } finally {
    context.installing = false;
  }
}

function candidateSelected(item) {
  for (const device of deviceState.values()) {
    if (device.kind !== item.kind || device.profile !== item.profile_id) continue;
    if (item.device?.id && item.device.id === device.ha?.device_id) return true;
    const connection = device.connection;
    if (item.host && connection?.host === item.host &&
        Number(item.port ?? 502) === Number(connection.port ?? 502) &&
        Number(item.unit ?? 1) === Number(connection.unit ?? 1)) return true;
  }
  return false;
}

function candidateCard(item, title, description) {
  const card = document.createElement('div');
  card.className = 'candidate';
  const heading = document.createElement('strong');
  heading.textContent = title;
  if (item.device?.name) heading.setAttribute('data-pm-no-i18n', '');
  const line = document.createElement('small');
  line.textContent = description;
  const actions = document.createElement('div');
  actions.className = 'actions';
  const pick = document.createElement('button');
  pick.type = 'button';
  pick.className = 'secondary';
  pick.disabled = item.requires_registry_device || candidateSelected(item);
  pick.textContent = item.requires_registry_device ? 'Gerätezuordnung in Home Assistant prüfen' : pick.disabled ? 'Bereits ausgewählt' : 'Zur Anlage hinzufügen';
  pick.addEventListener('click', () => {
    if (item.requires_registry_device || candidateSelected(item) || publishing || !modelReady) return;
    const settings = {_origin: item.host ? 'network_discovery' : 'ha_registry'};
    if (item.host) {
      settings.connection = {host: item.host, port: item.port ?? 502, unit: item.unit ?? 1,
        selected_model: item.selected_model || item.details?.identity?.model_name || '', source: item.source || 'network_discovery'};
    }
    if (item.device?.id || item.device?.config_entry_id) {
      settings.ha = {device_id: item.device.id || null, config_entry_id: item.device.config_entry_id || null};
    }
    addRow(item.kind, item.profile_id, item.device?.name || '', settings);
    activateDeviceCategory(item.kind);
    renderCandidates();
    msg('pickMessage', 'Zur Auswahl hinzugefügt. Wähle weitere Geräte oder gehe weiter zur Anlage.', 'success');
  });
  actions.append(pick);
  if (item.requires_registry_device) {
    const retry = document.createElement('button');
    retry.type = 'button';
    retry.className = 'secondary';
    retry.textContent = 'HA-Geräte neu einlesen';
    retry.addEventListener('click', scanDevices);
    actions.append(retry);
  }
  card.append(heading, line, actions);
  return card;
}

function renderCandidates() {
  const cards = [];
  for (const item of lastRegistryCandidates) {
    const endpoint = item.modbus_endpoint;
    const address = endpoint?.host ? endpoint.host + ':' + endpoint.port + ' · Unit ' + endpoint.unit : '';
    cards.push(candidateCard(item, item.device?.name || item.display_name,
      [item.display_name, item.device?.manufacturer, item.device?.model, address].filter(Boolean).join(' · ')));
  }
  for (const item of lastNetworkCandidates) {
    cards.push(candidateCard(item, item.display_name, item.host + ':' + (item.port ?? 502) + ' · Unit ' + (item.unit ?? 1)));
  }
  $('candidates').replaceChildren(...cards);
  const uncertain = [];
  for (const endpoint of lastEndpointCandidates) {
    if (lastNetworkCandidates.some(item => item.host === endpoint.host && Number(item.port) === Number(endpoint.port))) continue;
    const panel = document.createElement('details');
    panel.className = 'expert-options';
    const heading = document.createElement('summary');
    heading.textContent = endpoint.host + ':' + endpoint.port + ' · ' + setupText('Gerätetyp bitte prüfen');
    panel.append(heading);
    for (const profile of (endpoint.compatible_profiles || []).slice(0, 8)) {
      panel.append(candidateCard({...profile, host: endpoint.host, port: endpoint.port},
        profile.display_name, 'Identität nicht bestätigt'));
    }
    uncertain.push(panel);
  }
  $('uncertainCandidates').replaceChildren(...uncertain);
}

// Setup guidance is advisory only: it never changes device settings or credentials.
const inverterGuideData = {
  "ids": [
    "huawei_luna2000_battery",
    "abb_aurora",
    "alphaess",
    "anker_x1",
    "apsystems",
    "autarco",
    "deye_sunsynk_sofar_kstar",
    "e3dc",
    "ecoflow",
    "enphase_envoy",
    "envertech_evt800",
    "fenecon_fems",
    "foxess",
    "fronius",
    "fronius_verto",
    "generic_ha_inverter",
    "givenergy",
    "goodwe",
    "goodwe_esa",
    "growatt",
    "hoymiles_hiflow",
    "huawei_solar",
    "hypontech",
    "imeon",
    "indevolt",
    "kostal_plenticore",
    "luxpower",
    "midea_hec2",
    "opendtu",
    "pvoutput",
    "rct_power",
    "saj",
    "senec",
    "sigenergy",
    "sma",
    "solaredge",
    "solaredge_local",
    "solaredge_modbus_multi",
    "solaredge_nexis",
    "solarlog",
    "solarman",
    "solax",
    "solax_modbus",
    "solis",
    "sonnen",
    "sungrow_sg_cx",
    "sungrow_sh",
    "tesla_powerwall",
    "victron_gx",
    "zeversolar"
  ],
  "special": {
    "huawei_solar": {
      "de": [
        "Öffne FusionSolar → Geräte-Inbetriebnahme und melde dich mit deinem autorisierten Installateurkonto an.",
        "Aktiviere die für dein Modell dokumentierte Modbus-TCP-Schnittstelle (bei RTU stattdessen den dokumentierten seriellen Anschluss). Beschränke den Zugriff, soweit möglich, auf Home Assistant im lokalen Netz.",
        "Wähle im Huawei-Solar-Einrichtungsdialog die tatsächliche Verbindungsart; gib Host, Port und Geräteadresse entsprechend der eigenen Anlage ein. Aktiviere erweiterte Berechtigungen nur, wenn die Batteriesteuerung benötigt wird."
      ],
      "en": [
        "Open FusionSolar → Device commissioning and sign in with your authorised installer account.",
        "Enable the Modbus TCP interface documented for your model (or use the documented serial connection for RTU). Where possible restrict access to Home Assistant on your local network.",
        "In Huawei Solar select the actual connection type and enter the installation's host, port and device address. Enable elevated permissions only if battery control is required."
      ],
      "url": "https://github.com/wlcrs/huawei_solar",
      "extra": "https://github.com/wlcrs/huawei_solar/wiki/connecting-to-the-inverter"
    },
    "huawei_luna2000_battery": {
      "de": [
        "Richte den zugehörigen SUN2000 über Huawei Solar ein. Verwende keine zweite Modbus-Verbindung für den Speicher.",
        "Prüfe in Home Assistant, ob SoC und Batterieleistung verfügbar sind. Aktiviere erweiterte Berechtigungen in Huawei Solar nur bei gewünschter Steuerung; prüfe die tatsächlich verfügbaren Dienste."
      ],
      "en": [
        "Set up the associated SUN2000 using Huawei Solar. Do not create a second Modbus connection for the battery.",
        "Check battery state of charge and power in Home Assistant. Enable elevated permissions in Huawei Solar only if control is needed; check the available services."
      ],
      "url": "https://github.com/wlcrs/huawei_solar"
    },
    "fronius": {
      "de": [
        "Öffne die lokale Weboberfläche des Wechselrichters. Bei GEN24: Kommunikation → Solar API → Kommunikation über Solar API aktivieren.",
        "Gib in der Fronius-Integration die lokale Adresse ein. Die Solar API liefert Messwerte; sie erlaubt keine aktive Regelung."
      ],
      "en": [
        "Open the inverter’s local web interface. On GEN24: Communication → Solar API → enable communication via Solar API.",
        "Enter the local address in the Fronius integration. Solar API provides measurements; it does not provide active control."
      ],
      "url": "https://www.home-assistant.io/integrations/fronius/",
      "extra": "https://manuals.fronius.com/html/4204260312/en-US.html"
    },
    "fronius_verto": {
      "de": [
        "Öffne die lokale Weboberfläche des Verto. Unter Kommunikation → Solar API die Kommunikation über Solar API aktivieren, sofern dieser Integrationsweg genutzt wird.",
        "Gib in der Fronius-Integration die lokale Adresse ein. Solar API liefert ausschließlich Messwerte."
      ],
      "en": [
        "Open the Verto local web interface. Under Communication → Solar API enable communication via Solar API when using this integration path.",
        "Enter the local address in the Fronius integration. Solar API is read-only."
      ],
      "url": "https://manuals.fronius.com/html/4204260531/en-US.html",
      "extra": "https://www.home-assistant.io/integrations/fronius/"
    },
    "goodwe": {
      "de": [
        "Prüfe den lokalen Zugriff in SolarGo oder PvMaster. Ermittle die IP-Adresse des Wechselrichters bzw. Kommunikationsmoduls.",
        "Falls die Verbindung scheitert: prüfe die Modbus-TCP-Option des Kommunikationsmoduls und die ARM-Firmware. Die HA-Integration unterstützt unter anderem Geräte mit UDP 8899.",
        "Gib die lokale Adresse im GoodWe-Einrichtungsdialog ein. Verfügbare Sensoren hängen vom Modell ab; aus Messwerten folgt keine Schreibberechtigung."
      ],
      "en": [
        "Check local access in SolarGo or PvMaster and identify the inverter or communications module IP address.",
        "If connection fails, check the dongle's Modbus TCP setting and ARM firmware. The HA integration supports devices listening on UDP 8899, among others.",
        "Enter the local address in the GoodWe setup dialog. Available sensors vary by model; readings do not imply write access."
      ],
      "url": "https://www.home-assistant.io/integrations/goodwe/"
    },
    "sma": {
      "de": [
        "Öffne die lokale Weboberfläche des SMA-Geräts und prüfe, ob dein Modell von der ausgewählten Integration unterstützt wird.",
        "Bei der normalen SMA-Solar-Integration die lokale Adresse und das autorisierte Benutzerkonto verwenden. EnnexOS-Geräte sind dort nicht allgemein unterstützt."
      ],
      "en": [
        "Open the local web interface and verify that the selected integration supports the SMA model.",
        "For the standard SMA Solar integration use the local address and an authorised account. EnnexOS devices are not generally supported by this integration."
      ],
      "url": "https://www.home-assistant.io/integrations/sma/"
    }
  },
  "base": {
    "de": [
      "Prüfe Modell, Firmware und bereits vorhandene Home-Assistant-Geräte. Verwende eine funktionierende Anbindung weiter.",
      "Wenn das Gerät noch nicht angebunden ist, wähle im Setup Assistant „Installieren & einrichten“ und folge dem Dialog der ausgewählten Integration. Trage nur die dort benötigten, an der Anlage überprüften Angaben ein.",
      "Kontrolliere danach in Home Assistant die Aktualität der PV-Leistung und gegebenenfalls Netzleistung, Speicherleistung und SoC. Steuerung erst nach bestätigter Unterstützung und sicherer Funktionsprüfung freigeben."
    ],
    "en": [
      "Check model, firmware and existing Home Assistant devices. Reuse a working connection.",
      "If the device is not connected yet, choose Install & configure in the Setup Assistant and follow the selected integration's dialog. Enter only the requested values verified for your installation.",
      "In Home Assistant check that PV power and, where applicable, grid power, battery power and state of charge are current. Enable control only after confirming support and safe operation."
    ]
  },
  "modbus": {
    "de": [
      "Öffne die für dein Modell dokumentierte lokale Geräteoberfläche und aktiviere ausschließlich die für die vorhandene Modbus-Manager-Vorlage erforderliche Schnittstelle.",
      "Ermittle Host bzw. serielle Verbindung, Port und Geräteadresse aus der realen Anlage. Verwende nur eine bereits verfügbare, zum Modell passende Vorlage; keine Register oder Standardwerte raten.",
      "Vermeide parallele Verbindungen, wenn das Gerät diese nicht unterstützt. Erst Messwerte prüfen, dann gegebenenfalls dokumentierte Steuerfunktionen."
    ],
    "en": [
      "Open the documented local device interface for your model and enable only the interface required by the existing Modbus Manager template.",
      "Obtain the actual host or serial connection, port and device address. Use only an existing template that matches the model; do not guess registers or defaults.",
      "Avoid parallel connections if the device does not support them. Check readings before any documented control functions."
    ]
  },
  "manual": {
    "de": [
      "Dieses Profil nutzt vorhandene Home-Assistant-Sensoren. Richte die passende externe Integration nach deren Dokumentation ein; das Profil selbst ist kein Gerätetreiber.",
      "Öffne anschließend Einstellungen → Geräte & Dienste und kontrolliere die Entitäten. Im PV Manager „HA-Geräte neu einlesen“ wählen bzw. die Entitäten zuordnen."
    ],
    "en": [
      "This profile uses existing Home Assistant sensors. Set up the appropriate external integration according to its documentation; the profile is not a device driver.",
      "Then open Settings → Devices & services and check the entities. In PV Manager re-read the HA devices or assign the entities."
    ]
  }
};
const inverterGuideManual = 'https://github.com/floriseibold-create/pv-manager-apps/blob/main/handbuch/wechselrichter-einrichtung.md';
function inverterSetupGuide(profile, useModbus) {
  if (profile.kind !== 'inverter' && profile.profile_id !== 'huawei_luna2000_battery') return null;
  const id = profile.profile_id;
  const known = inverterGuideData.ids.includes(id);
  const specific = !useModbus && Object.prototype.hasOwnProperty.call(inverterGuideData.special,id) ? inverterGuideData.special[id] : null;
  const method = profile.installation?.method;
  const isManual = !profile.installation?.domain || ['manual','existing'].includes(method);
  const info = useModbus ? inverterGuideData.modbus : specific || (isManual ? inverterGuideData.manual : inverterGuideData.base);
  const box = document.createElement('section');
  box.className = 'connection';
  box.setAttribute('data-pm-no-i18n','');
  box.dataset.inverterSetupGuide = '';
  for (const lang of ['de','en']) {
    const area = document.createElement('div');
    area.dataset.inverterGuideLang = lang;
    area.hidden = lang !== (globalThis.PVManagerI18n?.preferred() === 'de' ? 'de' : 'en');
    const heading = document.createElement('strong');
    heading.textContent = lang === 'de' ? 'Vorbereitung am Gerät' : 'Prepare the device';
    const notice = document.createElement('p');
    notice.textContent = specific
      ? (lang === 'de' ? 'Dokumentationsbasierte Hinweise; Modell und Firmware prüfen.' : 'Documentation-based guidance; verify model and firmware.')
      : (lang === 'de' ? 'Allgemeine Hilfe: Der genaue Menüpfad muss am Modell geprüft werden.' : 'General guidance: verify the exact menu path for your model.');
    const list = document.createElement('ol');
    for (const step of info[lang]) {
      const li = document.createElement('li');
      li.textContent = step;
      list.append(li);
    }
    const link = document.createElement('a');
    link.href = inverterGuideManual + '#' + (known ? id : 'generic-setup');
    link.target = '_blank';
    link.rel = 'noopener noreferrer';
    link.textContent = lang === 'de' ? 'Ausführliche Anleitung im Handbuch öffnen (neuer Tab)' : 'Open detailed manual (new tab)';
    area.append(heading, notice, list, link);
    box.append(area);
  }
  return box;
}
globalThis.addEventListener('pv-manager-language-changed', () => {
  const lang = globalThis.PVManagerI18n?.preferred() === 'de' ? 'de' : 'en';
  document.querySelectorAll('[data-inverter-guide-lang]').forEach(node => {
    node.hidden = node.dataset.inverterGuideLang !== lang;
  });
});

function checkDependencies() {
  const selection = selected();
  const devices = Object.entries(TARGET_BY_KIND).flatMap(([kind, key]) =>
    selection[key].map(item => ({...item, kindLabel: KIND_LABELS[kind]})));
  if (selection.forecast_profile !== 'none') {
    devices.push({profile: selection.forecast_profile, kindLabel: 'Prognose'});
  }
  depContexts = {};
  const cards = [];
  for (const item of devices) {
    const profile = catalog.find(candidate => candidate.profile_id === item.profile);
    if (!profile) continue;
    const backend = profile.backend || {};
    const installation = profile.installation || {};
    const useModbus = backend.type === 'modbus_manager' && String(backend.preferred) === 'true';
    const domain = useModbus ? backend.domain || 'modbus_manager' : installation.domain || '';
    const shared = useModbus && backend.sharedWithProfile;
    const linked = Boolean(item.ha?.device_id || item.ha?.config_entry_id || item.connection?.source === 'existing_modbus_manager' ||
      (item.kindLabel === 'Prognose' && (status.installed_domains || []).includes(domain)));
    const cid = 'dep' + (++depCounter);
    depContexts[cid] = {profile_id: item.profile, connection: item.connection || {}, domain};
    const card = document.createElement('div');
    card.className = 'candidate';
    const title = document.createElement('strong');
    title.textContent = item.name || profile.display_name;
    title.setAttribute('data-pm-no-i18n', '');
    card.append(title);
    const detail = document.createElement('small');
    detail.textContent = shared ? 'Über den zugehörigen Wechselrichter eingerichtet' :
      linked ? 'Zuordnung in Home Assistant vorhanden' : 'Anbindung prüfen';
    card.append(detail);
    if (!shared) {
      const controls = document.createElement(linked ? 'details' : 'div');
      if (linked) {
        controls.className = 'expert-options';
        const summary = document.createElement('summary');
        summary.textContent = 'Expertenansicht · Einrichtung öffnen';
        controls.append(summary);
      }
      const action = document.createElement('button');
      action.type = 'button';
      action.textContent = 'Installieren & einrichten';
      action.addEventListener('click', () => installAndConfigure(cid));
      const actions = document.createElement('div');
      actions.className = 'actions';
      actions.append(action);
      if (domain) {
        const open = document.createElement('button');
        open.type = 'button';
        open.className = 'secondary';
        open.textContent = 'In HA öffnen';
        open.addEventListener('click', () => openHaIntegration(domain));
        actions.append(open);
      }
      const output = document.createElement('div');
      output.id = cid;
      output.setAttribute('role', 'status');
      if (!linked) {
        const guide = inverterSetupGuide(profile, useModbus);
        if (guide) controls.append(guide);
      }
      controls.append(actions, output);
      card.append(controls);
    }
    const facts = [useModbus ? backend.template : installation.method, domain,
      item.connection?.host ? item.connection.host + ':' + (item.connection.port || 502) + ' · Unit ' + (item.connection.unit ?? 1) : ''].filter(Boolean);
    if (facts.length) {
      const technical = document.createElement('details');
      technical.className = 'expert-options';
      const summary = document.createElement('summary');
      summary.textContent = 'Verbindungsdetails';
      const desc = document.createElement('p');
      desc.textContent = facts.join(' · ');
      technical.append(summary, desc);
      card.append(technical);
    }
    cards.push(card);
  }
  $('dependencies').replaceChildren(...cards);
  $('depMsg').textContent = cards.length
    ? '„Installieren & einrichten“ startet die echte Einrichtung in Home Assistant. Vollständige Angaben können sofort übernommen werden.'
    : 'Keine Geräte ausgewählt.';
}
