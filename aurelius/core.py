"""Bounded, non-executing skill inspection and content-addressed manifests."""
from __future__ import annotations

import hashlib
import json
import os
import re
import stat
from pathlib import Path, PurePosixPath

MAX_FILE = 1024 * 1024
MAX_TOTAL = 4 * MAX_FILE
MAX_FILES = 200
MAX_ENTRIES = 1000
TEXT_SUFFIXES = {'.md', '.txt', '.py', '.sh', '.bash', '.ps1', '.js', '.ts', '.json', '.yaml', '.yml', '.toml', '.ini', '.cfg', '.html', '.xml', '.csv', '.css'}
IGNORED_DIRECTORIES = {'.git', '__pycache__'}
BLOCKED_NAMES = {'.env', '.npmrc', '.netrc', 'id_rsa', 'id_ed25519', 'credentials.json', 'auth.json'}
HASH = re.compile(r'[0-9a-f]{64}\Z')
NAME = re.compile(r'[a-z0-9]+(?:-[a-z0-9]+)*\Z')
KEY = re.compile(r'([A-Za-z][A-Za-z0-9_-]*):(?:\s*(.*))\Z')
PATTERNS = (
    ('secret-like', 'error', re.compile(r'''(?i)\b(?:api[_ -]?key|access[_ -]?token|password|secret|bearer[_ -]?token)\s*[:=]\s*["']([A-Za-z0-9_./+\-=]{12,})["']'''), 'A quoted credential-like literal needs review.'),
    ('private-key', 'error', re.compile(r'-----BEGIN (?:[A-Z]+ )?PRIVATE KEY-----'), 'Private key marker; remove secret material before sharing.'),
    ('remote-shell', 'warning', re.compile(r'(?i)(?:^|\|)(?=[^\n|]*\|\s*(?:sudo\s+)?(?:ba|z|da)?sh\b)[^\n|]*?\b(?:curl|wget)\b'), 'Downloading directly into a shell can execute unreviewed content.'),
    ('destructive-shell', 'warning', re.compile(r'(?i)\brm\s+-(?:r[fF]|f[rR]|rfR|frR)\b'), 'Recursive forced deletion needs explicit scope and review.'),
    ('dynamic-execution', 'warning', re.compile(r'\b(?:eval|exec)\s*\('), 'Dynamic code execution requires review.'),
    ('permission-bypass', 'warning', re.compile(r'(?i)\b(?:dangerously-skip-permissions|danger-full-access|disable[-_]sandbox)\b'), 'Instruction or option may disable normal safeguards.'),
)

class InputError(ValueError):
    """Invalid or unsupported input; messages intentionally avoid content excerpts."""


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False).encode('utf-8')


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def safe_rel(value):
    if not isinstance(value, str) or not value or len(value) > 1024 or '\\' in value or ':' in value or any(not c.isprintable() for c in value):
        return False
    p = PurePosixPath(value)
    return not p.is_absolute() and all(x not in ('', '.', '..') for x in value.split('/')) and p.as_posix() == value


def credential_like_name(name: str) -> bool:
    lower = name.lower()
    return lower in BLOCKED_NAMES or lower.startswith('.env.') or lower.endswith(('.pem', '.key', '.p12', '.pfx'))


def ignored_file(name: str) -> bool:
    return name == '.git' or name.endswith(('.pyc', '.pyo'))


def regular_bytes(path: Path, limit: int = MAX_FILE) -> bytes:
    """Reject non-regular files, links and over-limit reads. No executable imports."""
    try:
        info = path.lstat()
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_size > limit:
            raise InputError('Input must be a bounded regular file, not a link or special file.')
        flags = os.O_RDONLY | getattr(os, 'O_NOFOLLOW', 0) | getattr(os, 'O_NONBLOCK', 0) | getattr(os, 'O_BINARY', 0)
        fd = os.open(path, flags)
        with os.fdopen(fd, 'rb') as f:
            actual = os.fstat(f.fileno())
            if not stat.S_ISREG(actual.st_mode) or actual.st_nlink != 1 or actual.st_size > limit or (actual.st_dev, actual.st_ino) != (info.st_dev, info.st_ino):
                raise InputError('Input changed or is not a bounded regular file.')
            data = f.read(limit + 1)
            if len(data) > limit:
                raise InputError('Input exceeded the file size limit.')
            return data
    except OSError as exc:
        raise InputError('Could not read the selected input file.') from exc


def collect(root: Path):
    root = Path(root)
    if not root.is_dir() or root.is_symlink():
        raise InputError('Choose an existing real skill directory.')
    result = {}; total = 0; entries = 0
    def fail(_): raise InputError('Could not enumerate the selected directory.')
    for folder, dirs, names in os.walk(root, topdown=True, followlinks=False, onerror=fail):
        base = Path(folder)
        for name in sorted(dirs + names):
            entries += 1
            if entries > MAX_ENTRIES: raise InputError('Directory entry limit exceeded.')
            p = base / name
            if p.is_symlink(): raise InputError('Links inside skill directories are not supported.')
            if credential_like_name(name):
                raise InputError('Credential-like file or directory name refused; remove it from the skill folder.')
        dirs[:] = sorted(d for d in dirs if d not in IGNORED_DIRECTORIES)
        for name in sorted(names):
            if ignored_file(name): continue
            p = base / name
            rel = p.relative_to(root).as_posix()
            if not safe_rel(rel): raise InputError('Unsupported relative file path.')
            if len(result) >= MAX_FILES: raise InputError('File count limit exceeded.')
            data = regular_bytes(p)
            total += len(data)
            if total > MAX_TOTAL: raise InputError('Directory byte limit exceeded.')
            result[rel] = data
    if 'SKILL.md' not in result: raise InputError('The selected directory has no SKILL.md.')
    return result


def parse_front(text: str):
    """Conservative YAML subset: top-level keys, simple strings and block scalars.

    This is not a general YAML parser. Complex constructs are reported as
    unsupported rather than being interpreted or evaluated.
    """
    lines = text.splitlines()
    if not lines or lines[0].strip() != '---': raise InputError('Missing opening frontmatter delimiter.')
    try: end = next(i for i in range(1, len(lines)) if lines[i].strip() == '---' and not lines[i].startswith((' ', '\t')))
    except StopIteration as exc: raise InputError('Missing closing frontmatter delimiter.') from exc
    values = {}; i = 1
    while i < end:
        line = lines[i]; i += 1
        if not line.strip() or line.lstrip().startswith('#'): continue
        m = KEY.fullmatch(line)
        if not m: raise InputError('Unsupported or invalid frontmatter.')
        key, val = m.groups()
        if key in values: raise InputError('Duplicate frontmatter key.')
        val = val.strip()
        nested = []
        while i < end and (lines[i].startswith(' ') or not lines[i].strip()):
            nested.append(lines[i].strip()); i += 1
        if val in ('>', '|', '>-', '|-', '>+', '|+'):
            val = (' ' if val.startswith('>') else '\n').join(nested).strip()
        elif key == 'metadata' and not val:
            if any(x and not KEY.fullmatch(x) for x in nested): raise InputError('Unsupported metadata map.')
            val = ''
        elif any(nested):
            raise InputError('Unsupported multiline frontmatter value; use a block scalar.')
        elif val.startswith('"'):
            try: val = json.loads(val)
            except (TypeError, ValueError) as exc: raise InputError('Invalid quoted string.') from exc
            if not isinstance(val,str): raise InputError('Frontmatter strings required.')
        elif val.startswith("'"):
            if not val.endswith("'") or len(val)<2: raise InputError('Invalid quoted string.')
            val = val[1:-1].replace("''", "'")
        else:
            if val.startswith(('[','{','&','*','!','@','`')): raise InputError('Unsupported YAML construct.')
            val = re.split(r'\s+#', val, maxsplit=1)[0].strip()
            if key in {'name','description','compatibility'} and (val.lower() in {'true','false','null','~'} or re.fullmatch(r'[+-]?\d+(?:\.\d+)?',val)):
                raise InputError('Required metadata values must be strings.')
            if ': ' in val: raise InputError('Quote frontmatter strings that contain a colon and space.')
        values[key]=val
    return values, '\n'.join(lines[end+1:])


def lint(root: Path):
    files = collect(root); findings = []
    def add(code, level, path, message, line=None):
        findings.append(dict(code=code, severity=level, path=path, line=line, message=message))
    try:
        content = files['SKILL.md'].decode('utf-8')
        values, body = parse_front(content)
    except UnicodeError: add('encoding','error','SKILL.md','SKILL.md must be UTF-8.'); values={}; body=''
    except InputError as exc: add('frontmatter','error','SKILL.md',str(exc)); values={}; body=''
    else:
        name=values.get('name',''); desc=values.get('description','')
        if len(name)>64 or not NAME.fullmatch(name): add('name-invalid','error','SKILL.md','Use 1–64 lowercase letters, digits and single internal hyphens.')
        if name != Path(root).resolve().name: add('name-directory','error','SKILL.md','Skill name must match directory name.')
        if not desc.strip() or len(desc)>1024: add('description-invalid','error','SKILL.md','Description must be a non-empty string of at most 1024 characters.')
        if 'compatibility' in values and not 1<=len(values['compatibility'])<=500: add('compatibility-invalid','error','SKILL.md','Compatibility must have 1–500 characters when provided.')
        if not body.strip(): add('empty-body','warning','SKILL.md','No instructions in the Markdown body.')
        if len(content.splitlines())>500: add('long-skill','warning','SKILL.md','Consider moving detailed references into separate files.')
    for rel,data in sorted(files.items()):
        if Path(rel).suffix.lower() not in TEXT_SUFFIXES:
            add('unscanned-file','warning',rel,'File type was hashed but is not covered by the text scanner.'); continue
        try: decoded=data.decode('utf-8')
        except UnicodeError:
            add('unscanned-encoding','warning',rel,'Non-UTF-8 file was not text-scanned.'); continue
        for number,line in enumerate(decoded.splitlines(),1):
            for code,level,rx,message in PATTERNS:
                if rx.search(line):
                    add(code,level,rel,message,number)
                    if len(findings)>=1000:
                        raise InputError('Finding limit exceeded; narrow the selected directory.')
    return {'schema_version':1,'ok':not any(f['severity']=='error' for f in findings),'files':len(files),'findings':findings}


def manifest_id(files): return digest({'schema_version':1,'files':files})


def snapshot(root: Path):
    files=[{'path':p,'size':len(b),'sha256':hashlib.sha256(b).hexdigest()} for p,b in sorted(collect(root).items())]
    return {'schema_version':1,'files':files,'manifest_id':manifest_id(files)}


def validate_manifest(m):
    if not isinstance(m,dict) or set(m)!={'schema_version','files','manifest_id'} or type(m['schema_version']) is not int or m['schema_version']!=1 or not isinstance(m['files'],list) or not 1<=len(m['files'])<=MAX_FILES:
        raise InputError('Invalid manifest schema.')
    paths=[]; total=0
    for f in m['files']:
        if not isinstance(f,dict) or set(f)!={'path','size','sha256'} or not safe_rel(f['path']) or type(f['size']) is not int or not 0<=f['size']<=MAX_FILE or not isinstance(f['sha256'],str) or not HASH.fullmatch(f['sha256']):
            raise InputError('Invalid manifest entry.')
        parts = f['path'].split('/')
        if any(credential_like_name(part) for part in parts):
            raise InputError('Credential-like manifest path refused.')
        if any(part in IGNORED_DIRECTORIES for part in parts[:-1]) or ignored_file(parts[-1]):
            raise InputError('Excluded manifest path refused.')
        paths.append(f['path']); total+=f['size']
    if paths!=sorted(set(paths)) or 'SKILL.md' not in paths or total>MAX_TOTAL or manifest_id(m['files'])!=m['manifest_id']:
        raise InputError('Invalid manifest paths, limits or digest.')
    file_paths = set(paths)
    for path in paths:
        if any(parent.as_posix() in file_paths for parent in PurePosixPath(path).parents):
            raise InputError('Manifest path conflicts with a file ancestor.')
    return {f['path']:f for f in m['files']}


def diff(before,after):
    a,b=validate_manifest(before),validate_manifest(after)
    return {'schema_version':1,'before':before['manifest_id'],'after':after['manifest_id'],'added':sorted(b.keys()-a.keys()),'removed':sorted(a.keys()-b.keys()),'changed':sorted(p for p in a.keys()&b.keys() if a[p]!=b[p])}
