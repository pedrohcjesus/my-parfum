"""Calcula métricas e ranqueia perfumes coletados do Fragrantica.

Uso:
  python3 -I calcular-metricas.py ARQUIVO [ARQUIVO ...] [--ordenar fixacao|positivos|wilson|desempenho]
                                   [--zona dia-quente|dia-frio|noite-quente|noite-fria] [--topo 5]
                                   [--sem-filtros] [--minimo-votos 100]
Aceita .jsonl ({"url","dados"} por linha) e .json (um perfume, ou {"perfumes":[{"nome","dados"}]}).
"""
import argparse, json, math

ZONAS = {
    "dia-quente": lambda m: m["calor"] >= 60 and m["dia"] >= 60,
    "dia-frio": lambda m: m["calor"] <= 40 and m["dia"] >= 30,
    "noite-quente": lambda m: m["calor"] >= 35 and m["dia"] <= 50,
    "noite-fria": lambda m: m["calor"] <= 40 and m["dia"] < 30,
}


def limite_inferior_wilson(sucessos, total, z=1.96):
    proporcao = sucessos / total
    centro = proporcao + z * z / (2 * total)
    margem = z * math.sqrt(proporcao * (1 - proporcao) / total + z * z / (4 * total * total))
    return (centro - margem) / (1 + z * z / total) * 100


def calcular(nome, dados):
    reacoes, longevidade, projecao, genero = dados["ratings"], dados["longevity"], dados["sillage"], dados["gender"]
    total = sum(reacoes.get(k, 0) for k in ("love", "like", "ok", "dislike", "hate"))
    votos_fixacao, votos_projecao = sum(longevidade.values()), sum(projecao.values())
    estacoes = sum(reacoes.get(k, 0) for k in ("spring", "summer", "fall", "winter"))
    dia_noite = reacoes.get("day", 0) + reacoes.get("night", 0)
    votos_genero = sum(genero.values())
    positivos = reacoes["love"] + reacoes["like"]
    acordes = dados.get("accords", {})
    return {
        "nome": nome, "votos": total, "votos_fixacao": votos_fixacao,
        "positivos": positivos / total * 100, "negativos": (reacoes["dislike"] + reacoes["hate"]) / total * 100,
        "wilson": limite_inferior_wilson(positivos, total),
        "fixacao": (longevidade.get("long lasting", 0) + longevidade.get("eternal", 0)) / votos_fixacao * 100,
        "projecao": (projecao.get("strong", 0) + projecao.get("enormous", 0)) / votos_projecao * 100,
        "calor": (reacoes.get("spring", 0) + reacoes.get("summer", 0)) / estacoes * 100,
        "dia": reacoes.get("day", 0) / dia_noite * 100,
        "feminino": (genero.get("female", 0) + genero.get("more female", 0)) / votos_genero * 100,
        "evitar": [k for k in ("oud", "leather", "smoky") if acordes.get(k, 0) >= 50],
        "doce": acordes.get("sweet", 0),
    }


def carregar(caminhos):
    perfumes = []
    for caminho in caminhos:
        if caminho.endswith(".jsonl"):
            for linha in open(caminho):
                registro = json.loads(linha)
                perfumes.append((registro["dados"]["titulo"], registro["dados"]))
            continue
        conteudo = json.load(open(caminho))
        if "perfumes" in conteudo:
            perfumes += [(p["nome"], p["dados"]) for p in conteudo["perfumes"]]
        else:
            dados = conteudo.get("dados", conteudo)
            perfumes.append((dados["titulo"], dados))
    return perfumes


def principal():
    analisador = argparse.ArgumentParser()
    analisador.add_argument("arquivos", nargs="+")
    analisador.add_argument("--ordenar", default="wilson", choices=["fixacao", "positivos", "wilson", "desempenho"])
    analisador.add_argument("--zona", choices=list(ZONAS))
    analisador.add_argument("--topo", type=int, default=5)
    analisador.add_argument("--sem-filtros", action="store_true")
    analisador.add_argument("--minimo-votos", type=int, default=100)
    argumentos = analisador.parse_args()
    metricas = []
    for nome, dados in carregar(argumentos.arquivos):
        try:
            m = calcular(nome, dados)
        except (KeyError, ZeroDivisionError):
            continue
        if m["votos"] < argumentos.minimo_votos or m["votos_fixacao"] < 80:
            continue
        metricas.append(m)
    if argumentos.zona:
        metricas = [m for m in metricas if ZONAS[argumentos.zona](m)]
    if not argumentos.sem_filtros:
        metricas = [m for m in metricas if not m["evitar"] and m["feminino"] <= 10 and m["negativos"] <= 12]
    chave = {"fixacao": "fixacao", "positivos": "positivos", "wilson": "wilson"}.get(argumentos.ordenar)
    metricas.sort(key=(lambda m: -m[chave]) if chave else (lambda m: -(m["fixacao"] + m["projecao"])))
    for m in metricas[: argumentos.topo]:
        print(f"{m['nome'][:34]:34} votos {m['votos']:6} wilson {m['wilson']:5.1f} pos {m['positivos']:5.1f} neg {m['negativos']:5.1f} "
              f"fixacao {m['fixacao']:5.1f} projecao {m['projecao']:5.1f} calor {m['calor']:3.0f} dia {m['dia']:3.0f} "
              f"fem {m['feminino']:3.0f} doce {m['doce']:3.0f} evitar {m['evitar']}")


principal()
