from pathlib import Path
import hashlib
import json
import re
import subprocess
import sys
from html.parser import HTMLParser
from urllib.parse import unquote, urlsplit

root = Path(__file__).resolve().parent.parent
repo = (root / 'outputs' / 'github-release' / 'library-radar-dev112p').resolve()
manifest = json.loads((root / 'work' / 'team_directory_moves.json').read_text(encoding='utf-8'))
required = ['A_stone140_应用与业务', 'B_chenhenry0429_雷达与采集', 'C_cy071210_识别算法', 'D_stone140_标注与评价']
for folder in required:
    assert (repo / folder / 'README.md').is_file(), folder

docs = [p for p in repo.rglob('*.md') if '.git' not in p.parts and '__pycache__' not in p.parts]
links = 0
for path in docs:
    text = path.read_text(encoding='utf-8-sig')
    for match in re.finditer(r'\]\(([^)]+)\)', text):
        value = match.group(1)
        if urlsplit(value).scheme or value.startswith('#'):
            continue
        target = (path.parent / unquote(value.split('#')[0])).resolve()
        assert target.is_relative_to(repo) and target.exists(), (str(path.relative_to(repo)), value)
        links += 1

# A's implementation/data and all of C's migrated implementation/design documents retain exact bytes.
preserved = [p for p in manifest['original_sha256'] if not p.endswith(('README.md', '使用说明.txt'))]
for name in preserved:
    assert hashlib.sha256((repo / name).read_bytes()).hexdigest() == manifest['original_sha256'][name], name


class HtmlLinks(HTMLParser):
    def __init__(self):
        super().__init__()
        self.targets = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'script' and attrs.get('src'):
            self.targets.append(attrs['src'])
        if tag == 'a' and attrs.get('href'):
            self.targets.append(attrs['href'])
        if tag == 'meta' and attrs.get('http-equiv', '').lower() == 'refresh':
            self.targets.append(attrs['content'].split('url=', 1)[1])


for rel in ('A_stone140_应用与业务/offline_viewer/index.html', 'modules/a_application/index.html',
            'modules/a_application/offline_viewer/index.html'):
    p = repo / rel
    parser = HtmlLinks()
    parser.feed(p.read_text(encoding='utf-8'))
    assert parser.targets, rel
    for value in parser.targets:
        assert (p.parent / unquote(value)).resolve().is_file(), (rel, value)

for rel in ('contract.py', 'offline_state_machine.py', 'radar_offline.py', 'read_data.py',
            'verify_transfer.py', 'selftest.py', 'run_demo.cmd', 'run_python.cmd'):
    before = subprocess.check_output(['git', 'show', '8e723d7:' + rel], cwd=repo)
    index_form = subprocess.check_output(['git', 'hash-object', '--path=' + rel, '--stdin'], cwd=repo, input=(repo / rel).read_bytes()).strip()
    source_form = subprocess.check_output(['git', 'hash-object', '--stdin'], cwd=repo, input=before).strip()
    assert index_form == source_form, rel

compile((repo / 'modules/c_algorithm/docs/generate_demo.py').read_text(encoding='utf-8'), 'legacy_entry.py', 'exec')
print(f'LAYOUT_OK: {len(required)} member workspaces; {len(docs)} Markdown files; {links} local links; asset/redirect paths and unchanged shared tools verified')
