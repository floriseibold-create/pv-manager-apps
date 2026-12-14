"""Translate PV Manager's flat device model at the external EOS REST boundary.

The isolated 0.3.0 strategic solver deliberately does not use this module.
"""
from copy import deepcopy

BATTERIES = ('batteries', 'electric_vehicles')
COLLECTIONS = (*BATTERIES, 'inverters', 'home_appliances')


def moved(collection):
    if collection in BATTERIES:
        return {'capacity_wh': 'nominal_capacity_wh', 'max_charge_power_w': 'max_charge_power_w',
                'max_discharge_power_w': 'max_discharge_power_w', 'full_charge_interval_days': 'full_charge_interval_days',
                'full_charge_detect_percentage': 'full_charge_detect_percentage'}
    if collection == 'inverters':
        return {'max_power_w': 'nominal_power_w', 'max_ac_charge_power_w': 'max_ac_charge_power_w'}
    return {}


def ohmrakel_config(config):
    opt = (config or {}).get('optimization') or {}
    algorithm = str(opt.get('algorithm','')).upper() if isinstance(opt,dict) else ''
    return isinstance(opt,dict) and (algorithm == 'OHMRAKEL42' or ('interval_sec' in opt and algorithm not in ('GENETIC','GENETIC0')))


def efficiency_fields(collection):
    if collection in BATTERIES:
        return {'charging_efficiency':'charge_efficiency', 'discharging_efficiency':'discharge_efficiency'}
    if collection == 'inverters':
        return {key:key for key in ('ac_to_dc_efficiency','dc_to_ac_efficiency',
                                    'dc_to_ac_efficiency_curve','ac_charge_limits_total_charge')}
    return {}


def retired(collection):
    if collection in BATTERIES:
        return {'charging_efficiency', 'discharging_efficiency', 'cell_chemistry'}
    if collection == 'inverters':
        return {'ac_to_dc_efficiency', 'dc_to_ac_efficiency', 'dc_to_ac_efficiency_curve', 'ac_charge_limits_total_charge'}
    return set()


def profile_device(item):
    return isinstance(item, dict) and any(k in item for k in ('profile_adjustment', 'battery_profile', 'inverter_profile'))


def items(value):
    if isinstance(value, dict):
        return [dict(v, device_id=v.get('device_id') or k) for k,v in value.items() if isinstance(v,dict)]
    return [v for v in value if isinstance(v,dict)] if isinstance(value,list) else []


def schema_fields(spec, collection):
    schemas = (spec.get('components') or {}).get('schemas') or {}
    def resolve(x):
        return schemas.get(x['$ref'].split('/')[-1], {}) if '$ref' in x else x
    for name in ('DevicesCommonSettings-Input', 'DevicesCommonSettings'):
        prop = (schemas.get(name,{}).get('properties') or {}).get(collection,{})
        for option in prop.get('anyOf', [prop]):
            option = resolve(option)
            item = option.get('additionalProperties') or option.get('items') or {}
            if isinstance(item,dict):
                fields = resolve(item).get('properties',{})
                if fields:
                    return fields
    return {}


def uses_profiles(collection, current=None, fields=None):
    if collection not in (*BATTERIES, 'inverters'):
        return False
    if fields:
        return 'profile_adjustment' in fields
    devices = (current or {}).get('devices') or {}
    return ohmrakel_config(current) or any(profile_device(x) for x in items(devices.get(collection)))


def writable(item):
    return {k:deepcopy(v) for k,v in item.items() if not k.startswith(('measurement_key','effective_','_')) and k != 'capacity_estimate'}


def native(collection, item, profiled, fields=None, *, ohmrakel=False):
    out = writable(item)
    if not profiled:
        for field in retired(collection) | {"levelized_cost_of_storage_kwh"}:
            if out.get(field) is None:
                out.pop(field, None)
        return out
    adjustment = deepcopy(out.get('profile_adjustment') or {})
    if 'levelized_cost_of_storage_kwh' in out:
        out['levelized_cost_of_storage_amt_kwh'] = out.pop('levelized_cost_of_storage_kwh')
    for old,new in moved(collection).items():
        if old in out:
            value = out.pop(old)
            if value is not None:
                adjustment[new] = value
            else:
                adjustment.pop(new, None)
    # Preserve upstream's migration semantics for explicitly disabled AC charging.
    if collection == 'inverters' and out.get('ac_to_dc_efficiency') == 0:
        adjustment['max_ac_charge_power_w'] = 0
    if ohmrakel:
        # Unlike the earlier profile API, rc4 accepts these reviewed scalar
        # efficiencies/curve settings directly inside profile_adjustment.
        # Preserve explicitly selected device profiles and unrelated limits.
        for old,new in efficiency_fields(collection).items():
            if old in out and out[old] is not None:
                adjustment[new] = deepcopy(out[old])
    for key in retired(collection):
        out.pop(key,None)
    out['profile_adjustment'] = adjustment
    profile_key = 'inverter_profile' if collection == 'inverters' else 'battery_profile'
    default_profile = 'generic-hybrid' if collection == 'inverters' else 'legacy-flat' if ohmrakel else 'generic-lfp'
    out.setdefault(profile_key, default_profile)
    if ohmrakel and collection in BATTERIES and out.get(profile_key) == 'legacy-flat' and 'max_charge_power_w' in adjustment:
        adjustment.setdefault('max_discharge_power_w', adjustment['max_charge_power_w'])
    return out


def draft(collection,item):
    out = deepcopy(item)
    if profile_device(item):
        adjustment = item.get('profile_adjustment') or {}
        if 'levelized_cost_of_storage_amt_kwh' in item:
            out.setdefault('levelized_cost_of_storage_kwh', item['levelized_cost_of_storage_amt_kwh'])
        for old,new in moved(collection).items():
            value = adjustment.get(new)
            if value is not None:
                out.setdefault(old, value)
        # Only explicit adjustment values are editable; never lift effective
        # reference-point values into a scalar override of a real profile.
        for old,new in efficiency_fields(collection).items():
            value = adjustment.get(new)
            if value is not None:
                out.setdefault(old, deepcopy(value))
    return out


def binding_field(collection, field, item, *, ohmrakel=False):
    if profile_device(item):
        if field == 'levelized_cost_of_storage_kwh':
            return 'levelized_cost_of_storage_amt_kwh'
        if ohmrakel and field in efficiency_fields(collection):
            return 'profile_adjustment/' + efficiency_fields(collection)[field]
        if field in retired(collection):
            return None
        if field in moved(collection):
            return 'profile_adjustment/' + moved(collection)[field]
    return field


def matches(expected, actual):
    if isinstance(expected,dict):
        return isinstance(actual,dict) and all(k in actual and matches(v,actual[k]) for k,v in expected.items())
    if isinstance(expected,list):
        return isinstance(actual,list) and len(expected)==len(actual) and all(matches(a,b) for a,b in zip(expected,actual))
    if isinstance(expected,bool) or isinstance(actual,bool):
        return expected is actual
    if isinstance(expected,(int,float)) and isinstance(actual,(int,float)):
        return abs(expected-actual)<=max(1e-9,abs(expected)*1e-9)
    return expected==actual


def clean_bindings(ha):
    """Never pass blank HA entity IDs (EOS would request /api/states/)."""
    for key,value in list(ha.items()):
        if not key.endswith('_entity_ids'):
            continue
        if isinstance(value,dict):
            ha[key] = {k:v for k,v in value.items() if isinstance(v,str) and v.strip()}
        elif isinstance(value,list):
            ha[key] = [v for v in value if isinstance(v,str) and v.strip()]
    return ha


def measurement_fields(item):
    out = dict(item)
    keys = item.get('measurement_keys') or []
    for field, suffix in (('measurement_key_soc_factor', '-soc-factor'),
                          ('measurement_key_power_3_phase_sym_w', '-power-3-phase-sym-w')):
        if not out.get(field):
            expected = str(item.get('device_id') or '') + suffix
            if expected in keys:
                out[field] = expected
    return out
