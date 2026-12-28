#!/usr/bin/env python3
"""Static completeness check for boxel-catalog listings.

    python3 -I scripts/check.py <catalog-root> [listing.json ...]   # no listing = every listing

Prints BLOCK / WARN / info lines per listing. Exits 1 if any BLOCK.
Reads files only; says nothing about how a listing renders or installs.
"""
import json, os, re, sys

ROOT = os.path.abspath(sys.argv[1])
os.chdir(ROOT)
CAT = '@cardstack/catalog/'
IMP = re.compile(r'''(?:import|export)\s+(type\s+)?(?:[^'";]*?\sfrom\s+)?['"]([^'"]+)['"]''')
KIND = {'ComponentListing': {'component'}, 'FieldListing': {'field'}, 'CardListing': {'card'},
        'AppListing': {'app', 'card'}}


def load(p):
    try:
        return json.load(open(p))['data']
    except Exception:
        return None


def links(d, key):
    """Non-null links of relationship `key` (linksTo) or `key.N` (linksToMany)."""
    out = []
    for k, v in (d.get('relationships') or {}).items():
        if (k == key or k.startswith(key + '.')) and (v.get('links') or {}).get('self'):
            out.append(v['links']['self'])
    return out


def target(frm, link):
    """Repo path a card link points at, 'URL' for absolute links, None if nothing is there."""
    if re.match(r'https?://', link):
        return 'URL'
    p = os.path.normpath(link[len(CAT):] if link.startswith(CAT) else os.path.join(os.path.dirname(frm), link))
    return p + '.json' if os.path.exists(p + '.json') else p if os.path.isfile(p) else None


def module(frm, ref):
    """Repo path of a module ref, '' for a module outside the catalog, None if missing."""
    if ref.startswith(CAT):
        base = os.path.normpath(ref[len(CAT):])
    elif ref.startswith('.'):
        base = os.path.normpath(os.path.join(os.path.dirname(frm), ref))
    else:
        return ''
    base = re.sub(r'\.(gts|ts|js)$', '', base)
    return next((base + e for e in ('.gts', '.ts', '/index.gts', '/index.ts') if os.path.exists(base + e)), None)


def exports(path, name):
    """True, 'default' (exported only as the default, under another name), or False."""
    src = open(path, errors='ignore').read()
    n = re.escape(name)
    if name == 'default':
        return 'export default' in src
    if (re.search(r'export\s+(default\s+)?(abstract\s+)?(async\s+)?(class|function\*?|const|let|var|enum|interface|type)\s+%s\b' % n, src)
            or re.search(r'export\s*\{[^}]*\b%s\b' % n, src) or re.search(r'export\s+\*\s+from', src)):
        return True
    return 'default' if re.search(r'export\s+default\s+%s\b' % n, src) else False


def imports(f):
    """(specifier, repo path or None if missing) for each catalog import of f; plus outside packages."""
    local, outside = [], set()
    for m in IMP.finditer(open(f, errors='ignore').read()):
        if m.group(1):  # type-only import: erased at build, nothing to ship
            continue
        s, r = m.group(2), module(f, m.group(2))
        if r == '':
            outside.add('/'.join(s.split('/')[:2]) if s.startswith('@') else '@cardstack/base' if 'cardstack.com/base' in s else s.split('/')[0])
        else:
            local.append((s, r))
    return local, outside


def instances(seeds):
    """Install copies the examples and every card they link to, transitively."""
    seen, stack, dead = [], list(seeds), []
    while stack:
        c = stack.pop(0)
        if c in seen:
            continue
        seen.append(c)
        for k, v in ((load(c) or {}).get('relationships') or {}).items():
            l = (v.get('links') or {}).get('self')
            if not l:
                continue
            t = target(c, l)
            if t is None:
                dead.append(f'{c}: {k} links to {l}, which does not exist')
            elif t.endswith('.json'):
                stack.append(t)
    return seen, dead


def is_listing(d):
    a = (d or {}).get('meta', {}).get('adoptsFrom', {})
    return a.get('name', '').endswith('Listing') and 'catalog-app/listing/listing' in a.get('module', '')


def all_listings():
    for dp, dn, fn in os.walk('.'):
        dn[:] = [x for x in dn if x not in ('.git', 'node_modules')]
        if dp.endswith('Listing'):
            for f in fn:
                p = os.path.normpath(os.path.join(dp, f))
                if f.endswith('.json') and is_listing(load(p)):
                    yield p


def review(path, names):
    out = []
    add = lambda lvl, msg: out.append((lvl, msg))
    d = load(path)
    if not is_listing(d):
        return [('BLOCK', 'not a listing card')]
    a = d.get('attributes') or {}
    kind = d['meta']['adoptsFrom']['name']
    rel = {k: links(d, k) for k in ('specs', 'examples', 'supportingCards', 'skills', 'categories', 'tags', 'images', 'cardInfo.cardThumbnail')}

    # 1. What the catalog shows
    for f in ('name', 'summary'):
        if not (a.get(f) or '').strip():
            add('BLOCK', f'{f} is empty')
    if not rel['specs'] and kind != 'SkillListing' and kind != 'ThemeListing':
        add('BLOCK', 'no specs linked: nothing installs')
    if not rel['examples']:
        add('BLOCK', 'no examples: the page shows "No examples provided."')
    elif len(rel['examples']) < 2:
        add('WARN', 'one example: the Summary panel has room for two')
    for f in ('categories', 'tags'):
        if not rel[f]:
            add('WARN', f'no {f}: it will not show up when someone filters by {f}')
    if not rel['images']:
        add('WARN', 'no images: the detail page shows an empty preview')
    if not rel['cardInfo.cardThumbnail'] and not (a.get('cardInfo') or {}).get('cardThumbnailURL'):
        add('WARN', 'no thumbnail: the tile falls back to a monogram')
    twins = [p for p in names.get((a.get('name') or '').strip().lower(), []) if p != path]
    if twins:
        add('WARN', 'same name as ' + ', '.join(twins))

    # 2. Every link lands on a file in the repo
    resolved = {}
    for key, ls in rel.items():
        for l in ls:
            t = target(path, l)
            resolved.setdefault(key, []).append(t)
            if t == 'URL':
                add('BLOCK', f'{key}: absolute URL {l} (links must be relative)')
            elif t is None:
                add('BLOCK', f'{key}: {l} does not exist')
    files = lambda key: [t for t in resolved.get(key, []) if t and t != 'URL']

    # 3. Each spec points at a real export and describes itself
    spec_mods, types = set(), set()
    for s in files('specs'):
        sa = (load(s) or {}).get('attributes') or {}
        ref = sa.get('ref') or {}
        types.add(sa.get('specType') or 'util')
        m = module(s, ref.get('module') or '')
        if m is None:
            add('BLOCK', f'{s}: module {ref.get("module")} does not exist')
        if not m:  # '' = a definition from outside the catalog (base): nothing to copy
            continue
        spec_mods.add(m)
        ex = exports(m, ref.get('name') or '')
        if ex == 'default':
            add('WARN', f'{s}: {m} exports {ref.get("name")} only as default; the ref name should be "default"')
        elif not ex:
            add('BLOCK', f'{s}: {m} does not export {ref.get("name")}')
        for f in ('cardDescription', 'readMe'):
            if not (sa.get(f) or '').strip():
                add('WARN', f'{s}: {f} is empty')
    if kind in KIND and files('specs') and not (types & KIND[kind]):
        add('BLOCK', f'{kind} links no {"/".join(sorted(KIND[kind]))} spec (has: {", ".join(sorted(types))})')

    # 4. Standalone. Install copies the module of each linked spec and of each copied card, verbatim,
    #    and nothing else (planModuleInstall / planInstanceInstall in runtime-common/catalog.ts).
    shipped, dead = instances(files('examples') + files('supportingCards'))
    for msg in dead:
        add('BLOCK', msg)
    inst_mods = set()
    for c in shipped:
        ad = (load(c) or {}).get('meta', {}).get('adoptsFrom', {})
        m = module(c, ad.get('module') or '')
        if m:
            inst_mods.add(m)
        elif m is None:
            add('BLOCK', f'{c}: adopts from {ad.get("module")}, which does not exist')
    copied, outside, used = spec_mods | inst_mods, set(), set(inst_mods)
    for f in sorted(copied):
        local, pkgs = imports(f)
        outside |= pkgs
        for spec, m in local:
            if m is None:
                add('BLOCK', f'{f}: import {spec} does not resolve')
            elif not spec.startswith('.'):
                used.add(m)
                add('WARN', f'{f} imports {spec} by its catalog address: the installed copy keeps running the catalog\'s version'
                    + (', and the copy of it that installs is never used' if m in copied else ''))
            elif m not in copied:
                add('BLOCK', f'{f} imports {spec}, but no linked spec copies {m}: the import breaks after install')
            else:
                used.add(m)
    for m in sorted(inst_mods - spec_mods):
        add('WARN', f'no linked spec for {m} (install copies it with its example; "Update Specs" would link it)')
    if inst_mods:
        for m in sorted(spec_mods - used):
            add('WARN', f'nothing that installs uses {m}: either it is extra, or the examples do not show it')

    add('info', f'{kind}: {len(rel["specs"])} specs, {len(rel["examples"])} examples, {len(rel["supportingCards"])} supporting, {len(rel["skills"])} skills, {len(rel["images"])} images')
    hosts = sorted({h for f in copied for h in re.findall(r'https?://([\w.-]+)', open(f, errors='ignore').read())} - {'cardstack.com', 'www.w3.org'})
    add('info', 'hosts named in the code that installs: ' + (', '.join(hosts) or 'none'))
    add('info', 'imports from outside the catalog: ' + (', '.join(sorted(outside)) or 'none'))
    return out


if __name__ == '__main__':
    every = list(all_listings())
    names = {}
    for p in every:
        names.setdefault(((load(p).get('attributes') or {}).get('name') or '').strip().lower(), []).append(p)
    blocked = 0
    for p in [os.path.relpath(os.path.abspath(x), ROOT) for x in sys.argv[2:]] or every:
        res = review(p, names)
        b, w = (sum(1 for l, _ in res if l == x) for x in ('BLOCK', 'WARN'))
        blocked += b
        print(f'\n== {p}  ({b} block, {w} warn)')
        for lvl, msg in sorted(res, key=lambda r: ('BLOCK', 'WARN', 'info').index(r[0])):
            print(f'  {lvl:5} {msg}')
    sys.exit(1 if blocked else 0)
