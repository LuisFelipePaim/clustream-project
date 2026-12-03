# Discussão dos resultados FAST

Resultados de depuração; não utilizar como conclusões definitivas.


## Pergunta central: controle com normalização batch retrospectiva


abrupt, CluStream próprio: ARI médio=0.7112; diferença absoluta assinada frente ao batch=+0.0264; razão SSE média=1.232; redução média por janela de tempo=-1969.6% e de pico tracemalloc=-252.9%. Valores negativos indicam custo adicional. Pico máximo observado=0.546 MiB. As médias não ponderam a janela final pelo tamanho.


abrupt, CluStream River: ARI médio=0.6603; diferença absoluta assinada frente ao batch=-0.0245; razão SSE média=1.128; redução média por janela de tempo=-1007.9% e de pico tracemalloc=+22.9%. Valores negativos indicam custo adicional. Pico máximo observado=0.110 MiB. As médias não ponderam a janela final pelo tamanho.


incremental, CluStream próprio: ARI médio=0.7223; diferença absoluta assinada frente ao batch=-0.0023; razão SSE média=1.002; redução média por janela de tempo=-1796.8% e de pico tracemalloc=-253.2%. Valores negativos indicam custo adicional. Pico máximo observado=0.548 MiB. As médias não ponderam a janela final pelo tamanho.


incremental, CluStream River: ARI médio=0.7139; diferença absoluta assinada frente ao batch=-0.0107; razão SSE média=1.034; redução média por janela de tempo=-925.8% e de pico tracemalloc=+23.3%. Valores negativos indicam custo adicional. Pico máximo observado=0.110 MiB. As médias não ponderam a janela final pelo tamanho.


insects, CluStream próprio: ARI médio=0.1764; diferença absoluta assinada frente ao batch=-0.0471; razão SSE média=1.061; redução média por janela de tempo=-205.7% e de pico tracemalloc=-169.3%. Valores negativos indicam custo adicional. Pico máximo observado=1.937 MiB. As médias não ponderam a janela final pelo tamanho.


insects, CluStream River: ARI médio=0.0349; diferença absoluta assinada frente ao batch=-0.1885; razão SSE média=1.151; redução média por janela de tempo=-3488.7% e de pico tracemalloc=-19.4%. Valores negativos indicam custo adicional. Pico máximo observado=0.737 MiB. As médias não ponderam a janela final pelo tamanho.


stationary, CluStream próprio: ARI médio=1.0000; diferença absoluta assinada frente ao batch=+0.0000; razão SSE média=1.000; redução média por janela de tempo=-1941.8% e de pico tracemalloc=-247.2%. Valores negativos indicam custo adicional. Pico máximo observado=0.540 MiB. As médias não ponderam a janela final pelo tamanho.


stationary, CluStream River: ARI médio=1.0000; diferença absoluta assinada frente ao batch=+0.0000; razão SSE média=1.000; redução média por janela de tempo=-992.8% e de pico tracemalloc=+24.0%. Valores negativos indicam custo adicional. Pico máximo observado=0.110 MiB. As médias não ponderam a janela final pelo tamanho.


## Pergunta central: protocolo causal com geometria preservada

abrupt, próprio com CFs crus e Welford atual: ARI médio=0.7076, diferença frente ao KMeans da mesma janela/escala=+0.0228, razão SSE=1.197; redução média de tempo=-951.9% e de pico tracemalloc=-214.3%. Ambos incluem o custo de atualizar seu normalizador. River não participa desse protocolo adicional.

incremental, próprio com CFs crus e Welford atual: ARI médio=0.7265, diferença frente ao KMeans da mesma janela/escala=-0.0003, razão SSE=1.006; redução média de tempo=-1086.2% e de pico tracemalloc=-206.7%. Ambos incluem o custo de atualizar seu normalizador. River não participa desse protocolo adicional.

insects, próprio com CFs crus e Welford atual: ARI médio=0.1845, diferença frente ao KMeans da mesma janela/escala=+0.0062, razão SSE=1.051; redução média de tempo=-331.4% e de pico tracemalloc=-129.9%. Ambos incluem o custo de atualizar seu normalizador. River não participa desse protocolo adicional.

stationary, próprio com CFs crus e Welford atual: ARI médio=1.0000, diferença frente ao KMeans da mesma janela/escala=+0.0000, razão SSE=1.000; redução média de tempo=-1099.5% e de pico tracemalloc=-212.5%. Ambos incluem o custo de atualizar seu normalizador. River não participa desse protocolo adicional.


## Concordância e validade

2/8 combinações dataset/política/semente satisfizeram o critério proposto (diferença de ARI <= 0.05 em >= 90% das janelas). Este não é um limite oficial do professor. A tabela agreement.csv distingue ARI entre partições e diferença de ARIs externos.

Os testes matemáticos validam operações locais, não garantem equivalência com River. Inicialização, raio, quantil, pesos e predição diferem. A implementação própria usa macro-centro mais próximo; River classifica primeiro pelo micro-cluster mais próximo. As divergências são compatíveis com essas diferenças, mas não foi feita ablação para atribuir causalmente cada parcela a uma decisão; testes locais não excluem todo erro possível.


## Sensibilidade e normalização

abrupt: ao passar de m=10 para m=50, ARI variou de 0.6581 para 0.7112; pico médio de 0.119 para 0.479 MiB; tempo de 0.0376 para 0.0821 s/janela. Tendências não provam ordem assintótica.

insects: ao passar de m=10 para m=50, ARI variou de 0.0305 para 0.1764; pico médio de 0.223 para 1.576 MiB; tempo de 0.0368 para 0.0904 s/janela. Tendências não provam ordem assintótica.

abrupt: ARI médio por política: batch=0.7112, incremental_arrival=0.6965, incremental_consistent=0.7076.

incremental: ARI médio por política: batch=0.7223, incremental_arrival=0.7232, incremental_consistent=0.7265.

insects: ARI médio por política: batch=0.1764, incremental_arrival=0.1586, incremental_consistent=0.1845.

stationary: ARI médio por política: batch=1.0000, incremental_arrival=0.9990, incremental_consistent=1.0000.

Normalização batch usa informações futuras. Vetores normalizados na chegada são um controle comum aos dois códigos, mas misturam sistemas de coordenadas. A política incremental_consistent guarda CFs crus e reexpressa o espaço atual; River não participa dessa comparação por falta de API pública para transformar seu estado.


## Drift, horizontes e propriedades teóricas

abrupt: ARI da janela mais recente por horizonte: h=1000: 0.7071. 6 consultas excederam o histórico disponível e foram excluídas dessas médias. Erro máximo de corte entre consultas com histórico disponível=200 objetos; 33.3% das consultas não tiveram remoções anteriores. Massa removida é irrecuperável; esse percentual é conservador e não mede completude exata do intervalo.

incremental: ARI da janela mais recente por horizonte: h=1000: 0.7249. 6 consultas excederam o histórico disponível e foram excluídas dessas médias. Erro máximo de corte entre consultas com histórico disponível=200 objetos; 33.3% das consultas não tiveram remoções anteriores. Massa removida é irrecuperável; esse percentual é conservador e não mede completude exata do intervalo.

insects: ARI da janela mais recente por horizonte: h=1000: 0.1617. 6 consultas excederam o histórico disponível e foram excluídas dessas médias. Erro máximo de corte entre consultas com histórico disponível=200 objetos; 0.0% das consultas não tiveram remoções anteriores. Massa removida é irrecuperável; esse percentual é conservador e não mede completude exata do intervalo.

stationary: ARI da janela mais recente por horizonte: h=1000: 1.0000. 6 consultas excederam o histórico disponível e foram excluídas dessas médias. Erro máximo de corte entre consultas com histórico disponível=200 objetos; 33.3% das consultas não tiveram remoções anteriores. Massa removida é irrecuperável; esse percentual é conservador e não mede completude exata do intervalo.

A tabela drift_contrasts.csv compara a última janela completa antes, a janela que cruza a mudança e a primeira completa após cada evento. Não se estima tempo de recuperação, pois não foi fixado um patamar de recuperação; contrastes descritivos não estabelecem causalidade.

O limite de micro-clusters e as somas agregadas foram verificados por testes. A tabela original de retenção foi reproduzida. Essas evidências sustentam invariantes e recuperação por identidade. A eficiência assintótica é uma análise teórica, não uma propriedade comprovada pelas médias de tempo.


## Limitações e conclusão

O baseline reprocessa cada janela, não o histórico inteiro. Sua implementação compilada pode superar loops Python; não se pressupõe ganho de velocidade. Snapshots ficam em RAM neste projeto, enquanto o artigo admite disco. O custo histórico pode superar o baseline de janela limitada.

Tempo inclui atualização online, normalização interna quando aplicável, snapshots e macro-clustering agendado. Predição, métricas e aquisição estão separados. Picos tracemalloc são de replays independentes; não são RSS. Entrada completa, EDA, arrays transformados e buffer de avaliação são externos ao modelo e constam dos registros. A instrumentação por fases no código próprio também tem custo e não está presente no River. A janela externa pode ser somada a ambos os métodos para uma comparação de sistema; o arquivo per_seed.csv agrega primeiro janelas dentro de cada semente. Os campos de bytes de arrays e buffers são payloads lógicos: no protocolo consistente a representação é um alias da entrada, e fatias podem ser views; não se devem somar esses valores como alocações independentes.

Classes de espécie/sexo são referências externas; não garantem seis grupos geométricos. A ordem é preservada; não há tuning pelos rótulos. A composição de classes em cada janela também afeta ARI e pureza; variações dessas métricas não medem isoladamente adaptação geométrica. As médias ignoram métricas indefinidas; validity_counts.csv informa quantas janelas contribuíram para cada métrica. As repetições mudam somente inicialização. Janelas são dependentes; não foram usadas como amostras independentes para testes de hipótese.

Hipótese de melhor qualidade com mais micro-clusters: avaliar pelas tabelas, sem pressupor monotonicidade. Hipótese de economia universal de recursos: não sustentada como afirmação geral; depende do baseline e do orçamento de snapshots. Hipótese de recuperação exata de todo o horizonte: refutada quando houve remoção de massa; exatidão se restringe aos CFs sobreviventes e ao corte efetivo.

Pendências: integração facom_stream.py; código do grupo; impressão digital oficial; identificação dos quatro integrantes; vídeo e submissões. Slides (entrega/slides.pdf) e relatório (entrega/relatorio.pdf) elaborados; faltam apenas nomes, matrículas e código do grupo nas capas. A adequação da tolerância proposta depende de confirmação do professor. O CSV original acompanha atribuição e licença geral CC BY 4.0 do repositório de origem, conforme DATA_LICENSE.md.


## Sondas suplementares de complexidade

Com d=10 e pressão de fusão, ao passar de m=10 para m=50, a média entre repetições das medianas de latência online de absorção foi de 31.3 para 73.1 µs/objeto; na fusão, de 78.8 para 206.8 µs/objeto. Isso é compatível com o custo adicional de procurar um par em vez de apenas o vizinho mais próximo, sem provar ordens assintóticas. complexity_controlled.csv também varia N, d, k e retenção isoladamente. As sondas usam três sementes no FULL e uma no FAST; tempos dependem da carga da máquina, e pequenas diferenças entre níveis não estabelecem monotonicidade.