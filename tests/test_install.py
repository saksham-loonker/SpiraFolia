"""Exercise the installed console scripts outside the source checkout."""

from pathlib import Path
import subprocess
import sysconfig

import pytest


@pytest.mark.parametrize('name', ['foliation', 'foliation-scroll', 'foliation-render', 'foliation-pcl'])
def test_installed_command(name, tmp_path):
    script = Path(sysconfig.get_path('scripts')) / name
    result = subprocess.run([str(script), '--help'], cwd=tmp_path, capture_output=True, text=True, timeout=60)
    assert result.returncode == 0, result.stderr
    assert 'usage:' in result.stdout
