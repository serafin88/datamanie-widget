"""Local release scan. Reports paths and categories, never matching secret values."""
import argparse
import re
from pathlib import Path

PATTERNS = {
    'private key': r'-----BEGIN (?:RSA |EC |OPENSSH |ENCRYPTED )?PRIVATE KEY-----',
    'local user path': r'(?i)(?:[a-z]:[\\/]+users[\\/]+|/home/)[^\\/\s"\']+',
    'email': r'(?i)\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b',
    'possible literal secret': r'(?im)\b(?:password|access_token|refresh_token|api_key|client_secret)\s*[:=]\s*["\'][^"\'\r\n]{8,}["\']',
    'possible Czech phone': r'(?<![\w\d])(?:\+420[ ]?)?[67]\d{8}(?![\w\d])',
}
PRIVATE = {'settings.json','last_data.json','diagnostic.log','crash.log','cookies','login data','local state','.env'}

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('root', nargs='?', default='.')
    args = p.parse_args()
    root = Path(args.root)
    if not root.is_dir(): p.error('root must be a directory')
    count = flags = 0
    for f in sorted(root.rglob('*')):
        if not f.is_file(): continue
        rel = f.relative_to(root)
        parts = {s.lower() for s in rel.parts}
        if parts & {'.git','__pycache__','.venv','venv'}: continue
        count += 1
        if f.name.lower() in PRIVATE or f.suffix.lower() in {'.har','.log'} or f.name.lower().startswith('.env.') or 'browser-profile' in parts:
            print(f'{rel}: private artifact'); flags += 1
        # Vendor notices contain public author contacts; review them as notices, not user data.
        if parts & {'native-notices','licenses'}: continue
        if f.suffix.lower() not in {'.py','.md','.txt','.json','.iss','.bat','.spec','.ini','.cfg','.toml','.xml','.yaml','.yml','.js','.html','.csv','.env'}: continue
        for n,line in enumerate(f.read_text(encoding='utf-8',errors='replace').splitlines(),1):
            for label,pattern in PATTERNS.items():
                if re.search(pattern,line):
                    print(f'{rel}:{n}: {label}'); flags += 1
    print(f'{count} files inventoried; {flags} findings for manual review. Binary contents and images require separate review.')
    return int(bool(flags))

if __name__ == '__main__':
    raise SystemExit(main())
