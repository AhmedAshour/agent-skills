"""Minimal App Store Connect API client. No pip installs: the ES256 token is signed with `openssl`.

Key: env ASC_ISSUER_ID, ASC_KEY_ID, ASC_PRIVATE_KEY_PATH (AuthKey_XXXX.p8), or the same lines in
ASC_CONFIG (default ~/.config/asc/config.env). Env wins over the file. Same setup as store-ready/scripts/asc.mjs.
"""
import base64, json, os, subprocess, time, urllib.request, urllib.error

KEYS = ('ASC_ISSUER_ID', 'ASC_KEY_ID', 'ASC_PRIVATE_KEY_PATH')


def _config():
    cfg = {}
    path = os.environ.get('ASC_CONFIG', os.path.expanduser('~/.config/asc/config.env'))
    if os.path.exists(path):
        for line in open(path):
            line = line.strip()
            if '=' in line and not line.startswith('#'):
                k, v = line.split('=', 1)
                cfg[k.replace('export ', '').strip()] = v.strip().strip('"\'')
    cfg.update({k: os.environ[k] for k in KEYS if os.environ.get(k)})
    missing = [k for k in KEYS if not cfg.get(k)]
    if missing:
        raise SystemExit(f'Set {", ".join(missing)} (env or {path})')
    cfg['ASC_PRIVATE_KEY_PATH'] = os.path.expanduser(cfg['ASC_PRIVATE_KEY_PATH'])
    return cfg


_cfg = _config()


def _b64(b):
    return base64.urlsafe_b64encode(b).rstrip(b'=').decode()


def _es256(msg):
    """Sign with openssl, then turn its DER signature into the raw r||s that JWT wants."""
    der = subprocess.run(['openssl', 'dgst', '-sha256', '-sign', _cfg['ASC_PRIVATE_KEY_PATH']],
                         input=msg, capture_output=True, check=True).stdout
    i = 2 if der[1] < 0x80 else 2 + (der[1] & 0x7f)
    out = b''
    for _ in range(2):
        if der[i] != 2:
            raise SystemExit('unexpected signature format from openssl')
        n = der[i + 1]
        out += der[i + 2:i + 2 + n].lstrip(b'\x00').rjust(32, b'\x00')
        i += 2 + n
    return out


_tok = {'exp': 0, 'value': ''}


def _token():
    now = int(time.time())
    if _tok['exp'] - now > 60:
        return _tok['value']
    head = _b64(json.dumps({'alg': 'ES256', 'kid': _cfg['ASC_KEY_ID'], 'typ': 'JWT'}).encode())
    claims = _b64(json.dumps({'iss': _cfg['ASC_ISSUER_ID'], 'iat': now, 'exp': now + 900,
                              'aud': 'appstoreconnect-v1'}).encode())
    _tok['value'] = f'{head}.{claims}.{_b64(_es256(f"{head}.{claims}".encode()))}'
    _tok['exp'] = now + 900
    return _tok['value']


def call(method, path, body=None):
    """Returns (status, parsed_json_or_text). Never raises on HTTP errors."""
    url = path if path.startswith('http') else 'https://api.appstoreconnect.apple.com' + path
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method,
                                 headers={'Authorization': 'Bearer ' + _token(), 'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(req) as r:
            raw = r.read()
            return r.status, (json.loads(raw) if raw else None)
    except urllib.error.HTTPError as e:
        raw = e.read()
        try:
            return e.code, json.loads(raw)
        except Exception:
            return e.code, raw.decode()[:800]


def app_id(bundle_id):
    s, d = call('GET', f'/v1/apps?filter[bundleId]={bundle_id}')
    if s >= 300 or not d['data']:
        raise SystemExit(f'app not found for {bundle_id}: {s} {d}')
    return d['data'][0]['id']


def live_version(app, platform='IOS'):
    """The live product page = the newest READY_FOR_SALE version. Lists all versions instead of using
    filter[appStoreState], which sometimes returns nothing for a live app."""
    s, d = call('GET', f'/v1/apps/{app}/appStoreVersions?filter[platform]={platform}&limit=50')
    live = [v for v in (d or {}).get('data', []) if v['attributes'].get('appStoreState') == 'READY_FOR_SALE'] if s < 300 else []
    if not live:
        raise SystemExit(f'no live {platform} version (pass --version <id>): {s}')
    return max(live, key=lambda v: v['attributes'].get('createdDate') or '')['id']


def localizations(version):
    s, d = call('GET', f'/v1/appStoreVersions/{version}/appStoreVersionLocalizations?limit=50')
    return {l['attributes']['locale']: l['id'] for l in d['data']}
