# Coleção de perfumes

Guia e oráculo da minha coleção de perfumes. Registra o que eu tenho, avalia o que falta e ajuda a decidir as próximas compras, com dados do [Fragrantica](https://www.fragrantica.com/).

## Por onde começar

| Quero... | Abra |
|---|---|
| Ver o que eu tenho | [minha-colecao/README.md](minha-colecao/README.md) |
| Saber o que a coleção tem e o que falta | [analises/da-colecao/avaliacao-da-colecao.md](analises/da-colecao/avaliacao-da-colecao.md) |
| Decidir os próximos 2 perfumes | [analises/de-compras/proximas-compras.md](analises/de-compras/proximas-compras.md) |
| Ver a linha Natura Homem inteira (29 perfumes, 13/11/2026) | [analises/de-linhas-de-marcas/natura-linha-homem.md](analises/de-linhas-de-marcas/natura-linha-homem.md) |
| Ver a linha Granado Vintage (57 perfumes, 13/11/2026) | [analises/de-linhas-de-marcas/granado-linha-vintage.md](analises/de-linhas-de-marcas/granado-linha-vintage.md) |
| Ver o catálogo completo da Natura e a recomendação por ocasião (240 perfumes, 13/11/2026) | [analises/de-linhas-de-marcas/natura-catalogo-completo.md](analises/de-linhas-de-marcas/natura-catalogo-completo.md) |
| Conferir ou corrigir o que o oráculo sabe de mim | [meu-perfil-de-gosto/perfil-do-usuario.md](meu-perfil-de-gosto/perfil-do-usuario.md) |
| Entender como cada perfume é classificado | [metodo-e-fontes/metodo-de-classificacao.md](metodo-e-fontes/metodo-de-classificacao.md) |

## Estrutura

```
colecao-de-perfumes/
├── AGENTS.md                  Instruções do oráculo (papel, princípios, formato das respostas); o CLAUDE.md só aponta para ele
├── CHANGELOG.md               Mudanças principais, mais recente no topo
├── minha-colecao/             Uma ficha por perfume que eu tenho
├── candidatos-a-compra/       Fichas dos perfumes que estou considerando comprar
├── analises/                  Análises por assunto
│   ├── da-colecao/            Avaliação do que eu tenho
│   ├── de-compras/            Próximas compras e preços no Mercado Livre
│   └── de-linhas-de-marcas/   Natura, Granado e outras linhas inteiras
├── meu-perfil-de-gosto/       Meu gosto, clima, ocasiões, orçamento e pendências
├── metodo-e-fontes/           Método de classificação e fontes
├── dados/fragrantica/         Dados estruturados coletados (votos, acordes, notas)
└── arquivo-historico/         Versões originais dos arquivos antigos (não apagar)
    └── versoes-originais/
```

## Como usar o oráculo

Abra uma conversa do Claude Code nesta pasta. O arquivo [AGENTS.md](AGENTS.md) é lido automaticamente e o oráculo já conhece o perfil e a coleção. Exemplos:

- "O que acha do Dior Sauvage para a minha coleção?"
- "Compare o Azzaro Pour Homme com o meu Fervo Intenso."
- "Comprei o perfume X. Atualize o repositório."

## Convenções

Arquivos em kebab-case, em português, sem abreviações. Cada afirmação é marcada como **Confirmado**, **Estimado** ou **Não sei**. Preços só entram se forem verificados em loja brasileira.
