const assert = require('node:assert/strict');
const {readFileSync} = require('node:fs');
const path = require('node:path');
const test = require('node:test');
const vm = require('node:vm');

const guide = readFileSync(path.join(__dirname, '../app/setup-guide.js'), 'utf8');

function setup() {
  const fields = new Map();
  const requests = [];
  const devices = new Map();
  function element() {
    return {
      dataset: {}, parentElement: {dataset: {}}, classList: {toggle() {}},
      append(...children) { (this.children ||= []).push(...children); },
      setAttribute() {}, querySelector() { return element(); }, replaceChildren() {},
      addEventListener(name, action) { this[name] = action; }, focus() { this.focused = true; },
    };
  }
  function field(id) {
    if (!fields.has(id)) fields.set(id, element());
    return fields.get(id);
  }
  const categories = {inverter: 'inverters', battery: 'batteries'};
  const installationModel = {active: {}, configured: {}, source: 'empty'};
  const globals = {
    $: field, deviceState: devices, installationModel, status: {}, loading: false, draftTimer: null,
    TARGET_BY_KIND: categories, KIND_LABELS: {inverter: 'WR', battery: 'Speicher'},
    lastRegistryCandidates: [], lastNetworkCandidates: [], lastEndpointCandidates: [], catalog: [],
    document: {createElement: element, querySelector: field, querySelectorAll: () => []},
    window: {scrollTo() {}}, clearTimeout, setTimeout, esc: String,
    activateDeviceCategory(kind) { field('activeCategory').textContent = kind; },
    assertSelectionReadable: value => value, refreshVehicleWallboxSelectors() {}, scanDevices() {},
    confirm: () => true, refreshAll: async () => {},
    msg(id, text) { field(id).textContent = text; },
    selected() {
      const selection = {installation_name: 'Test', forecast_profile: 'none', removed_device_ids: [],
        _selection_meta: {row_count: devices.size, selected_count: devices.size}};
      for (const [kind, key] of Object.entries(categories)) {
        selection[key] = [...devices.values()].filter(item => item.kind === kind);
      }
      return selection;
    },
    async api(route, method, body) {
      requests.push(route);
      if (route === '/api/draft' || route === '/api/plan') return {result: body};
      if (route === '/api/install/pv-manager') return {result: {}};
      throw Error(route);
    },
  };
  const ctx = vm.createContext(globals);
  vm.runInContext(guide, ctx);
  const run = expression => vm.runInContext(expression, ctx);
  run('modelReady = statusReady = true');
  return {devices, field, installationModel, requests, run};
}

test('partial draft can be resumed and Next focuses the missing category', async () => {
  const {devices, field, installationModel, requests, run} = setup();
  devices.set('wr', {profile: 'sungrow_sh', kind: 'inverter'});
  run('queueDraft()');
  assert.equal(await run('flushDraft()'), true);
  assert.equal(field('saveStatus').textContent, 'Entwurf gespeichert');
  assert.deepEqual(requests, ['/api/draft']);
  installationModel.source = 'draft';
  run('showGuideStep(0, false)');
  assert.equal(field('guideNext').textContent, 'Entwurf fortsetzen');
  run('navigateGuide(1); navigateGuide(1)');
  assert.equal(run('guideStep'), 2);
  assert.equal(field('activeCategory').textContent, 'battery');
  assert.match(field('plantRequirement').textContent, /Speicher/);
  assert.equal(field('saveStatus').textContent, 'Entwurf gespeichert');
  await run('savePlan()');
  assert.deepEqual(requests, ['/api/draft']);
  devices.set('sbr', {profile: 'sungrow_sbr_via_sh', kind: 'battery'});
  run('updateGuideActions()');
  assert.equal(field('plantRequirement').hidden, true);
});

test('first publication stages the integration and plan and exposes the HA handoff', async () => {
  const {devices, requests, run, field} = setup();
  devices.set('wr', {profile: 'sungrow_sh', kind: 'inverter'});
  devices.set('bat', {profile: 'sungrow_sbr_via_sh', kind: 'battery'});
  run('guideStep = 4; queueDraft()');
  await run('finishSetup()');
  assert.deepEqual(requests, ['/api/draft', '/api/install/pv-manager', '/api/plan']);
  assert.equal(field('handoff').hidden, false);
  assert.equal(field('handoffOpen').hidden, false);
  assert.equal(field('guideNext').hidden, true);
});

test('ambiguous Modbus suggestion gives a refresh action and cannot be added', () => {
  const {run} = setup();
  const card = run("candidateCard({kind:'inverter', profile_id:'sungrow_sh', requires_registry_device:true}, 'Sungrow', '')");
  const [pick, refresh] = card.children[2].children;
  assert.equal(pick.disabled, true);
  assert.equal(refresh.textContent, 'HA-Geräte neu einlesen');
});

test('repository choice sends consent only after the user accepts the displayed repository', async () => {
  const {run,field} = setup();
  run(`globalThis.depContexts = {dep1: {profile_id: 'goodwe_hca_g3_11'}};
       globalThis.calls = [];
       globalThis.flowCount = 0;
       globalThis.startConfigFlow = async () => { flowCount++; };
       globalThis.api = async (path,method,body) => {
         calls.push(body);
         return {result: body.repository_approval ? {ready:true} : {
           action:'confirm_repository', store:'hacs', repository:'https://github.com/lbbrhzn/ocpp',
           approval_key:'hacs:lbbrhzn/ocpp'
         }};
       }`);
  await run("installAndConfigure('dep1')");
  let [heading, address, actions] = field('dep1').children;
  assert.match(heading.textContent, /HACS/);
  assert.equal(address.textContent, 'https://github.com/lbbrhzn/ocpp');
  await actions.children[1].click();
  assert.equal(run('calls.length'),1);
  assert.equal(run('flowCount'),0);
  await run("installAndConfigure('dep1')");
  actions = field('dep1').children.at(-1);
  await actions.children[0].click();
  assert.equal(run('calls[2].repository_approval'),'hacs:lbbrhzn/ocpp');
  assert.equal(run('flowCount'),1);
});
