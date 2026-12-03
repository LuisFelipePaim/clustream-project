"""Empacota artefatos executados, código e dados atribuídos; exclui caches locais."""
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import nbformat

root = Path(__file__).resolve().parent
destination = root.parent/'clustream-project.zip'
intermediate_names = {'figure_contact_sheet.png','pdf_received_page1.png',
                      'quality_insects_pdf_check.png','official_pdf_contact_sheet.png'}

status_lines = ['# Estado verificável da entrega',
                'Enunciado oficial FACOM32701 v3 recebido e conferido integralmente em 02/12/2026; ver AUDITORIA_OFICIAL.md. A conferência do PDF está atendida; a entrega acadêmica permanece incompleta.']
for mode in ['FAST','FULL']:
    status_file = root/'results'/mode/'logs/status.json'
    status = json.loads(status_file.read_text(encoding='utf8')) if status_file.exists() else {'completed':False}
    validation_file = root/'results/logs'/f'notebook_validation_{mode}.json'
    validation = json.loads(validation_file.read_text(encoding='utf8')) if validation_file.exists() else {'completed':False}
    status_lines.append(f"\n- {mode}: execução concluída={status.get('completed',False)}; "
                        f"configurações={status.get('configurations','pendente')}; "
                        f"linhas de resultados={status.get('rows','pendente')}; "
                        f"notebook com kernel novo={validation.get('completed',False)}.")
status_lines.append('\nTestes: ver results/logs/unit_tests.log. A aprovação matemática não equivale à concordância com River; ver acceptance.csv. '
                    'Pendências acadêmicas: facom_stream.py, impressão digital oficial, código do grupo, quatro integrantes/matrículas, concordância com River e confirmação da tolerância, vídeo e submissões. Slides e relatório em entrega/ (identificação a preencher).')
(root/'DELIVERY_STATUS.md').write_text('\n'.join(status_lines)+'\n',encoding='utf8')

for notebook_path in root.glob('*.ipynb'):
    notebook = nbformat.read(notebook_path,as_version=4)
    errors=[output for cell in notebook.cells if cell.cell_type=='code' for output in cell.outputs
            if output.output_type=='error']
    if errors:
        raise RuntimeError(f'Notebook contém erros: {notebook_path.name}')

paths=[]
for path in sorted(root.rglob('*')):
    if not path.is_file():
        continue
    rel=path.relative_to(root)
    if any(part in {'__pycache__','.venv','.ipynb_checkpoints','cache'} for part in rel.parts):
        continue
    if path.name in intermediate_names or path.suffix in {'.pyc','.pkl','.zip'}:
        continue
    if path.name=='windows_partial.csv':
        continue
    if rel.parts[0]=='references' and path.suffix in {'.pdf','.txt'}:
        continue
    if path.name=='PACKAGE_MANIFEST.json':
        continue
    paths.append(path)
manifest={str(path.relative_to(root)).replace('\\','/'):
          dict(bytes=path.stat().st_size,sha256=hashlib.sha256(path.read_bytes()).hexdigest())
          for path in paths}
manifest_path=root/'PACKAGE_MANIFEST.json'
manifest_path.write_text(json.dumps(manifest,indent=2,ensure_ascii=False),encoding='utf8')
paths.append(manifest_path)
with ZipFile(destination,'w',compression=ZIP_DEFLATED,compresslevel=6) as archive:
    for path in paths:
        archive.write(path,arcname=str(Path(root.name)/path.relative_to(root)))
with ZipFile(destination) as archive:
    problem=archive.testzip()
    if problem:
        raise RuntimeError(f'Falha na integridade ZIP: {problem}')
print(json.dumps(dict(file=str(destination),bytes=destination.stat().st_size,files=len(paths)),ensure_ascii=True))
