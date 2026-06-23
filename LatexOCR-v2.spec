# -*- mode: python ; coding: utf-8 -*-
# LatexOCR v2 Desktop -- PyInstaller spec
# Entry: backend/main.py

import os
from PyInstaller.utils.hooks import collect_all

# Collect dependencies
torch_d, torch_b, torch_h = collect_all('torch')
trans_d, trans_b, trans_h = collect_all('transformers')
tok_d, tok_b, tok_h = collect_all('tokenizers')
hub_d, hub_b, hub_h = collect_all('huggingface_hub')
p2t_d, p2t_b, p2t_h = collect_all('pix2tex')
wv_d, wv_b, wv_h = collect_all('webview')

a = Analysis(
    ['backend/main.py'],
    pathex=['backend'],
    binaries=(
        torch_b + trans_b + tok_b + hub_b + p2t_b + wv_b
    ),
    datas=(
        torch_d + trans_d + tok_d + hub_d + p2t_d + wv_d
        + [
            ('backend/web/dist', 'web/dist'),
            ('backend/api.py', '.'),
            ('backend/model_manager.py', '.'),
            ('backend/tray.py', '.'),
            ('icon.png', '.'),
        ]
    ),
    hiddenimports=(
        torch_h + trans_h + tok_h + hub_h + p2t_h + wv_h
        + [
            'webview',
            'pystray',
            'x_transformers', 'yaml',
            'scipy', 'scipy.spatial', 'scipy.spatial.distance',
            'numpy', 'multiprocessing',
            'api', 'model_manager', 'tray',
        ]
    ),
    hookspath=[],
    runtime_hooks=[],
    excludes=[
        'matplotlib',
        'IPython', 'notebook', 'jupyter',
    ],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz, a.scripts, [],
    exclude_binaries=True,
    name='LatexOCR-V2-UI',
    debug=False,
    strip=False,
    upx=False,
    console=False,
    icon='app.ico',
)

coll = COLLECT(
    exe, a.binaries, a.datas,
    strip=False, upx=False,
    name='LatexOCR-V2-UI',
)
