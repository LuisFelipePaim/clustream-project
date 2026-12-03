# Plano e protocolo previamente definidos

O protocolo abaixo foi definido a partir dos textos antes dos resultados. Em 02/12/2026, o PDF correto FACOM32701, versão v3, foi recebido e conferido integralmente; a matriz de conformidade está em AUDITORIA_OFICIAL.md. Essa conferência não altera retrospectivamente sementes, parâmetros, resultados ou tolerância. Permanecem pendentes facom_stream.py, código do grupo, impressão digital oficial e requisitos finais de entrega.

## Estrutura numerada do notebook

0. Ambiente e configuração centralizada.
1. Fundamentação: CF temporal, raio, relevance stamp e complexidade.
2. Insects: aquisição sequencial e metadados.
3. Adaptador independente e pendência do facom_stream.py.
4. Análise exploratória retrospectiva.
5. Gaussianas estacionárias, abruptas e incrementais.
6. Normalização: Welford, batch e geometria consistente.
7. MicroCluster: estatísticas e aditividade.
8. CluStream: atualização online e predição.
9. Pyramidal Time Frame e retenção.
10. Identidades, subtração e horizontes.
11. K-means ponderado NumPy.
12. Testes determinísticos e exemplo manual.
13. Métricas por janela.
14. Baseline KMeans por janela.
15. River: assinatura e diferenças verificadas.
16. Protocolo fixado antes dos resultados.
17. Experimento 1: validação e concordância.
18. Experimento 2: sensibilidade ao orçamento de micro-clusters.
19. Drift e horizontes.
20. Normalização incremental versus batch.
21. Tempo e memória em rodadas separadas.
22. Figuras e tabelas.
23. Discussão gerada de resultados efetivamente medidos.
24. Conclusão, auditoria e pendências.

## Decisões anteriores à execução

- FAST: primeiros 3.000 Insects, 3.000 sintéticos, uma semente, m em [10,50]. FULL: 52.848 Insects na ordem original, 6.000 em cada cenário sintético, cinco sementes, m em [10,20,50,100,200].
- Janela retrospectiva não sobreposta de 1.000; última janela incluída se n>=k+1, caso contrário registrada como não avaliável. Silhueta com os mesmos até 250 índices por comparação.
- k=6 Insects e k=3 sintéticos. Nenhum rótulo participa do treino. KMeans por janela, n_init=10.
- Comparação comum: batch retrospectivo e incremental com vetores transformados na chegada (estes misturam coordenadas e constituem um controle deliberado). Experimento próprio adicional guarda CFs crus e avalia tudo no sistema Welford atual. SSEs de protocolos diferentes não são comparados.
- Critério proposto, não oficial: diferença absoluta de ARI externo <=0,05 em pelo menos 90% das janelas de cada dataset/protocolo/semente; concordância direta reportada separadamente, sem limite arbitrário. Diferenças de algoritmo podem reprovar o critério sem provar um erro matemático.
- Raio: fator 2 vezes RMS euclidiano populacional. River usa média dos desvios amostrais por atributo, diferença explicitada.
- Inicialização própria: primeiros m pontos como singleton, timestamps reais. O artigo propõe k-means em buffer inicial; River redefine timestamps iniciais. Simplificação explícita sem buffer adicional.
- Obsolescência: relevance stamp (quantil normal exato, m/(2N), média para N<2m), limite t-1000. Macro atualização a cada 1.000 pontos; snapshots a cada 100, alpha=2, l=2, retenção alpha**l+1 em cada ordem divisível, compartilhando uma única cópia dos CFs entre ordens. Teste reproduz a Tabela 1 do artigo em t=55.
- IDs monotônicos e conjuntos de ancestrais podados aos IDs presentes nos snapshots retidos. Não se guarda log ilimitado. Horizonte é exato apenas para massa ainda representada, no corte efetivo recuperado; remoções perdem informação. A diferença entre corte solicitado e efetivo é reportada.
- Tempo sem tracemalloc; rodada independente para memória. Métricas, gráficos e aquisição fora do treinamento. Buffer de avaliação e base carregada declarados separadamente; tracemalloc não equivale a RSS nem garante todas as alocações nativas.
- Hipóteses: mais m aumenta capacidade e custo, mas não garante melhor ARI; horizontes curtos podem melhorar adaptação, mas podem perder suporte. Não se ajusta tolerância após observar resultados.

## Arquitetura

Uma implementação canônica em `clustream.py` permite testes sem executar experimentos. `experiments.py` centraliza o protocolo e exportações. O notebook é a interface didática, sem cópias divergentes da implementação: exibe o código-fonte das classes. Scripts de execução FAST/FULL usam os mesmos módulos. Não há dependência da implementação River dentro do algoritmo próprio.
