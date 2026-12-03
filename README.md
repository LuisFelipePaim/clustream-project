# CluStream — Ciência de Dados II / UFU

Implementação própria em Python e NumPy, validação contra River 0.27.0 e comparação com KMeans sklearn por janelas. O projeto pergunta quanto de qualidade, tempo e memória muda ao substituir processamento batch por resumos incrementais. Não pressupõe que streaming vencerá um baseline de janela limitada.

O enunciado oficial FACOM32701, versão v3, foi recebido e conferido integralmente em 02/12/2026. O tema, os dados e o protocolo prático são compatíveis com o documento; a concordância com River não atingiu o critério proposto nas condições não estacionárias.

## Identificação

| Campo | Valor |
|---|---|
| Integrantes e matrículas | Marcelo Gonçalves Alves — 12321BSI298<br>Lorena Fernandes Izidoro — 12321BSI294<br>Mariane Cruz Paschoini — 12421BSI321<br>Luis Felipe Garcia de Souza Paim — 12321BSI267 |
| Código do grupo | A PREENCHER |
| Impressão digital oficial | PENDENTE DO ARQUIVO OFICIAL |
| Vídeo | [Google Drive](https://drive.google.com/drive/folders/1NKPFquae3wlAJYr0_skvVF9U-_lKDjJ1?usp=sharing) |
| Slides (PDF) | [slidesTrabalho.pdf](slidesTrabalho.pdf) |
| Relatório final (PDF) | [entrega/relatorio.pdf](entrega/relatorio.pdf) |

## Instalação

Testado com Python 3.12 em Windows. Em PowerShell, a partir desta pasta:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip install jupyterlab
.\.venv\Scripts\python.exe -m ipykernel install --user --name clustream --display-name "CluStream"
.\.venv\Scripts\python.exe -m jupyterlab clustream.ipynb
```

No Jupyter, selecione o kernel CluStream. Para os comandos abaixo, use o Python desse ambiente. As versões das bibliotecas efetivamente usadas estão fixadas em `requirements.txt`; JupyterLab é apenas uma interface opcional. Os resultados registram ambiente, versões, CPU, RAM, configuração e assinatura real do River.

`pyarrow==26.0.0` também é necessário para ler checkpoints locais: o pandas 3 usou esse backend de strings no ambiente que os gerou. Se um ambiente criado anteriormente apresentar `No module named 'pyarrow'` na célula 19, execute `.\.venv\Scripts\python.exe -m pip install -r requirements.txt`, reinicie o kernel e execute o notebook novamente. Não é necessário excluir checkpoints nem repetir os experimentos.

Se aparecer `ModuleNotFoundError: No module named 'numpy'`, clique no nome do kernel no canto superior direito e escolha **CluStream**. Esse kernel usa o caminho absoluto do Python da `.venv`; um kernel genérico `python3` pode resolver outro Python pelo PATH. Após trocar, reinicie o kernel e execute todas as células. Para conferir o interpretador ativo em uma célula, use `import sys; print(sys.executable)`; o caminho deve terminar em `clustream-project\.venv\Scripts\python.exe`.

## Execução e reprodução

```powershell
python -m unittest discover -s tests -v
python experiments.py --mode FAST
python reporting.py --mode FAST
python experiments.py --mode FULL
python reporting.py --mode FULL
python benchmark.py --mode FULL
```

O notebook principal é `clustream.ipynb`. Selecione o kernel **CluStream** e use **Restart Kernel and Run All**. O padrão é FAST. Para reproduzir o protocolo completo, altere o modo para `FULL` na célula de configuração ou defina `CLUSTREAM_MODE=FULL` antes de abrir o notebook.

FAST usa os primeiros 3.000 objetos de cada base, uma semente e orçamentos 10 e 50. FULL preserva os 52.848 objetos do Insects, usa 6.000 objetos por cenário sintético, sementes 42–46 e orçamentos 10, 20, 50, 100 e 200. Os resultados FAST são depuração e não devem fundamentar conclusões definitivas. FULL pode levar dezenas de minutos ou mais, sobretudo pelo replay com tracemalloc do River.

Os resultados e checkpoints não são versionados: são gerados pela execução. Cada configuração concluída possui checkpoint local em `results/<MODO>/cache/`. O executor retoma apenas se código, configuração, versões e hash interno dos dados coincidirem. Use `--no-resume` para repetir todas as configurações. Pickles são produzidos localmente; não carregue checkpoints de origem desconhecida. `logs/status.json` com `completed=true` indica que o conjunto inteiro daquele modo terminou; a mera existência de CSV parcial não indica conclusão.

## Dados e integridade

- **Insects abrupt_balanced:** obtido diretamente de `river.datasets.Insects`. O carregador confirma 52.848 registros, 33 atributos e seis classes. A sequência f1–f33 e a ordem original das linhas são preservadas. Rótulos são usados apenas para avaliação. Não se assume a associação de códigos de classe a espécies sem um dicionário confirmado.
- **Sintéticos:** três gaussianas em 2D, desvio 0,6, semente de geração 42. Cenários estacionário, abrupto após n/2 objetos e deslocamento incremental entre n/3 e 2n/3. A geração é fixa entre repetições; só as sementes dos algoritmos variam.

Souza et al. descrevem sensores ópticos, atributos de energia/picos/harmônicos e três espécies em ambos os sexos. A ordem do benchmark controla mudanças de temperatura oculta. Os pontos documentados da variante abrupt_balanced são 14.352, 19.500, 33.240, 38.682 e 39.510 (Tabela 2). Não se inventam unidades para cada coluna nem correspondências espécie–código. Os atributos são normalizados pela relevância de suas escalas para a distância euclidiana.

O River baixa o arquivo para seu cache externo, usualmente `~/river_data/Insects/abrupt_balanced.csv`. A cópia original também está em `data/raw/abrupt_balanced.csv`, acompanhada da atribuição e licença do repositório de origem em `DATA_LICENSE.md`. A página declara CC BY 4.0, com ressalva para fontes externas; o Insects foi produzido pelos próprios autores. O SHA-256 interno inclui bytes float64 little-endian, em ordem, e rótulos separados por quebra de linha. Ele **não é** a impressão digital oficial do professor. Após receber `facom_stream.py`, a integração deve substituir somente `stream_adapter` e registrar as especificações reais, sem presumir a interface.

Se o download remoto estiver indisponível em outra máquina, copie o CSV entregue para o cache esperado pela API antes de executar:

A integração oficial pode alterar a sequência ou a amostragem do stream; nesse caso, os experimentos precisam ser reexecutados com a impressão digital oficial correspondente.

```powershell
python -c "from pathlib import Path; import shutil; from river import datasets; target=datasets.Insects().path; target.parent.mkdir(parents=True,exist_ok=True); shutil.copyfile(Path('data/raw/abrupt_balanced.csv'),target)"
```

## Implementação e limites

O CF temporal guarda `(N, LS, SS, LT, ST)`. Centro, variância populacional, raio RMS euclidiano e relevance stamp derivam desses momentos. O modelo usa até q micro-clusters e a interface `learn_one(x)` / `predict_one(x)`. Inicializa os primeiros q objetos como singletons, conserva timestamps reais, absorve pela borda RMS, remove o menor relevance stamp obsoleto e, quando necessário, funde o par mais próximo. A inicialização singleton simplifica a inicialização k-means em buffer do artigo.

O macro-clustering usa Lloyd ponderado NumPy com k-means++ ponderado e cinco reinícios. `predict_one` é puro, retorna `None` antes de existir macro-clustering e depois escolhe o macro-centro mais próximo. Os macro-centros seguem calendário de 1.000 objetos; na última janela incompleta podem estar defasados.

A pirâmide retém os últimos `alpha**l+1` snapshots em cada ordem divisível, compartilhando uma cópia entre ordens. Os testes reproduzem a Tabela 1 do artigo. Snapshots ficam em RAM; o artigo admite disco. A memória cresce com as ordens logarítmicas, e não é somente o tamanho dos CFs atuais.

IDs monotônicos e ancestrais podados aos snapshots retidos permitem subtrair CFs compatíveis após fusões; índices de lista não são identidades. Um horizonte usa o último snapshot não posterior ao corte solicitado. A recuperação é exata somente para a massa sobrevivente e o corte efetivo, sujeita a arredondamento. Pontos de micro-clusters removidos são irrecuperáveis. Os CSVs registram horizonte solicitado/efetivo, erro de corte e diagnósticos de perda. Não há histórico ilimitado de eventos ou observações dentro do algoritmo.

River difere: usa `stats.Var` com Welford, raio por média de desvios amostrais, quantil aproximado, timestamps iniciais redefinidos, primeiro obsoleto, KMeans incremental sem peso por massa e predição pelo micro-cluster mais próximo. O código consultado não implementa snapshots/pirâmide/horizontes. O notebook contém a tabela de comparação e os logs preservam o código-fonte da referência instalada. O critério experimental pode reprovar mesmo com os testes locais aprovados; não se declara equivalência.

## Protocolo experimental

Avaliação retrospectiva no fim de janelas consecutivas, não sobrepostas, de 1.000 objetos. KMeans é ajustado separadamente em cada janela, `n_init=10`; os incrementais nunca veem objetos posteriores à janela avaliada. k=6 para Insects e k=3 para sintéticos, iguais entre métodos dentro de cada comparação. A última janela é incluída se possuir mais de k objetos. Nenhum hiperparâmetro é escolhido usando rótulos das janelas finais.

Três políticas de normalização:

1. `batch`: StandardScaler sobre toda a base, controle retrospectivo com informação futura.
2. `incremental_arrival`: Welford causal e transformação na chegada; próprio e River recebem vetores idênticos. Os vetores históricos permanecem em coordenadas antigas, uma inconsistência geométrica explicitamente investigada.
3. `incremental_consistent`: próprio guarda CFs crus e usa a escala Welford atual. O KMeans de comparação usa a mesma transformação por final de janela. Não se declara equivalência com River nesse protocolo adicional.

Experimento 1: próprio, River e KMeans nas quatro bases sob os dois protocolos comuns. Experimento 2: sensibilidade do próprio em Insects e sintético abrupto, mantendo recência, raio, política batch e demais escolhas constantes. A política consistente investiga também horizontes 1.000, 5.000 e 10.000 em todas as bases. Horizontes maiores que o stream disponível podem coincidir e possuem erro de corte explícito.

ARI externo, pureza explícita, silhueta e SSE são calculados por janela. Silhueta usa até 250 índices fixos, idênticos entre métodos da comparação. SSE usa centro recalculado de cada partição, e não o centro interno do modelo. A razão SSE usa exatamente os mesmos objetos/representação; SSE zero do baseline e métricas indefinidas geram NaN e justificativa. Não se comparam SSEs de políticas diferentes.

Critério de concordância **proposto antes dos resultados**, não oficial: diferença absoluta do ARI externo próprio–River ≤0,05 em pelo menos 90% das janelas de cada dataset/política/semente. A concordância direta das partições é reportada separadamente. A tolerância não é alterada após os resultados e depende da confirmação do professor.

Tempo usa `perf_counter` sem tracemalloc. Memória usa replay independente com tracemalloc; não é RSS e pode não capturar toda alocação nativa. Aquisição, EDA, gráficos, predição e métricas ficam fora de `train_s`. Atualização, snapshots e macro-clustering agendado entram no tempo de treino; Welford interno entra quando aplicável. A normalização externa possui tempo separado. A base completa, representação normalizada e buffer de avaliação são externos ao modelo e têm bytes reportados; some o buffer a ambos os métodos para avaliar o sistema com métricas. Picos incluem o estado histórico vivo e overhead de instrumentação. `history_numeric_bytes` é somente limite inferior do payload numérico.

Primeiro agregamos janelas dentro de cada semente; depois calculamos média, desvio e mediana entre sementes. Não tratamos janelas dependentes como repetições independentes. Tempos são específicos desta máquina e sujeitos a carga de fundo; conclusões de complexidade exigem a análise teórica, não apenas tendências gráficas.

Os campos de bytes de entrada, representação e buffer descrevem payloads lógicos. A representação consistente é um alias da entrada, e janelas podem ser views: não some esses campos como se fossem alocações independentes. A rotina `benchmark.py` varia N, d, m, k e retenção separadamente e registra latências de absorção e fusão; é uma sonda suplementar, não prova experimental de ordem assintótica.

## Arquivos da entrega

```text
clustream.ipynb                  notebook principal, com modo FAST/FULL
clustream.py                    implementação Python/NumPy
experiments.py                  aquisição, métricas e execução
reporting.py                    EDA, figuras, tabelas e discussão
benchmark.py                    análise experimental de tempo e memória
tests/test_clustream.py          testes executados pelo notebook
tests/test_metrics.py            testes das métricas
requirements.txt                dependências
README.md                       identificação e reprodução
DATA_LICENSE.md                 origem e licença dos dados
data/raw/abrupt_balanced.csv     base original
references/RIVER_LICENSE        licença do código River exibido
slidesTrabalho.pdf              slides fornecidos pelo grupo
entrega/relatorio.pdf            relatório técnico
entrega/LINKS_MOODLE.txt         links do repositório e do vídeo
```

O `.gitignore` permite apenas esses arquivos e o futuro arquivo oficial `facom_stream.py`. Ambientes virtuais, caches, resultados regeneráveis, cópias de notebooks, fontes HTML dos documentos e ferramentas de preparação ficam fora do Git. Os testes são mantidos porque o notebook os executa. Os sintéticos são gerados pelo código.

As tabelas e figuras são criadas em `results/` durante a execução. O modo FULL produz as medições completas; FAST serve para conferir a instalação. O código River exibido no notebook é BSD-3-Clause; a licença integral está em `references/RIVER_LICENSE`.

## Documentos e vídeo

Os slides da entrega são [slidesTrabalho.pdf](slidesTrabalho.pdf), copiados do PDF fornecido pelo grupo na pasta superior. O relatório está em [entrega/relatorio.pdf](entrega/relatorio.pdf).

Vídeo: [pasta no Google Drive](https://drive.google.com/drive/folders/1NKPFquae3wlAJYr0_skvVF9U-_lKDjJ1?usp=sharing).

## Pendências da entrega

- Integrar o arquivo oficial `facom_stream.py` e gerar a impressão digital pelo procedimento real.
- Preencher o código do grupo e a impressão digital oficial nesta identificação.
- Confirmar a tolerância de ARI com o professor e analisar as reprovações sem alterar o limite retrospectivamente.

## Referências

- Aggarwal, C. C.; Han, J.; Wang, J.; Yu, P. S. **A Framework for Clustering Evolving Data Streams.** VLDB, 2003, p. 81–92. [Original](https://www.vldb.org/conf/2003/papers/S04P02.pdf), [cópia hospedada pelo autor](https://hanj.cs.illinois.edu/pdf/vldb03_clstm.pdf).
- Souza, V. M.; dos Reis, D. M.; Maletzke, A. G.; Batista, G. E. A. P. A. **Challenges in benchmarking stream learning algorithms with real-world data.** Data Mining and Knowledge Discovery 34, 1805–1858, 2020. [Preprint](https://arxiv.org/abs/2005.00113).
- [River CluStream](https://riverml.xyz/latest/api/cluster/CluStream/), [Insects](https://riverml.xyz/latest/api/datasets/Insects/), [código River 0.27.0](https://github.com/online-ml/river/blob/0.27.0/river/cluster/clustream.py).
- [Scikit-learn KMeans](https://scikit-learn.org/stable/modules/generated/sklearn.cluster.KMeans.html), [StandardScaler](https://scikit-learn.org/stable/modules/generated/sklearn.preprocessing.StandardScaler.html), [métricas](https://scikit-learn.org/stable/modules/clustering.html#clustering-performance-evaluation).
- [NumPy](https://numpy.org/doc/), [pandas](https://pandas.pydata.org/docs/), [Matplotlib](https://matplotlib.org/stable/).
