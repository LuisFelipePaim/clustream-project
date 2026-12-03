# Discussão dos resultados FULL

Execução FULL concluída e enunciado oficial FACOM32701 v3 conferido. A integração de facom_stream.py e a impressão digital oficial continuam pendentes; ver AUDITORIA_OFICIAL.md.


## Pergunta central: controle com normalização batch retrospectiva


abrupt, CluStream próprio: ARI médio=0.9553; diferença absoluta assinada frente ao batch=+0.0003; razão SSE média=1.001; redução média por janela de tempo=-2050.7% e de pico tracemalloc=-299.9%. Valores negativos indicam custo adicional. Pico máximo observado=0.670 MiB. As médias não ponderam a janela final pelo tamanho.


abrupt, CluStream River: ARI médio=0.8688; diferença absoluta assinada frente ao batch=-0.0862; razão SSE média=1.189; redução média por janela de tempo=-919.0% e de pico tracemalloc=+23.3%. Valores negativos indicam custo adicional. Pico máximo observado=0.111 MiB. As médias não ponderam a janela final pelo tamanho.


incremental, CluStream próprio: ARI médio=0.8410; diferença absoluta assinada frente ao batch=-0.0018; razão SSE média=1.002; redução média por janela de tempo=-1516.6% e de pico tracemalloc=-304.8%. Valores negativos indicam custo adicional. Pico máximo observado=0.684 MiB. As médias não ponderam a janela final pelo tamanho.


incremental, CluStream River: ARI médio=0.7748; diferença absoluta assinada frente ao batch=-0.0680; razão SSE média=1.294; redução média por janela de tempo=-712.2% e de pico tracemalloc=+22.9%. Valores negativos indicam custo adicional. Pico máximo observado=0.111 MiB. As médias não ponderam a janela final pelo tamanho.


insects, CluStream próprio: ARI médio=0.1112; diferença absoluta assinada frente ao batch=-0.0875; razão SSE média=1.084; redução média por janela de tempo=-402.9% e de pico tracemalloc=-341.1%. Valores negativos indicam custo adicional. Pico máximo observado=3.011 MiB. As médias não ponderam a janela final pelo tamanho.


insects, CluStream River: ARI médio=0.0524; diferença absoluta assinada frente ao batch=-0.1463; razão SSE média=1.201; redução média por janela de tempo=-5452.3% e de pico tracemalloc=-22.1%. Valores negativos indicam custo adicional. Pico máximo observado=0.748 MiB. As médias não ponderam a janela final pelo tamanho.


stationary, CluStream próprio: ARI médio=1.0000; diferença absoluta assinada frente ao batch=+0.0000; razão SSE média=1.000; redução média por janela de tempo=-1654.8% e de pico tracemalloc=-294.6%. Valores negativos indicam custo adicional. Pico máximo observado=0.665 MiB. As médias não ponderam a janela final pelo tamanho.


stationary, CluStream River: ARI médio=1.0000; diferença absoluta assinada frente ao batch=+0.0000; razão SSE média=1.000; redução média por janela de tempo=-904.0% e de pico tracemalloc=+23.6%. Valores negativos indicam custo adicional. Pico máximo observado=0.111 MiB. As médias não ponderam a janela final pelo tamanho.


## Pergunta central: protocolo causal com geometria preservada

abrupt, próprio com CFs crus e Welford atual: ARI médio=0.9529, diferença frente ao KMeans da mesma janela/escala=-0.0021, razão SSE=1.001; redução média de tempo=-1203.1% e de pico tracemalloc=-257.2%. Ambos incluem o custo de atualizar seu normalizador. River não participa desse protocolo adicional.

incremental, próprio com CFs crus e Welford atual: ARI médio=0.8421, diferença frente ao KMeans da mesma janela/escala=-0.0010, razão SSE=1.003; redução média de tempo=-1050.1% e de pico tracemalloc=-260.6%. Ambos incluem o custo de atualizar seu normalizador. River não participa desse protocolo adicional.

insects, próprio com CFs crus e Welford atual: ARI médio=0.1114, diferença frente ao KMeans da mesma janela/escala=-0.0837, razão SSE=1.080; redução média de tempo=-394.6% e de pico tracemalloc=-204.8%. Ambos incluem o custo de atualizar seu normalizador. River não participa desse protocolo adicional.

stationary, próprio com CFs crus e Welford atual: ARI médio=1.0000, diferença frente ao KMeans da mesma janela/escala=+0.0000, razão SSE=1.000; redução média de tempo=-1105.9% e de pico tracemalloc=-253.7%. Ambos incluem o custo de atualizar seu normalizador. River não participa desse protocolo adicional.


## Concordância e validade

10/40 combinações dataset/política/semente satisfizeram o critério proposto (diferença de ARI <= 0.05 em >= 90% das janelas). Este não é um limite oficial do professor. A tabela agreement.csv distingue ARI entre partições e diferença de ARIs externos.

Os testes matemáticos validam operações locais, não garantem equivalência com River. Inicialização, raio, quantil, pesos e predição diferem. A implementação própria usa macro-centro mais próximo; River classifica primeiro pelo micro-cluster mais próximo. As divergências são compatíveis com essas diferenças, mas não foi feita ablação para atribuir causalmente cada parcela a uma decisão; testes locais não excluem todo erro possível.


## Sensibilidade e normalização

abrupt: ao passar de m=10 para m=200, ARI variou de 0.9510 para 0.9543; pico médio de 0.142 para 2.919 MiB; tempo de 0.0341 para 0.2899 s/janela. Tendências não provam ordem assintótica.

insects: ao passar de m=10 para m=200, ARI variou de 0.0304 para 0.1986; pico médio de 0.510 para 24.932 MiB; tempo de 0.0416 para 0.5635 s/janela. Tendências não provam ordem assintótica.

abrupt: ARI médio por política: batch=0.9553, incremental_arrival=0.9532, incremental_consistent=0.9529.

incremental: ARI médio por política: batch=0.8410, incremental_arrival=0.8376, incremental_consistent=0.8421.

insects: ARI médio por política: batch=0.1112, incremental_arrival=0.1083, incremental_consistent=0.1114.

stationary: ARI médio por política: batch=1.0000, incremental_arrival=0.9995, incremental_consistent=1.0000.

Normalização batch usa informações futuras. Vetores normalizados na chegada são um controle comum aos dois códigos, mas misturam sistemas de coordenadas. A política incremental_consistent guarda CFs crus e reexpressa o espaço atual; River não participa dessa comparação por falta de API pública para transformar seu estado.


## Drift, horizontes e propriedades teóricas

abrupt: ARI da janela mais recente por horizonte: h=1000: 0.9552, h=5000: 0.9071. 50 consultas excederam o histórico disponível e foram excluídas dessas médias. Erro máximo de corte entre consultas com histórico disponível=1000 objetos; 16.7% das consultas não tiveram remoções anteriores. Massa removida é irrecuperável; esse percentual é conservador e não mede completude exata do intervalo.

incremental: ARI da janela mais recente por horizonte: h=1000: 0.8440, h=5000: 0.9094. 50 consultas excederam o histórico disponível e foram excluídas dessas médias. Erro máximo de corte entre consultas com histórico disponível=1000 objetos; 16.7% das consultas não tiveram remoções anteriores. Massa removida é irrecuperável; esse percentual é conservador e não mede completude exata do intervalo.

insects: ARI da janela mais recente por horizonte: h=1000: 0.1119, h=5000: 0.1055, h=10000: 0.1093. 65 consultas excederam o histórico disponível e foram excluídas dessas médias. Erro máximo de corte entre consultas com histórico disponível=3000 objetos; 0.0% das consultas não tiveram remoções anteriores. Massa removida é irrecuperável; esse percentual é conservador e não mede completude exata do intervalo.

stationary: ARI da janela mais recente por horizonte: h=1000: 1.0000, h=5000: 1.0000. 50 consultas excederam o histórico disponível e foram excluídas dessas médias. Erro máximo de corte entre consultas com histórico disponível=1000 objetos; 16.7% das consultas não tiveram remoções anteriores. Massa removida é irrecuperável; esse percentual é conservador e não mede completude exata do intervalo.

A tabela drift_contrasts.csv compara a última janela completa antes, a janela que cruza a mudança e a primeira completa após cada evento. Não se estima tempo de recuperação, pois não foi fixado um patamar de recuperação; contrastes descritivos não estabelecem causalidade.

O limite de micro-clusters e as somas agregadas foram verificados por testes. A tabela original de retenção foi reproduzida. Essas evidências sustentam invariantes e recuperação por identidade. A eficiência assintótica é uma análise teórica, não uma propriedade comprovada pelas médias de tempo.


## Limitações e conclusão

O baseline reprocessa cada janela, não o histórico inteiro. Sua implementação compilada pode superar loops Python; não se pressupõe ganho de velocidade. Snapshots ficam em RAM neste projeto, enquanto o artigo admite disco. O custo histórico pode superar o baseline de janela limitada.

Tempo inclui atualização online, normalização interna quando aplicável, snapshots e macro-clustering agendado. Predição, métricas e aquisição estão separados. Picos tracemalloc são de replays independentes; não são RSS. Entrada completa, EDA, arrays transformados e buffer de avaliação são externos ao modelo e constam dos registros. A instrumentação por fases no código próprio também tem custo e não está presente no River. A janela externa pode ser somada a ambos os métodos para uma comparação de sistema; o arquivo per_seed.csv agrega primeiro janelas dentro de cada semente. Os campos de bytes de arrays e buffers são payloads lógicos: no protocolo consistente a representação é um alias da entrada, e fatias podem ser views; não se devem somar esses valores como alocações independentes.

Classes de espécie/sexo são referências externas; não garantem seis grupos geométricos. A ordem é preservada; não há tuning pelos rótulos. A composição de classes em cada janela também afeta ARI e pureza; variações dessas métricas não medem isoladamente adaptação geométrica. As médias ignoram métricas indefinidas; validity_counts.csv informa quantas janelas contribuíram para cada métrica. As repetições mudam somente inicialização. Janelas são dependentes; não foram usadas como amostras independentes para testes de hipótese.

Hipótese de melhor qualidade com mais micro-clusters: avaliar pelas tabelas, sem pressupor monotonicidade. Hipótese de economia universal de recursos: não sustentada como afirmação geral; depende do baseline e do orçamento de snapshots. Hipótese de recuperação exata de todo o horizonte: refutada quando houve remoção de massa; exatidão se restringe aos CFs sobreviventes e ao corte efetivo.

Pendências: integração facom_stream.py; código do grupo; impressão digital oficial; identificação dos quatro integrantes; vídeo e submissões. Slides (entrega/slides.pdf) e relatório (entrega/relatorio.pdf) elaborados; faltam apenas nomes, matrículas e código do grupo nas capas. A adequação da tolerância proposta depende de confirmação do professor. O CSV original acompanha atribuição e licença geral CC BY 4.0 do repositório de origem, conforme DATA_LICENSE.md.


## Sondas suplementares de complexidade

Com d=10 e pressão de fusão, ao passar de m=10 para m=200, a média entre repetições das medianas de latência online de absorção foi de 33.7 para 276.8 µs/objeto; na fusão, de 86.2 para 2803.9 µs/objeto. Isso é compatível com o custo adicional de procurar um par em vez de apenas o vizinho mais próximo, sem provar ordens assintóticas. complexity_controlled.csv também varia N, d, k e retenção isoladamente. As sondas usam três sementes no FULL e uma no FAST; tempos dependem da carga da máquina, e pequenas diferenças entre níveis não estabelecem monotonicidade.