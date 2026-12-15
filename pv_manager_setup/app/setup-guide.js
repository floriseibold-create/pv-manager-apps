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
      "extra": "https://github.com/wlcrs/huawei_solar/wiki"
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
      "url": "https://www.home-assistant.io/integrations/fronius/"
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
      "url": "https://www.home-assistant.io/integrations/fronius/"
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
    },
    "abb_aurora": {
      "de": [
        "Lass den dokumentierten RS485-Anschluss des Aurora-Wechselrichters mit einem geeigneten USB-RS485-Adapter verbinden. Die HA-Integration unterstützt hier keinen TCP/IP-Zugang.",
        "Bei Tageslicht in HA Einstellungen → Geräte & Dienste → Integration hinzufügen → Aurora ABB PowerOne Solar PV. Seriellen Anschluss und tatsächliche Geräteadresse wählen (häufig 2).",
        "PV-Leistung prüfen; nachts kann das Gerät nicht erreichbar sein."
      ],
      "en": [
        "Have the documented Aurora RS485 connection attached via a suitable USB-RS485 adapter. This HA integration does not support TCP/IP access.",
        "During daylight go to HA Settings → Devices & services → Add integration → Aurora ABB PowerOne Solar PV. Select the serial port and actual device address (often 2).",
        "Check PV power; the inverter may be unavailable at night."
      ],
      "url": "https://www.home-assistant.io/integrations/aurora_abb_powerone/",
      "limited": false
    },
    "alphaess": {
      "de": [
        "Melde dich im AlphaESS Open API Portal an und registriere deine eigene Anlage für den Entwicklerzugang.",
        "Übernimm AppID und AppSecret ausschließlich in den Einrichtungsdialog der passenden AlphaESS-Integration. Nicht im PV Manager oder im Handbuch speichern.",
        "Prüfe Anlagenzuordnung und Aktualität der Cloud-Messwerte; daraus folgt keine lokale Schreibberechtigung."
      ],
      "en": [
        "Sign in to the AlphaESS Open API portal and register your own system for developer access.",
        "Enter the AppID and AppSecret only in the matching AlphaESS integration's setup dialog, not in PV Manager or the manual.",
        "Check the site assignment and freshness of cloud readings; these do not imply local write access."
      ],
      "url": "https://github.com/CharlesGillanders/homeassistant-alphaESS",
      "extra": "https://open.alphaess.com/",
      "limited": false
    },
    "apsystems": {
      "de": [
        "Dieses Profil nennt ECU; die HA-Core-Integration APsystems ist für EZ1 dokumentiert. Prüfe zuerst das genaue Modell; verwende für ein ECU dessen passende vorhandene Integration.",
        "Nur für EZ1: per Bluetooth in der APsystems-App verbinden → Settings → Local Mode → Enable Local Mode → Continuously. Bei fehlendem Menü die Dokumentation beachten; keine bestehende Cloud-Verbindung ungeprüft entfernen.",
        "In HA APsystems hinzufügen; Leistung prüfen. Bei älteren EZ1 die dokumentierte Begrenzung der Schreibfrequenz beachten."
      ],
      "en": [
        "This profile names ECU; the HA core APsystems integration documents EZ1. Check the exact model first; use an appropriate existing integration for an ECU.",
        "EZ1 only: connect via Bluetooth in the APsystems app → Settings → Local Mode → Enable Local Mode → Continuously. If the menu is missing, follow the documentation; do not remove a working cloud connection without checking.",
        "Add APsystems in HA and verify power. Observe documented write-frequency limits for older EZ1 units."
      ],
      "url": "https://www.home-assistant.io/integrations/apsystems/",
      "limited": true
    },
    "autarco": {
      "de": [
        "Prüfe zuerst, ob die Anlage im eigenen Autarco-Konto angezeigt wird.",
        "In HA die Autarco-Integration hinzufügen und dem Cloud-Anmeldedialog folgen. Keine lokale Modbus-Freigabe für diesen Cloud-Pfad nötig.",
        "Die richtige Anlage und Zeitstempel der Leistung prüfen."
      ],
      "en": [
        "Check that your system is visible in your Autarco account.",
        "Add Autarco in HA and follow its cloud setup dialog. No local Modbus enablement is required for this cloud path.",
        "Verify the correct site and power timestamps."
      ],
      "url": "https://www.home-assistant.io/integrations/autarco/",
      "limited": false
    },
    "e3dc": {
      "de": [
        "Prüfe, ob dein Hauskraftwerk das in der gewählten HA-Integration dokumentierte Protokoll unterstützt. Die HA-Core-Integration E3/DC unterstützt keine ausschließlich über RSCP erreichbaren Anlagen.",
        "Für die Core-Integration den dokumentierten E3/DC-Modbus-Protokollmodus am eigenen Gerät prüfen und im HA-Dialog die lokale Adresse eintragen. Bestehende RSCP-Anbindungen nicht umstellen, sondern weiterverwenden.",
        "Für RSCP die Dokumentation der tatsächlich installierten Integration verwenden; Sensoren und Steuerung getrennt prüfen."
      ],
      "en": [
        "Check that your system supports the protocol documented for the selected HA integration. The HA core E3/DC integration does not support RSCP-only systems.",
        "For the core integration, verify the documented E3/DC Modbus protocol mode on the device and enter its local address in HA. Keep any working RSCP connection instead of switching protocols.",
        "For RSCP use the installed integration's documentation; verify readings and control separately."
      ],
      "url": "https://www.home-assistant.io/integrations/e3dc/",
      "extra": "https://github.com/volkerrichert/home-assistant-e3dc",
      "limited": false
    },
    "enphase_envoy": {
      "de": [
        "Prüfe, ob das IQ Gateway/Envoy im lokalen Netz erreichbar ist. IP-Adresse aus der Router-Geräteliste ermitteln.",
        "In HA Einstellungen → Geräte & Dienste → Enphase Envoy hinzufügen. Je nach Firmware die angeforderten Enlighten-Zugangsdaten oder ein gültiges Token im HA-Dialog eingeben.",
        "Bei manueller Token-Eingabe Ablaufdatum beachten; unter Integration → Neu konfigurieren aktualisieren. PV-Leistung am richtigen Gateway prüfen."
      ],
      "en": [
        "Check that the IQ Gateway/Envoy is reachable on your local network; obtain its address from the router.",
        "Add Enphase Envoy under HA Settings → Devices & services. Depending on firmware, enter the requested Enlighten credentials or valid token in the HA dialog.",
        "For manual tokens, track expiry and renew via the integration's Reconfigure action. Check PV power on the correct gateway."
      ],
      "url": "https://www.home-assistant.io/integrations/enphase_envoy/",
      "limited": false
    },
    "envertech_evt800": {
      "de": [
        "Bei Tageslicht den EVT800 per WLAN ins lokale Netz bringen; seine IP-Adresse im Router ablesen.",
        "Lokale Geräte-Weboberfläche öffnen, autorisiert anmelden → Other settings → Protocol → TCP server.",
        "In HA Envertech EVT800 hinzufügen, IP, tatsächlichen TCP-Port (dokumentierter Standard 14889) und TCP server auswählen. Leistung prüfen."
      ],
      "en": [
        "During daylight connect the EVT800 to local Wi-Fi and find its IP address in the router.",
        "Open its local web UI, sign in as authorised → Other settings → Protocol → TCP server.",
        "Add Envertech EVT800 in HA, enter IP and actual TCP port (documented default 14889), select TCP server, and check power."
      ],
      "url": "https://www.home-assistant.io/integrations/envertech_evt800/",
      "limited": false
    },
    "fenecon_fems": {
      "de": [
        "Im FEMS-Online-Monitoring die vorhandenen FEMS-Apps prüfen; für die REST/JSON-Anbindung muss die passende lesende Schnittstelle verfügbar sein.",
        "Lokale FEMS-Adresse ermitteln und gemäß der installierten FEMS-Integration konfigurieren. Nutzt diese Modbus statt REST, gilt die dazugehörige FEMS-App-Dokumentation.",
        "Schreibzugriff ist eine separate Funktion; nur bei vorhandener Freigabe und dokumentierter Unterstützung konfigurieren."
      ],
      "en": [
        "Check installed FEMS apps in FEMS online monitoring; REST/JSON access requires the appropriate read interface.",
        "Identify the local FEMS address and configure the installed FEMS integration. If it uses Modbus instead of REST, use the corresponding FEMS app documentation.",
        "Write access is separate; configure it only if enabled and documented."
      ],
      "url": "https://docs.fenecon.de/fems/fems-app/interfaces/App_REST-JSON_read_access.html",
      "extra": "https://docs.fenecon.de/fems/fems-app/App_ModbusTCP_read_access.html",
      "limited": false
    },
    "foxess": {
      "de": [
        "Prüfe die genaue FoxESS-Baureihe und den vom Integrationsprojekt unterstützten Anschluss (RS485-Adapter oder dokumentierter Netzwerkadapter). Ein beliebiger WLAN-Dongle ist kein garantierter Modbus-Zugang.",
        "In HA die vorhandene FoxESS-Modbus-Integration öffnen bzw. nach ihrer Anleitung installieren. Verbindungstyp, Adresse und Modell passend zum tatsächlich genutzten Adapter auswählen.",
        "Messwerte prüfen; Schreibzugriff nur bei nachgewiesener Modellunterstützung freigeben."
      ],
      "en": [
        "Check the exact FoxESS series and the integration's supported connection (RS485 adapter or documented network adapter). An arbitrary Wi-Fi dongle is not necessarily a Modbus endpoint.",
        "Open the existing FoxESS Modbus integration or install it according to its instructions. Select connection type, address and model matching the actual adapter.",
        "Verify readings; enable writes only for confirmed supported hardware."
      ],
      "url": "https://github.com/nathanmarlor/foxess_modbus",
      "limited": false
    },
    "givenergy": {
      "de": [
        "Wechselrichter im lokalen Netzwerk erreichbar machen und IP/Hostname aus dem Router ablesen.",
        "In HA GivEnergy Local hinzufügen; laut Projektdokumentation ist TCP 8899 erreichbar zu halten. Tatsächlichen Port prüfen.",
        "Messwerte und verfügbare Ladefunktionen prüfen, ohne parallel eine konkurrierende Steuerung zu betreiben."
      ],
      "en": [
        "Make the inverter reachable on the local network and obtain its IP/hostname from the router.",
        "Add GivEnergy Local in HA; the project documents TCP 8899. Verify the actual port.",
        "Check readings and available charging functions without running a competing controller."
      ],
      "url": "https://github.com/cdpuk/givenergy-local",
      "limited": false
    },
    "growatt": {
      "de": [
        "Für Growatt Server zuerst im eigenen ShinePhone/ShineServer-Konto prüfen, ob die Anlage online ist.",
        "Growatt in HA hinzufügen und den jeweils angebotenen Anmeldeweg verwenden. Nur die zum eigenen Konto passende Region wählen.",
        "Wird stattdessen der Modbus Manager ausgewählt, muss das exakte MIN/MOD/MAX-Modell samt Kommunikationsadapter zur vorhandenen Vorlage passen. Cloud-Zugang ist keine lokale Modbus-Freigabe."
      ],
      "en": [
        "For Growatt Server, first check that the system is online in your ShinePhone/ShineServer account.",
        "Add Growatt in HA and use the offered authentication method and correct account region.",
        "If Modbus Manager is selected instead, the exact MIN/MOD/MAX model and communications adapter must match an existing template. Cloud access does not enable local Modbus."
      ],
      "url": "https://www.home-assistant.io/integrations/growatt_server/",
      "limited": false
    },
    "hoymiles_hiflow": {
      "de": [
        "Prüfe die HMS-*-WB/HiFlow-Modellkompatibilität und ob HA Bluetooth-Empfang am Wechselrichter hat; gegebenenfalls einen unterstützten Bluetooth-Proxy verwenden.",
        "HiFlow BLE nach Projektdokumentation hinzufügen und das tatsächlich gefundene Gerät auswählen. Keine OpenDTU- oder Modbus-IP für diesen Bluetooth-Pfad eingeben.",
        "Live-Leistung bei Tageslicht prüfen."
      ],
      "en": [
        "Check HMS-*-WB/HiFlow model compatibility and HA Bluetooth coverage; use a supported Bluetooth proxy if required.",
        "Add HiFlow BLE as documented and select the discovered device. Do not enter an OpenDTU or Modbus IP for this Bluetooth path.",
        "Verify live power in daylight."
      ],
      "url": "https://github.com/TheTiEr/ha-hiflow-ble",
      "limited": false
    },
    "hypontech": {
      "de": [
        "Prüfe, ob deine Anlage im Hypontech-Cloud-Konto online ist.",
        "In HA Hypontech Cloud hinzufügen und dem Anbieter-Anmeldedialog folgen. Diese Anbindung erfordert keine lokale Modbus-Freigabe.",
        "Anlagenzuordnung und Messwertalter prüfen; Cloud-Messwerte nicht ungeprüft für schnelle Regelung verwenden."
      ],
      "en": [
        "Check that your system is online in your Hypontech Cloud account.",
        "Add Hypontech Cloud in HA and follow the provider login dialog. This connection does not require local Modbus enablement.",
        "Verify site assignment and data age; do not use cloud readings for fast control without validation."
      ],
      "url": "https://www.home-assistant.io/integrations/hypontech/",
      "limited": false
    },
    "imeon": {
      "de": [
        "IMEON lokal ins Netzwerk bringen. OS One muss laut HA-Dokumentation mindestens Version 1.8.1.4 sein.",
        "In OS One → Applications → ModuleAPI → Activate wählen (Aktivierungsschaltfläche beim Modul).",
        "In HA den erkannten Imeon Inverter übernehmen oder manuell hinzufügen. Messwerte für PV und Speicher prüfen."
      ],
      "en": [
        "Connect IMEON to your local network. HA documentation requires OS One 1.8.1.4 or later.",
        "In OS One → Applications → ModuleAPI → Activate (activation control on the module).",
        "Use the discovered Imeon Inverter in HA or add it manually. Check PV and battery readings."
      ],
      "url": "https://www.home-assistant.io/integrations/imeon_inverter/",
      "limited": false
    },
    "indevolt": {
      "de": [
        "Im eigenen Indevolt-System prüfen, welches Leistungsmodul und welche Batteriepakete installiert sind; Geräte entsprechend der Herstellerdokumentation ins Netzwerk bringen.",
        "Die passende Indevolt-Integration in HA hinzufügen (Core oder Herstellerpaket je nach HA-Version und Modell); den angezeigten Geräteeinrichtungsdialog vollständig abschließen.",
        "Geräteanzahl und Leistungswerte prüfen; Steuerung nur für das tatsächlich unterstützte Gerätemodell aktivieren."
      ],
      "en": [
        "Identify the installed Indevolt power module and battery packs; connect devices as described by the manufacturer.",
        "Add the matching Indevolt integration in HA (core or vendor package depending on HA version and model), and complete its device setup dialog.",
        "Verify device count and power readings; enable control only for the supported model."
      ],
      "url": "https://docs.indevolt.com/docs/hardware/open-data/home-assistant/",
      "extra": "https://www.home-assistant.io/integrations/indevolt/",
      "limited": false
    },
    "kostal_plenticore": {
      "de": [
        "Lokale IP im Router ermitteln und den PLENTICORE-Webserver im Browser öffnen. Prüfe den Zugang mit deinem autorisierten Benutzerkonto.",
        "In HA Kostal Plenticore hinzufügen: IP und Webserver-Passwort eingeben. Installateurzugang erfordert laut HA-Dokumentation Master Key als Passwort und Service Code; nur wenn benötigt und autorisiert.",
        "Für externe Batteriesteuerung ausschließlich die zum Modell passende KOSTAL-Anleitung und den tatsächlich gewählten Steuerpfad verwenden. Standardintegration und Modbus sind nicht automatisch dasselbe."
      ],
      "en": [
        "Find the local IP in the router and open the PLENTICORE web server. Verify access with your authorised account.",
        "Add Kostal Plenticore in HA: enter IP and web UI password. Installer access requires the master key as password and service code according to HA documentation; only when required and authorised.",
        "For external battery control follow the model-specific KOSTAL manual and selected control path. The standard integration and Modbus are not automatically the same."
      ],
      "url": "https://www.home-assistant.io/integrations/kostal_plenticore/",
      "extra": "https://documents.kostal.com/Interconnection-and-setup-of-several-KOSTAL-inverters/202308/en-GB/368191371.html",
      "limited": false
    },
    "luxpower": {
      "de": [
        "Prüfe, ob der verwendete LuxPower-Dongle von deiner vorhandenen Integration unterstützt wird und im selben erreichbaren LAN ist.",
        "IP-Adresse des Dongles und die erforderlichen Seriennummern am Gerät ablesen; nur im passenden LuxPower-Integrationsdialog eintragen. Port nach dessen Dokumentation (bei diesem Projekt 8000).",
        "Die genaue Integrationsvariante prüfen; keine zweite Verbindung zu einem bereits angebundenen Dongle aufbauen."
      ],
      "en": [
        "Check that the LuxPower dongle is supported by your existing integration and reachable on the LAN.",
        "Read the dongle IP and required serial numbers; enter them only in the matching LuxPower integration. Use its documented port (8000 for this project).",
        "Verify the exact integration variant; do not establish a second connection to a working dongle."
      ],
      "url": "https://github.com/ant0nkr/luxpower-ha-integration",
      "limited": true
    },
    "opendtu": {
      "de": [
        "Im lokalen OpenDTU-Webinterface prüfen, ob alle Wechselrichter erkannt werden.",
        "Wenn die bestehende Anbindung MQTT verwendet: Settings → MQTT; Broker, Zugang und Home Assistant MQTT Auto Discovery passend zum eigenen Broker konfigurieren. In HA MQTT einrichten.",
        "Bei einer vorhandenen OpenDTU-Integration deren eigenen Dialog nutzen. PV-Leistung pro Wechselrichter und Summenbildung kontrollieren."
      ],
      "en": [
        "Check that all inverters appear in the local OpenDTU web interface.",
        "If the existing connection uses MQTT: Settings → MQTT; configure broker, credentials and Home Assistant MQTT Auto Discovery for your broker. Set up MQTT in HA.",
        "For an existing OpenDTU integration use its own dialog. Check individual inverter power and avoid duplicate totals."
      ],
      "url": "https://www.opendtu.solar/firmware/configuration/mqtt_settings/",
      "extra": "https://www.home-assistant.io/integrations/mqtt/",
      "limited": false
    },
    "pvoutput": {
      "de": [
        "Im eigenen PVOutput-Konto das passende registrierte System und den API-Zugang prüfen.",
        "PVOutput gemäß der HA-Dokumentation mit System-ID und den erforderlichen API-Daten einrichten. Hier werden Portalwerte abgefragt, kein lokaler Wechselrichter gesteuert.",
        "Zeitstempel und Zeitzone prüfen; nicht als ungeprüfte Echtzeitregelungsquelle verwenden."
      ],
      "en": [
        "Check the registered system and API access in your own PVOutput account.",
        "Configure PVOutput according to HA documentation using the system ID and required API credentials. This reads portal data; it does not control a local inverter.",
        "Verify timestamps and time zone; do not use as an unverified real-time control source."
      ],
      "url": "https://www.home-assistant.io/integrations/pvoutput/",
      "limited": false
    },
    "rct_power": {
      "de": [
        "RCT-Wechselrichter mit dem lokalen Netz verbinden und seine IP im Router prüfen.",
        "RCT Power in HA hinzufügen: Host und tatsächlichen API-Port eintragen (Projektdokumentation nennt 8899 als Standard).",
        "Leistung, Netz und Speicherwerte kontrollieren; Steuerbefehle nur nutzen, wenn sie in der vorhandenen Integration unterstützt werden."
      ],
      "en": [
        "Connect the RCT inverter to your local network and find its IP in the router.",
        "Add RCT Power in HA: enter host and actual API port (project documentation gives 8899 as default).",
        "Check PV, grid and battery readings; use control commands only when supported by the installed integration."
      ],
      "url": "https://github.com/weltenwort/home-assistant-rct-power-integration",
      "limited": false
    },
    "saj": {
      "de": [
        "Prüfe, ob der SAJ-Wechselrichter bzw. Datenlogger eine von der SAJ-HA-Integration unterstützte lokale Weboberfläche besitzt.",
        "Lokale IP im Router ablesen; SAJ entsprechend der HA-Dokumentation mit dieser Adresse konfigurieren. Cloud-Varianten nicht mit dem lokalen SAJ-Pfad verwechseln.",
        "Die lokalen Leistungssensoren prüfen; dieser Pfad ist als Messwertquelle dokumentiert."
      ],
      "en": [
        "Check whether the SAJ inverter or logger exposes a local web interface supported by the SAJ HA integration.",
        "Find the local IP in the router; configure SAJ with this address according to HA documentation. Do not confuse cloud variants with the local SAJ path.",
        "Check local power sensors; this path is documented for readings."
      ],
      "url": "https://www.home-assistant.io/integrations/saj/",
      "limited": false
    },
    "senec": {
      "de": [
        "Prüfe die SENEC.Home-Baureihe und Firmware sowie die lokale IP-Adresse. Der Setup Assistant nutzt die verlinkte SENEC-Integration.",
        "In HA den SENEC-Dialog öffnen; für ein lokales System die Adresse des Speichers bzw. Wechselrichters und den passenden Gerätetyp wählen. Bei Bedarf dokumentierte zusätzliche Anbieteranmeldung nutzen.",
        "Zuerst Messwerte prüfen. Sicherheitsbedingte Herstellersperren niemals umgehen; Steuerfunktionen sind modell- und firmwareabhängig."
      ],
      "en": [
        "Check SENEC.Home series, firmware and local IP address. Setup Assistant uses the linked SENEC integration.",
        "Open the SENEC dialog in HA; for a local system enter the storage/inverter address and matching device type. Use the documented additional provider login if required.",
        "Check readings first. Never bypass manufacturer safety restrictions; control depends on model and firmware."
      ],
      "url": "https://github.com/marq24/ha-senec-v3",
      "limited": false
    },
    "sigenergy": {
      "de": [
        "Für lokale Sigen-Anbindungen muss der Modbus-TCP-Server am passenden Sigen-Gerät in mySigen freigegeben sein; wenn die Option fehlt, den Installateur kontaktieren.",
        "Lokale IP des dokumentierten Endpunkts ermitteln. Prüfe die Domain der tatsächlich installierten Sigenergy-Integration; die verlinkte Dokumentation kann einen anderen Domainnamen verwenden.",
        "Integration nach deren Anleitung konfigurieren. Lesemodus beibehalten, bis Schreibfunktionen und sichere Betriebsgrenzen verifiziert sind."
      ],
      "en": [
        "Local Sigen connections require the Modbus TCP server on the appropriate device to be enabled in mySigen; contact the installer if the option is unavailable.",
        "Identify the documented endpoint's local IP. Verify the installed Sigenergy integration domain; the linked project may use a different domain name.",
        "Configure according to that integration's instructions. Keep read-only mode until write functions and safe operating limits are verified."
      ],
      "url": "https://github.com/TypQxQ/Sigenergy-Home-Assistant-Integration",
      "limited": true
    },
    "solaredge": {
      "de": [
        "Prüfe, ob deine Anlage im SolarEdge-Monitoringportal online ist.",
        "SolarEdge in HA hinzufügen und den aktuell angezeigten Anmeldeweg der Core-Integration nutzen; nicht pauschal einen alten API-Key voraussetzen.",
        "Richtige Anlage und Aktualität der Cloud-Daten prüfen. Dieser Pfad benötigt keine lokale Modbus-Freigabe."
      ],
      "en": [
        "Check that your system is online in the SolarEdge monitoring portal.",
        "Add SolarEdge in HA and use the core integration's current authentication flow; do not assume an old API key is always required.",
        "Verify the correct site and freshness of cloud data. This path does not require local Modbus enablement."
      ],
      "url": "https://www.home-assistant.io/integrations/solaredge/",
      "limited": false
    },
    "solaredge_local": {
      "de": [
        "Prüfe zuerst, welches Protokoll deine bereits installierte SolarEdge-Local-Integration verwendet. Der Profilname allein beweist keine Modbus-Kompatibilität.",
        "Nur bei einer dokumentiert passenden lokalen SolarEdge-Modbus-Anbindung: SetApp → Site Communication → Modbus TCP aktivieren. Bei älteren Displaygeräten den entsprechenden Herstellerpfad verwenden.",
        "IP, tatsächlich eingestellten Port und Geräte-ID auslesen und in der gewählten lokalen Integration eintragen. Nur einen Client verwenden, wenn der Wechselrichter darauf beschränkt ist.",
        "Bei bestehender Verbindung nichts ändern. Daten und unterstützte Steuerfunktionen getrennt prüfen."
      ],
      "en": [
        "First identify the protocol used by your installed SolarEdge Local integration. The profile name alone does not establish Modbus compatibility.",
        "For a documented compatible local SolarEdge Modbus connection only: SetApp → Site Communication → enable Modbus TCP. For older display models follow the corresponding vendor instructions.",
        "Read the actual IP, port and device ID and enter them in the selected local integration. Use a single client if the inverter has that restriction.",
        "Keep working connections unchanged. Verify readings and supported control functions separately."
      ],
      "url": "https://www.home-assistant.io/integrations/solaredge_modbus/",
      "limited": true
    },
    "solaredge_modbus_multi": {
      "de": [
        "Nur bei einer dokumentiert passenden lokalen SolarEdge-Modbus-Anbindung: SetApp → Site Communication → Modbus TCP aktivieren. Bei älteren Displaygeräten den entsprechenden Herstellerpfad verwenden.",
        "IP, tatsächlich eingestellten Port und Geräte-ID auslesen und in der gewählten lokalen Integration eintragen. Nur einen Client verwenden, wenn der Wechselrichter darauf beschränkt ist.",
        "Bei bestehender Verbindung nichts ändern. Daten und unterstützte Steuerfunktionen getrennt prüfen."
      ],
      "en": [
        "For a documented compatible local SolarEdge Modbus connection only: SetApp → Site Communication → enable Modbus TCP. For older display models follow the corresponding vendor instructions.",
        "Read the actual IP, port and device ID and enter them in the selected local integration. Use a single client if the inverter has that restriction.",
        "Keep working connections unchanged. Verify readings and supported control functions separately."
      ],
      "url": "https://github.com/WillCodeForCats/solaredge-modbus-multi",
      "extra": "https://www.home-assistant.io/integrations/solaredge_modbus/",
      "limited": false
    },
    "solarlog": {
      "de": [
        "Prüfe, ob der Solar-Log-Datenlogger im lokalen Netz erreichbar ist und die vom HA-Projekt unterstützte lokale Daten-Schnittstelle anbietet.",
        "Lokale IP ermitteln; in HA Solar-Log entsprechend der dortigen Konfigurationsanleitung hinzufügen.",
        "Prüfe, ob die gelieferten Werte einzelne Wechselrichter oder die gesamte Anlage darstellen; keine Summen doppelt erfassen."
      ],
      "en": [
        "Check that the Solar-Log data logger is reachable and exposes the local data interface supported by HA.",
        "Identify its local IP and add Solar-Log according to HA configuration instructions.",
        "Check whether readings represent individual inverters or the whole system; do not count totals twice."
      ],
      "url": "https://www.home-assistant.io/integrations/solarlog/",
      "limited": false
    },
    "solarman": {
      "de": [
        "Prüfe am Datenlogger, ob es sich um eine von deiner Solarman-Integration unterstützte Variante handelt. Der Logger und nicht zwingend der Wechselrichter ist der Netzwerk-Endpunkt.",
        "IP-Adresse und Logger-Seriennummer aus Router und Geräteetikett ermitteln. In der passenden Solarman-Integration das exakte Geräteprofil wählen; der Port ist implementationsabhängig (klassischer Logger häufig 8899).",
        "PV-, Netz- und Speicherwerte mit der Originalanzeige vergleichen. Keine fremden Registerprofile oder Schreibfunktionen ausprobieren."
      ],
      "en": [
        "Check whether your data logger variant is supported by the installed Solarman integration. The logger, not necessarily the inverter, is the network endpoint.",
        "Obtain IP and logger serial from the router and label. Select the exact device profile in the matching Solarman integration; port varies by implementation (classic logger often 8899).",
        "Compare PV, grid and battery data with the original display. Do not try unrelated register profiles or write functions."
      ],
      "url": "https://github.com/StephanJoubert/home_assistant_solarman",
      "limited": false
    },
    "deye_sunsynk_sofar_kstar": {
      "de": [
        "Deye, Sunsynk, Sofar und KSTAR sind unterschiedliche Gerätefamilien. Prüfe das exakte Modell und den Solarman-kompatiblen Logger.",
        "Prüfe am Datenlogger, ob es sich um eine von deiner Solarman-Integration unterstützte Variante handelt. Der Logger und nicht zwingend der Wechselrichter ist der Netzwerk-Endpunkt.",
        "IP-Adresse und Logger-Seriennummer aus Router und Geräteetikett ermitteln. In der passenden Solarman-Integration das exakte Geräteprofil wählen; der Port ist implementationsabhängig (klassischer Logger häufig 8899).",
        "PV-, Netz- und Speicherwerte mit der Originalanzeige vergleichen. Keine fremden Registerprofile oder Schreibfunktionen ausprobieren."
      ],
      "en": [
        "Deye, Sunsynk, Sofar and KSTAR are different device families. Check the exact model and compatible Solarman logger.",
        "Check whether your data logger variant is supported by the installed Solarman integration. The logger, not necessarily the inverter, is the network endpoint.",
        "Obtain IP and logger serial from the router and label. Select the exact device profile in the matching Solarman integration; port varies by implementation (classic logger often 8899).",
        "Compare PV, grid and battery data with the original display. Do not try unrelated register profiles or write functions."
      ],
      "url": "https://github.com/StephanJoubert/home_assistant_solarman",
      "limited": true
    },
    "solax": {
      "de": [
        "Prüfe die vom HA-Projekt dokumentierte SolaX-Baureihe und ob die lokale Daten-Schnittstelle des Geräts bzw. Dongles verfügbar ist.",
        "Lokale Adresse ermitteln, SolaX Power gemäß Integrationsdokumentation konfigurieren; für Modbus stattdessen das passende Modbus-Profil wählen.",
        "Messwerte prüfen; die normale SolaX-Power-Integration nicht automatisch als Schreibschnittstelle behandeln."
      ],
      "en": [
        "Check the SolaX series documented by HA and availability of the local data interface on the device or dongle.",
        "Identify its local address and configure SolaX Power as documented; for Modbus select the appropriate Modbus profile instead.",
        "Verify readings; do not assume the standard SolaX Power integration provides write access."
      ],
      "url": "https://www.home-assistant.io/integrations/solax/",
      "limited": false
    },
    "solax_modbus": {
      "de": [
        "Prüfe anhand der SolaX-Modbus-Dokumentation, welche Verbindung (TCP oder geeigneter RS485-Anschluss) dein konkretes Modell unterstützt.",
        "Bei Auswahl der vorhandenen SolaX-Integration: Verbindungsdaten, Gerätetyp und eindeutigen Präfix nach dem Dialog eintragen. Bei Modbus Manager stattdessen die mitgelieferte passende Vorlage verwenden.",
        "Keine parallelen Verbindungen oder nicht bestätigten Ladebefehle einrichten."
      ],
      "en": [
        "Use SolaX Modbus documentation to determine the connection type supported by the exact model (TCP or suitable RS485).",
        "If using the existing SolaX integration, enter connection details, device type and unique prefix as requested. If using Modbus Manager, use its existing matching template instead.",
        "Do not configure parallel connections or unverified charging commands."
      ],
      "url": "https://homeassistant-solax-modbus.readthedocs.io/en/stable/installation/",
      "limited": false
    },
    "solis": {
      "de": [
        "Prüfe, welche Solis-Integration tatsächlich installiert ist. Bei SolisCloud-Anbindungen muss die Anlage im passenden Portal erreichbar sein.",
        "Für die verlinkte SolisCloud-Integration API-Zugang im eigenen Konto gemäß deren Anleitung beantragen und im Integrationsdialog eintragen. Andere lokale Integrationen können abweichende Daten benötigen.",
        "Cloud-Zeitstempel prüfen. Eine Cloud-Integration ist keine automatisch verfügbare lokale Batteriesteuerung."
      ],
      "en": [
        "Identify which Solis integration is installed. SolisCloud connections require the system to be reachable in the correct portal.",
        "For the linked SolisCloud integration, request API access on your account as documented and enter it in the integration dialog. Other local integrations may require different values.",
        "Check cloud timestamps. Cloud access does not imply local battery control."
      ],
      "url": "https://solis.rhino-inquisitor.com/installation.html",
      "limited": true
    },
    "sonnen": {
      "de": [
        "Lokale Adresse der sonnenBatterie aus dem Router ermitteln und die Weboberfläche öffnen.",
        "Nur bei unterstützter tokenbasierter API v2: Dashboard → Software Integration → API-Token nach Dokumentation erzeugen bzw. übernehmen und im passenden HA-Dialog eintragen.",
        "Ältere API-Varianten nicht blind umstellen. PV-, Batterie- und Netzwerte prüfen; Lesezugriff ist keine garantierte Schreibfreigabe."
      ],
      "en": [
        "Identify the sonnenBatterie local address in the router and open its web interface.",
        "For a supported token-based API v2 only: Dashboard → Software Integration → obtain the API token as documented and enter it in the matching HA dialog.",
        "Do not blindly migrate older API variants. Check PV, battery and grid readings; read access does not imply write permission."
      ],
      "url": "https://github.com/Leonhard-Schwarz/ha_sonnenbatterie_v2",
      "limited": true
    },
    "sungrow_sh": {
      "de": [
        "Bei Sungrow SH mit WiNet-S/S2: iSolarCloud → Einstellungen → Gerät → Kommunikationsmodul → Einstellungen → Allgemeine Parameter → Modbus TCP 502 öffnen und übernehmen, falls dieser lokale Anschluss verwendet wird.",
        "Die tatsächliche IP und Geräteadresse des gewählten Anschlusses ermitteln. Direkter LAN-Port und WiNet-Modul können unterschiedliche Endpunkte sein.",
        "Bei Modbus Manager die zum Modell passende vorhandene SH-Vorlage verwenden. Bei einer funktionierenden Sungrow-Integration diese weiterverwenden. Keine parallelen Steuerungen einrichten."
      ],
      "en": [
        "For Sungrow SH using WiNet-S/S2: iSolarCloud → Settings → Device → communications module → Settings → Common parameters → open Modbus TCP 502 and apply, if using this local connection.",
        "Identify the actual IP and device address of the selected endpoint. Direct LAN and WiNet can be different endpoints.",
        "For Modbus Manager use an existing matching SH template. Reuse any working Sungrow integration. Do not set up competing controllers."
      ],
      "url": "https://support.gridx.ai/de/articles/621966-sungrow-hybrid-sh",
      "extra": "https://sungrow-hass.kroper.uk/TROUBLESHOOTING/",
      "limited": false
    },
    "tesla_powerwall": {
      "de": [
        "Prüfe die Powerwall-Generation und ob das Gateway im lokalen Netz erreichbar ist. HA dokumentiert Powerwall 2 und Powerwall 3 mit Einschränkungen; Powerwall 1 nicht.",
        "In HA das erkannte Tesla-Powerwall-Gerät übernehmen oder Tesla Powerwall manuell hinzufügen und dem Gateway-Dialog folgen.",
        "PV-Leistung, Netzleistung und SoC prüfen. Die Core-Integration stellt nicht automatisch alle Ladeleistungs- und Batteriesteuerbefehle bereit."
      ],
      "en": [
        "Verify Powerwall generation and local gateway reachability. HA documents Powerwall 2 and Powerwall 3 with limitations, not Powerwall 1.",
        "Use the discovered Tesla Powerwall in HA or add it manually and follow the gateway dialog.",
        "Check PV power, grid power and state of charge. The core integration does not necessarily provide all charging and battery control commands."
      ],
      "url": "https://www.home-assistant.io/integrations/powerwall/",
      "limited": false
    },
    "victron_gx": {
      "de": [
        "GX Remote Console öffnen → Einstellungen → Integrationen → Modbus-TCP-Server → aktivieren. Bei älteren Venus-OS-Versionen unter Einstellungen → Dienste → Modbus TCP.",
        "Lokale GX-IP und die für das konkrete Gerät ausgewiesene Unit-ID ermitteln. Die GX-Verbindung entsprechend der vorhandenen HA-Modbus-Konfiguration einrichten; das Profil liefert keine neuen Registervorlagen.",
        "Zuerst Messwerte prüfen. Modbus nur im vertrauenswürdigen lokalen Netz verfügbar machen; ESS-Steuerung separat nach Victron-Dokumentation prüfen."
      ],
      "en": [
        "Open GX Remote Console → Settings → Integrations → Modbus TCP Server → enable. On older Venus OS: Settings → Services → Modbus TCP.",
        "Find the local GX IP and the actual unit ID for the device. Configure the GX connection using the existing HA Modbus configuration; this profile does not provide new register templates.",
        "Verify readings first. Restrict Modbus to a trusted local network; verify ESS control separately in Victron documentation."
      ],
      "url": "https://www.victronenergy.com/media/pg/Cerbo_GX/de/configuration.html",
      "extra": "https://www.victronenergy.com/live/ccgx%3Amodbustcp_faq",
      "limited": false
    },
    "zeversolar": {
      "de": [
        "Prüfe, ob dein Zeversolar-Datenlogger die von der HA-Integration unterstützte lokale Schnittstelle bietet.",
        "Lokale Adresse ermitteln; Zeversolar nach HA-Dokumentation hinzufügen.",
        "Leistung und Ertrag bei aktivem Wechselrichter kontrollieren; keine Batteriesteuerung aus der reinen Messwertanbindung ableiten."
      ],
      "en": [
        "Check that your Zeversolar logger exposes the local interface supported by HA.",
        "Find the local address and add Zeversolar according to HA documentation.",
        "Verify power and yield while the inverter is active; do not infer battery control from monitoring."
      ],
      "url": "https://www.home-assistant.io/integrations/zeversolar/",
      "limited": false
    },
    "ecoflow": {
      "de": [
        "PowerStream und PowerOcean verwenden unterschiedliche Integrationswege. Prüfe das Modell und die tatsächlich installierte EcoFlow-Integration.",
        "Für Cloud-Anbindung die benötigten API-Daten ausschließlich im passenden HA-Dialog eingeben; für eine dokumentierte lokale PowerOcean-Anbindung die vorhandene Integration und deren Gerätefreigabe verwenden.",
        "Die verlinkte Integration ist eine mögliche Alternative, keine automatische Änderung des Profil-Backends. Messwerte und Schreibfähigkeit getrennt prüfen."
      ],
      "en": [
        "PowerStream and PowerOcean use different integration paths. Check the model and actually installed EcoFlow integration.",
        "For cloud access enter required API credentials only in the matching HA dialog; for documented local PowerOcean access use the existing integration and its device enablement.",
        "The linked integration is a possible alternative, not an automatic change to this profile's backend. Verify readings and write capability separately."
      ],
      "url": "https://github.com/shuette42/ecoflow-energy-ha",
      "limited": true
    },
    "anker_x1": {
      "de": [
        "Das Profil erwartet vorhandene HA-Sensoren; die Unterstützung des X1 in der gewählten Anker-Integration muss separat bestätigt werden.",
        "Prüfe in Anker-App die Betriebsbereitschaft. In HA Einstellungen → Geräte & Dienste die bereits bereitgestellten Leistungssensoren prüfen.",
        "Im PV Manager „HA-Geräte neu einlesen“ wählen und die richtigen Sensoren dem Profil zuordnen. Keine nicht verifizierten Steuerfunktionen freigeben."
      ],
      "en": [
        "This profile expects existing HA sensors; X1 support in the selected Anker integration must be confirmed separately.",
        "Check operation in Anker-App. In HA Settings → Devices & services verify the existing power sensors.",
        "In PV Manager re-read HA devices and map the correct sensors. Do not enable unverified controls."
      ],
      "url": "https://anker-webview-eu.anker.com/home-assistant",
      "limited": true
    },
    "goodwe_esa": {
      "de": [
        "Die GoodWe-Core-Integration ist kein Beleg für ESA-Kompatibilität. Die konkrete ESA-Schnittstelle vor der Zuordnung prüfen.",
        "Prüfe in SolarGo die Betriebsbereitschaft. In HA Einstellungen → Geräte & Dienste die bereits bereitgestellten Leistungssensoren prüfen.",
        "Im PV Manager „HA-Geräte neu einlesen“ wählen und die richtigen Sensoren dem Profil zuordnen. Keine nicht verifizierten Steuerfunktionen freigeben."
      ],
      "en": [
        "Core GoodWe support does not establish ESA compatibility. Verify the actual ESA interface before mapping.",
        "Check operation in SolarGo. In HA Settings → Devices & services verify the existing power sensors.",
        "In PV Manager re-read HA devices and map the correct sensors. Do not enable unverified controls."
      ],
      "url": "https://www.home-assistant.io/integrations/goodwe/",
      "limited": true
    },
    "midea_hec2": {
      "de": [
        "Für HEC2 wurde kein verifizierter gerätespezifischer Menüpfad gefunden. Eine funktionierende externe HA-Anbindung ist Voraussetzung.",
        "Prüfe in Herstelleroberfläche / vendor interface die Betriebsbereitschaft. In HA Einstellungen → Geräte & Dienste die bereits bereitgestellten Leistungssensoren prüfen.",
        "Im PV Manager „HA-Geräte neu einlesen“ wählen und die richtigen Sensoren dem Profil zuordnen. Keine nicht verifizierten Steuerfunktionen freigeben."
      ],
      "en": [
        "No verified HEC2-specific menu path was found. A working external HA connection is required.",
        "Check operation in Herstelleroberfläche / vendor interface. In HA Settings → Devices & services verify the existing power sensors.",
        "In PV Manager re-read HA devices and map the correct sensors. Do not enable unverified controls."
      ],
      "limited": true
    },
    "solaredge_nexis": {
      "de": [
        "Nexis-Kompatibilität ist nicht aus der Dokumentation älterer SolarEdge-Modelle ableitbar. Keine Modbus-Freigabe allein aufgrund des Profilnamens ändern.",
        "Prüfe in SetApp die Betriebsbereitschaft. In HA Einstellungen → Geräte & Dienste die bereits bereitgestellten Leistungssensoren prüfen.",
        "Im PV Manager „HA-Geräte neu einlesen“ wählen und die richtigen Sensoren dem Profil zuordnen. Keine nicht verifizierten Steuerfunktionen freigeben."
      ],
      "en": [
        "Nexis compatibility cannot be inferred from older SolarEdge documentation. Do not change Modbus settings solely based on the profile name.",
        "Check operation in SetApp. In HA Settings → Devices & services verify the existing power sensors.",
        "In PV Manager re-read HA devices and map the correct sensors. Do not enable unverified controls."
      ],
      "url": "https://www.home-assistant.io/integrations/solaredge_modbus/",
      "limited": true
    },
    "sungrow_sg_cx": {
      "de": [
        "Die SH-Hybrid-Anleitung ist kein bestätigter CX-Menüpfad. Nutze den modellgerechten Kommunikationsanschluss und eine vorhandene HA-Anbindung.",
        "Prüfe in iSolarCloud die Betriebsbereitschaft. In HA Einstellungen → Geräte & Dienste die bereits bereitgestellten Leistungssensoren prüfen.",
        "Im PV Manager „HA-Geräte neu einlesen“ wählen und die richtigen Sensoren dem Profil zuordnen. Keine nicht verifizierten Steuerfunktionen freigeben."
      ],
      "en": [
        "The SH hybrid guide is not a verified CX menu path. Use the model-specific communications endpoint and an existing HA connection.",
        "Check operation in iSolarCloud. In HA Settings → Devices & services verify the existing power sensors.",
        "In PV Manager re-read HA devices and map the correct sensors. Do not enable unverified controls."
      ],
      "url": "https://support.gridx.ai/de/articles/621966-sungrow-hybrid-sh",
      "limited": true
    },
    "generic_ha_inverter": {
      "de": [
        "Es gibt keinen festgelegten Gerätetreiber für dieses Profil. Eine externe HA-Integration oder ein verifizierter Leistungssensor ist erforderlich.",
        "Prüfe in Home Assistant die Betriebsbereitschaft. In HA Einstellungen → Geräte & Dienste die bereits bereitgestellten Leistungssensoren prüfen.",
        "Im PV Manager „HA-Geräte neu einlesen“ wählen und die richtigen Sensoren dem Profil zuordnen. Keine nicht verifizierten Steuerfunktionen freigeben."
      ],
      "en": [
        "No fixed device driver exists for this profile. An external HA integration or verified power sensor is required.",
        "Check operation in Home Assistant. In HA Settings → Devices & services verify the existing power sensors.",
        "In PV Manager re-read HA devices and map the correct sensors. Do not enable unverified controls."
      ],
      "limited": false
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
  },
  "modbusSpecial": {
    "sungrow_sh": {
      "de": [
        "Bei Sungrow SH mit WiNet-S/S2: iSolarCloud → Einstellungen → Gerät → Kommunikationsmodul → Einstellungen → Allgemeine Parameter → Modbus TCP 502 öffnen und übernehmen, falls dieser lokale Anschluss verwendet wird.",
        "Die tatsächliche IP und Geräteadresse des gewählten Anschlusses ermitteln. Direkter LAN-Port und WiNet-Modul können unterschiedliche Endpunkte sein.",
        "Bei Modbus Manager die zum Modell passende vorhandene SH-Vorlage verwenden. Bei einer funktionierenden Sungrow-Integration diese weiterverwenden. Keine parallelen Steuerungen einrichten."
      ],
      "en": [
        "For Sungrow SH using WiNet-S/S2: iSolarCloud → Settings → Device → communications module → Settings → Common parameters → open Modbus TCP 502 and apply, if using this local connection.",
        "Identify the actual IP and device address of the selected endpoint. Direct LAN and WiNet can be different endpoints.",
        "For Modbus Manager use an existing matching SH template. Reuse any working Sungrow integration. Do not set up competing controllers."
      ],
      "url": "https://support.gridx.ai/de/articles/621966-sungrow-hybrid-sh"
    },
    "fronius": {
      "de": [
        "Für GEN24 im lokalen Webinterface die Modbus-Schnittstelle nach dem modellgerechten Fronius-Handbuch aktivieren; Solar API ist ein anderer Zugriffsweg.",
        "Im Modbus Manager die vorhandene Fronius-GEN24-Vorlage wählen und Host, Port sowie Geräteadresse aus der Anlage übernehmen. Andere Fronius-Modelle nicht pauschal mit GEN24 gleichsetzen.",
        "Für aktive Batteriesteuerung die dokumentierte Modbus-Schreibfreigabe prüfen. Steuerung erst nach sicherer Prüfung aktivieren."
      ],
      "en": [
        "For GEN24 enable the Modbus interface in the local UI according to the model-specific Fronius manual; Solar API is a different access path.",
        "In Modbus Manager select the existing Fronius GEN24 template and enter the actual host, port and unit address. Do not assume other Fronius models match GEN24.",
        "For active battery control verify the documented Modbus write permission. Enable control only after safe verification."
      ],
      "limited": true
    },
    "sma": {
      "de": [
        "Im lokalen SMA-Webinterface das genaue Modell und die dokumentierte Modbus-TCP/SunSpec-Freigabe prüfen; nicht jedes SMA-Gerät unterstützt denselben Weg.",
        "Vorhandene SMA-Vorlage des Modbus Managers passend zu Modell und Firmware wählen. Tatsächlichen Host, Port und Unit-ID eintragen; keine Standardwerte blind übernehmen."
      ],
      "en": [
        "In the local SMA web UI check the exact model and documented Modbus TCP/SunSpec enablement; not all SMA devices use the same method.",
        "Select the existing SMA Modbus Manager template matching model and firmware. Enter actual host, port and unit ID; do not blindly use defaults."
      ],
      "limited": true
    },
    "growatt": {
      "de": [
        "Für MIN/MOD/MAX den Modelltyp und den tatsächlich unterstützten lokalen Kommunikationsadapter anhand der Modbus-Manager-Dokumentation prüfen. ShineServer-Zugang allein ist keine Modbus-Verbindung.",
        "Passende vorhandene Vorlage wählen und tatsächlichen Host, Port und Unit-ID eintragen. Bei fehlender Modbus-Freigabe Herstellerdokumentation bzw. Installateur nutzen."
      ],
      "en": [
        "For MIN/MOD/MAX verify the exact model and supported local adapter against the Modbus Manager documentation. ShineServer access alone is not Modbus access.",
        "Select the existing matching template and enter actual host, port and unit ID. Use model documentation or the installer if Modbus is not available."
      ],
      "limited": true
    },
    "solax_modbus": {
      "de": [
        "Modell und lokal unterstützten TCP- oder RS485-Adapter nach SolaX-Dokumentation bestimmen.",
        "Vorhandene SolaX-Inverter-Vorlage des Modbus Managers auswählen; tatsächliche Verbindungsdaten eingeben. Keine zweite Modbus-Verbindung zu einem bereits funktionierenden Gerät anlegen."
      ],
      "en": [
        "Identify the model and supported local TCP or RS485 adapter using SolaX documentation.",
        "Select the existing SolaX Inverter template in Modbus Manager; enter actual connection details. Do not create a second connection to a working device."
      ],
      "url": "https://homeassistant-solax-modbus.readthedocs.io/en/stable/installation/",
      "limited": true
    }
  }
};
const inverterGuideManual = 'https://github.com/floriseibold-create/pv-manager-apps/blob/main/handbuch/wechselrichter-einrichtung.md';
function inverterSetupGuide(profile, useModbus) {
  if (profile.kind !== 'inverter' && profile.profile_id !== 'huawei_luna2000_battery') return null;
  const id = profile.profile_id;
  const known = inverterGuideData.ids.includes(id);
  const source = useModbus ? inverterGuideData.modbusSpecial : inverterGuideData.special;
  const specific = Object.prototype.hasOwnProperty.call(source,id) ? source[id] : null;
  const method = profile.installation?.method;
  const isManual = !profile.installation?.domain || ['manual','existing'].includes(method);
  const info = specific || (useModbus ? inverterGuideData.modbus : (isManual ? inverterGuideData.manual : inverterGuideData.base));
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
    notice.textContent = specific && !specific.limited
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
