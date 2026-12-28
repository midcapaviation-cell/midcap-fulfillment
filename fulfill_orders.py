#!/usr/bin/env python3
"""Midcap Aviation - zero-AI Printful custom-order fulfillment (GitHub Actions).

Polls Printful for DRAFT orders (Etsy personalized orders are imported as drafts,
"Requires personalization"), reads the buyer's personalization, runs the existing
print-files/process_order.py generator, builds the approved "shifted" back print
(art top 2.98 in below the canvas top, as in print-files/back-shifted/), hosts the
PNG at a public URL, and attaches it to the draft item - keeping the front chest
mark and sleeve flag files that are already on the draft.

AUTO_CONFIRM=false (default): the draft stays a draft and a "Proof Ready" email
goes to ALERT_EMAIL so Jeremy can send the proof to the buyer and confirm.
AUTO_CONFIRM=true: the draft is confirmed (POST /orders/{id}/confirm).
Anything unclear -> "NEEDS REVIEW" email, Printful draft left untouched.

  python fulfill_orders.py                 # live run (GitHub Actions)
  python fulfill_orders.py --dry-run       # samples/mock_orders.json, no network APIs
"""
import argparse, datetime, email, email.header, email.utils, hashlib, html, imaplib
import json, os, re, shutil, smtplib, subprocess, sys, time, traceback
from email.message import EmailMessage

HERE = os.path.dirname(os.path.abspath(__file__))
PF_DIR = os.path.join(HERE, 'print-files')
API = 'https://api.printful.com'
MARKER = 'AUTO_PROCESSED'
REVIEW_MARK = 'AUTO_REVIEW'
DEFAULT_STORE = '19242959'
DEFAULT_ALERT = 'midcapaviation@gmail.com'
CANVAS = (3600, 4800)

# Printful file-library IDs of the left-chest MIDCAP AVIATION mark (used only if the draft item has no front file)
CHEST_LIBRARY_IDS = {'navy': 1155314145, 'sand': 1155314151}


def log(*a):
    print(*a, flush=True)


def env_bool(name, default=False):
    v = os.environ.get(name)
    if v is None or v.strip() == '':
        return default
    return v.strip().lower() in ('1', 'true', 'yes', 'on')


# ------------------------------------------------------------------ state
class State:
    """Local record of handled drafts (cached between GitHub Actions runs).
    Printful itself is the durable record for processed orders: the attached file
    name carries AUTO_PROCESSED, so a lost state file never causes re-processing."""
    def __init__(self, path):
        self.path = path
        try:
            self.data = json.load(open(path, encoding='utf8'))
        except Exception:
            self.data = {}
        self.data.setdefault('orders', {})

    def get(self, oid):
        return self.data['orders'].get(str(oid))

    def put(self, oid, **kw):
        rec = self.data['orders'].setdefault(str(oid), {})
        rec.update(kw)
        rec['updated'] = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')

    def save(self):
        os.makedirs(os.path.dirname(os.path.abspath(self.path)), exist_ok=True)
        tmp = self.path + '.tmp'
        json.dump(self.data, open(tmp, 'w', encoding='utf8'), indent=1, sort_keys=True)
        os.replace(tmp, self.path)


# ------------------------------------------------------------------ Printful API
class Printful:
    def __init__(self, token, store):
        import requests
        self.s = requests.Session()
        self.s.headers.update({'Authorization': f'Bearer {token}', 'X-PF-Store-Id': str(store)})

    def req(self, method, path, **kw):
        url = path if path.startswith('http') else API + path
        for attempt in range(5):
            r = self.s.request(method, url, timeout=90, **kw)
            if r.status_code == 429:
                wait = int(r.headers.get('Retry-After') or 30)
                log(f'  Printful rate limit, waiting {wait}s')
                time.sleep(min(wait, 120))
                continue
            if r.status_code >= 400:
                raise RuntimeError(f'Printful {method} {path} -> HTTP {r.status_code}: {r.text[:500]}')
            return r.json()
        raise RuntimeError(f'Printful {method} {path}: rate limited repeatedly')

    def drafts(self):
        out, offset = [], 0
        while True:
            j = self.req('GET', f'/orders?status=draft&limit=100&offset={offset}')
            res = j.get('result') or []
            out += res
            total = (j.get('paging') or {}).get('total', len(out))
            offset += len(res)
            if not res or offset >= total:
                return out

    def order(self, oid):
        return self.req('GET', f'/orders/{oid}')['result']

    def update(self, oid, payload):
        return self.req('PUT', f'/orders/{oid}', json=payload)['result']

    def confirm(self, oid):
        return self.req('POST', f'/orders/{oid}/confirm')['result']

    def add_file(self, url, filename):
        return self.req('POST', '/files', json={'url': url, 'filename': filename})['result']

    def file(self, fid):
        return self.req('GET', f'/files/{fid}')['result']


# ------------------------------------------------------------------ public hosting of generated PNGs
class HostError(RuntimeError):
    pass


class FileHost:
    """Printful never accepts raw bytes: POST /files and order files take a publicly
    reachable URL that Printful downloads. Two hosting modes:
      github-release (default): upload the PNG as an asset of a release in THIS repo and
        use its browser_download_url. Works only if the repository is PUBLIC.
      url-template: upload somewhere else and build the URL from FILE_URL_TEMPLATE
        (placeholders {filename} {order_id}); optional FILE_UPLOAD_CMD is run first with
        FILE_PATH, FILE_NAME, ORDER_ID in the environment.
    """
    def __init__(self):
        self.mode = (os.environ.get('FILE_HOST') or 'github-release').strip().lower()
        self.repo = os.environ.get('GITHUB_REPOSITORY', '')
        self.token = os.environ.get('GITHUB_TOKEN', '')
        self.tag = os.environ.get('RELEASE_TAG') or 'print-files'
        self._release = None
        self._public = None

    def check(self):
        """Fail early (before touching any order) if hosting cannot work."""
        if self.mode == 'url-template':
            if not os.environ.get('FILE_URL_TEMPLATE'):
                raise HostError('FILE_HOST=url-template but FILE_URL_TEMPLATE is not set')
            return
        if self.mode != 'github-release':
            raise HostError(f'unknown FILE_HOST "{self.mode}" (use github-release or url-template)')
        if not (self.repo and self.token):
            raise HostError('GITHUB_REPOSITORY / GITHUB_TOKEN not available for GitHub release hosting')
        import requests
        r = requests.get(f'https://api.github.com/repos/{self.repo}', headers=self._gh(), timeout=60)
        if r.status_code != 200:
            raise HostError(f'cannot read repository {self.repo}: HTTP {r.status_code}')
        self._public = not r.json().get('private', True)
        if not self._public and not env_bool('ALLOW_PRIVATE_REPO_ASSETS'):
            raise HostError(f'repository {self.repo} is private: Printful cannot download release assets from a private '
                            'repository. Make the repository public (print files only, no secrets) or set FILE_HOST=url-template.')

    def _gh(self):
        return {'Authorization': f'Bearer {self.token}', 'Accept': 'application/vnd.github+json',
                'X-GitHub-Api-Version': '2022-11-28'}

    def _get_release(self):
        import requests
        if self._release:
            return self._release
        r = requests.get(f'https://api.github.com/repos/{self.repo}/releases/tags/{self.tag}', headers=self._gh(), timeout=60)
        if r.status_code == 404:
            r = requests.post(f'https://api.github.com/repos/{self.repo}/releases', headers=self._gh(), timeout=60,
                              json={'tag_name': self.tag, 'name': 'Custom order print files',
                                    'body': 'Print files generated for personalized Etsy orders. Printful downloads them from here.'})
        if r.status_code not in (200, 201):
            raise HostError(f'cannot open release "{self.tag}": HTTP {r.status_code} {r.text[:300]}')
        self._release = r.json()
        return self._release

    def publish(self, path, filename, order_id):
        import requests
        if self.mode == 'url-template':
            cmd = os.environ.get('FILE_UPLOAD_CMD')
            if cmd:
                env = dict(os.environ, FILE_PATH=os.path.abspath(path), FILE_NAME=filename, ORDER_ID=str(order_id))
                p = subprocess.run(cmd, shell=True, env=env, capture_output=True, text=True)
                if p.returncode != 0:
                    raise HostError(f'FILE_UPLOAD_CMD failed (exit {p.returncode}): {(p.stderr or p.stdout)[-400:]}')
            url = os.environ['FILE_URL_TEMPLATE'].format(filename=filename, order_id=order_id)
        else:
            rel = self._get_release()
            for a in rel.get('assets', []):
                if a.get('name') == filename:   # re-run: replace the old asset
                    requests.delete(f'https://api.github.com/repos/{self.repo}/releases/assets/{a["id"]}', headers=self._gh(), timeout=60)
            up = rel['upload_url'].split('{')[0]
            h = dict(self._gh(), **{'Content-Type': 'image/png'})
            r = requests.post(up, params={'name': filename}, headers=h, data=open(path, 'rb').read(), timeout=300)
            if r.status_code != 201:
                raise HostError(f'release asset upload failed: HTTP {r.status_code} {r.text[:300]}')
            url = r.json()['browser_download_url']
        # make sure the URL really serves the PNG before handing it to Printful
        for i in range(6):
            try:
                g = requests.get(url, timeout=60)
                if g.status_code == 200 and g.content[:8] == b'\x89PNG\r\n\x1a\n':
                    if hashlib.sha256(g.content).hexdigest() == hashlib.sha256(open(path, 'rb').read()).hexdigest():
                        return url
            except Exception:
                pass
            time.sleep(5)
        raise HostError(f'hosted file is not publicly downloadable or differs from the generated PNG: {url}')


# ------------------------------------------------------------------ Gmail (IMAP read, SMTP send)
def _decode(s):
    if s is None:
        return ''
    return ''.join(p.decode(c or 'utf8', 'replace') if isinstance(p, bytes) else p for p, c in email.header.decode_header(s))


def _msg_text(msg):
    parts = []
    for part in msg.walk():
        ct = part.get_content_type()
        if ct in ('text/plain', 'text/html') and not part.get_filename():
            try:
                t = part.get_payload(decode=True).decode(part.get_content_charset() or 'utf8', 'replace')
            except Exception:
                continue
            if ct == 'text/html':
                t = re.sub(r'(?is)<(script|style).*?</\1>', ' ', t)
                t = re.sub(r'(?i)<br\s*/?>|</p>|</div>|</tr>|</li>|</h\d>', '\n', t)
                t = re.sub(r'<[^>]+>', ' ', t)
                t = html.unescape(t)
            parts.append(t)
    return '\n'.join(parts)


class Gmail:
    def __init__(self):
        self.user = os.environ.get('GMAIL_USER', '')
        self.pw = os.environ.get('GMAIL_APP_PASSWORD', '')
        self.alert = os.environ.get('ALERT_EMAIL') or DEFAULT_ALERT
        self._cache = {}

    @property
    def can_read(self):
        return bool(self.user and self.pw)

    def sale_email_text(self, external_id):
        """Text of the Etsy 'You made a sale' email for this Etsy order/receipt id, or None."""
        if not (self.can_read and external_id):
            return None
        if external_id in self._cache:
            return self._cache[external_id]
        text = None
        M = imaplib.IMAP4_SSL('imap.gmail.com', 993)
        try:
            M.login(self.user, self.pw)
            M.select('"[Gmail]/All Mail"', readonly=True)
            since = (datetime.date.today() - datetime.timedelta(days=45)).strftime('%d-%b-%Y')
            typ, data = M.search(None, 'FROM', '"etsy.com"', 'SINCE', since, 'TEXT', f'"{external_id}"')
            ids = (data[0] or b'').split() if typ == 'OK' else []
            for mid in reversed(ids):
                typ, md = M.fetch(mid, '(RFC822)')
                if typ != 'OK' or not md or not isinstance(md[0], tuple):
                    continue
                msg = email.message_from_bytes(md[0][1])
                body = _msg_text(msg)
                subj = _decode(msg.get('Subject'))
                if str(external_id) in body or str(external_id) in subj:
                    text = subj + '\n' + body
                    if re.search(r'sale|order', subj, re.I):
                        break
        finally:
            try:
                M.logout()
            except Exception:
                pass
        self._cache[external_id] = text
        return text

    def send(self, subject, body, attachments=()):
        if not (self.user and self.pw):
            log(f'  (email not sent: GMAIL_USER / GMAIL_APP_PASSWORD not set) subject: {subject}')
            return False
        m = EmailMessage()
        m['From'] = self.user
        m['To'] = self.alert
        m['Subject'] = subject
        m.set_content(body)
        for p in attachments:
            if p and os.path.exists(p):
                m.add_attachment(open(p, 'rb').read(), maintype='image', subtype='png', filename=os.path.basename(p))
        with smtplib.SMTP_SSL('smtp.gmail.com', 465, timeout=60) as s:
            s.login(self.user, self.pw)
            s.send_message(m)
        return True


# ------------------------------------------------------------------ order / item interpretation
def item_text(item):
    prod = item.get('product') or {}
    return ' '.join(str(x) for x in (item.get('name'), prod.get('name'), item.get('sku')) if x)


def classify(item):
    """-> (design, product) design: homefield | yourplane | None (not personalized)."""
    t = item_text(item).lower()
    product = 'hoodie' if re.search(r'hoodie|sweatshirt', t) else 'trucker' if re.search(r'\b(trucker|hat|cap)\b', t) else 'tee'
    if re.search(r'home\s*-?\s*field|airport diagram', t):
        return 'homefield', product
    if re.search(r'your\s*plane|tail number|personalized airplane|n-number', t):
        return 'yourplane', product
    return None, product


def colour_of(item):
    prod = item.get('product') or {}
    # Prefer the synced item name (the Etsy variant the buyer chose); the catalog product name is the fallback.
    cand = None
    for t in (item.get('name'), prod.get('name')):
        m = re.search(r'\(([^()]*)\)\s*$', str(t or ''))
        if m and re.search(r'(?i)navy|sand|tan', m.group(1)):
            cand = m.group(1)
            break
    if cand is None:
        cand = ' '.join(str(x) for x in (item.get('name'), prod.get('name')) if x)
    c = cand.lower()
    if 'navy' in c:
        return 'Navy'
    if 'sand' in c or 'tan' in c:
        return 'Sand'          # Etsy calls Printful's Sand "Tan"
    return cand.strip()


def size_of(item):
    prod = item.get('product') or {}
    t = ' '.join(str(x) for x in (item.get('name'), prod.get('name')) if x)
    m = re.search(r'\(([^()]*)\)\s*$', t)
    if m:
        parts = [p.strip() for p in m.group(1).split('/')]
        if len(parts) > 1:
            return parts[-1]
    return ''


PERSO_KEYS = re.compile(r'personali|customi[sz]ation', re.I)
SKIP_KEYS = {'files', 'product', 'retail_price', 'price', 'name', 'sku', 'external_id'}

# Etsy custom-option titles / prompts that Printful copies in front of the buyer's text.
PROMPT_LABELS = [
    r'personali[sz]ation(?:\s+(?:request|details|text))?',
    r'home\s*airport\s*code', r'home\s*-?\s*field(?:\s*code)?', r'airport\s*(?:code|identifier|id)',
    r'tail\s*number(?:\s*\(n-?number\))?', r'n-?number', r'registration(?:\s*number)?',
    r'plane\s*profile', r'profile', r'wing\s*type',
]
LABEL_RX = re.compile(r'(?i)(?<![a-z])(' + '|'.join(PROMPT_LABELS) + r')\s*(?:\([^)]*\))?\s*[:：\-]\s*')


def printful_personalization(item):
    """Buyer personalization carried on the Printful order item.
    Live Etsy orders arrive with it on the item as e.g. "Personalization: Home airport code: KVAD".
    Returns a list of raw strings (labels still attached; clean_personalization strips them)."""
    found = []
    def add(v):
        v = str(v).strip()
        if v and v not in found:
            found.append(v)
    def walk(obj, key=''):
        if isinstance(obj, dict):
            # option entry {"id"/"name": ..., "value": ...}
            if 'value' in obj and ('id' in obj or 'name' in obj) and not isinstance(obj.get('value'), (dict, list)):
                label = str(obj.get('name') or obj.get('id') or '')
                val = obj.get('value')
                if val not in (None, '') and (PERSO_KEYS.search(label) or PERSO_KEYS.search(key) or LABEL_RX.search(label + ':')):
                    add(f'{label.replace("_", " ")}: {val}' if label and not PERSO_KEYS.fullmatch(label.strip()) else val)
                return
            for k, v in obj.items():
                if str(k) in SKIP_KEYS:
                    continue
                walk(v, str(k))
        elif isinstance(obj, list):
            for v in obj:
                walk(v, key)
        elif isinstance(obj, str) and obj.strip():
            if PERSO_KEYS.search(key) or re.search(r'(?i)personali[sz]ation\s*:', obj):
                add(obj)
    for k, v in item.items():
        if k in SKIP_KEYS:
            continue
        walk(v, str(k))
    return found


def email_personalization(text, design, n_items_personalized):
    """Pull the buyer's personalization from an Etsy sale email body (fallback only)."""
    if not text:
        return []
    t = text.replace('\r', '')
    out = []
    for m in re.finditer(r'(?im)^\s*(tail number[^\n:]*|plane profile[^\n:]*|home airport code[^\n:]*|home field[^\n:]*|personali[sz]ation[^\n:]*)\s*:\s*(.*)$', t):
        label, val = m.group(1).strip(), m.group(2).strip()
        if val and not re.match(r'(?i)^(not provided|none|-)$', val):
            out.append(f'{label}: {val}')
    if out:
        return out
    m = re.search(r'(?is)personali[sz]ation\s*:?\s*\n?(.*?)(?:\n\s*\n|quantity|price|item total|transaction|$)', t)
    if m and m.group(1).strip():
        return [' '.join(m.group(1).split())]
    return []


def clean_personalization(design, raws):
    """Strip Etsy prompt prefixes ("Personalization:", "Home airport code:", "Tail number:", ...)
    and return (note, profile, buyer_text). Labels left in the note make process_order.py read
    words like CODE as airport identifiers ("More than one airport identifier found: CODE, KVAD")."""
    text = '\n'.join(raws)
    profile = ''
    # 2026-12-28: capture the FULL option chosen in the separate "Plane profile" field, including its number
    # ("Low-wing 3" must stay "Low-wing 3", never collapse to "Low-wing"). Nine generic options:
    # High-wing, Low-wing 1..5, Taildragger 1..3. A plain "Low-wing" stays "Low-wing" (= Low-wing 2 downstream).
    m = re.search(r'(?i)(?:plane\s*profile|wing\s*type|profile)\s*[:：\-]\s*'
                  r'((?:high|low)\s*-?\s*wing(?:\s*-?\s*(?:[0-9]+|one|two|three|four|five)\b)?'
                  r'|tail\s*-?\s*draggers?(?:\s*-?\s*(?:[0-9]+|one|two|three)\b)?)', text)
    if m:
        profile = ' '.join(m.group(1).split())
    parts = []
    pieces = re.split(r'[\n;|]+', text)
    for piece in pieces:
        piece = piece.strip()
        if not piece:
            continue
        labels = list(LABEL_RX.finditer(piece))
        if not labels:
            for sub in [x.strip() for x in piece.split(',') if x.strip()]:
                parts.append(sub)
            continue
        lead = piece[:labels[0].start()].strip(' ,')
        if lead:
            parts.append(lead)
        for i, lm in enumerate(labels):
            end = labels[i + 1].start() if i + 1 < len(labels) else len(piece)
            val = piece[lm.end():end].strip(' ,')
            lab = lm.group(1).lower()
            if re.match(r'personali', lab):
                if val:
                    parts.append(val)
                continue
            if 'profile' in lab or 'wing' in lab:
                if val:
                    parts.append(val)
                continue
            if not val or re.match(r'(?i)^(not provided|none|-)$', val):
                continue
            if ('home' in lab or 'airport' in lab) and design == 'yourplane':
                parts.append('home field ' + val)
            else:
                parts.append(val)
    seen, out = set(), []
    for p_ in parts:
        k = p_.lower()
        if k not in seen:
            seen.add(k)
            out.append(p_)
    note = ', '.join(out)
    # safety net: no prompt label may survive into the note
    note = LABEL_RX.sub('', note)
    note = re.sub(r'\s*,\s*(,\s*)+', ', ', note).strip(' ,')
    return note, profile, ' | '.join(raws)


def item_marked(item):
    for f in item.get('files') or []:
        if MARKER in str(f.get('filename') or ''):
            return True
    return False


# ------------------------------------------------------------------ generator
def run_generator(order_key, design, product, colour, size, note, profile, out_root):
    prod_s = {'tee': 'tee', 'hoodie': 'hoodie', 'trucker': 'trucker hat'}[product]
    design_s = 'Home Field' if design == 'homefield' else 'Your Plane'
    cmd = [sys.executable, 'process_order.py', '--order-id', order_key, '--product', f'{design_s} {prod_s}',
           '--color', colour or '', '--note', note or '', '--out-root', out_root]
    if size:
        cmd += ['--size', size]
    if profile:
        cmd += ['--profile', profile]
    p = subprocess.run(cmd, cwd=PF_DIR, capture_output=True, text=True,
                       env=dict(os.environ, NODE_PATH=os.environ.get('NODE_PATH', os.path.join(HERE, 'node_modules'))))
    out = (p.stdout or '') + (p.stderr or '')
    folder = os.path.join(out_root, re.sub(r'[^A-Za-z0-9_-]+', '-', order_key).strip('-') or 'order')
    status = 'PROOF READY' if 'STATUS: PROOF READY' in out else 'NEEDS REVIEW' if 'STATUS: NEEDS REVIEW' in out else 'ERROR'
    reasons = [l[len('REVIEW:'):].strip() for l in out.splitlines() if l.startswith('REVIEW:')]
    if status == 'ERROR':
        reasons.append(f'process_order.py exit {p.returncode}: {out.strip()[-600:]}')
    return dict(rc=p.returncode, status=status, reasons=reasons, folder=folder, output=out, cmd=' '.join(cmd))


def _alpha_rows(im, thr=8):
    import numpy as np
    a = np.array(im.convert('RGBA'))[..., 3]
    return np.where((a > thr).any(1))[0]


def make_shifted_back(src, dst, design, colour):
    """Move the generated tee/hoodie back print down by the approved safe shift:
        shift = min(780, 4800 - 76 - bbox[3])
    so the art sits about 2.1-2.6 in lower, without clipping the MIDCAP AVIATION line at the bottom.
    Your Plane tee/hoodie backs first get the listing's MIDCAP AVIATION maker's-mark line."""
    from PIL import Image
    import numpy as np
    im = Image.open(src)
    if im.size != CANVAS:
        raise RuntimeError(f'unexpected back print size {im.size} for {src}')
    info = {}
    if design == 'yourplane':
        # Custom Your Plane tee/hoodie backs get the same MIDCAP AVIATION maker's-mark line as the
        # approved listing backs (makers_mark.py: IBM Plex Mono SemiBold, 0.20 in cap, 0.20 em tracking,
        # centred, cap top 0.30 in below the lowest art ink; Khaki #B3AB8B on Navy, True Navy #1E2C4A on Sand).
        # Added BEFORE the shift so the mark moves down with the art. Trucker embroidery never comes here.
        sys.path.insert(0, PF_DIR)
        sys.path.insert(0, os.path.join(PF_DIR, 'templates'))
        sys.path.insert(0, os.path.join(PF_DIR, 'templates', 'aviation'))
        import makers_mark as MM
        tmp = dst + '.mm.png'
        im.convert('RGBA').save(tmp, dpi=(300, 300), icc_profile=im.info.get('icc_profile'))
        plan = MM.plan(tmp)
        plan['color'] = '#B3AB8B' if (colour or '').lower() == 'navy' else '#1E2C4A'
        MM.apply_png(tmp, p=plan)
        im = Image.open(tmp)
        im.load()
        os.unlink(tmp)
        info['makers_mark'] = 'added (%s, cap top %.3f in below art bottom %.3f in)' % (
            plan['color'], float(plan['cap_top']), float(plan['art_bottom']))
    rgba = im.convert('RGBA')
    bbox = rgba.getchannel('A').point(lambda v: 255 if v > 8 else 0).getbbox()
    if not bbox:
        raise RuntimeError(f'back print is empty: {src}')
    shift = min(780, 4800 - 76 - bbox[3])
    if shift < 0:
        raise RuntimeError(f'back print art reaches row {bbox[3]}, no room to shift safely')
    arr = np.array(rgba)
    out = np.zeros_like(arr)
    if shift:
        out[shift:] = arr[:arr.shape[0] - shift]
    else:
        out = arr
    res = Image.fromarray(out, 'RGBA')
    res.save(dst, dpi=(300, 300), icc_profile=im.info.get('icc_profile'), optimize=True)
    nb = res.getchannel('A').point(lambda v: 255 if v > 8 else 0).getbbox()
    info.update(bbox_before=list(bbox), shift_px=int(shift), shift_in=round(shift / 300, 3),
                bbox_after=list(nb), art_top_in=round(nb[1] / 300, 3), art_bottom_in=round(nb[3] / 300, 3))
    return info


def find_outputs(folder, design, product):
    import glob
    files = sorted(glob.glob(os.path.join(folder, '**', '*'), recursive=True))
    res = {}
    for p in files:
        b = os.path.basename(p)
        if not b.endswith('.png'):
            continue
        if product == 'trucker' and b.endswith('_trucker-embroidery.png'):
            res['print'] = p
        elif product in ('tee', 'hoodie') and re.search(r'-(back)_', b) and '_proof' not in b:
            res['print'] = p
        if b.endswith('_proof.png'):
            res['proof'] = p
    if 'print' not in res and product == 'trucker':
        for p in files:
            if p.endswith('_trucker-embroidery.png'):
                res['print'] = p
    return res


# ------------------------------------------------------------------ Printful payload
def file_ref(f):
    """Reference an existing file on the draft without changing it."""
    d = {}
    if f.get('id'):
        d['id'] = f['id']
    elif f.get('url'):
        d['url'] = f['url']
    if f.get('type'):
        d['type'] = f['type']
    if f.get('position'):
        d['position'] = f['position']
    return d


def build_item_update(item, product, new_file, colour):
    """new_file: dict(id=..., filename=...) or dict(url=...). Returns the item payload."""
    existing = item.get('files') or []
    files = []
    if product == 'trucker':
        target_types = [f.get('type') for f in existing if str(f.get('type', '')).startswith(('embroidery_front', 'front', 'default'))]
        ttype = target_types[0] if target_types else 'embroidery_front'
        nf = dict(new_file, type=ttype)
        for f in existing:
            if f.get('type') == ttype and f.get('position'):
                nf['position'] = f['position']
        files.append(nf)
        for f in existing:
            if f.get('type') != ttype and f.get('type') != 'preview':
                files.append(file_ref(f))
    else:
        back = [f for f in existing if f.get('type') == 'back']
        nf = dict(new_file, type='back')
        if back and back[0].get('position'):
            nf['position'] = back[0]['position']
        kept = [f for f in existing if f.get('type') not in ('back', 'preview')]
        files += [file_ref(f) for f in kept]
        files.append(nf)
        if not any(f.get('type') in ('front', 'default', 'front_large') for f in kept):
            lid = CHEST_LIBRARY_IDS.get((colour or '').lower())
            if lid:
                files.append({'id': lid, 'type': 'front'})
    upd = {'id': item['id'], 'files': files}
    for k in ('variant_id', 'sync_variant_id', 'quantity', 'external_id'):
        if item.get(k) not in (None, ''):
            upd[k] = item[k]
    if item.get('options'):
        upd['options'] = item['options']
    return upd


def wait_file_ok(pf, fid, timeout=240):
    t0 = time.time()
    while True:
        f = pf.file(fid)
        st = f.get('status')
        if st == 'ok':
            return f
        if st in ('failed',):
            raise RuntimeError(f'Printful could not process file {fid}: {f}')
        if time.time() - t0 > timeout:
            raise RuntimeError(f'Printful file {fid} still "{st}" after {timeout}s')
        time.sleep(6)


# ------------------------------------------------------------------ per-order processing
def dashboard_link(oid):
    return f'https://www.printful.com/dashboard/default/orders/{oid}'


def process_draft(order, ctx):
    oid = order['id']
    ext = str(order.get('external_id') or '')
    items = order.get('items') or []
    perso = [(it, *classify(it)) for it in items]
    perso = [(it, d, p) for it, d, p in perso if d]
    if not perso:
        return dict(result='skip', reason='no personalized items')
    if all(item_marked(it) for it, _, _ in perso):
        return dict(result='skip', reason='already has AUTO_PROCESSED file attached')
    st = ctx['state'].get(oid)
    fingerprint = hashlib.sha1(json.dumps([(it.get('id'), it.get('options'), it.get('name')) for it, _, _ in perso], sort_keys=True, default=str).encode()).hexdigest()[:12]
    if st and st.get('status') == 'review' and st.get('fingerprint') == fingerprint and not ctx['retry_review']:
        return dict(result='skip', reason='already flagged NEEDS REVIEW (unchanged)')
    if st and st.get('status') == 'processed':
        return dict(result='skip', reason='already processed (state file)')

    email_text, email_err = None, None
    results = []
    for n, (it, design, product) in enumerate(perso, 1):
        if item_marked(it):
            results.append(dict(item=it, design=design, product=product, status='ALREADY'))
            continue
        colour = colour_of(it)
        size = size_of(it)
        pairs = printful_personalization(it)
        source = 'Printful item fields' if pairs else ''
        if not pairs and ext and ctx['gmail'] is not None:
            try:
                if email_text is None and email_err is None:
                    email_text = ctx['gmail'].sale_email_text(ext) or ''
                pairs = email_personalization(email_text, design, len(perso))
                source = 'Etsy sale email' if pairs else ''
            except Exception as e:
                email_err = f'{type(e).__name__}: {e}'
        note, profile, buyer_raw = clean_personalization(design, pairs)
        if not pairs and not (design == 'homefield'):
            results.append(dict(item=it, design=design, product=product, colour=colour, status='NEEDS REVIEW',
                                note=buyer_raw, reasons=['No buyer personalization found in the Printful order'
                                                         + (f' or in the Etsy sale email for Etsy order {ext}' if ext else '')
                                                         + (f' (Gmail read failed: {email_err})' if email_err else '')]))
            continue
        if not pairs and design == 'homefield':
            source = 'blank Home Field box -> KFDK default'
        key = f'PF{oid}-{it["id"]}'
        g = run_generator(key, design, product, colour, size, note, profile, ctx['out_root'])
        r = dict(item=it, design=design, product=product, colour=colour, size=size, note=buyer_raw, parsed_note=note,
                 profile=profile, source=source, generator=g['cmd'])
        if g['status'] != 'PROOF READY':
            r.update(status='NEEDS REVIEW', reasons=g['reasons'] or [g['status']])
            results.append(r)
            continue
        outs = find_outputs(g['folder'], design, product)
        if 'print' not in outs:
            r.update(status='NEEDS REVIEW', reasons=['generator reported PROOF READY but no print PNG was found'])
            results.append(r)
            continue
        os.makedirs(ctx['deliver'], exist_ok=True)
        if product == 'trucker':
            final = os.path.join(ctx['deliver'], f'{MARKER}_{oid}_{it["id"]}_trucker-embroidery.png')
            shutil.copyfile(outs['print'], final)
            r['shift'] = 'n/a (embroidery)'
        else:
            final = os.path.join(ctx['deliver'], f'{MARKER}_{oid}_{it["id"]}_back.png')
            try:
                r['shift'] = make_shifted_back(outs['print'], final, design, colour)
            except Exception as e:
                r.update(status='NEEDS REVIEW', reasons=[f'could not build the shifted back print: {e}'])
                results.append(r)
                continue
        from PIL import Image
        with Image.open(final) as chk:
            chk.verify()
        r.update(status='PROOF READY', print_png=final, proof_png=outs.get('proof') or final,
                 generated_png=outs['print'], bytes=os.path.getsize(final))
        results.append(r)

    bad = [r for r in results if r['status'] == 'NEEDS REVIEW']
    if bad:
        return dict(result='review', items=results, fingerprint=fingerprint, ext=ext)
    return dict(result='ready', items=results, fingerprint=fingerprint, ext=ext)


def attach_and_finish(order, res, ctx):
    pf = ctx['pf']
    oid = order['id']
    updates = []
    previews = []
    for r in res['items']:
        it = r['item']
        if r['status'] == 'ALREADY':
            updates.append({'id': it['id'], 'files': [file_ref(f) for f in it.get('files') or [] if f.get('type') != 'preview']})
            continue
        fname = os.path.basename(r['print_png'])
        if ctx['dry_payloads'] is not None:
            url = 'https://example.invalid/dry-run/' + fname   # dry run: no upload
            r['hosted_url'] = url
            updates.append(build_item_update(it, r['product'], {'url': url, 'filename': fname}, r['colour']))
            continue
        url = ctx['host'].publish(r['print_png'], fname, oid)
        lib = pf.add_file(url, fname)
        lib = wait_file_ok(pf, lib['id'])
        r['hosted_url'] = url
        r['printful_file_id'] = lib['id']
        if lib.get('preview_url'):
            previews.append(lib['preview_url'])
        updates.append(build_item_update(it, r['product'], {'id': lib['id'], 'filename': fname}, r['colour']))
    untouched = [it for it in order.get('items') or [] if it['id'] not in {u['id'] for u in updates}]
    payload = {'items': updates + [{'id': it['id']} for it in untouched]}
    r2 = ctx['dry_payloads']
    if r2 is not None:
        r2.append(dict(order_id=oid, put=f'PUT /orders/{oid}', payload=payload))
        return payload
    pf.update(oid, payload)
    if ctx['auto_confirm']:
        pf.confirm(oid)
    return payload


# ------------------------------------------------------------------ emails
def proof_email(order, res, auto_confirm, attached):
    oid = order['id']
    lines = [f'Printful draft order {oid} (Etsy order {res.get("ext") or "?"})', '',
             ('The custom print file is attached to the draft and the order was CONFIRMED automatically (AUTO_CONFIRM=true).'
              if auto_confirm else
              'The custom print file is attached to the Printful draft. The order is still a DRAFT and has NOT been confirmed.'), '']
    atts = []
    for r in res['items']:
        it = r['item']
        lines += [f'Item {it["id"]}: {item_text(it)}',
                  f'  Design: {"Home Field" if r["design"] == "homefield" else "Your Plane"} / {r["product"]} / {r.get("colour")}',
                  f'  Buyer personalization ({r.get("source") or "?"}): {r.get("note") or "(blank)"}',
                  f'  Sent to generator as note "{r.get("parsed_note")}"' + (f', profile "{r["profile"]}"' if r.get('profile') else ''),
                  f'  Print file: {os.path.basename(r.get("print_png", ""))}' + (f'  shift: {r["shift"]}' if isinstance(r.get('shift'), dict) else ''),
                  '']
        atts.append(r.get('proof_png'))
    lines += [f'Open the draft in Printful: {dashboard_link(oid)}', '']
    if not auto_confirm:
        lines += ['Next steps: check the attached proof, send it to the buyer on Etsy, and when the buyer approves,',
                  'open the draft above and click "Confirm order".']
    return (f'{"Confirmed" if auto_confirm else "Proof Ready"}: Printful draft {oid}', '\n'.join(lines), atts)


def review_email(order, res):
    oid = order['id']
    lines = [f'Printful draft order {oid} (Etsy order {res.get("ext") or "?"}) needs a manual check.',
             'The Printful draft was left untouched.', '']
    atts = []
    for r in res['items']:
        it = r['item']
        lines += [f'Item {it["id"]}: {item_text(it)}',
                  f'  Status: {r["status"]}',
                  f'  Buyer personalization: {r.get("note") or "(none found)"}']
        for why in r.get('reasons') or []:
            lines.append(f'  Reason: {why}')
        lines.append('')
        if r.get('proof_png'):
            atts.append(r['proof_png'])
    lines += [f'Open the draft in Printful: {dashboard_link(oid)}']
    return (f'NEEDS REVIEW: Printful draft {oid}', '\n'.join(lines), atts)


# ------------------------------------------------------------------ main
def load_mock(path):
    d = json.load(open(path, encoding='utf8'))
    return d['result'] if isinstance(d, dict) and 'result' in d else d


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--dry-run', action='store_true', help='use mock orders, no Printful/Gmail/GitHub calls')
    ap.add_argument('--orders', help='mock orders JSON (dry run; default samples/mock_orders.json)')
    ap.add_argument('--out', default=os.path.join(HERE, 'out'), help='working output folder')
    ap.add_argument('--state', default=os.path.join(HERE, 'state', 'processed.json'))
    ap.add_argument('--retry-review', action='store_true', help='re-check drafts previously flagged NEEDS REVIEW')
    a = ap.parse_args(argv)

    dry = a.dry_run or env_bool('DRY_RUN')
    auto_confirm = env_bool('AUTO_CONFIRM', False)
    out_root = os.path.join(a.out, 'orders')
    ctx = dict(state=State(a.state if not dry else os.path.join(a.out, 'dry_state.json')), out_root=out_root,
               deliver=os.path.join(a.out, 'print-files'), auto_confirm=auto_confirm, retry_review=a.retry_review,
               dry_payloads=[] if dry else None, gmail=None, pf=None, host=None)
    if dry:
        shutil.rmtree(a.out, ignore_errors=True)
        os.makedirs(out_root, exist_ok=True)
        orders = load_mock(a.orders or os.path.join(HERE, 'samples', 'mock_orders.json'))
        log(f'DRY RUN: {len(orders)} mock orders, AUTO_CONFIRM={auto_confirm}')
    else:
        token = os.environ.get('PRINTFUL_API_TOKEN')
        if not token:
            log('ERROR: PRINTFUL_API_TOKEN is not set')
            return 2
        ctx['pf'] = Printful(token, os.environ.get('PRINTFUL_STORE_ID') or DEFAULT_STORE)
        ctx['gmail'] = Gmail()
        ctx['host'] = FileHost()
        orders = ctx['pf'].drafts()
        log(f'{len(orders)} draft orders in Printful, AUTO_CONFIRM={auto_confirm}')

    summary = []
    host_checked = False
    exit_code = 0
    for order in orders:
        oid = order.get('id')
        if not dry and order.get('status') not in (None, 'draft'):
            continue
        if not dry:
            try:
                order = ctx['pf'].order(oid)   # full item details (files, options)
            except Exception as e:
                log(f'order {oid}: cannot read order: {e}')
                exit_code = 1
                continue
        try:
            res = process_draft(order, ctx)
        except Exception as e:
            traceback.print_exc()
            res = dict(result='review', ext=str(order.get('external_id') or ''), fingerprint='',
                       items=[dict(item=it, design='?', product='?', status='NEEDS REVIEW', reasons=[f'unexpected error: {type(e).__name__}: {e}'])
                              for it in order.get('items') or [{}]])
        if res['result'] == 'skip':
            log(f'order {oid}: skip ({res["reason"]})')
            summary.append(dict(order=oid, result='skip', reason=res['reason']))
            continue
        if res['result'] == 'ready':
            try:
                if not dry and not host_checked:
                    ctx['host'].check()
                    host_checked = True
                payload = attach_and_finish(order, res, ctx)
                res['payload'] = payload
                subj, body, atts = proof_email(order, res, auto_confirm, True)
                if dry:
                    log(f'order {oid}: PROOF READY (dry run, nothing uploaded)')
                else:
                    ctx['gmail'].send(subj, body, atts)
                    ctx['state'].put(oid, status='processed', confirmed=auto_confirm, fingerprint=res['fingerprint'])
                summary.append(dict(order=oid, result='ready', payload=payload, items=[{k: v for k, v in r.items() if k != 'item'} for r in res['items']]))
            except Exception as e:
                res['result'] = 'review'
                for r in res['items']:
                    if r['status'] == 'PROOF READY':
                        r.setdefault('reasons', []).append(f'upload/attach failed: {e}')
                log(f'order {oid}: attach failed: {e}')
        if res['result'] == 'review':
            subj, body, atts = review_email(order, res)
            log(f'order {oid}: NEEDS REVIEW')
            for r in res['items']:
                for why in r.get('reasons') or []:
                    log(f'   - item {r["item"].get("id")}: {why}')
            if dry:
                ctx['dry_payloads'].append(dict(order_id=oid, put=None, note='NEEDS REVIEW: draft left untouched'))
            else:
                try:
                    ctx['gmail'].send(subj, body, atts)
                except Exception as e:
                    log(f'   alert email failed: {e}')
                ctx['state'].put(oid, status='review', fingerprint=res.get('fingerprint'))
            summary.append(dict(order=oid, result='review', items=[{k: v for k, v in r.items() if k != 'item'} for r in res['items']]))
    if not dry:
        ctx['state'].save()
    os.makedirs(a.out, exist_ok=True)
    json.dump(dict(dry_run=dry, auto_confirm=auto_confirm, summary=summary, payloads=ctx['dry_payloads']),
              open(os.path.join(a.out, 'summary.json'), 'w', encoding='utf8'), indent=1, default=str)
    log(f'Summary written to {os.path.join(a.out, "summary.json")}')
    if dry:
        bad = [s for s in summary if s['result'] not in ('ready', 'skip')]
        return 0 if not bad else 1
    return exit_code


if __name__ == '__main__':
    sys.exit(main())
