#!/bin/bash
# Uso: coletar-perfume.sh ID_DA_JANELA ARQUIVO_DE_URLS ARQUIVO_DE_SAIDA.jsonl [PASSOS_DE_ROLAGEM]
# Uma URL do Fragrantica por linha. Grava uma linha {"url","dados"} por perfume.
# Retomável: pula URLs que já estão na saída. Para depois de 3 falhas seguidas (possível bloqueio).
PASTA="$(cd "$(dirname "$0")" && pwd)"
JANELA="$1"; LISTA="$2"; SAIDA="$3"; PASSOS="${4:-16}"; REGISTRO="${SAIDA%.jsonl}.log"
touch "$SAIDA"; falhas=0
while read -r url; do
  [ -z "$url" ] && continue
  grep -qF "\"url\": \"$url\"" "$SAIDA" && continue
  sucesso=0
  for tentativa in 1 2; do
    osascript -e "tell application \"Safari\" to set URL of tab 1 of window id $JANELA to \"$url\""
    sleep 6
    for _ in $(seq 1 "$PASSOS"); do
      osascript -e "tell application \"Safari\" to do JavaScript \"window.scrollBy(0,700)\" in tab 1 of window id $JANELA" >/dev/null
      sleep 0.9
    done
    for _ in 1 2 3; do "$PASTA/executar-na-janela.sh" "$JANELA" "$PASTA/mostrar-mais-reviews.js" >/dev/null; sleep 2; done
    osascript -e "tell application \"Safari\" to do JavaScript \"window.scrollBy(0,3000)\" in tab 1 of window id $JANELA" >/dev/null; sleep 1
    "$PASTA/executar-na-janela.sh" "$JANELA" "$PASTA/extrair-fragrantica.js" > "$SAIDA.tmp"
    resultado=$(URL="$url" ARQUIVO="$SAIDA.tmp" python3 -I -c "
import json,os
try:
    dados=json.load(open(os.environ['ARQUIVO']))
    mesma_pagina = dados['url'].split('?')[0].rstrip('/')==os.environ['URL'].rstrip('/')
    print(json.dumps({'url':os.environ['URL'],'dados':dados},ensure_ascii=False) if dados.get('nota') is not None and mesma_pagina else 'FALHA pagina diferente ou sem nota')
except Exception:
    print('FALHA json')")
    if [[ "$resultado" == FALHA* ]]; then echo "$(date +%H:%M:%S) $url tentativa $tentativa: $resultado" >> "$REGISTRO"; sleep 4
    else echo "$resultado" | sed 's#^{"url":"#{"url": "#' >> "$SAIDA"; sucesso=1; falhas=0; break; fi
  done
  if [ $sucesso -eq 0 ]; then falhas=$((falhas+1)); echo "$(date +%H:%M:%S) $url DESISTI" >> "$REGISTRO"; [ $falhas -ge 3 ] && { echo "PAROU: 3 falhas seguidas" >> "$REGISTRO"; exit 2; }; fi
  sleep 2
done < "$LISTA"
rm -f "$SAIDA.tmp"; echo "CONCLUIDO" >> "$REGISTRO"
