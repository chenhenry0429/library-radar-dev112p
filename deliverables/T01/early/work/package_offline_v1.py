from pathlib import Path
import sys
import json
import subprocess
import zipfile
import hashlib

base = Path(__file__).resolve().parent.parent
package = base / 'outputs' / 'DEV112P_离线接口_v1_工具包'
sys.path.insert(0, str(package))
from verify_transfer import verify

delivery = base / 'outputs' / 'DEV112P_v1_模拟数据交接包.zip'
verify(delivery)
receiver = base / 'work' / 'receiver_v1_release'
receiver.mkdir(exist_ok=False)
with zipfile.ZipFile(delivery) as z:
    z.extractall(receiver)
for script, args in [('verify_transfer.py', ['.']), ('read_data.py', ['20261103_PDEMO_S01_lifecycle_01'])]:
    p = subprocess.run([sys.executable, '-X', 'utf8', script, *args], cwd=receiver,
                       capture_output=True, text=True, encoding='utf-8', check=True)
    print(p.stdout)

# Run the actual Windows one-click entry, including final data ZIP creation and pause.
p = subprocess.run(['cmd.exe', '/d', '/c', 'run_demo.cmd'], cwd=package, input='\n',
                   capture_output=True, text=True, encoding='utf-8', errors='replace', check=True, timeout=40)
print(p.stdout)
assert 'Demo completed.' in p.stdout
report = package / '测试报告.md'
with report.open('a', encoding='utf-8') as f:
    f.write('\n已另外实测 Windows 的 run_python.cmd 正常入口及错误退出码；run_demo.cmd 完整生成演示和交付 ZIP。接收方临时目录从交付 ZIP 解压后，SHA-256 校验及独立 read_data.py 读取均成功。\n')

names = ['contract.py', 'offline_state_machine.py', 'radar_offline.py', 'read_data.py',
         'verify_transfer.py', 'selftest.py', 'config_template.json', 'meta_template.json',
         'run_python.cmd', 'run_demo.cmd', 'README_组员离线读取.txt', 'README_先读我.md', '测试报告.md']
files = {name: package / name for name in names}
for file in (package / 'DEMO_ONLY' / 'release_demo').rglob('*'):
    if file.is_file():
        files[file.relative_to(package).as_posix()] = file
manifest = dict(schema_version='1.0', stage='toolkit', source_kind='synthetic',
                files={name: hashlib.sha256(file.read_bytes()).hexdigest() for name, file in files.items()})
target = base / 'outputs' / 'DEV112P_离线接口_v1_完整代码与演示.zip'
with zipfile.ZipFile(target, 'x', zipfile.ZIP_DEFLATED) as z:
    for name, file in files.items():
        z.write(file, name)
    z.writestr('manifest.json', json.dumps(manifest, ensure_ascii=False, indent=2))
verify(target)

# Inspect the completed archive itself and check that old unfinished tools/labels are excluded.
with zipfile.ZipFile(target) as z:
    assert not any('verified_demo' in n or n.endswith('_labels.csv') or '__pycache__' in n for n in z.namelist())
    assert 'DEMO_ONLY/release_demo/output/20261103_PDEMO_S01_lifecycle_01/demo_run_01/timeline.csv' in z.namelist()
    assert all(z.read(n) == files[n].read_bytes() for n in files)
print('FINAL_CODE_ZIP:', target, target.stat().st_size)
print('FINAL_DATA_ZIP:', delivery, delivery.stat().st_size)
