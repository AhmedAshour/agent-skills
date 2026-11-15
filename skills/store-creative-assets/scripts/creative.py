#!/usr/bin/env python3
"""Upload, submit and place App Store creative assets (iOS 27 product page header + search results).

  creative.py submit --bundle-id com.example.steady --state run.json \
      header:en-US=header-en.png header:ar-SA=header-ar.png \
      search:en-US=search-en.png search:ar-SA=search-ar.png
  creative.py status --state run.json
  creative.py place  --state run.json        # after Apple approves; safe to re-run
  creative.py inventory --bundle-id com.example.steady --download /tmp/live   # what's placed now, per locale
  creative.py cancel --state run.json        # withdraw the run's review submission
  creative.py sync   --state run.json        # for a scheduled job: once APPROVED, place on the live + newer versions

  Key: ASC_ISSUER_ID / ASC_KEY_ID / ASC_PRIVATE_KEY_PATH in env or ~/.config/asc/config.env (see asc.py).
  Pillow (optional) checks sizes and alpha before upload: pip install pillow

  An asset may be `kind:locale=@<imageId>` to reuse an image already in the Asset Library
  (e.g. one left in PREPARE_FOR_SUBMISSION by a cancelled submission) instead of re-uploading.

Why three steps: a live (READY_FOR_SALE) version refuses a placement whose image is not
APPROVED ("The asset must be in the APPROVED state because the parent is already
approved"), so the images are submitted for review on their own first, then placed.
"""
import argparse, json, os, sys, time, urllib.request
sys.path.insert(0, os.path.dirname(__file__))
from asc import call, app_id, live_version, localizations

TYPES = {'header': 'PRODUCT_PAGE_HEADER_ASSET', 'search': 'APP_STORE_SEARCH_RESULTS_ASSET'}
# Pixel specs (Apple "Creative assets specifications", Oct 2026). No alpha channel.
SPECS = {'header': [(3840, 1646), (5244, 2950)], 'search': [(3840, 2560), (5244, 2950)]}


def check_file(kind, path):
    try:
        from PIL import Image
    except ImportError:
        return
    im = Image.open(path)
    if kind == 'search':
        ok = (abs(im.width / im.height - 1.5) < 0.01 and 1920 <= im.width <= 3840) or im.size == (5244, 2950)
    else:
        ok = im.size in SPECS[kind]
    if not ok:
        raise SystemExit(f'{path}: {im.size} does not match {kind} specs {SPECS[kind]}')
    if im.mode in ('RGBA', 'LA', 'P'):
        raise SystemExit(f'{path}: has alpha/palette ({im.mode}) — save as RGB')


def upload(library, path):
    name, size = os.path.basename(path), os.path.getsize(path)
    s, d = call('POST', '/v1/appAssetLibraryImages', {'data': {'type': 'appAssetLibraryImages',
        'attributes': {'category': 'CREATIVE_ASSETS', 'fileName': name, 'fileSize': size},
        'relationships': {'assetLibrary': {'data': {'type': 'appAssetLibraries', 'id': library}}}}})
    if s >= 300:
        raise SystemExit(f'reserve {name}: {s} {json.dumps(d)[:600]}')
    iid, ops = d['data']['id'], d['data']['attributes'].get('uploadOperations') or []
    data = open(path, 'rb').read()
    for op in ops:  # presigned — no bearer token
        req = urllib.request.Request(op['url'], data=data[op['offset']:op['offset'] + op['length']], method=op['method'],
                                     headers={h['name']: h['value'] for h in op.get('requestHeaders', [])})
        with urllib.request.urlopen(req) as r:
            assert r.status < 300, r.status
    s, d = call('PATCH', f'/v1/appAssetLibraryImages/{iid}',
                {'data': {'type': 'appAssetLibraryImages', 'id': iid, 'attributes': {'uploaded': True}}})
    if s >= 300:
        raise SystemExit(f'commit {name}: {s} {json.dumps(d)[:600]}')
    for _ in range(60):
        st = image_state(iid)
        if st not in ('AWAITING_UPLOAD', 'UPLOAD_COMPLETE', None):
            break
        time.sleep(5)
    print(f'uploaded {name} -> {iid} ({st})')
    return iid


def image_state(iid):
    s, d = call('GET', f'/v1/appAssetLibraryImages/{iid}')
    st = d['data']['attributes'].get('state') if s < 300 else None
    return st.get('state') if isinstance(st, dict) else st


def cmd_submit(a):
    items = []
    for spec in a.assets:
        kind_loc, path = spec.split('=', 1)
        kind, locale = kind_loc.split(':', 1)
        if kind not in TYPES:
            raise SystemExit(f'unknown kind {kind} (header|search)')
        if not path.startswith('@'):
            check_file(kind, path)
            path = os.path.abspath(path)
        items.append((kind, locale, path))
    app = app_id(a.bundle_id)
    state = {'bundleId': a.bundle_id, 'app': app, 'assets': []}
    for kind, locale, path in items:
        image = path[1:] if path.startswith('@') else upload(app, path)
        state['assets'].append({'kind': kind, 'locale': locale, 'file': path, 'image': image})
    # Apple can take 20+ min to process an image (UPLOAD_COMPLETE); it can't join a review until it's done
    # (409 ASSET_IN_POST_PROCESSING). Write the state first so a rerun can pass @ids instead of re-uploading.
    json.dump(state, open(a.state, 'w'), indent=1)
    for asset in state['assets']:
        for _ in range(240):
            if image_state(asset['image']) not in ('AWAITING_UPLOAD', 'UPLOAD_COMPLETE', None):
                break
            time.sleep(10)
    # Reuse an open draft (one per platform; a failed earlier run leaves one behind) instead of failing.
    s, d = call('GET', f'/v1/reviewSubmissions?filter[app]={app}&filter[platform]=IOS&filter[state]=READY_FOR_REVIEW&include=items&limit=5')
    open_rs = (d.get('data') or []) if s < 300 else []
    if open_rs:
        rs = open_rs[0]['id']
        print(f'reusing open review submission {rs}')
    else:
        s, d = call('POST', '/v1/reviewSubmissions', {'data': {'type': 'reviewSubmissions', 'attributes': {'platform': 'IOS'},
            'relationships': {'app': {'data': {'type': 'apps', 'id': app}}}}})
        if s >= 300:
            raise SystemExit(f'reviewSubmission: {s} {json.dumps(d)[:600]} (an open submission may already exist)')
        rs = d['data']['id']
    for asset in state['assets']:
        s, d = call('POST', '/v1/reviewSubmissionItems', {'data': {'type': 'reviewSubmissionItems', 'relationships': {
            'reviewSubmission': {'data': {'type': 'reviewSubmissions', 'id': rs}},
            'appAssetLibraryImage': {'data': {'type': 'appAssetLibraryImages', 'id': asset['image']}}}}})
        if s >= 300 and 'already' in json.dumps(d).lower():
            continue  # item is in the reused draft already
        if s >= 300:
            raise SystemExit(f'add item {asset["file"]}: {s} {json.dumps(d)[:600]}')
    state['reviewSubmission'] = rs
    json.dump(state, open(a.state, 'w'), indent=1)
    if a.no_submit:
        print(f'draft review submission {rs} left unsubmitted (--no-submit)')
        return
    s, d = call('PATCH', f'/v1/reviewSubmissions/{rs}',
                {'data': {'type': 'reviewSubmissions', 'id': rs, 'attributes': {'submitted': True}}})
    print('submitted' if s < 300 else f'submit failed {s} {json.dumps(d)[:600]}', d['data']['attributes']['state'] if s < 300 else '')


def cmd_status(a):
    st = json.load(open(a.state))
    for asset in st['assets']:
        print(f"{asset['kind']:6} {asset['locale']:6} {image_state(asset['image'])}  {os.path.basename(asset['file'])}")
    if st.get('reviewSubmission'):
        s, d = call('GET', f"/v1/reviewSubmissions/{st['reviewSubmission']}")
        print('reviewSubmission', d['data']['attributes']['state'] if s < 300 else s)


def cmd_place(a):
    st = json.load(open(a.state))
    locs = localizations(a.version or live_version(st['app']))
    for asset in st['assets']:
        state = image_state(asset['image'])
        tag = f"{asset['kind']}:{asset['locale']}"
        if state != 'APPROVED':
            print(f'{tag}: {state} — not placed yet')
            continue
        loc = locs.get(asset['locale'])
        if not loc:
            print(f'{tag}: locale not on this version ({", ".join(locs)})')
            continue
        _, existing = call('GET', f'/v1/appStoreVersionLocalizations/{loc}/placements?limit=50')
        current = [p for p in existing['data'] if p['attributes']['placementType'] == TYPES[asset['kind']]]
        if current and not a.replace:
            print(f'{tag}: already has a {asset["kind"]} placement (use --replace)')
            continue
        for p in current:  # placements can't be edited — delete, then create
            call('DELETE', f"/v1/appAssetLibraryPlacements/{p['id']}")
        s, d = call('POST', '/v1/appAssetLibraryPlacements', {'data': {'type': 'appAssetLibraryPlacements',
            'attributes': {'placementType': TYPES[asset['kind']], 'placementGroup': 'DEFAULT_PROFILE'},
            'relationships': {'appStoreVersionLocalization': {'data': {'type': 'appStoreVersionLocalizations', 'id': loc}},
                              'image': {'data': {'type': 'appAssetLibraryImages', 'id': asset['image']}}}}})
        print(f'{tag}: ' + ('placed (' + d['data']['attributes'].get('state', '') + ')' if s < 300 else f'FAILED {s} {json.dumps(d)[:400]}'))


# Versions that need the banners: the live one, plus any newer version on its way (a new App Store version starts
# with NO placements, so banners vanish at release unless they are placed on it too).
ACTIVE = {'READY_FOR_SALE', 'PREPARE_FOR_SUBMISSION', 'READY_FOR_REVIEW', 'WAITING_FOR_REVIEW', 'IN_REVIEW',
          'PENDING_DEVELOPER_RELEASE', 'PENDING_APPLE_RELEASE', 'PROCESSING_FOR_DISTRIBUTION', 'ACCEPTED',
          'DEVELOPER_REJECTED', 'REJECTED', 'METADATA_REJECTED', 'INVALID_BINARY'}
IN_REVIEW = {'WAITING_FOR_REVIEW', 'IN_REVIEW'}


def cmd_sync(a):
    """For a scheduler: once every image in the state file is APPROVED, make sure the live version and every newer
    in-progress version show them (skips locales already showing the same image). Prints one summary line first:
    WAITING / PROBLEM / PLACED / UP-TO-DATE. Exit 0 always except API errors, so a loop can keep going."""
    st = json.load(open(a.state))
    states = {f"{x['kind']}:{x['locale']}": image_state(x['image']) for x in st['assets']}
    if any(v not in ('APPROVED',) for v in states.values()):
        bad = {k: v for k, v in states.items() if v not in ('APPROVED', 'WAITING_FOR_REVIEW', 'IN_REVIEW', 'PREPARE_FOR_SUBMISSION', 'UPLOAD_COMPLETE', 'COMPLETE')}
        print(('PROBLEM ' if bad else 'WAITING ') + ' '.join(f'{k}={v}' for k, v in states.items()))
        return
    s, d = call('GET', f"/v1/apps/{st['app']}/appStoreVersions?filter[platform]=IOS&limit=20")
    created = lambda v: v['attributes'].get('createdDate') or ''
    versions = [v for v in d['data'] if v['attributes']['appStoreState'] in ACTIVE]
    # older versions also report READY_FOR_SALE; the live one is the newest of those
    live = max((v for v in versions if v['attributes']['appStoreState'] == 'READY_FOR_SALE'), key=created, default=None)
    versions = [v for v in versions if v is live or (v['attributes']['appStoreState'] != 'READY_FOR_SALE'
                                                     and (not live or created(v) > created(live)))]
    log, changed = [], []
    for v in versions:
        vname = f"{v['attributes']['versionString']} ({v['attributes']['appStoreState']})"
        if v['attributes']['appStoreState'] in IN_REVIEW:  # placements are locked; delete-then-create would drop the old one
            log.append(f'{vname}: in review — placing after it is released'); continue
        locs = localizations(v['id'])
        for asset in st['assets']:
            tag = f"{vname} {asset['kind']}:{asset['locale']}"
            loc = locs.get(asset['locale'])
            if not loc:
                log.append(f'{tag}: locale not on this version'); continue
            _, ex = call('GET', f'/v1/appStoreVersionLocalizations/{loc}/placements?limit=50&include=image')
            current = [p for p in ex['data'] if p['attributes']['placementType'] == TYPES[asset['kind']]]
            if any(p['relationships']['image']['data']['id'] == asset['image'] for p in current):
                continue
            for p in current:  # placements can't be edited — delete, then create
                call('DELETE', f"/v1/appAssetLibraryPlacements/{p['id']}")
            s, r = call('POST', '/v1/appAssetLibraryPlacements', {'data': {'type': 'appAssetLibraryPlacements',
                'attributes': {'placementType': TYPES[asset['kind']], 'placementGroup': 'DEFAULT_PROFILE'},
                'relationships': {'appStoreVersionLocalization': {'data': {'type': 'appStoreVersionLocalizations', 'id': loc}},
                                  'image': {'data': {'type': 'appAssetLibraryImages', 'id': asset['image']}}}}})
            (changed if s < 300 else log).append(f'{tag}: ' + ('placed' if s < 300 else f'FAILED {s} {json.dumps(r)[:300]}'))
    failed = [l for l in log if 'FAILED' in l]
    head = 'PROBLEM' if failed else ('PLACED' if changed else 'UP-TO-DATE')
    print(head, '— versions:', ', '.join(f"{v['attributes']['versionString']} {v['attributes']['appStoreState']}" for v in versions))
    for l in changed + log:
        print(' ', l)


def cmd_inventory(a):
    """Header/search placements on the live version, per locale. Run this BEFORE designing:
    an app may already have an approved asset whose style the new one should follow."""
    app = app_id(a.bundle_id)
    version = a.version or live_version(app)
    for locale, loc in localizations(version).items():
        _, d = call('GET', f'/v1/appStoreVersionLocalizations/{loc}/placements?limit=50&include=image')  # include= is what returns relationships
        found = [p for p in d['data'] if p['attributes']['placementType'] in TYPES.values()]
        if not found:
            print(f'{locale:6} (no header/search placement)')
        for p in found:
            iid = p['relationships']['image']['data']['id']
            _, im = call('GET', f'/v1/appAssetLibraryImages/{iid}')
            attrs = im['data']['attributes']
            kind = next(k for k, v in TYPES.items() if v == p['attributes']['placementType'])
            print(f"{locale:6} {kind:6} {attrs.get('fileName')}  {image_state(iid)}  {iid}")
            ia = attrs.get('imageAsset')
            if a.download and ia:
                os.makedirs(a.download, exist_ok=True)
                url = ia['templateUrl'].replace('{w}', str(ia['width'])).replace('{h}', str(ia['height'])).replace('{f}', 'png')
                urllib.request.urlretrieve(url, os.path.join(a.download, f'{kind}-{locale}.png'))


def cmd_cancel(a):
    st = json.load(open(a.state))
    rs = st['reviewSubmission']
    s, d = call('PATCH', f'/v1/reviewSubmissions/{rs}',
                {'data': {'type': 'reviewSubmissions', 'id': rs, 'attributes': {'canceled': True}}})
    if s >= 300:
        raise SystemExit(f'cancel: {s} {json.dumps(d)[:600]}')
    for _ in range(30):  # CANCELING → COMPLETE takes ~30-60 s; a new submission can't open until then
        s, d = call('GET', f'/v1/reviewSubmissions/{rs}')
        if d['data']['attributes']['state'] != 'CANCELING':
            break
        time.sleep(10)
    print('reviewSubmission', d['data']['attributes']['state'], '— images stay in the library (reuse with @id)')


p = argparse.ArgumentParser()
sub = p.add_subparsers(dest='cmd', required=True)
s1 = sub.add_parser('submit'); s1.add_argument('--bundle-id', required=True); s1.add_argument('--state', required=True)
s1.add_argument('--no-submit', action='store_true'); s1.add_argument('assets', nargs='+', help='kind:locale=path')
s2 = sub.add_parser('status'); s2.add_argument('--state', required=True)
s3 = sub.add_parser('place'); s3.add_argument('--state', required=True); s3.add_argument('--version', help='appStoreVersion id (default: live)')
s3.add_argument('--replace', action='store_true')
s6 = sub.add_parser('sync'); s6.add_argument('--state', required=True)
s4 = sub.add_parser('inventory'); s4.add_argument('--bundle-id', required=True); s4.add_argument('--version')
s4.add_argument('--download', help='dir to save the currently placed images')
s5 = sub.add_parser('cancel'); s5.add_argument('--state', required=True)
a = p.parse_args()
{'submit': cmd_submit, 'status': cmd_status, 'place': cmd_place, 'inventory': cmd_inventory, 'cancel': cmd_cancel, 'sync': cmd_sync}[a.cmd](a)
