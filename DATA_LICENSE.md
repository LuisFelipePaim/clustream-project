# Dados Insects: origem e licença

O [USP Data Stream Repository](https://sites.google.com/view/uspdsrepository), consultado em **2 de dezembro de 2026**, declara licença **Creative Commons Attribution 4.0 International (CC BY 4.0)** para o repositório. A página permite compartilhar/adaptar com atribuição, link para a licença e indicação de mudanças, e ressalva conjuntos provenientes de fontes externas.

O Insects é apresentado por Souza e colaboradores como conjunto coletado e construído pelo próprio grupo, conforme as seções 5.3–5.5 do artigo. Por isso, aplicamos a licença declarada do repositório a este conjunto originário dos autores; essa associação usa a declaração geral do repositório e a proveniência documentada, e não uma licença individual embutida no CSV.

**Atribuição:** Souza, V. M.; dos Reis, D. M.; Maletzke, A. G.; Batista, G. E. A. P. A. *Challenges in benchmarking stream learning algorithms with real-world data*. Data Mining and Knowledge Discovery, 34, 1805–1858, 2020. DOI: https://doi.org/10.1007/s10618-020-00698-5. Preprint: https://arxiv.org/abs/2005.00113.

**Licença:** https://creativecommons.org/licenses/by/4.0/

**Arquivo:** `data/raw/abrupt_balanced.csv`, obtido sem alterações pelo carregador oficial `river.datasets.Insects(variant="abrupt_balanced")`, River 0.27.0, em 2 de dezembro de 2026. Não há cabeçalho; as primeiras 33 colunas são atributos f1–f33 e a última é o código de classe. A sequência e os bytes do arquivo original foram preservados. Nenhuma correspondência de código de classe a espécie foi inventada.

`results/logs/data_license_verification.json` registra origem, link de licença, tamanho e SHA-256 dos bytes do CSV. Esse hash é de integridade e não substitui a impressão digital oficial exigida pelo professor.

As bases sintéticas são produzidas pelo código próprio do projeto e podem ser regeneradas com sementes fixas; não foram apresentadas como dados fornecidos pelos autores do Insects.
