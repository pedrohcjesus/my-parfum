# Changelog — Coleção de perfumes

Mudanças principais, mais recente no topo. Uma linha por mudança relevante.

## 2026-12-11

- Um agente só no projeto: o `perfumes-lead`; os dois especialistas (coletor do Fragrantica e curador da coleção) viraram roteiros em `.claude/playbooks/` (decisão do Pedro).

## 2026-12-02

- Segunda rodada, só linhas masculinas (91 endereços), tentada às 20h21 depois de 1 hora de espera: o site ainda respondia 429 e nenhum perfume novo entrou. Corrigida no coletor uma falha: quem esperava a vez de abrir aba não reconferia a ordem de parar.
- Novo coletor `coletar-em-abas.py` (uma janela do Safari, uma aba por perfume, até 8 em paralelo, com testes) e extrator lendo as reviews também em aba escondida (pedido do Pedro: não abrir várias janelas). Coleta de O Boticário parada em 397 de 646 perfumes: o Fragrantica respondeu "muitos pedidos" (429) após cerca de 50 minutos com 8 em paralelo; nada contornado, retomável (lista em `dados/fragrantica/boticario-enderecos-da-marca.txt`).

## 2026-11-25

- Pastas reorganizadas por assunto: `minha-colecao/`, `candidatos-a-compra/`, `analises/` (da-colecao, de-compras, de-linhas-de-marcas), `meu-perfil-de-gosto/`, `metodo-e-fontes/` (o `dados/fragrantica/` não mudou).
- Instruções do oráculo passam para `AGENTS.md` (o `CLAUDE.md` só aponta para ele); links e caminhos atualizados.
- Organização do projeto para agentes (arquivos de agentes mantidos só no computador).
- Pasta do projeto renomeada de `my-parfum` para `colecao-de-perfumes` (reorganização agêntica do espaço de trabalho).

## 2026-11-14

- Natura Homem: perfumes novos e seus detalhes adicionados (commit do histórico).

## 2026-11-13

- Coletas e análises das linhas Natura (catálogo completo) e Granado Vintage.

## 2026-11-08

- Memória da coleção de perfumes commitada (histórico do Git).

## 2026-11-07

- Primeiras fichas, avaliação da coleção e coletas do Fragrantica (dados de 07/11).
