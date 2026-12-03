# Conferência com o enunciado oficial FACOM32701 v3

Fonte: `ufu_FACOM32701-CDII-Projeto-DataStreams-v3-2s2026-Trabalho-1 (1).pdf`, cinco páginas, recebido e conferido integralmente em 02/12/2026. A identificação e o SHA-256 do arquivo constam em `results/logs/official_requirements.json`. O texto integral do PDF não é redistribuído no ZIP.

O Tema 3, o uso do Insects, a implementação própria em Python/NumPy, River como referência e K-means por janela são compatíveis com o roteiro. O PDF não fixa variante do Insects, tamanho de janela, número de sementes ou valor de tolerância. Portanto `abrupt_balanced`, janela 1.000, cinco sementes e limite de ARI 0,05 em 90% das janelas são escolhas do pedido/protocolo, não determinações oficiais. A conferência não muda esses critérios após observar resultados.

## Matriz de aceitação

| Página | Requisito oficial | Evidência no projeto | Situação |
|---|---|---|---|
| 1–2 | Escolher um tema e comparar streaming com batch | Tema 3; classes e experimentos CluStream/K-means | Atendido |
| 2 | CF estendido com componentes temporais | `MicroCluster`, testes e célula 09 | Atendido |
| 2 | Janela piramidal e snapshots | Retenção reproduz a Tabela 1 do artigo; célula 11 | Atendido |
| 2 | Horizonte por subtração de snapshots | IDs/ancestrais, corte efetivo e perda por remoção; células 12 e 22 | Implementado com limitações explícitas; não recupera massa removida |
| 3 | Uma base real e uma sintética | Insects completo e três cenários gaussianos | Atendido |
| 3 | Verificar faltantes, limpeza e justificar a chegada | EDA; falha explícita em não finitos; duplicatas preservadas e ordem original | Atendido |
| 3 | Normalização incremental e comparação com StandardScaler na base inteira | Três políticas; protocolo causal com CFs crus e controle retrospectivo separados | Atendido |
| 3 | Explicar modelo temporal | Janela deslizante aproximada na consulta, CFs acumulativos e remoção por recência; sem fading exponencial; slide 3 | Atendido |
| 3 | Exemplo com ao menos três objetos, pseudocódigos, parâmetros e complexidades | Células 03, 09–13; slides 5–6, 8 e 10 de `entrega/slides.pdf` (exemplo com cinco objetos executado na implementação) | Atendido |
| 3 | Parte teórica em 12 slides PDF | `entrega/slides.pdf`, 12 slides 16:9 gerados de `entrega/slides.html`: problema, modelo de stream, CF, exemplo passo a passo, pseudocódigos online/offline, pirâmide, parâmetros, complexidade, vantagens/limitações | Atendido; capa com nomes, matrículas e código do grupo a preencher |
| 3 | Vídeo de 8–10 minutos, mínimo 720p, quatro integrantes aparecendo e falando; sem vozes sintéticas | Gravação e identificação dos integrantes não fornecidas | Não atendido |
| 4 | Estatísticas descritivas e dispersão | CSVs EDA, PCA exploratório e gaussianas | Atendido |
| 4 | Batch por janela: silhueta, ARI, SSE e tempo | `windows.csv`; KMeans com n_init=10 | Atendido |
| 4 | Justificar distância | Distância euclidiana, CFs e objetivo quadrático | Atendido |
| 4 | Python/NumPy próprio com learn_one/predict_one, sem chamar a biblioteca internamente | `clustream.py`, independente de River/sklearn | Atendido |
| 4 | Comparar implementação e referência no mesmo stream e explicar diferenças | Dois protocolos comuns, ARI externo e ARI de partições separados; seis diferenças de código listadas no relatório, seção 5 | Atendido na execução e análise; sem ablação causal |
| 4 | ARI dentro de uma tolerância | FULL: somente 10/40 combinações satisfazem o limite previamente proposto, todas estacionárias | Não atendido pelo critério proposto; tolerância oficial não especificada |
| 4 | Sensibilidade ao número de micro-clusters com qualidade, memória e tempo | m=10,20,50,100,200; cinco sementes; Insects e sintético abrupto | Atendido no FULL |
| 4 | ARI, pureza, silhueta e razão SSE na mesma janela | Métricas comuns; índices de silhueta iguais; SSE pela mesma convenção | Atendido |
| 4 | Número de micro-clusters, pico tracemalloc e objetos/s | Replays separados e memória histórica incluída | Atendido |
| 4 | Relatório técnico PDF de até quatro páginas, referências à parte | `entrega/relatorio.pdf`: 3 páginas de corpo + 1 de referências, com as seis seções pedidas, Tabelas 1–2 e Figuras 1–2 (`entrega/make_figures.py`); apoio em `results/FULL/DISCUSSAO.md` | Atendido; cabeçalho com grupo e link do repositório a preencher |
| 5 | Pipeline executável do início ao fim | FAST/FULL executados em kernel novo, 28 células sem erros e 23 testes | Atendido |
| 5 | Código e dados no repositório | Código, CSV original do Insects com atribuição e geradores sintéticos no ZIP | Arquivos preparados; publicação GitHub pendente |
| 5 | Arquivo facom_stream.py utilizado | Não fornecido; o PDF apenas o exige na entrega, sem interface ou link de obtenção | Dependente de arquivo externo |
| 5 | README com nomes/matrículas, código do grupo, impressão digital, vídeo e reprodução | Reprodução documentada; identificação e links permanecem placeholders | Parcialmente atendido; depende dos dados do grupo |
| 5 | Grupo de exatamente quatro alunos e inscrição | Quatro integrantes e matrículas informados em 02/12/2026 e inseridos em README, slides e relatório; confirmação da inscrição não fornecida | Parcialmente atendido |
| 5 | GitHub, links de repositório/vídeo e submissão dos PDFs no Moodle | PDFs prontos em `entrega/`; modelo do arquivo de links em `entrega/LINKS_MOODLE.txt`; publicação e envio não realizados | Pendente |

## Prazos e avaliação declarados no documento

A inscrição consta para **12/11/2026 às 23:59** e a entrega única para **30/11/2026 às 23:59**. Ambos os prazos nominais são anteriores à conferência de **02/12/2026**. O PDF não menciona prorrogação. Em 02/12/2026 o grupo informou que o professor prorrogou o prazo; a nova data não está registrada aqui e deve ser anotada quando confirmada por escrito.

O roteiro prevê peso de 50% para atrasos de 5 minutos até 24 horas e não aceita atrasos superiores a 24 horas. Essas são as regras impressas; esta conferência não estabelece se houve autorização posterior para entrega.

A distribuição indicada é: slides 4,0 pontos; vídeo 2,0; implementação contra a biblioteca 4,0, total 10,0. O roteiro também prevê arguição em que qualquer integrante deve explicar trechos e prever efeitos de mudanças antes de executar.

## Decisões após a conferência

Mantêm-se algoritmo, dados, parâmetros, sementes, medições e tolerância previamente definidos. Foram atualizados documentação, pseudocódigos de apoio, descrição do modelo temporal e auditoria. Não se ampliou a tolerância para aprovar as condições que falharam. A implementação não é declarada validada de forma geral contra River.

Em 02/12/2026 foram produzidos os slides (`entrega/slides.pdf`) e o relatório técnico (`entrega/relatorio.pdf`) a partir dos resultados FULL já medidos, sem novos experimentos nem mudança de critério. Duas afirmações conferidas no artigo original foram incorporadas: o Lema 2 (erro de horizonte ≤ 1/α^(l−1)) e os parâmetros do artigo (α=2, l=10, δ=512, t=2). Os notebooks executados ainda exibem a auditoria anterior nas células 26–28; `audit.csv` e `DISCUSSAO.md` foram atualizados diretamente e `reporting.py` já gera o novo texto.

O requisito de leitura do enunciado está resolvido. A entrega acadêmica completa ainda depende do arquivo oficial, das informações do grupo, da confirmação da tolerância de ARI, do vídeo e das submissões. Se facom_stream.py alterar a sequência ou os dados, será necessário refazer os experimentos sobre o stream oficial.
