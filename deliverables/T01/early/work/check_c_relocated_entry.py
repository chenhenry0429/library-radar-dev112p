from pathlib import Path
import hashlib
import json
import subprocess
import sys
import tempfile

root = Path(__file__).resolve().parent.parent
repo = root / 'outputs' / 'github-release' / 'library-radar-dev112p'
temporary_root = (root / 'work' / 'github-test-temp').resolve()
temporary_root.mkdir(exist_ok=True)
entries = ['C_cy071210_识别算法/generate_demo.py', 'modules/c_algorithm/docs/generate_demo.py']
digests = []
for entry in entries:
    with tempfile.TemporaryDirectory(dir=temporary_root, prefix='moved-c-') as test_folder:
        test_path = Path(test_folder).resolve()
        assert test_path.is_relative_to(temporary_root)
        result = subprocess.run([sys.executable, '-X', 'utf8', str(repo / entry)], cwd=test_path,
            capture_output=True, text=True, encoding='utf-8', timeout=30)
        if result.returncode:
            print(result.stdout[-2500:])
            print(result.stderr[-2000:])
            raise RuntimeError('Relocated generator failed: ' + entry)
        output = test_path / 'outputs' / 'offline_demo'
        files = sorted(output.iterdir())
        assert len(files) == 4
        digests.append({p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in files})
        print('C_ENTRY_OK:', entry, '; output files:', len(files))
assert digests[0] == digests[1], 'Legacy forwarding changed generated content'
print('C_FORWARDING_OK: canonical and legacy commands generate identical file content')
