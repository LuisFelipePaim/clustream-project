"""Gera o notebook didático a partir dos módulos canônicos, sem duplicar algoritmos."""
from pathlib import Path
import nbformat as nbf

nb = nbf.v4.new_notebook()
nb.metadata = {'kernelspec': {'display_name':'CluStream', 'language':'python', 'name':'clustream'},
               'language_info': {'name':'python','version':'3.12'}}
cells = []
def md(text):
    cells.append(nbf.v4.new_markdown_cell(text))
def code(number, title, explanation, source):
    md(f'### Célula {number:02d} — {title}\n\n{explanation}')
    cells.append(nbf.v4.new_code_cell(f'# Célula {number:02d} — {title}\n'+source))

md(r'''# CluStream: implementação e avaliação experimental

**UFU — Ciência de Dados II · Tema 3 · Python e NumPy**

Integrantes e matrículas: **A PREENCHER**. Código do grupo: **A PREENCHER**.
Vídeo: **A PREENCHER**. Impressão digital oficial: **pendente de facom_stream.py**.

O PDF oficial FACOM32701, versão v3, foi recebido e conferido integralmente em 02/12/2026. A matriz por página está em `AUDITORIA_OFICIAL.md`. Este notebook cobre a implementação e os experimentos práticos; a entrega acadêmica também exige slides, vídeo e relatório. `facom_stream.py` e a impressão digital oficial continuam pendentes. O critério proposto de concordância com River foi satisfeito somente no cenário estacionário; não se declara validação geral nem entrega acadêmica integralmente concluída.

Pergunta central: quanto de qualidade se perde e quanto de memória e tempo se ganha ao trocar K-means batch por CluStream? Ganhos não são pressupostos. O baseline trabalha em cada janela, enquanto o modelo streaming conserva resumos históricos e snapshots.

Leia `PLANO.md` para o protocolo definido antes dos resultados. O modo FAST é depuração; resultados definitivos exigem FULL. Execute **Restart Kernel and Run All** na pasta do projeto. O notebook importa dois módulos canônicos para compartilhar o mesmo algoritmo com os testes e a linha de comando; as células exibem o código relevante e não mantêm uma implementação divergente.

Roteiro: seções 0–6 (ambiente, teoria e dados), 7–12 (algoritmos e testes), 13–16 (métricas, referências e protocolo), 17–22 (experimentos), 23–24 (discussão, conclusão e auditoria).
''')
md('## Seção 0 — Ambiente e configuração\n\nInstalação, em um ambiente virtual: `python -m pip install -r requirements.txt`. Não há dependência de GPU. O código registra versões e limita bibliotecas nativas a um thread nos experimentos, reduzindo oversubscription. A instalação é separada da medição.')
code(1,'Configuração centralizada',
     'Definimos todas as escolhas experimentais antes de observar resultados. FAST reduz objetos, sementes e orçamentos; FULL mantém a sequência completa do Insects. O parâmetro de recência é independente do orçamento de micro-clusters na implementação própria. Espera-se uma configuração reproduzível, usada por todas as células posteriores.',
'''from pathlib import Path
import os
from experiments import Config

RANDOM_SEED = 42
N_MACRO_CLUSTERS = 6
MAX_MICRO_CLUSTERS = 50
MAX_MICRO_CLUSTERS_VALUES = [10, 20, 50, 100, 200]
EVALUATION_WINDOW_SIZE = 1000
N_RUNS = 5
DATASET_VARIANT = "abrupt_balanced"
EXECUTION_MODE = os.environ.get("CLUSTREAM_MODE", "FAST")
ROOT = Path.cwd()
if not (ROOT / "clustream.py").exists():
    raise RuntimeError("Abra o notebook na pasta clustream-project")
CFG = Config(mode=EXECUTION_MODE, seed=RANDOM_SEED, k_insects=N_MACRO_CLUSTERS,
             m=MAX_MICRO_CLUSTERS, m_values=tuple(MAX_MICRO_CLUSTERS_VALUES),
             window=EVALUATION_WINDOW_SIZE, n_runs=N_RUNS, variant=DATASET_VARIANT,
             radius_factor=2., obsolete_window=1000, relevance_m=50,
             initialization_buffer=0, macro_gap=1000, snapshot_interval=100,
             pyramid_alpha=2, pyramid_l=2, horizons=(1000,5000,10000),
             silhouette_sample=250, synthetic_full_n=6000, fast_n=3000,
             ari_tolerance=.05, acceptance_fraction=.90)
OUT = ROOT / "results" / CFG.mode
print("Modo:", CFG.mode, "Sementes:", CFG.seeds, "Orçamentos:", CFG.budgets)
''')
code(2,'Importações e identificação computacional',
     'A evidência de reprodutibilidade inclui Python, SO, CPU, RAM e versões realmente usadas. Importações de sklearn e River pertencem à avaliação e à referência; o algoritmo próprio importa somente NumPy e a biblioteca padrão. O resultado esperado é a ficha do ambiente, preservada nos logs.',
'''import inspect
import json
import subprocess
import sys
from dataclasses import asdict
import numpy as np
import pandas as pd
from IPython.display import display, Markdown, Image, Code
from river import cluster
from sklearn.cluster import KMeans
from clustream import (CluStream, MicroCluster, OnlineStandardizer,
                       PyramidalTimeFrame, weighted_kmeans, nonnegative)
from experiments import (environment, load_insects, stream_adapter, synthetic, prepare,
                         metrics, quality_pass, memory_pass, run_suite)
from reporting import exploratory, result_figures, discussion_and_audit

np.random.seed(CFG.seed)
pd.set_option("display.max_colwidth",None)
display(pd.Series(environment()))
''')
md(r'''## Seção 1 — Fundamentação teórica

Um stream pode ser ilimitado, ordenado e não estacionário. Reexecutar K-means sobre todo o histórico exige reter os objetos e pode privilegiar conceitos antigos. CluStream separa resumos locais **online** de consultas **offline**: micro-clusters agregam pontos próximos; macro-clusters agrupam seus representantes.

**Modelo temporal:** as consultas por horizonte representam uma janela deslizante aproximada, delimitada pelo corte efetivamente recuperado. A manutenção usa CFs acumulativos por micro-cluster, com criação, fusão e remoção por recência; não expira individualmente cada objeto antigo. Não há decaimento exponencial. Assim, a janela de consulta não deve ser confundida com uma janela deslizante exata na fase online, nem com uma janela amortecida.

**Pseudocódigo conceitual online (complementa a implementação executável):** receber ponto e timestamp; atualizar Welford quando a geometria crua estiver ativa; inicializar singleton até preencher q; depois localizar o micro-centro mais próximo e calcular sua borda; absorver se couber; caso contrário, remover o resumo obsoleto com menor relevance stamp ou fundir o par mais próximo, e criar o novo singleton; capturar snapshots nos ticks programados e podar ancestrais expirados; atualizar macro-clusters no calendário estabelecido.

**Pseudocódigo conceitual offline:** receber horizonte e k; recuperar o último snapshot não posterior ao corte solicitado; relacionar IDs históricos aos descendentes atuais; subtrair somente antecessores compatíveis e informar perda por remoções e erro do corte; representar os CFs sobreviventes no mesmo sistema de coordenadas; agrupar seus centroides com pesos N pelo K-means NumPy; devolver centros e diagnóstico. Na consulta sobre o estado atual, omite-se a subtração. Esses roteiros não substituem o código completo abaixo.

Representamos o CF temporal por $CF=(N,LS,SS,LT,ST)$, equivalente a $(n,CF_x^1,CF_x^2,CF_t^1,CF_t^2)$ do artigo. As estatísticas são somas de objetos disjuntos:

$$LS=\sum_i x_i,\quad SS=\sum_i x_i\odot x_i,\quad LT=\sum_i t_i,\quad ST=\sum_i t_i^2.$$
$$c=LS/N,\quad v=SS/N-c\odot c,\quad \bar t=LT/N,\quad v_t=ST/N-\bar t^2.$$

O raio RMS euclidiano é $r=\sqrt{\sum_j v_j}$. Absorvemos um ponto se sua distância ao micro-centro mais próximo não ultrapassa $f r$, com $f=2$ como referência. Em um singleton, o limite é a distância ao outro micro-centro mais próximo. Um ponto externo exige espaço: remove-se o micro-cluster com menor relevance stamp se obsoleto; caso contrário, funde-se o par mais próximo e cria-se um novo singleton.

Para parâmetro de recência $m_r$ e $N\ge 2m_r$, usamos $R=\bar t+\sqrt{v_t}\,\Phi^{-1}(m_r/(2N))$, conforme a expressão do artigo; para $N<2m_r$, usa-se $\bar t$. A hipótese normal é uma aproximação temporal, não uma prova de normalidade dos dados. O orçamento de micro-clusters é chamado `m` na API própria e corresponde ao $q$ do artigo; não é o mesmo que $m_r$.

Os CFs são aditivos: $CF(A\cup B)=CF(A)+CF(B)$ para conjuntos disjuntos. A subtração requer $B\subseteq A$, identidade histórica compatível e uma representação comum. Não permite recuperar os pontos individuais nem dividir um micro-cluster arbitrariamente.

| Conceito | Papel e unidade |
|---|---|
| Janela de avaliação | Últimos 1.000 objetos, não sobreposta; usada por métricas e baseline |
| Horizonte de consulta | Intervalo de interesse obtido por subtração de snapshots |
| Obsolescência | Limiar móvel $t-1000$ aplicado ao relevance stamp |
| Janela piramidal | Política de resolução e retenção histórica, não janela de descarte de pontos |
| Macro-gap | Frequência de recalcular macro-centros; 1.000 chegadas |

Busca do micro-centro: $O(qd)$; inserir/fundir CFs: $O(d)$; buscar par para fusão: $O(q^2d)$, com matriz temporária $O(q^2d)$ nesta implementação NumPy. Macro-clustering: $O(RIqkd)$ para $R$ inicializações e $I$ iterações. Snapshots: $S=O((\alpha^l+1)\log_\alpha T)$; CFs históricos ocupam $O(Sqd)$. As relações de ancestralidade podadas custam até $O(Sq)$ IDs distribuídos entre os micro-clusters atuais, mais IDs criados entre capturas. Esta implementação mantém snapshots em RAM; o artigo admite disco.

Referência principal: [Aggarwal et al., VLDB 2003](https://hanj.cs.illinois.edu/pdf/vldb03_clstm.pdf), consultada integralmente; fonte original: [VLDB](https://www.vldb.org/conf/2003/papers/S04P02.pdf). Inicialização própria por singleton é uma simplificação explícita da inicialização k-means em buffer proposta no artigo. A igualdade na borda é absorvida; River usa desigualdade estrita.

**Arguição:** por que CF economiza espaço? Guarda $2d+3$ números por resumo em vez de $Nd$ valores. Essa compressão perde a possibilidade de reconstruir os objetos e separações internas arbitrárias. Mais micro-clusters aumentam granularidade, sem garantir melhor ARI.
''')
code(3,'Estabilidade numérica das estatísticas',
     'A diferença entre momentos pode produzir resíduos negativos por cancelamento. A função aceita apenas desvios negativos pequenos em relação à escala dos momentos; inconsistências relevantes geram erro. A inspeção conecta as fórmulas à implementação usada pelos testes e pelos experimentos.',
     'display(Code(inspect.getsource(nonnegative), language="python"))')
md('## Seções 2 e 3 — Insects e adaptador oficial\n\nOs dados vêm de sinais de voo medidos por sensor óptico; os 33 atributos resumem picos de energia e posições de harmônicos. A referência descreve três espécies em ambos os sexos. O CSV do River usa códigos de classe; não se inventa a associação código–espécie nem a unidade de cada `f1`–`f33`. A ordem do benchmark foi construída para controlar alterações de temperatura, variável oculta. Tabela 2: mudanças após 14.352, 19.500, 33.240, 38.682 e 39.510 objetos. Fonte: [Souza et al., 2020, seções 5.4–5.5](https://arxiv.org/html/2005.00113v1).\n\nO repositório de origem declara CC BY 4.0; o CSV original é entregue com atribuição e proveniência em DATA_LICENSE.md. A ressalva da licença para fontes externas é documentada; Insects foi produzido pelos autores do artigo. O carregamento usa o cache externo do River, conforme README. O arquivo `facom_stream.py` ainda não foi fornecido. `stream_adapter` é uma interface própria, sem alegar compatibilidade com uma interface oficial desconhecida. SHA-256 serve somente à integridade interna.\n\n**Arguição:** por que preservar a sequência? Embaralhar dilui as mudanças temporais e altera o problema. As seis classes não asseguram seis grupos naturais; k=6 é uma referência fixada, sem tuning com rótulos.')
code(4,'Aquisição sequencial e integridade',
     'Carregamos a variante oficial pela API instalada, convertendo atributos em ordem f1 a f33 e separando o rótulo externo. A representação completa é usada apenas por aquisição e EDA, fora do estado e das medições do algoritmo. Esperamos confirmar 52.848 × 33 e seis classes; inconsistências interrompem a execução.',
'''display(Code(inspect.getsource(stream_adapter), language="python"))
X_INSECTS, Y_INSECTS, INTERNAL_SHA256 = load_insects()
display(pd.Series(dict(shape=X_INSECTS.shape, classes=np.unique(Y_INSECTS),
                       internal_sha256=INTERNAL_SHA256, official_fingerprint="PENDENTE")))
''')
md('## Seção 4 — Análise exploratória\n\nA EDA é retrospectiva e separada dos experimentos. Não removemos duplicatas nem valores extremos automaticamente: repetições podem ser legítimas em sensores. Se surgir valor inválido, o pipeline falha explicitamente para exigir uma política causal justificada. A base atual é mantida em ordem. O PCA e seu scaler usam toda a base apenas para visualização; não entram no modelo incremental.')
code(5,'Estatísticas e gráficos exploratórios',
     'Contamos faltantes, não finitos, duplicados, extremos pelo IQR e classes. Exportamos descrição, correlações, médias, variâncias e classes por janela. Histogramas/boxplots, correlação/PCA e evolução temporal respondem a perguntas complementares. Os PNG/PDF são salvos a 300 DPI. O resultado esperado é uma caracterização verificável do Insects completo.',
'''EDA_SUMMARY = exploratory(ROOT)
display(pd.Series(EDA_SUMMARY))
display(pd.read_csv(ROOT/"results/EDA/tables/descriptive.csv").head(10))
for image_name in ["feature_distributions", "correlation_pca", "temporal_eda"]:
    display(Image(filename=str(ROOT/"results/EDA/figures"/(image_name+".png")), width=1000))
''')
md('## Seção 5 — Bases sintéticas\n\nGeramos três gaussianas bidimensionais com ruído de desvio 0,6, rótulos conhecidos e semente 42. O cenário estacionário mantém os centros. O abrupto muda após n/2 objetos. O incremental interpola centros entre n/3 e 2n/3; não é uma mistura probabilística gradual. A quantidade k=3 é a mesma para todos os métodos nesses experimentos. Os dados gerados são fixos entre repetições: só as sementes dos algoritmos variam.')
code(6,'Gerador controlado de drift',
     'A geração define pontos de mudança exatos, sem tentar inferi-los dos rótulos de avaliação. Exibimos o código e a figura antes/durante/depois. Essa base permite verificar propriedades em condições onde a estrutura geradora é conhecida e oferece um controle para interpretar o Insects.',
'''display(Code(inspect.getsource(synthetic), language="python"))
display(Image(filename=str(ROOT/"results/EDA/figures/synthetic_scenarios.png"), width=1000))
''')
md(r'''## Seção 6 — Pré-processamento e geometria

Mantemos os 33 atributos numéricos para preservar a representação do benchmark sem selecionar variáveis pelos rótulos finais. Correlações são exploradas, mas não motivam exclusões automáticas. A redundância entre atributos pode dar peso adicional a fenômenos correlacionados e é uma limitação dessa escolha.

A distância euclidiana é compatível com o objetivo quadrático do K-means e com somas de primeiro e segundo momentos. Escalas muito diferentes podem dominar a distância. Welford atualiza $\mu$ e $M_2$ em uma passagem: $\delta=x-\mu$, $\mu' = \mu+\delta/N$, $M_2'=M_2+\delta(x-\mu')$. Usa-se variância populacional, com escala 1 em dimensão constante.

Há três políticas. **batch** ajusta StandardScaler sobre toda a sequência e recebe informação futura: controle retrospectivo. **incremental_arrival** transforma cada ponto após atualizar Welford; próprio e River recebem exatamente o mesmo vetor, mas os vetores antigos ficam em coordenadas antigas. Esse protocolo comum é deliberadamente diagnosticado como geometricamente inconsistente. **incremental_consistent** guarda CFs crus na implementação própria; distâncias são medidas com a escala atual e as consultas transformam todos os representantes no mesmo instante. River não possui API pública para reexpressar seu estado e fica fora dessa terceira comparação.

Sob $z_j=(x_j-\mu_j)/s_j$, expandir a soma e o quadrado fornece:
$$LS_z=(LS_x-N\mu)/s,\qquad SS_z=(SS_x-2\mu\odot LS_x+N\mu^2)/s^2.$$
Essas fórmulas exigem uma transformação afim diagonal comum a todos os pontos do CF e escalas positivas; não valem para aplicar um scaler diferente a cada ponto já agregado. Os CFs crus e históricos podem ser transformados com as mesmas estatísticas disponíveis no instante da consulta. Não se utiliza informação posterior à janela avaliada.

**Arguição:** por que atualizar o scaler sem reexpressar os CFs é perigoso? A média de coordenadas de momentos diferentes pode deixar de representar qualquer centro em um sistema único. Congelar uma escala seria um controle possível, mas não substituiria esta comparação incremental.
''')
code(7,'Normalizador incremental Welford',
     'Inspecionamos a atualização estável da média e variância. Atualizar com o objeto atual é permitido no protocolo retrospectivo, antes de agrupá-lo; não há objetos futuros. A saída será usada pelos três protocolos de normalização e validada contra estatísticas NumPy.',
     'display(Code(inspect.getsource(OnlineStandardizer), language="python"))')
code(8,'Transformação afim dos CFs',
     'Comparamos somas transformadas por estatísticas agregadas às somas dos mesmos três objetos transformados diretamente. Esse teste ilustra a condição de transformação comum e evita misturar coordenadas ao consultar resumos. O resultado esperado é igualdade numérica dentro da tolerância de ponto flutuante.',
'''example = np.array([[1.,2.],[3.,4.],[5.,6.]])
cf = MicroCluster.point(example[0],1)
for timestamp, point in enumerate(example[1:],2):
    cf.insert(point,timestamp)
mean, scale = example.mean(0), example.std(0)
transformed = cf.affine(mean,scale)
z = (example-mean)/scale
np.testing.assert_allclose(transformed.ls,z.sum(0),atol=1e-12)
np.testing.assert_allclose(transformed.ss,(z*z).sum(0))
display(pd.DataFrame({"LS_z":transformed.ls,"SS_z":transformed.ss}))
''')
md('## Seção 7 — MicroCluster\n\nO estado contém N, LS, SS, LT e ST; cada operação corresponde às equações da seção 1. Cópias independentes impedem que atualizações alterem snapshots antigos. A fusão soma estatísticas de conjuntos disjuntos e preserva relações entre IDs. O relevance stamp usa quantil normal da biblioteca padrão; a implementação River usa uma aproximação polinomial e variância amostral, outra fonte de divergência.')
code(9,'Representação temporal e exemplo manual',
     'Exibimos a implementação canônica e um exemplo de três chegadas. Os valores esperados são LS=(9,12), SS=(35,56), centro=(3,4), variância=(8/3,8/3), LT=6, ST=14 e raio=2√(16/3). A tabela mostra cada estado intermediário para facilitar a defesa oral.',
'''display(Code(inspect.getsource(MicroCluster), language="python"))
manual_rows = []
manual_cf = None
for timestamp, point in enumerate(example,1):
    if manual_cf is None:
        manual_cf = MicroCluster.point(point,timestamp)
    else:
        manual_cf.insert(point,timestamp)
    manual_rows.append(dict(t=timestamp,x=point.tolist(),N=manual_cf.n,
        LS=manual_cf.ls.tolist(),SS=manual_cf.ss.tolist(),LT=manual_cf.lt,ST=manual_cf.st,
        centro=manual_cf.center.tolist(),variancia=manual_cf.variance.tolist(),
        raio=manual_cf.radius(),media_temporal=manual_cf.time_mean,var_temporal=manual_cf.time_variance))
display(pd.DataFrame(manual_rows))
''')
md('## Seção 8 — Fase online\n\nA inicialização cria os primeiros q singletons com timestamps reais e usa memória limitada. Depois, cada objeto é absorvido ou força remoção/fusão/criação. O limite q é respeitado após cada atualização. Contadores são agregados, sem log ilimitado de eventos. `predict_one` retorna `None` antes do primeiro macro-clustering; depois retorna o macro-centro mais próximo e não modifica o modelo. No protocolo cru, preserva a transformação usada quando os macro-centros foram calculados. Na janela final incompleta, os macro-centros seguem o calendário anterior, igualmente para River; esse estado possivelmente defasado é uma limitação observável.')
code(10,'Atualização online e predição',
     'Inspecionamos construtor, aprendizagem e predição para relacionar cada decisão à teoria. A busca usa vetorização NumPy, e a fase offline é agendada separadamente. Espera-se que os testes confirmem limite de memória estrutural, contadores, absorção de singleton e predição sem mutação.',
'''for method in [CluStream.__init__,CluStream.learn_one,CluStream.predict_one]:
    display(Code(inspect.getsource(method),language="python"))
''')
md(r'''## Seção 9 — Janela temporal piramidal

Um tick corresponde a 100 objetos. Uma ordem $i$ referencia os instantes divisíveis por $\alpha^i$, com $\alpha=2$. Cada ordem retém os últimos $\alpha^l+1=5$ snapshots, com $l=2$. O mesmo snapshot é compartilhado entre ordens e seu CF é copiado apenas uma vez. Quando referências antigas expiram, o objeto é liberado se nenhuma ordem o usa. Assim a resolução é maior no passado recente. O teste reproduz exatamente os 14 instantes únicos da Tabela 1 do artigo, para tick 55. A sentinela vazia em t=0 permite representar o início; não é um snapshot artificial dos dados.

**Arguição:** guardar um snapshot a cada 100 objetos basta? A frequência base é apenas a unidade de resolução; quem limita o crescimento é a retenção por múltiplas ordens. Uma lista ilimitada de intervalos fixos não seria janela piramidal.
''')
code(11,'Snapshots independentes e retenção',
     'Exibimos a estrutura e reproduzimos a tabela de referência sem usar os experimentos de qualidade. A identidade compartilhada entre ordens evita duplicação desnecessária; a cópia dos arrays protege os estados históricos. O resultado esperado é a lista de instantes que servirá aos testes de horizonte.',
'''display(Code(inspect.getsource(PyramidalTimeFrame),language="python"))
demo_pyramid = PyramidalTimeFrame(alpha=2,l=2,interval=1)
for timestamp in range(1,56):
    demo_pyramid.capture(timestamp,[])
print("Instantes únicos em t=55:",[t for t,_ in demo_pyramid.snapshots()])
''')
md('## Seção 10 — Identidade e horizonte temporal\n\nCada nova estrutura recebe ID monotônico. Fusões criam um ID novo e unem ancestrais; a poda mantém apenas IDs necessários aos snapshots retidos e o ID atual. Um histórico identifica o micro-cluster existente naquele corte; só se subtrai seu CF do descendente correspondente. Após fusão, subtraem-se todos os antecessores históricos disjuntos. Um micro-cluster criado depois do corte não tem massa histórica a subtrair. Posições na lista nunca definem identidade.\n\nO corte é o snapshot mais recente não posterior ao instante solicitado. O resultado é exato **para a massa sobrevivente nesse corte efetivo**, sujeito a arredondamento. Se houve remoção, observações do horizonte podem ter sido perdidas: não se promete reconstrução integral. A sentinela de início e horizontes maiores que a sequência disponível produzem diferença de corte explicitamente registrada.\n\n**Arguição:** por que não subtrair o elemento de índice 3 de dois snapshots? A posição pode ter sido reutilizada após remoção ou alterada por fusão. São os IDs e suas relações que provam compatibilidade matemática.')
code(12,'Consulta e subtração compatível',
     'Inspecionamos a recuperação temporal e seus diagnósticos. Ela informa horizonte solicitado, efetivo, erro de corte, massa histórica sem descendente e remoções. Esperamos recuperar estatísticas compatíveis sem armazenar eventos ou objetos ilimitados; os casos exatos são verificados por exemplos pequenos.',
'''for method in [CluStream.get_micro_clusters_for_horizon,CluStream.get_macro_clusters_for_horizon]:
    display(Code(inspect.getsource(method),language="python"))
''')
md(r'''## Seção 11 — Macro-clustering ponderado

Cada micro-centro $c_i$ é um pseudo-ponto com peso $w_i=N_i$. Minimizamos $J=\sum_i w_i\|c_i-\mu_{a_i}\|^2$. O novo macro-centro é $\mu_k=\sum_{i:a_i=k}w_i c_i/\sum_{i:a_i=k}w_i$. Ignorar pesos trataria um singleton como equivalente a milhares de observações.

Para atribuições que conservam cada micro-cluster inteiro, a decomposição é
$$\sum_i\sum_{x\in MC_i}\|x-\mu_{a_i}\|^2=\sum_i\underbrace{\sum_{x\in MC_i}\|x-c_i\|^2}_{\text{dispersão interna constante}}+\sum_i N_i\|c_i-\mu_{a_i}\|^2.$$
Portanto, a parte otimizada é o objetivo ponderado. Isso não equivale ao ótimo batch irrestrito, que pode separar pontos do mesmo micro-cluster. A inicialização usa k-means++ ponderado e cinco reinícios; essa é uma modernização explícita da semeadura proporcional à massa descrita no artigo. Clusters vazios recebem representantes de maior erro ponderado. Há tolerância, limite de iterações e semente fixa.

**Arguição:** macro-clustering faz parte do tempo online? É agendado durante o fluxo, mas seu tempo é contabilizado separadamente em `offline_cumulative_s`; `train_s` inclui ambos porque ambos fazem parte do serviço medido.
''')
code(13,'K-means ponderado NumPy',
     'Exibimos a implementação própria e o caso analítico de pesos 9 e 1 em centros 0 e 10. Com k=1, espera-se centro 1 e objetivo 90, verificando que a fase offline não ignora frequências dos micro-clusters. O mesmo método processa CFs atuais ou por horizonte.',
'''display(Code(inspect.getsource(weighted_kmeans),language="python"))
weighted_centers, objective = weighted_kmeans(np.array([[0.],[10.]]),np.array([9.,1.]),1)
print("Centro esperado=1:",weighted_centers,"Objetivo esperado=90:",objective)
''')
md('## Seção 12 — Testes unitários e matemáticos\n\nA aprovação matemática precede experimentos em escala. Os testes cobrem inserção, momentos, raio, quantil, aditividade, fusão, singleton, remoção, limite q, identidade entre snapshots, poda, Welford, transformação afim, macro-clustering ponderado, clusters vazios e predição. Um teste compara a retenção à tabela do artigo; outros usam somas manuais independentes do River. Não se usa concordância experimental como substituto de correção local.')
code(14,'Executar testes determinísticos',
     'Executamos unittest em processo separado para evitar dependência de variáveis ocultas do notebook. O log textual é salvo. Qualquer falha interrompe o notebook antes dos experimentos, oferecendo evidência de que as operações fundamentais foram efetivamente testadas.',
'''test_env = dict(os.environ,PYTHONIOENCODING="utf-8")
test_result = subprocess.run([sys.executable,"-m","unittest","discover","-s","tests","-v"],
                             capture_output=True,text=True,encoding="utf-8",env=test_env)
(ROOT/"results/logs").mkdir(parents=True,exist_ok=True)
(ROOT/"results/logs/unit_tests.log").write_text(test_result.stdout+test_result.stderr,encoding="utf8")
print(test_result.stdout+test_result.stderr)
assert test_result.returncode==0,"Testes falharam; não prosseguir"
''')
md(r'''## Seção 13 — Métricas

O ARI compara pares de objetos, corrige concordância esperada ao acaso e é invariante à permutação dos IDs dos clusters. Pode ser negativo, próximo de zero ou 1. Diferença de ARIs contra rótulos externos não é o ARI entre as duas partições. A pureza é $\frac{1}{N}\sum_k\max_j |C_k\cap L_j|$; favorece fragmentação e não deve ser interpretada sozinha.

A silhueta mede coesão e separação, em $[-1,1]$, mas pode ter pouca discriminação em alta dimensão. Usamos até 250 objetos por janela, com os mesmos índices para todos os métodos e sementes de uma comparação. Casos com um grupo ou tantos grupos quanto objetos da amostra produzem NaN e motivo registrado.

O SSE principal usa **centroides recalculados de cada partição avaliada**, não o estado dos micro-clusters. Isso isola a dispersão da partição, sem medir diretamente o erro dos centros armazenados. A convenção é comum aos métodos. Razão SSE stream/batch usa os mesmos objetos e a mesma representação; baseline zero produz NaN. Não se comparam valores absolutos de SSE entre diferentes políticas de escala.

**Arguição:** por que não percentuais de ARI? Valores negativos ou próximos de zero tornam percentuais pouco interpretáveis; usamos diferenças absolutas assinadas. Razão de SSE pode ser interpretada porque o denominador é não negativo e a representação é comum.
''')
code(15,'Métricas reutilizáveis',
     'Inspecionamos pureza explícita, ARI sklearn, silhueta amostral e SSE por partição. Os rótulos aparecem apenas nessa avaliação externa. Esperamos valores calculados sem alterar os modelos e com justificativas para métricas indefinidas.',
     'display(Code(inspect.getsource(metrics),language="python"))')
md('## Seção 14 — Baseline batch\n\nKMeans sklearn é ajustado separadamente em cada janela, k=6 Insects e k=3 sintéticos, `n_init=10`, sementes 42–46 no FULL. A última janela com mais de k objetos é avaliada; se insuficiente, seria registrada com NaN. Não se reprocessa todo o histórico, portanto não se promete economia de memória em relação a um baseline que já é limitado à janela. O número de clusters foi fixado sem selecionar pela qualidade contra rótulos.')
code(16,'Protocolo retrospectivo por janela',
     'A função treina somente até o final da janela atual, faz predições nela e calcula métricas separadamente. Mostramos sua lógica para verificar o baseline e a comparabilidade. Na normalização consistente, o baseline transforma toda a janela com Welford disponível naquele final, a mesma escala usada para avaliar o modelo próprio.',
     'display(Code(inspect.getsource(quality_pass),language="python"))')
md('## Seção 15 — Referência River\n\nVerificamos o código da versão instalada, além da [documentação](https://riverml.xyz/latest/api/cluster/CluStream/). O texto introdutório menciona snapshots, mas o código consultado não contém janela piramidal nem consulta por horizonte. River usa o primeiro q objetos como singletons, redefine timestamps iniciais para q−1, usa média dos desvios amostrais por dimensão no raio, aproxima o quantil normal e escolhe o primeiro obsoleto encontrado. Seu KMeans incremental recebe cada micro-centro uma vez, sem peso N. A predição mapeia primeiro ao micro-centro mais próximo. Essas diferenças impedem alegar equivalência ao artigo ou ao código próprio.')
code(17,'Assinatura e diferenças verificadas',
     'Registramos a assinatura real e uma tabela comparativa por componente. A leitura do método learn_one verifica a agenda e a ausência de pesos na fase macro. O código-fonte completo da referência é preservado em logs por execução, permitindo auditar a versão usada.',
'''print("Assinatura instalada:",inspect.signature(cluster.CluStream))
comparison = pd.DataFrame([
    ["CF temporal","Somas espaciais e temporais","N,LS,SS,LT,ST","Welford via stats.Var"],
    ["Inicialização","K-means em buffer inicial","q singletons, t real","q singletons, t=q−1"],
    ["Absorção","Fator do RMS euclidiano","RMS populacional; borda <=","Média desvios amostrais; borda <"],
    ["Remoção","Menor relevance stamp","Menor stamp, m_r fixo","Primeiro obsoleto, m_r=q"],
    ["Fusão","Par de centros mais próximo","Distância euclidiana; ancestralidade","Distância euclidiana"],
    ["Snapshots e pirâmide","Retenção por ordens","Compartilhados em RAM, IDs podados","Ausentes no código consultado"],
    ["Horizontes","Subtração de CFs por idlist","Subtração por ancestral; perda por remoção","Sem API de consulta histórica"],
    ["Macro-clustering","K-means ponderado","Lloyd NumPy ponderado, k-means++","KMeans incremental sem pesos"],
    ["Predição","Consulta offline","Macro-centro mais próximo","Micro-centro → macro-cluster"],
],columns=["Componente","Artigo","Próprio","River instalado"])
display(comparison)
display(Code(inspect.getsource(cluster.CluStream.learn_one),language="python"))
''')
md('## Seção 16 — Protocolo definido antes dos resultados\n\nAvaliação retrospectiva ao fim de janelas consecutivas de 1.000 objetos. Incrementais recebem a mesma sequência sem embaralhamento; rótulos não treinam nenhum método. Mantemos seis macro-clusters como referência, e três nas bases sintéticas. A janela equilibra resolução temporal, suporte às métricas e custo; não foi otimizada com rótulos. O próprio e River recebem vetores idênticos nos dois protocolos comuns. A terceira política é adicional e preserva geometria apenas no código próprio.\n\n**Critério proposto:** diferença absoluta do ARI externo próprio–River ≤0,05 em pelo menos 90% das janelas de cada dataset/política/semente. É um limite interpretável de cinco pontos na escala de ARI, não um teste estatístico nem um critério oficial. Ele pode reprovar; não será alterado após os resultados. O ARI entre partições é reportado à parte. A aprovação oficial da tolerância permanece pendente.\n\n**Hipóteses prévias:** maior orçamento tende a aumentar granularidade e custo, sem garantir qualidade; horizontes curtos podem favorecer conceitos recentes, mas perder suporte; snapshots custam memória e podem eliminar qualquer vantagem frente a um batch de janela limitada. As sementes mudam somente componentes estocásticos, preservando a sequência temporal. Resumimos primeiro janelas dentro de cada repetição; as bandas entre sementes não são intervalos de confiança de janelas independentes.')
code(18,'Registrar parâmetros efetivos',
     'A configuração é serializável e acompanha cada execução. O relatório distingue parâmetros próprios dos disponibilizados por River: snapshots, horizontes e geometria crua são exclusivos do próprio; `time_window` é obsolescência e não descarte exato de todos os pontos antigos. A saída esperada permite reproduzir as condições de cada comparação.',
     'display(pd.Series(asdict(CFG)))\nprint("Inicialização própria: singleton progressivo, sem buffer adicional")')
md('## Seção 17 — Experimento 1: validação contra River\n\nO executor realiza as comparações comuns nas quatro bases e salva as métricas por dataset, método, política, orçamento, janela e semente. FAST usa 3.000 objetos, uma semente e dois orçamentos; FULL usa todo o Insects, 6.000 objetos em cada cenário sintético, cinco sementes e cinco orçamentos. Cada configuração concluída gera checkpoint. A retomada exige o mesmo hash do código, configuração, versões e integridade dos dados; arquivos pickle são locais e não devem ser carregados de terceiros.')
code(19,'Executar o protocolo completo do modo selecionado',
     'Executamos tempo sem tracemalloc e um replay separado para memória. Aquisição, gráficos e métricas não entram no treino. O código salva resultados reais e só escreve status de conclusão após todas as configurações. Checkpoints evitam refazer configurações idênticas ao reabrir o notebook. FULL pode levar bastante tempo em CPU convencional.',
'''RESULTS = run_suite(CFG,ROOT,resume=True)
display(RESULTS.groupby(["dataset","method","experiment"]).size().rename("linhas"))
print((OUT/"logs/status.json").read_text(encoding="utf8"))
''')
code(20,'Concordância e tolerância proposta',
     'Diferenciamos a diferença de ARIs externos da concordância direta entre partições. A tabela acceptance usa o critério fixado antes dos resultados, sem ajustá-lo para aprovar. Espera-se uma evidência honesta de concordância ou divergência; divergência exige interpretação das variantes, não aprovação automática.',
'''AGREEMENT = pd.read_csv(OUT/"tables/agreement.csv")
ACCEPTANCE = pd.read_csv(OUT/"tables/acceptance.csv")
display(ACCEPTANCE)
display(AGREEMENT.groupby(["dataset","policy"])[["partition_ari","external_ari_abs_gap"]].agg(["mean","max"]))
''')
md('## Seção 18 — Experimento 2: quantidade de micro-clusters\n\nA sensibilidade varia exclusivamente o orçamento de micro-clusters em Insects e no cenário abrupto, mantendo raio, recência, macro-gap, retenção e política batch fixos. Na implementação própria, recência `relevance_m=50` é independente do orçamento; River liga os dois parâmetros internamente, por isso a sensibilidade principal usa próprio e baseline. Não se seleciona orçamento pelo desempenho final contra rótulos. A comparação valida tendência e custo em cinco níveis, sem provar uma complexidade assintótica.')
code(21,'Consolidar sensibilidade',
     'Agregamos primeiro as janelas em cada semente e depois calculamos média, desvio e mediana entre sementes. Assim não tratamos janelas dependentes como repetições independentes. Os resultados esperados mostram qualidade e recursos por orçamento, inclusive casos em que aumentar m não melhora ARI.',
'''SENSITIVITY = RESULTS[(RESULTS.experiment=="sensitivity") & (RESULTS.method=="own")]
per_seed_sensitivity = SENSITIVITY.groupby(["dataset","m","seed"])[["ari","purity","silhouette","sse_ratio","peak_bytes","train_s","throughput"]].mean()
display(per_seed_sensitivity.groupby(["dataset","m"]).agg(["mean","std","median"]))
''')
md('## Seção 19 — Drift e horizontes\n\nConsultamos horizontes 1.000, 5.000 e 10.000 objetos, registrando corte efetivo e perda por remoções. Nas bases curtas, horizontes longos abrangem toda a sequência disponível e não constituem três condições distintas; essa limitação fica explícita no erro de corte. Os resultados medem a qualidade da janela mais recente agrupada a partir dos CFs desse horizonte, não métricas calculadas sobre todos os objetos históricos. Os gráficos marcam apenas mudanças documentadas/geradas. Não estimamos tempo de recuperação sem definir previamente um limiar operacional.')
code(22,'Resultados de consultas temporais',
     'Exibimos desempenho e diagnóstico de recuperação por horizonte. Mesmo que a subtração seja correta, a massa removida não volta a existir; o campo de exatidão integral é conservador. A tabela permite interpretar qualquer aparente vantagem de horizontes curtos e verificar se o corte representou o intervalo solicitado.',
'''HORIZON_RESULTS = pd.read_csv(OUT/"tables/horizons.csv")
available_queries = HORIZON_RESULTS[HORIZON_RESULTS.end>=HORIZON_RESULTS.requested_horizon]
print("Consultas com horizonte maior que histórico, excluídas destas médias:",len(HORIZON_RESULTS)-len(available_queries))
display(available_queries.groupby(["dataset","requested_horizon"])[["ari","boundary_error","query_s","unmatched_historical_mass"]].agg(["count","mean","max"]))
''')
md('## Seção 20 — Normalização incremental versus batch\n\nComparamos ARI e pureza entre políticas como medidas externas, mas SSE e raios dependem da representação. O protocolo incremental consistente compara o próprio e KMeans sob a escala de cada final de janela. Os vetores recebidos por River e próprio são idênticos apenas em `batch` e `incremental_arrival`. Os resultados de cada condição têm identificação própria e não são apresentados como um único experimento equivalente.')
code(23,'Efeito da normalização',
     'Consolidamos qualidade externa e custo, mantendo separados controles com informação futura e processamento causal. Nenhuma política é declarada superior antes de verificar os dados. O efeito nos raios também é registrado por janela para diagnosticar alterações da geometria.',
'''NORMALIZATION = RESULTS[(RESULTS.method=="own") & (RESULTS.experiment!="sensitivity")]
display(NORMALIZATION.groupby(["dataset","policy"])[["ari","purity","silhouette","throughput","peak_bytes","mean_radius"]].mean())
''')
md('## Seção 21 — Desempenho computacional\n\n`train_s` mede atualizações do modelo, snapshots e macro-clustering agendado, incluindo Welford interno no protocolo consistente. Pré-processamento externo está em `preprocessing_s`, predição em `predict_s` e métricas em `metrics_s`. Throughput é n/tempo de treino. Contadores de fases são acumulados e permitem separar online, offline e snapshots no próprio; River não expõe a mesma instrumentação interna.\n\nO replay de memória começa antes de criar o modelo. Pico por janela inclui o estado histórico vivo; a fonte externa, matriz completa para EDA e buffer de avaliação são reportados à parte. O baseline também recebe sua janela da fonte externa. Para comparar o sistema com avaliação, some o buffer comum a ambos. `history_numeric_bytes` é limite inferior de payload numérico e não inclui overhead Python; o pico tracemalloc inclui snapshots, IDs e esse overhead rastreável. Tracemalloc pode não capturar toda alocação nativa e não equivale ao RSS do processo. Medição de tempo roda sem tracemalloc; tarefas de tempo simultâneas na máquina ainda podem causar ruído.')
code(24,'Recursos e escopo da medição',
     'Inspecionamos o replay independente e resumimos tempos por fase, buffer externo e memória histórica. A separação evita interpretar custo de métricas como custo do algoritmo. O resultado esperado dá suporte à pergunta central, inclusive se snapshots tornarem o próprio mais custoso que batch por janela.',
'''display(Code(inspect.getsource(memory_pass),language="python"))
display(RESULTS.groupby(["dataset","method","policy"])[["train_s","predict_s","metrics_s","peak_bytes","evaluation_buffer_bytes","history_numeric_bytes","throughput"]].mean())
from benchmark import complexity_figure
COMPLEXITY = complexity_figure(CFG,ROOT)
display(COMPLEXITY.groupby(["variable","value","workload"])[["total_s","macro_query_s","absorption_median_us","merge_median_us","history_numeric_bytes","lineage_ids"]].mean())
''')
md('## Seção 22 — Figuras científicas\n\nOs painéis combinam informações complementares. Cores de métodos são consistentes: azul próprio, laranja River, verde KMeans. Bandas e barras representam dispersão entre sementes após resumir janelas, não incerteza inferencial baseada em janelas independentes. PNG e PDF usam rótulos, unidades e títulos do protocolo. Gráficos FAST continuam sendo depuração.')
code(25,'Gerar e exibir figuras',
     'Geramos os painéis de qualidade, concordância/recursos, sensibilidade, normalização, horizonte e manutenção temporal. Exportamos os resultados automaticamente e exibimos cada figura para inspeção visual no notebook. Os valores vêm exclusivamente dos CSVs produzidos pelo modo selecionado.',
'''result_figures(CFG,ROOT)
for figure_path in sorted((OUT/"figures").glob("*.png")):
    display(Markdown(f"**{figure_path.stem} — {CFG.mode}**"))
    display(Image(filename=str(figure_path),width=1050))
''')
md('## Seções 23 e 24 — Discussão e conclusão\n\nA discussão é gerada a partir das medidas efetivamente obtidas. Usa diferenças absolutas de ARI, razão SSE e reduções de tempo/memória com sinal: valores negativos significam custo adicional. Compara variantes sem atribuir automaticamente toda divergência a erro de implementação. Os contrastes antes/depois do drift são descritivos. Resultados FAST não respondem definitivamente à pergunta do trabalho.')
code(26,'Discussão quantitativa e limitações',
     'Produzimos o texto científico de apoio ao relatório final, com resultados observados e interpretações separáveis das limitações. A conclusão responde à pergunta central por dataset e não força um ganho universal para CluStream. O resultado é preservado em DISCUSSAO.md e acompanhado de tabelas detalhadas.',
'''DISCUSSION, AUDIT = discussion_and_audit(CFG,ROOT)
display(Markdown(DISCUSSION))
''')
md('## Preparação para a arguição\n\nAs perguntas abaixo complementam as respostas ao longo do notebook. Elas abordam representações, decisões metodológicas e previsão de efeitos antes de modificar os hiperparâmetros.')
code(27,'Perguntas e respostas fundamentadas',
     'Organizamos perguntas para que qualquer integrante consiga explicar os mecanismos e limites do experimento. As respostas não dependem de aprovar o critério de concordância. Questões de previsão destacam que mudanças de hiperparâmetro podem ter efeitos concorrentes, exigindo evidência experimental.',
'''qa = [
    ("Por que streaming?","Uma passagem e CFs evitam manter todos os pontos no modelo; mudanças temporais exigem adaptação."),
    ("Micro versus macro?","Micro é resumo local online; macro é agrupamento ponderado offline dos representantes."),
    ("Como calcular centro, variância e raio?","LS/N; SS/N−(LS/N)² por dimensão; raiz da soma das variâncias, vezes fator de borda."),
    ("Quando absorver, criar, remover ou fundir?","Absorver dentro da borda; fora dela criar. Para liberar espaço, remover o menor relevance stamp obsoleto ou fundir o par mais próximo."),
    ("Relevance stamp é a última chegada?","Não. É média temporal em grupos pequenos ou quantil normal aproximado por momentos em grupos grandes."),
    ("Por que timestamps verdadeiros na inicialização?","Mantêm os CFs temporais fiéis à chegada; River redefine os timestamps iniciais, uma diferença documentada."),
    ("Por que não subtrair índices?","Fusão e remoção alteram posições. IDs e ancestrais permitem comprovar subconjunto histórico."),
    ("Snapshots recuperam tudo?","Não. O corte pode ser aproximado e a massa removida é perdida; os metadados registram isso."),
    ("Por que snapshots recentes são densos?","As ordens baixas expiram rápido; ordens altas preservam cortes antigos mais espaçados."),
    ("Custo espacial completo?","CFs atuais O(qd), snapshots O(Sqd), IDs O(Sq) e temporários de fusão O(q²d), além de buffers externos."),
    ("Por que pesos no macro?","Cada representante deve contribuir proporcionalmente à quantidade de objetos que representa."),
    ("Aumentar q garante qualidade?","Não. Granularidade aumenta, mas não implica monotonicidade do ARI; tempo e memória tendem a subir."),
    ("Aumentar fator de raio?","Tende a absorver mais e criar/fundir menos; pode misturar populações distintas."),
    ("Reduzir horizonte?","Pode focar conceitos recentes, mas reduz suporte e pode deixar menos de k micro-clusters."),
    ("Aumentar macro-gap?","Reduz frequência e custo da fase offline, podendo tornar predições defasadas."),
    ("ARI mede o quê?","Concordância de pares corrigida pelo acaso, independente dos IDs dos grupos."),
    ("Limitação da pureza?","Pode ser elevada apenas fragmentando os dados em muitos grupos."),
    ("Limitação da silhueta?","Depende da geometria e pode ser indefinida; aqui é estimada em amostra comum de até 250 objetos."),
    ("Como interpretar razão SSE?","Acima de 1: partição streaming com maior dispersão que batch na mesma janela/escala. Não compara escalas diferentes."),
    ("Por que seis classes não bastam para validar?","Espécie e sexo podem sobrepor-se geometricamente; referência externa não define ótimo euclidiano."),
    ("Drift é qualquer oscilação?","Não. Aqui os eventos são gerados ou documentados; oscilações métricas isoladas não provam mudança distributiva."),
    ("O batch é sempre mais caro?","Não. KMeans em janela limitada e código compilado pode ser mais rápido e usar menos memória que snapshots em Python."),
    ("Por que a tolerância 0,05?","Critério metodológico proposto antes dos resultados, cinco pontos de ARI; não é oficial e requer confirmação."),
    ("O que foi confirmado matematicamente?","Invariantes, CFs, ponderação, retenção e subtração compatível nos testes; isso não prova equivalência River nem complexidade empírica."),
    ("O que ainda falta?","facom_stream.py, impressão oficial, código do grupo, quatro integrantes identificados, tolerância confirmada, slides, vídeo, relatório final e submissões. O PDF oficial já foi conferido."),
]
display(pd.DataFrame(qa,columns=["Pergunta","Resposta"]))
''')
code(28,'Auditoria dos requisitos e pendências',
     'A tabela confronta o pedido textual com evidências, sem declarar requisitos externos como atendidos. As células indicadas permitem localizar cada componente. O status da execução integral do notebook é verificado pelo script validate_notebook.py e registrado em arquivo separado; sua ausência permanece uma limitação explícita.',
'''DISCUSSION, AUDIT = discussion_and_audit(CFG,ROOT)
display(AUDIT)
validation_path = ROOT/"results/logs"/f"notebook_validation_{CFG.mode}.json"
if validation_path.exists():
    display(pd.Series(json.loads(validation_path.read_text(encoding="utf8"))))
else:
    print("Validação integral ainda não registrada; executar validate_notebook.py.")
print("Entrega acadêmica pendente dos arquivos e informações oficiais indicados na auditoria.")
''')
md('## Referências e reprodução\n\n- Aggarwal, C. C.; Han, J.; Wang, J.; Yu, P. S. **A Framework for Clustering Evolving Data Streams.** VLDB 2003, p. 81–92. [Artigo](https://hanj.cs.illinois.edu/pdf/vldb03_clstm.pdf).\n- Souza, V. M. et al. **Challenges in benchmarking stream learning algorithms with real-world data.** Data Mining and Knowledge Discovery 34, 1805–1858, 2020. [Preprint](https://arxiv.org/abs/2005.00113).\n- [River CluStream](https://riverml.xyz/latest/api/cluster/CluStream/), [Insects](https://riverml.xyz/latest/api/datasets/Insects/), [código-fonte River](https://github.com/online-ml/river/blob/0.27.0/river/cluster/clustream.py).\n- [KMeans sklearn](https://scikit-learn.org/stable/modules/generated/sklearn.cluster.KMeans.html), [StandardScaler](https://scikit-learn.org/stable/modules/generated/sklearn.preprocessing.StandardScaler.html), [métricas de clustering](https://scikit-learn.org/stable/modules/clustering.html#clustering-performance-evaluation).\n- [NumPy](https://numpy.org/doc/), [pandas](https://pandas.pydata.org/docs/), [Matplotlib](https://matplotlib.org/stable/).\n\nComandos: `python -m unittest discover -s tests -v`; `python experiments.py --mode FAST`; `python experiments.py --mode FULL`; `python reporting.py --mode FULL`. Para reexecutar sem checkpoints, acrescente `--no-resume`. Para notebook: `python -m jupyterlab clustream.ipynb`. Ver README para ambiente virtual e validação automática.')

nb.cells = cells
nbf.write(nb,Path('clustream.ipynb'))
print(f'Notebook gerado: {len(cells)} células, {sum(c.cell_type=="code" for c in cells)} de código.')
