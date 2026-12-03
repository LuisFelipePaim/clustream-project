# Prompt para gerar o relatório técnico — CluStream (FACOM32701, Tema 3)

Copie tudo a partir da linha abaixo e cole num assistente de IA. Todos os números foram extraídos de `results/FULL/tables/` e conferidos; os trechos do artigo foram conferidos no PDF original.

---

## Tarefa

Escreva, em português do Brasil, o **relatório técnico da parte prática** de um projeto de graduação da disciplina FACOM32701 – Ciência de Dados II (UFU). O leitor é o professor da disciplina, que conhece agrupamento e data streams e vai avaliar o trabalho.

**Formato de saída:** um único documento HTML completo, A4 (`@page { size: A4; margin: 15mm 16mm 14mm; }`), fonte sem serifa de 9 a 10 pt, pronto para ser impresso em PDF pelo Chrome. O corpo deve ter **no máximo 4 páginas**; as referências começam em página nova (`break-before: page`) e não contam no limite. Imagens com caminho relativo `figs/...`. Não use bibliotecas externas nem JavaScript.

**Seções obrigatórias (exigidas pelo enunciado, nesta ordem):**
1. Introdução e pergunta central
2. Dados: base real
3. Metodologia: implementação, pré-processamento e protocolo de avaliação
4. Resultados dos Experimentos 1 e 2 (tabelas e os gráficos fornecidos)
5. Discussão: resposta à pergunta central com números e relação com a teoria (a complexidade prevista se confirmou?); justificativa dos parâmetros, das métricas e do tamanho da janela
6. Conclusões e limitações do algoritmo e dos dados

**Pergunta central do enunciado (use literalmente):** “Quanto de qualidade se perde, e quanto de memória e tempo se ganha, ao trocar o algoritmo batch pelo algoritmo de streaming? As propriedades teóricas do algoritmo se confirmam de forma empírica?”

**Cabeçalho:** título, disciplina, “Tema 3 (CluStream)” integrantes com matrícula — Marcelo Gonçalves Alves (12321BSI298); Lorena Fernandes Izidoro (12321BSI294); Mariane Cruz Paschoini (12421BSI321); Luis Felipe Garcia de Souza Paim (12321BSI267) — e campos destacados em amarelo para preencher depois: `[código do grupo]` e `[link GitHub]`. Não invente esses dois valores.

## Regras de conteúdo

- Use **somente** os números deste prompt. Não arredonde de forma que mude a conclusão e não invente medidas, testes estatísticos ou valores-p.
- O critério de concordância com o River **não foi atingido** (10/40). Diga isso claramente. Não altere a tolerância, não a chame de oficial e não diga que a implementação foi “validada” contra o River de forma geral.
- Não afirme que o CluStream foi mais rápido ou usou menos memória que o K-means por janela: foi o contrário. O ganho é estrutural (memória do passado e consultas por horizonte).
- Tendências de tempo e memória são **compatíveis** com a análise de complexidade; não diga que “provam” uma ordem assintótica.
- Não diga que o River implementa snapshots ou horizontes: o código consultado (0.27.0) não implementa.
- Não atribua causalmente cada parte da divergência com o River a uma diferença específica: não foi feita ablação.
- Não associe códigos de classe do Insects a espécies específicas.
- Distância euclidiana, k = 6 (Insects) e k = 3 (sintéticos) foram fixados sem usar rótulos.
- Frases curtas e diretas, voz ativa. Defina cada sigla no primeiro uso (CF, ARI, SSE). Sem adjetivos de autoelogio.

## Contexto do algoritmo (Aggarwal, Han, Wang & Yu, VLDB 2003)

- Duas fases. **Online:** mantém até q micro-clusters, cada um um vetor de características temporal CF = (N, LS, SS, LT, ST), com LS = Σx, SS = Σx² por atributo, LT = Σt, ST = Σt². **Offline:** K-means ponderado sobre os centros dos micro-clusters (peso N).
- CF é aditivo (fusão = soma) e subtrativo (CF(A) − CF(B), B ⊆ A), o que permite consultar horizontes subtraindo snapshots.
- Quadro temporal piramidal: ordem i guarda instantes divisíveis por α^i; cada ordem retém α^l + 1 snapshots. **Lema 2 do artigo:** para todo horizonte h existe snapshot com t_c − t_s ≤ (1 + 1/α^(l−1))·h.
- Parâmetros usados no artigo: α = 2, l = 10, δ = 512, fator de borda t = 2, InitNumber = 2000; q fixado em 10 vezes o número de clusters naturais nos testes de escalabilidade. O artigo relata SSQ várias ordens de grandeza menor que o do algoritmo STREAM no KDD-CUP’99 (Network Intrusion) e vazão maior que a do STREAM em regime estável; também diz que q deve ser “suficientemente maior” que o número de clusters naturais.

## Implementação do grupo (Python/NumPy, sem chamar River nem scikit-learn)

- Interface `learn_one(x)` / `predict_one(x)`. `predict_one` devolve o macro-centro mais próximo, não altera o modelo e devolve `None` antes do primeiro macro-clustering.
- Inicialização: os q primeiros objetos viram singletons com timestamp real (simplificação declarada; o artigo usa K-means num buffer inicial).
- Absorção: o ponto entra no micro-cluster mais próximo se a distância ≤ f·r, com f = 2 e r = raio RMS euclidiano (√Σ variâncias populacionais). Para singleton, a borda é a distância ao centro vizinho mais próximo. Igualdade na borda absorve.
- Se não couber: remove o micro-cluster de menor relevance stamp R se R < t − δ, com R = μ_t + σ_t·Φ⁻¹(m_r/2N) para N ≥ 2m_r e R = μ_t caso contrário; senão funde o par mais próximo (novo ID, união de ancestrais). Depois cria um singleton com o ponto.
- Snapshots a cada 100 objetos, α = 2, l = 2, uma cópia compartilhada entre ordens. Teste unitário reproduz exatamente a Tabela 1 do artigo (14 instantes únicos em t = 55: 16 24 32 36 40 44 46 48 50 51 52 53 54 55).
- Subtração de horizonte por IDs monotônicos e ancestrais podados (nunca por posição na lista). Exata só para a massa sobrevivente e no corte efetivo; massa de micro-clusters removidos é irrecuperável; erro de corte e perdas são registrados.
- Macro-clustering: Lloyd ponderado com k-means++ ponderado, 5 reinícios, a cada 1.000 objetos (`macro_gap`).
- Demais parâmetros: δ = 1.000 objetos, m_r = 50, q = 50 no Experimento 1.
- 23 testes unitários passam (aditividade, subtração, transformação afim dos CFs, retenção piramidal, invariante |M| ≤ q, predição sem efeito colateral). O notebook executa do início ao fim em kernel novo (28 células de código, 0 erros).
- Complexidade: busca do mais próximo O(qd); absorver/criar O(d); relevance stamps O(q); par para fusão O(q²d) (matriz temporária O(q²d) nesta implementação NumPy); macro O(R·I·q·k·d) a cada `macro_gap`; espaço: CFs O(qd), snapshots O(α^l·log_α T·qd). K-means sobre todo o histórico: O(n_init·I·T·k·d) de tempo e O(Td) de memória; por janela: O(n_init·I·W·k·d) e O(Wd).

## Dados

- **Base real: Insects, variante `abrupt_balanced`** (Souza et al., 2020), via `river.datasets.Insects`: 52.848 objetos × 33 atributos numéricos (f1–f33, energia, picos e harmônicos de sinais de voo medidos por sensor óptico), 6 classes balanceadas (8.807–8.808 por classe; três espécies × dois sexos). 0 valores faltantes, 0 linhas duplicadas. Valores extremos pelo critério 1,5·IQR: de 15 a 7.035 por atributo, mantidos por serem medições legítimas; o pipeline falha explicitamente se houver valor não finito. Desvios-padrão dos atributos variam de 0,14 a 1.573 (normalização necessária para a distância euclidiana).
- **Ordem de chegada:** a ordem original do arquivo foi preservada. Os autores a construíram para refletir mudanças de temperatura (variável oculta); drifts abruptos documentados após os objetos 14.352, 19.500, 33.240, 38.682 e 39.510. Embaralhar destruiria o drift estudado. Rótulos só são usados na avaliação.
- **Sintéticos de controle:** três gaussianas 2D, desvio 0,6, semente de geração 42, 6.000 objetos por cenário: estacionário; abrupto em n/2; incremental (centros interpolados entre n/3 e 2n/3).
- O arquivo `facom_stream.py` exigido pelo enunciado não foi fornecido ao grupo; o stream usa o carregador do River na ordem original. Mencione isso nas limitações.

## Protocolo

- Janelas consecutivas, sem sobreposição, de W = 1.000 objetos. No fim de cada janela, os modelos incrementais (que nunca viram objetos posteriores) rotulam os objetos da janela; o K-means do scikit-learn (`n_init` = 10) é ajustado apenas nessa janela. 53 janelas no Insects, 6 em cada sintético.
- Métricas por janela: ARI e pureza (externas); silhueta numa amostra fixa de até 250 objetos, idêntica entre métodos; razão SSE_stream / SSE_K-means nos mesmos objetos e na mesma escala (SSE calculado com o centro recalculado de cada partição). Recursos: número de micro-clusters, vazão de treino (objetos/s, cronometrada sem tracemalloc) e pico de tracemalloc medido num replay independente (não é RSS).
- 5 sementes (42–46). Primeiro agregam-se as janelas dentro de cada semente; depois média e desvio entre sementes. Janelas não são tratadas como amostras independentes.
- Normalização, três políticas: (i) `batch`: StandardScaler na base inteira (controle retrospectivo, usa informação futura); (ii) `incremental_arrival`: Welford causal, cada ponto transformado na chegada, implementação própria e River recebem vetores idênticos (vetores antigos ficam em coordenadas antigas); (iii) `incremental_consistent`: só a implementação própria; guarda CFs crus e reexpressa todos na escala Welford atual pela transformação afim exata LS_z = (LS − Nμ)/s, SS_z = (SS − 2μ·LS + Nμ²)/s².
- **Experimento 1:** q = 50; própria × River 0.27.0 × K-means; políticas (i) e (ii); quatro bases.
- **Experimento 2:** q ∈ {10, 20, 50, 100, 200}; implementação própria; Insects e sintético abrupto; política batch; demais parâmetros fixos.
- **Critério de concordância, fixado antes dos resultados (não oficial; o enunciado não fixa valor):** |ARI_própria − ARI_River| ≤ 0,05 em pelo menos 90% das janelas de cada combinação base × política × semente.
- Justificativas: W = 1.000 coincide com o `macro_gap`, dá ~167 objetos por classe no Insects (suficiente para ARI e SSE) e 53 janelas; deixa pelo menos 5 janelas completas entre os drifts mais espaçados (os eventos 38.682 e 39.510 caem na mesma janela). q = 50 ≈ 8k, próximo dos 10k do artigo. f = 2 e α = 2 como no artigo. δ = 1.000 igual à janela (artigo: 512). l = 2 reproduz a Tabela 1 com poucos snapshots, ao custo de horizonte menos preciso (erro relativo ≤ 50%, contra ≈ 0,2% com l = 10). Silhueta é O(n²), daí a amostra de 250.

## Resultados — Experimento 1 (q = 50, média de 5 sementes)

Política `batch`:

| Base | Método | ARI | Pureza | Silhueta | SSE/SSE_KM | Objetos/s | Pico (MiB) |
|---|---|---|---|---|---|---|---|
| Insects | K-means por janela | 0,199 | 0,591 | 0,143 | 1,000 | 52.137 | 0,61 |
| Insects | CluStream próprio | 0,111 | 0,506 | 0,155 | 1,084 | 10.527 | 2,68 |
| Insects | CluStream River | 0,052 | 0,442 | 0,161 | 1,201 | 943 | 0,74 |
| Abrupto | K-means | 0,955 | 0,984 | 0,718 | 1,000 | 222.794 | 0,14 |
| Abrupto | Próprio | 0,955 | 0,985 | 0,717 | 1,001 | 10.969 | 0,56 |
| Abrupto | River | 0,869 | 0,923 | 0,723 | 1,189 | 22.987 | 0,11 |
| Incremental | K-means | 0,843 | 0,920 | 0,654 | 1,000 | 182.432 | 0,14 |
| Incremental | Próprio | 0,841 | 0,921 | 0,656 | 1,002 | 11.751 | 0,56 |
| Incremental | River | 0,775 | 0,876 | 0,624 | 1,294 | 23.149 | 0,11 |
| Estacionário | K-means / próprio / River | 1,000 | 1,000 | 0,862 | 1,000 | 207.727 / 11.956 / 21.135 | 0,14 / 0,56 / 0,11 |

Desvio do ARI entre sementes ≤ 0,007, exceto River nas sintéticas com drift (0,062 no abrupto, 0,050 no incremental).

Política `incremental_arrival` (ARI; SSE/SSE_KM entre parênteses): Insects K-means 0,193, próprio 0,108 (1,076), River 0,059 (1,208); abrupto 0,955, 0,953 (1,001), 0,822 (1,328); incremental 0,844, 0,838 (1,004), 0,822 (1,078); estacionário 0,9995 nos três.

Número de micro-clusters: 50 para próprio e River em todas as janelas. Snapshots retidos pela implementação própria: média 17,3 no Insects (máximo 23). Payload numérico histórico máximo: 0,63 MB no Insects (q = 50). A base Insects inteira em float64 ocupa 13,95 MB.

Concordância com o River (fração média de janelas dentro de 0,05; ARI médio entre as partições próprio × River; maior |ΔARI|; combinações aprovadas):

| Base | batch | arrival | ARI partições (batch / arrival) | Maior |ΔARI| | Aprovadas |
|---|---|---|---|---|---|
| Estacionário | 100% | 100% | 1,00 / 1,00 | 0,00 | 5/5 · 5/5 |
| Abrupto | 73% | 50% | 0,88 / 0,83 | 0,28 | 0/5 · 0/5 |
| Incremental | 60% | 57% | 0,82 / 0,85 | 0,27 | 0/5 · 0/5 |
| Insects | 51% | 50% | 0,31 / 0,29 | 0,32 | 0/5 · 0/5 |

Total: **10 de 40 combinações aprovadas, todas no cenário estacionário.**

Diferenças verificadas no código-fonte do River 0.27.0: variância amostral de Welford e raio pela média dos desvios por atributo (próprio: RMS euclidiano populacional); quantil normal aproximado por polinômio; redefinição dos timestamps iniciais; remove o **primeiro** micro-cluster obsoleto encontrado (não o de menor R); macro-clustering por K-means incremental **sem peso por massa**; predição pelo micro-cluster mais próximo e depois seu macro-cluster (próprio: macro-centro mais próximo); desigualdade estrita na borda. Sem pesos, um singleton vale o mesmo que um micro-cluster de centenas de objetos, o que é coerente com a razão SSE de 1,19–1,29 do River após drift. A baixa vazão do River no Insects (943 obj/s) é coerente com processamento por dicionários em Python puro com d = 33, mas a causa não foi isolada.

## Resultados — Experimento 2 (implementação própria, política batch, média ± desvio de 5 sementes)

Insects (K-means por janela: ARI 0,199, pureza 0,591, silhueta 0,143, ~50 mil obj/s, pico ~0,61 MiB):

| q | ARI | Pureza | Silhueta | SSE/SSE_KM | Treino (s/janela) | Pico (MiB) | Objetos/s | Fusões acum. | Remoções acum. | Payload histórico (MB) |
|---|---|---|---|---|---|---|---|---|---|---|
| 10 | 0,030 | 0,414 | 0,223 | 1,203 | 0,042 | 0,51 | 25.046 | 679 | 181 | 0,127 |
| 20 | 0,055 | 0,455 | 0,185 | 1,133 | 0,054 | 0,92 | 19.066 | 887 | 450 | 0,254 |
| 50 | 0,111 | 0,506 | 0,155 | 1,084 | 0,103 | 2,68 | 10.030 | 1.701 | 1.329 | 0,635 |
| 100 | 0,166 | 0,556 | 0,134 | 1,053 | 0,237 | 7,42 | 4.392 | 2.370 | 2.944 | 1,270 |
| 200 | 0,199 | 0,579 | 0,132 | 1,033 | 0,564 | 24,93 | 1.927 | 2.702 | 6.700 | 2,539 |

Snapshots únicos retidos ao final: 23 para todo q. Desvios entre sementes pequenos (ARI ≤ 0,008).

Sintético abrupto (K-means: ARI 0,955, ~285 mil obj/s, pico ~0,14 MiB):

| q | ARI | SSE/SSE_KM | Treino (s/janela) | Pico (MiB) | Objetos/s |
|---|---|---|---|---|---|
| 10 | 0,951 | 1,004 | 0,034 | 0,14 | 29.445 |
| 20 | 0,953 | 1,002 | 0,043 | 0,23 | 23.234 |
| 50 | 0,955 | 1,001 | 0,072 | 0,56 | 13.955 |
| 100 | 0,955 | 1,000 | 0,131 | 1,21 | 7.660 |
| 200 | 0,954 | 1,000 | 0,290 | 2,92 | 3.503 |

Leituras já verificadas: de q = 10 para 200 (×20) no Insects, tempo por janela ×13,5 e pico ×49. A matriz temporária de pares q²d para q = 200 e d = 33 ocupa ~10,6 MB, o que explica o crescimento superlinear do pico (custo desta implementação, não do algoritmo). O payload histórico cresce linearmente em q, e o número de snapshots se estabiliza, como previsto. Sondas controladas (d = 10, pressão de fusão, q = 10 → 200): latência mediana de absorção 33,7 → 276,8 µs/objeto; de fusão 86,2 → 2.803,9 µs/objeto. Com q ≥ 100 (≈ 17k), a qualidade no Insects alcança a do K-means por janela, coerente com a recomendação do artigo de q bem maior que k.

## Resultados complementares

- **Normalização (ARI médio do próprio por política batch / arrival / consistent):** Insects 0,111 / 0,108 / 0,111; abrupto 0,955 / 0,953 / 0,953; incremental 0,841 / 0,838 / 0,842; estacionário 1,000 / 0,9995 / 1,000. No protocolo causal consistente, a diferença de ARI para o K-means na mesma janela e escala é −0,084 no Insects, −0,002 no abrupto, −0,001 no incremental e 0,000 no estacionário; razão SSE 1,080 / 1,001 / 1,003 / 1,000. Conclusão: a normalização causal custa pouca qualidade frente ao controle que usa informação futura.
- **Horizontes (política consistent, ARI da janela mais recente):** Insects h = 1.000: 0,112; h = 5.000: 0,106; h = 10.000: 0,109. Abrupto h = 1.000: 0,955; h = 5.000: 0,907. Incremental 0,844 / 0,909. Estacionário 1,000 / 1,000. Erro máximo de corte com histórico disponível: 1.000 objetos (sintéticos) e 3.000 (Insects). No Insects, todas as consultas tiveram remoções anteriores, logo a recuperação nunca cobre toda a massa do intervalo.

## Figuras disponíveis (use as duas, com legenda numerada)

- `figs/fig1_insects_validacao.png`: Insects, q = 50, política batch; à esquerda ARI externo por janela, à direita SSE/SSE_K-means; linhas para K-means, próprio e River (média ± desvio de 5 sementes); linhas pontilhadas nos drifts documentados.
- `figs/fig2_sensibilidade.png`: quatro painéis (ARI, razão SSE, pico tracemalloc em MiB, objetos/s) em função de q ∈ {10, 20, 50, 100, 200}, Insects e abrupto, média ± desvio de 5 sementes.

## Pontos que a discussão deve cobrir

1. **Qualidade:** perda nula nos sintéticos (|ΔARI| ≤ 0,002; razão SSE ≤ 1,002), mesmo com drift; no Insects com q = 50, perda de 0,088 em ARI, 0,085 em pureza e 8% em SSE, que desaparece com q = 200.
2. **Tempo e memória:** contra o K-means por janela, não houve ganho (≈5× mais lento; pico 2,68 contra 0,61 MiB no Insects). O ganho é estrutural: o K-means por janela esquece o passado, e reagrupar todo o histórico exigiria guardar a base inteira (13,95 MB, crescendo com T), enquanto o estado histórico com q = 50 ocupa 0,63 MB e permite consultar qualquer horizonte. Os números dependem de Python versus código compilado e desta máquina.
3. **Teoria × prática:** espaço linear em q e snapshots logarítmicos confirmados; pico superlinear explicado pelo termo O(q²d); tempo entre O(qd) e O(q²d); recomendação de q do artigo coerente com o Insects.
4. **River:** concordância só no estacionário; diferenças de projeto listadas; sem ablação.
5. **Parâmetros, métricas e janela:** justificativas acima. ARI é corrigido pelo acaso e independe dos IDs; pureza favorece partições finas; silhueta por amostra; razão SSE na mesma escala.
6. **Limitações:** k fixo e clusters convexos; muitos parâmetros; perda irreversível da massa removida; sem decaimento temporal; classes do Insects não formam grupos euclidianos separados (silhueta ≈ 0,14, ARI absoluto baixo para todos os métodos); tempos específicos da máquina e de Python; tracemalloc não é RSS; janelas dependentes; `facom_stream.py` não fornecido, e os experimentos devem ser refeitos se o stream oficial mudar a sequência.

## Referências (formato ABNT, em página separada)

1. AGGARWAL, C. C.; HAN, J.; WANG, J.; YU, P. S. A Framework for Clustering Evolving Data Streams. In: Proceedings of the 29th VLDB Conference, Berlim, 2003, p. 81–92.
2. SOUZA, V. M. A.; DOS REIS, D. M.; MALETZKE, A. G.; BATISTA, G. E. A. P. A. Challenges in benchmarking stream learning algorithms with real-world data. Data Mining and Knowledge Discovery, v. 34, p. 1805–1858, 2020.
3. MONTIEL, J. et al. River: machine learning for streaming data in Python. Journal of Machine Learning Research, v. 22, n. 110, p. 1–8, 2021 (versão 0.27.0).
4. PEDREGOSA, F. et al. Scikit-learn: Machine Learning in Python. Journal of Machine Learning Research, v. 12, p. 2825–2830, 2011.
5. WELFORD, B. P. Note on a method for calculating corrected sums of squares and products. Technometrics, v. 4, n. 3, p. 419–420, 1962.
6. ARTHUR, D.; VASSILVITSKII, S. k-means++: the advantages of careful seeding. In: Proceedings of the 18th ACM-SIAM SODA, 2007, p. 1027–1035.
7. HUBERT, L.; ARABIE, P. Comparing partitions. Journal of Classification, v. 2, p. 193–218, 1985.
8. HARRIS, C. R. et al. Array programming with NumPy. Nature, v. 585, p. 357–362, 2020.

## Verificação antes de entregar

Antes de responder, confira: (a) as seis seções estão presentes e na ordem; (b) cada número do texto aparece neste prompt; (c) o corpo cabe em 4 páginas A4 com as duas figuras e no máximo duas tabelas; (d) o texto diz que o critério de concordância não foi atingido e que não houve ganho de tempo/memória contra o K-means por janela; (e) os quatro integrantes aparecem com as matrículas corretas, e código do grupo e link do GitHub continuam como marcadores amarelos.
