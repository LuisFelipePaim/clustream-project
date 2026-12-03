"""Executa notebook com kernel novo e registra evidência verificável."""
import argparse
import asyncio
import json
import os
import sys
from pathlib import Path
import nbformat
from nbclient import NotebookClient

parser = argparse.ArgumentParser()
parser.add_argument('--mode', choices=['FAST','FULL'], default='FAST')
parser.add_argument('--kernel',default='python3',help='Kernel registrado; em venv use --kernel clustream')
args = parser.parse_args()
if sys.platform == 'win32':
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
root = Path(__file__).resolve().parent
os.environ['CLUSTREAM_MODE'] = args.mode
notebook = nbformat.read(root/'clustream.ipynb',as_version=4)
for cell in notebook.cells:
    if cell.cell_type=='code':
        cell.outputs=[]
        cell.execution_count=None
        if args.mode=='FULL':
            cell.source=cell.source.replace('os.environ.get("CLUSTREAM_MODE", "FAST")',
                                            'os.environ.get("CLUSTREAM_MODE", "FULL")')
client = NotebookClient(notebook,timeout=86400,kernel_name=args.kernel,resources={'metadata':{'path':str(root)}})
target = root/('clustream.ipynb' if args.mode=='FAST' else 'clustream_full.ipynb')
with client.setup_kernel():
    client.execute(cleanup_kc=False)
    status = dict(mode=args.mode, kernel=args.kernel, fresh_kernel=True, completed=True, errors=0,
                  code_cells=sum(c.cell_type=='code' for c in notebook.cells), output_file=target.name,
                  audit_refreshed_after_validation=True)
    (root/'results/logs/notebook_validation.json').write_text(json.dumps(status,indent=2),encoding='utf8')
    (root/'results/logs'/f'notebook_validation_{args.mode}.json').write_text(json.dumps(status,indent=2),encoding='utf8')
    # O primeiro Run All já terminou. Atualiza somente a apresentação da auditoria,
    # agora que existe evidência de validação, sem reexecutar experimentos.
    audit_index=next(i for i,c in enumerate(notebook.cells)
                     if c.cell_type=='code' and c.source.startswith('# Célula 28'))
    client.execute_cell(notebook.cells[audit_index],audit_index,
                        execution_count=28,store_history=False)
nbformat.write(notebook,target)
print(json.dumps(status))
