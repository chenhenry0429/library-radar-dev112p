from pathlib import Path
import json
import shutil

base = Path(__file__).resolve().parent.parent
src = base / 'outputs' / 'DEV112P_离线接口_v1_工具包'
dst = base / 'outputs' / 'github-release' / 'library-radar-dev112p'
dst.mkdir(parents=True, exist_ok=True)
names = ['contract.py', 'offline_state_machine.py', 'radar_offline.py', 'read_data.py',
         'verify_transfer.py', 'selftest.py', 'config_template.json', 'meta_template.json',
         'run_python.cmd', 'run_demo.cmd', 'README_组员离线读取.txt', 'README_先读我.md']
for name in names:
    shutil.copy2(src / name, dst / name)
guide = dst / 'README_先读我.md'
guide.write_text(guide.read_text(encoding='utf-8').replace('\nrun_python.cmd ', '\n.\\run_python.cmd '), encoding='utf-8')
(dst / 'docs').mkdir(exist_ok=True)
shutil.copy2(base / 'outputs' / 'pdf' / 'DEV112P_离线接口v1_操作手册.pdf', dst / 'docs' / 'operation-manual.pdf')
shutil.copy2(src / '测试报告.md', dst / 'docs' / 'validation-report.md')
demo_src = src / 'DEMO_ONLY' / 'release_demo'
demo_dst = dst / 'DEMO_ONLY' / 'release_demo'
for file in demo_src.rglob('*'):
    if file.is_file():
        target = demo_dst / file.relative_to(demo_src)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(file, target)
for run_file in demo_dst.rglob('run.json'):
    run = json.loads(run_file.read_text(encoding='utf-8'))
    for item in [*run['inputs'].values(), run['validation_raw']]:
        original = Path(item['path'])
        item['path'] = original.relative_to(demo_src).as_posix()
    run['published_example_note'] = 'Synthetic example. Input paths are relative to DEMO_ONLY/release_demo; hashes and business outputs are unchanged.'
    run_file.write_text(json.dumps(run, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print(dst)
