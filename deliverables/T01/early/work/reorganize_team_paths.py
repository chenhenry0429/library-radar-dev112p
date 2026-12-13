"""Move existing tracked files without changing their bytes or original history."""
from pathlib import Path
import hashlib
import json
import subprocess

root = Path(__file__).resolve().parent.parent
repo = (root / 'outputs' / 'github-release' / 'library-radar-dev112p').resolve()
git_root = Path(subprocess.check_output(['git', 'rev-parse', '--show-toplevel'], cwd=repo, text=True).strip()).resolve()
assert git_root == repo
assert not subprocess.check_output(['git', 'status', '--porcelain'], cwd=repo).strip(), 'Uncommitted changes exist'
mapping = {
    'modules/a_application/README.md': 'A_stone140_应用与业务/README.md',
    'modules/a_application/index.html': 'A_stone140_应用与业务/offline_viewer/index.html',
    'modules/a_application/demo-data.js': 'A_stone140_应用与业务/offline_viewer/demo-data.js',
    'modules/a_application/使用说明.txt': 'A_stone140_应用与业务/offline_viewer/使用说明.txt',
    'modules/b_acquisition/README.md': 'B_chenhenry0429_雷达与采集/README.md',
    'modules/c_algorithm/README.md': 'C_cy071210_识别算法/README.md',
    'modules/c_algorithm/docs/generate_demo.py': 'C_cy071210_识别算法/generate_demo.py',
    'modules/c_algorithm/docs/B0_M1流程草图_v0.3.md': 'C_cy071210_识别算法/docs/B0_M1流程草图_v0.3.md',
    'modules/c_algorithm/docs/官方信号处理链梳理_v0.2.md': 'C_cy071210_识别算法/docs/官方信号处理链梳理_v0.2.md',
    'modules/c_algorithm/docs/数据层级需求清单_v0.3.md': 'C_cy071210_识别算法/docs/数据层级需求清单_v0.3.md',
    'modules/d_evaluation/README.md': 'D_stone140_标注与评价/README.md',
}
checks = {}
for src, dst in mapping.items():
    a, b = (repo / src).resolve(), (repo / dst).resolve()
    assert a.is_relative_to(repo) and b.is_relative_to(repo), 'Move would leave intended repository'
    assert a.is_file() and not b.exists(), (src, dst)
    checks[dst] = hashlib.sha256(a.read_bytes()).hexdigest()
for src, dst in mapping.items():
    b = repo / dst
    b.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(['git', 'mv', '--', src, dst], cwd=repo, check=True)
    assert hashlib.sha256(b.read_bytes()).hexdigest() == checks[dst]
(root / 'work' / 'team_directory_moves.json').write_text(json.dumps(dict(mapping=mapping, original_sha256=checks), ensure_ascii=False, indent=2), encoding='utf-8')
print(f'Preserved all bytes in {len(mapping)} tracked file moves within {repo}')
