#!/bin/bash
# Uso: executar-na-janela.sh ID_DA_JANELA ARQUIVO_JS
# Executa o JavaScript na aba 1 da janela do Safari indicada e imprime o retorno.
CODIGO="$(cat "$2")" ID_DA_JANELA="$1" osascript -l JavaScript -e '
const safari = Application("Safari");
const ambiente = $.NSProcessInfo.processInfo.environment;
const codigo = ambiente.objectForKey("CODIGO").js;
const idDaJanela = parseInt(ambiente.objectForKey("ID_DA_JANELA").js);
const janela = safari.windows.whose({id: idDaJanela})[0];
safari.doJavaScript(codigo, {in: janela.tabs[0]});'
