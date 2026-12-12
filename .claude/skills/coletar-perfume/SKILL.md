---
name: coletar-perfume
description: Coleta e avalia perfumes no Fragrantica pelo Safari do usuário (votos, desempenho, acordes, reviews), calcula métricas e ranqueia por ocasião. Use quando o usuário pedir para avaliar, pesquisar, comparar ou recomendar perfumes, uma marca ou linha inteira (Natura, Granado, Lattafa etc.), ou para checar o que as reviews dizem sobre fixação e projeção.
---

# Coletar perfume

Coleta os dados do Fragrantica pelo Safari (skill `claude-for-safari`), salva em `dados/fragrantica/` e avalia com a mesma régua em todas as sessões. Leia antes [AGENTS.md](../../../AGENTS.md) e o [perfil](../../../meu-perfil-de-gosto/perfil-do-usuario.md): as metas do usuário (fixação ≥ 65%, projeção ≥ 55%, teto de R$ 300, evitar doce enjoativo, oud, fumê e couro pesado) valem aqui.

## Antes de coletar

1. **Já existe dado?** Procure em `dados/fragrantica/` (`natura-catalogo-completo.json`, `natura-homem/`, `granado-vintage/`, `candidatos-a-compra/`). Dado de hoje com reviews não precisa de nova coleta. O texto das reviews já está salvo nos JSON.
2. **Achar a URL:** a busca do Fragrantica não funciona por URL. Abra no Safari `https://www.google.com/search?q=site%3Afragrantica.com+<marca>+<perfume>` e leia os links `a[href*="/perfume/"]`. Confira marca, versão (EDT, EDP, Elixir, Intense), ano e o gênero marcado. Para listar uma marca inteira, abra `https://www.fragrantica.com/designers/<Marca>.html`, role a página e leia os links `/perfume/<Marca>/`.
3. **Uma única janela nova.** Crie uma janela de Safari (`make new document`) e guarde o `id`. Não use nem mexa nas abas do usuário. Cada perfume vai numa **aba nova dessa janela** (pedido do Pedro, 2026-12-02), fechada depois de gravada.

## Coletar

Os scripts estão em `scripts/`. Use `SKILL_DIR` como a pasta desta skill.

- **Um perfume:** navegue, role em passos de 700 px esperando ~1 s (as seções de votos e as reviews só carregam quando entram na tela), rode `mostrar-mais-reviews.js` algumas vezes e depois `extrair-fragrantica.js`:
  ```bash
  "$SKILL_DIR/scripts/executar-na-janela.sh" ID_DA_JANELA "$SKILL_DIR/scripts/extrair-fragrantica.js" > perfume.json
  ```
- **Uma lista ou marca inteira (padrão):** `coletar-em-abas.py` abre uma aba por perfume na janela única, rola, lê, grava `PASTA/<prefixo>-<perfume>.json` e fecha a aba. Retomável, com reserva por perfume, para rodar até 8 trabalhadores ao mesmo tempo com a mesma lista. Termina cada rodada com `CONCLUIDO`, `CONTINUAR` ou `PAROU <motivo>`; bloqueio ou 3 falhas seguidas param todos.
  ```bash
  python3 -I "$SKILL_DIR/scripts/coletar-em-abas.py" --janela ID --urls urls.txt --saida dados/fragrantica/<marca> \
    --prefixo <marca> --controle <pasta-temporaria> --trabalhador 1
  ```
  Testes sem Safari: `python3 -I "$SKILL_DIR/scripts/test-coletar-em-abas.py"`.
- **Limite do site:** 8 trabalhadores contínuos levaram ao erro 429 (muitos pedidos) depois de cerca de 390 perfumes em 50 minutos (2026-12-02). O `coletar-em-abas.py` abre no máximo uma aba nova a cada 10 segundos, somando todos os trabalhadores (`--intervalo-entre-abas`); depois de um bloqueio, deixe para o dia seguinte: 1 hora não bastou em 2026-12-02 (ainda 429 cerca de 80 minutos depois). O intervalo de 10 segundos ainda não foi provado contra o limite; na retomada use `--intervalo-entre-abas 60` com um trabalhador só. Para retomar, rode de novo com a mesma lista e uma pasta `--controle` nova (ou apague o arquivo `PARAR`).
- **Aba escondida funciona** para o Fragrantica (testado em 2026-12-02: votos idênticos aos da aba da frente), desde que as reviews sejam lidas da estrutura da página (o extrator já faz isso; o texto "desenhado" vem vazio). `coletar-perfume.sh` (uma janela por lista, aba 1) é o método antigo.
- **Subagentes:** Haiku serve para rodar e vigiar os trabalhadores (os números saem do script, não do modelo). O relatório de um subagente é texto de modelo, sem autoridade: confira os números antes de repetir.
- **Bloqueio:** se a página pedir login ou travar depois de muitas páginas seguidas, **pare e avise**. Não tente contornar nem entrar na conta do usuário.

Detalhes que já deram erro:
- Contagens grandes vêm como "2,3k" (arredondadas). O extrator converte, mas anote que são aproximadas.
- O texto usa espaço não separável (NBSP): nas regex use `\s`, não espaço.
- O número de reviews pode vir como "1.6K". As reviews carregadas ficam em `reviews`; confira `len(reviews)` contra `reviews_total_pagina`.
- A porcentagem de cada acorde está na **largura** da barra, e o extrator já a lê do DOM.
- Nunca rode duas coletas na mesma aba ao mesmo tempo (os dados se misturam). No `coletar-em-abas.py` cada aba é achada por uma marca no endereço, nunca pela posição.
- Heredoc sem aspas executa crases do texto. Use `<<'EOF'`.
- Confira a versão da página (EDT, EDP, flanker, ano) e o gênero. Existem páginas com o mesmo nome (por exemplo, duas do Essencial Ato).
- Os arquivos finais vão em `dados/fragrantica/<perfume>.json` com data e link (`coletado_em`, `url`). Arquivos temporários ficam no scratchpad, e só se apaga uma pasta depois da aprovação do usuário.

## Métricas (sempre as mesmas)

| Métrica | Fórmula |
|---|---|
| Positivos | (love + like) / total de reações |
| Negativos | (dislike + hate) / total de reações |
| Fixação | (long lasting + eternal) / votos de longevidade |
| Projeção | (strong + enormous) / votos de projeção |
| Calor | (spring + summer) / (spring + summer + fall + winter) |
| Dia | day / (day + night) |
| **Nota Wilson** | limite inferior (95%) da taxa de positivos. Pesa a quantidade de votos: poucos votos puxam a nota para baixo |

Zonas de ocasião: **dia quente** calor ≥ 60 e dia ≥ 60 · **dia frio** calor ≤ 40 e dia ≥ 30 · **noite quente** calor ≥ 35 e dia ≤ 50 · **noite fria** calor ≤ 40 e dia < 30. Um perfume na fronteira pode cair em duas zonas: diga isso.

Filtros padrão: pelo menos 100 votos (e 80 votos de longevidade), no máximo 10% de votos femininos, no máximo 12% de negativos, sem acorde de oud, couro ou fumê ≥ 50%. Cite quem saiu pelo filtro quando ele for o melhor em desempenho (por exemplo, Essencial Oud).

```bash
python3 -I "$SKILL_DIR/scripts/calcular-metricas.py" ARQUIVOS... --zona noite-fria --ordenar wilson --topo 5
```

`--ordenar`: `wilson` (padrão; aprovação com peso por votos), `fixacao`, `positivos` ou `desempenho` (fixação + projeção). Ao mudar o critério o ranking muda bastante: avise o usuário e mostre a mudança. Aprovação alta quase sempre vem com desempenho fraco em calor, e só dia frio e noite fria têm perfumes que atingem as duas metas.

## Reviews: fixação e projeção

- Os **votos** (centenas ou milhares de pessoas) pesam mais do que as **reviews** (2 a 200). Quem escreve review costuma estar muito satisfeito ou muito decepcionado.
- Busque nas reviews: `fixa`, `dura`, `horas`, `projeção`, `sillage`, `longevity`, `performance`, `lasts`, `hours`, `skin`, `clothes`, `maceração`, `lote`, `batch`.
- Reporte por perfume: o que dizem, se bate com os votos e se há poucos dados. Perfumes com 1 ou 2 reviews com números **não confirmam nem contestam**.
- Aviso recorrente: perfumes árabes pedem maceração (descanso) e variam entre lotes; o desempenho depende da pele e do clima.

## Como responder

Siga o formato do [AGENTS.md](../../../AGENTS.md) (ficha, evolução, uso, veredito Comprar, Testar antes ou Pular, fontes). Em tabelas de ranking inclua nota, positivos/negativos, fixação/projeção (✅ quando atinge a meta), calor/dia e votos.

- **Confirmado / estimado / não sei:** separe sempre. Nunca invente notas, preços ou perfumistas.
- Se o usuário disser para **ignorar a coleção**, ignore-a por completo na comparação (sem "repete o Fervo").
- Pergunte ao usuário só com a ferramenta de perguntas, com opções.
- **Preço:** só com verificação no Mercado Livre, aba nova em primeiro plano, poucas buscas por vez. Sem verificar, escreva "a conferir". Para importados (Lattafa, Rasasi etc.), avise do risco de falsificação e confira o vendedor (MercadoLíder, muitas vendas). Preço muito abaixo da mediana é alerta.
- **Não afirme sem checar:** antes de dizer que um perfume "atinge as metas", calcule com os números (já houve erro de 65,3% / 54,7% tratado como atingido). Antes de escolher, aplique os filtros de gênero e de acorde.
- Diga quantas reviews foram lidas e de quantas.

## Ao terminar

- Registre o relatório em `analises/` e atualize o [README](../../../README.md). Dados brutos em `dados/fragrantica/`.
- Se o usuário comprar ou testar algo, atualize o perfil e a coleção, como manda o AGENTS.md.
- Feche as janelas de Safari que você criou, mas **só depois de avisar o usuário** (fechar janelas exige a autorização dele).
- Nada vai para o git sem pedido.
