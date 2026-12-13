"""Camada de IA: transforma as análises num "pacote de fatos" e pede ao Claude
um relatório para o treinador ou a resposta a uma pergunta.

Princípio de produto: o modelo não vê os eventos brutos, só fatos já calculados.
Assim cada afirmação do relatório pode ser conferida nos números do app, e o
modelo é instruído a dizer quando os dados não respondem à pergunta.
"""

from __future__ import annotations

import json
import os

import pandas as pd

from . import analises as an

MODELO = os.environ.get("MODELO_CLAUDE", "claude-sonnet-5-5")


def _arred(v, casas=2):
    try:
        return round(float(v), casas)
    except (TypeError, ValueError):
        return v


def montar_fatos(ev: pd.DataFrame, partidas_time: pd.DataFrame, time: str) -> dict:
    """Resumo compacto (e verificável) de tudo o que o app calcula para o recorte escolhido."""
    resumo = an.resumo_partidas(ev, partidas_time, time)
    gols = an.gols_sofridos(ev, time)
    sofridas = an.finalizacoes_sofridas(ev, time)
    perdas = an.perdas_de_bola(ev, time)
    cons = an.construcao(ev, time)
    chances = an.chances_perdidas(ev, time)
    finalizacao = an.finalizacao_por_jogador(ev, time)
    n = len(partidas_time)

    perigosas = perdas[perdas.gerou_finalizacao]
    perdas_def = perdas[perdas.Terço == "Defensivo"]

    return {
        "time": time,
        "recorte": {
            "jogos": n,
            "periodo": f"{partidas_time.match_date.min()} a {partidas_time.match_date.max()}",
            "campanha": partidas_time.resultado.value_counts().to_dict(),
            "gols_marcados": int(partidas_time.gols_pro.sum()),
            "gols_sofridos": int(partidas_time.gols_contra.sum()),
            "xg_pro": _arred(resumo["xG pró"].sum()),
            "xg_contra": _arred(resumo["xG contra"].sum()),
        },
        "jogos": [
            {"data": r.Data, "adversario": r["Adversário"], "mando": r.Mando, "placar": r.Placar,
             "xg_pro": _arred(r["xG pró"]), "xg_contra": _arred(r["xG contra"])}
            for _, r in resumo.iterrows()
        ],
        "defesa": {
            "gols_sofridos_por_origem": gols.Origem.value_counts().to_dict() if len(gols) else {},
            "gols_sofridos_por_zona": gols["Zona da finalização"].value_counts().to_dict() if len(gols) else {},
            "gols_sofridos_por_tipo_de_assistencia": gols["Assistência"].value_counts().to_dict() if len(gols) else {},
            "gols_sofridos_de_cabeca": int((gols["Parte do corpo"] == "Cabeça").sum()) if len(gols) else 0,
            "gols_sofridos_por_intervalo": an.gols_por_intervalo(ev, time)["Gols sofridos"].to_dict(),
            "finalizacoes_sofridas": len(sofridas),
            "xg_sofrido_bola_parada": _arred(sofridas[sofridas.Origem.isin({"Escanteio", "Falta", "Falta direta", "Lateral", "Pênalti"})].shot_statsbomb_xg.sum()),
            "xg_sofrido_jogada": _arred(sofridas[~sofridas.Origem.isin({"Escanteio", "Falta", "Falta direta", "Lateral", "Pênalti"})].shot_statsbomb_xg.sum()),
            "lista_gols_sofridos": [
                {k: (_arred(v) if isinstance(v, float) else v) for k, v in linha.items()
                 if k in ("Minuto", "Adversário", "Autor", "Origem", "xG", "Zona da finalização",
                          "Assistência", "Corredor da assistência (lado deles)", "Segundos da jogada",
                          "Como perdemos a bola")}
                for _, linha in gols.iterrows()
            ],
        },
        "perdas_de_bola": {
            "total": len(perdas),
            "por_jogo": _arred(len(perdas) / max(n, 1), 1),
            "por_terco": perdas.Terço.value_counts().to_dict(),
            "geraram_finalizacao_adversaria": len(perigosas),
            "xg_cedido_apos_perdas": _arred(perigosas.xg_seguinte.sum()),
            "terminaram_em_gol_sofrido": int(perdas.gol_seguinte.sum()),
            "perigosas_por_terco": perigosas.Terço.value_counts().to_dict(),
            "jogadores_com_mais_perdas_no_terco_defensivo": perdas_def.player.value_counts().head(5).to_dict(),
            "jogadores_com_mais_perdas_que_geraram_finalizacao": perigosas.player.value_counts().head(5).to_dict(),
            "percentual_sob_pressao": _arred(100 * perdas.sob_pressao.mean(), 1),
        },
        "ataque": {
            "por_corredor_de_entrada_no_terco_final": {
                k: {c: _arred(v) for c, v in linha.items()} for k, linha in cons["por_corredor"].iterrows()
            },
            "cruzamentos": cons["cruzamentos"],
            "cruzamentos_certos": cons["cruzamentos_certos"],
            "chances_claras_desperdicadas_xg_maior_igual_0_3": len(chances),
            "xg_desperdicado_nessas_chances": _arred(chances.shot_statsbomb_xg.sum()),
            "chances_desperdicadas_por_jogador": chances.player.value_counts().head(5).to_dict(),
            "finalizacao_por_jogador_sem_penaltis": {
                j: {c: _arred(v) for c, v in linha.items()} for j, linha in finalizacao.head(8).iterrows()
            },
            "lideres_em_entradas_no_terco_final": cons["por_jogador"]["Entradas no terço final"].head(5).to_dict(),
            "lideres_em_passes_para_finalizacao": cons["por_jogador"]["Passes para finalização"].sort_values(ascending=False).head(5).to_dict(),
        },
        "definicoes": {
            "xG": "probabilidade de uma finalização virar gol (modelo StatsBomb)",
            "origem": "como começou a posse que terminou em gol (escanteio, falta, lateral, jogada, contra-ataque, tiro de meta...)",
            "perda_de_bola": "posse nossa que terminou em passe errado, desarme, domínio errado ou drible sem sucesso",
            "perda_que_gerou_finalizacao": "a posse adversária imediatamente seguinte terminou em finalização",
            "corredor": "esquerdo/central/direito do ponto de vista de quem ataca; para gols sofridos é o lado do adversário",
        },
    }


SISTEMA = """Você é analista de desempenho de um clube de futebol e escreve para a comissão técnica.
Regras:
- Use SOMENTE os números do pacote de fatos (JSON) fornecido. Não invente estatísticas, jogadores ou lances.
- Cite o número que sustenta cada afirmação (ex.: "6 dos 24 gols sofridos vieram de faltas").
- Se a pergunta não puder ser respondida com esses dados, diga isso claramente e sugira qual dado faltaria (por exemplo, vídeo ou dados de rastreamento).
- Seja direto e prático, como um analista falando com o treinador. Português do Brasil.
- Diferencie fato (o que os dados mostram) de hipótese (o que você supõe e o vídeo precisaria confirmar).
- Lembre que o corredor dos gols sofridos está do ponto de vista do adversário: o corredor esquerdo deles é o nosso lado direito."""

PEDIDO_RELATORIO = """Escreva o relatório do recorte com estas seções, em markdown:
## Resumo em 3 linhas
## Onde estamos sofrendo gols
## Onde perdemos a bola e o que isso custa
## Por que não transformamos posse em gol
## Jogadores em destaque (positivo e atenção)
## 3 prioridades para os próximos treinos
## O que estes dados não mostram"""


def _cliente(chave: str | None):
    import anthropic

    return anthropic.Anthropic(api_key=chave or os.environ.get("ANTHROPIC_API_KEY"))


def _mensagens(fatos: dict, pedido: str) -> list[dict]:
    return [{"role": "user", "content": f"<fatos>\n{json.dumps(fatos, ensure_ascii=False, default=str)}\n</fatos>\n\n{pedido}"}]


def transmitir(fatos: dict, pedido: str | None = None, chave: str | None = None):
    """Gera o texto em streaming (para o app mostrar enquanto escreve)."""
    import anthropic

    cliente = _cliente(chave.strip() if chave else None)
    try:
        with cliente.messages.stream(model=MODELO, max_tokens=2500, system=SISTEMA,
                                     messages=_mensagens(fatos, pedido or PEDIDO_RELATORIO)) as stream:
            yield from stream.text_stream
    except anthropic.AuthenticationError:
        yield ("⚠️ A chave da API não foi aceita. Confira se ela foi criada em console.anthropic.com "
               "(começa com `sk-ant-api03-`) e se foi colada inteira, sem espaços.")
    except anthropic.BadRequestError as erro:
        if "credit" in str(erro).lower():
            yield "⚠️ A conta da API está sem créditos. Adicione créditos em console.anthropic.com → Billing."
        else:
            yield "⚠️ A API recusou o pedido. Tente de novo em instantes."
    except anthropic.APIError:
        yield "⚠️ Não foi possível falar com a IA agora. Tente de novo em instantes."


def destaques_automaticos(fatos: dict) -> list[str]:
    """Leitura sem IA generativa: regras simples sobre os mesmos fatos (funciona sem chave de API)."""
    d, p, a, r = fatos["defesa"], fatos["perdas_de_bola"], fatos["ataque"], fatos["recorte"]
    total = max(r["gols_sofridos"], 1)
    bola_parada = sum(v for k, v in d["gols_sofridos_por_origem"].items()
                      if k in ("Escanteio", "Falta", "Falta direta", "Lateral", "Pênalti"))
    out = [
        f"{r['jogos']} jogos: {r['gols_marcados']} gols marcados (xG {r['xg_pro']:.1f}) e "
        f"{r['gols_sofridos']} sofridos (xG contra {r['xg_contra']:.1f}).",
        f"{bola_parada} de {r['gols_sofridos']} gols sofridos ({100 * bola_parada / total:.0f}%) saíram de jogadas "
        "iniciadas em bola parada (escanteio, falta, lateral ou pênalti).",
    ]
    if d["gols_sofridos_de_cabeca"]:
        n_cab = d["gols_sofridos_de_cabeca"]
        out.append(f"{n_cab} {'gol sofrido foi' if n_cab == 1 else 'gols sofridos foram'} de cabeça.")
    if d["gols_sofridos_por_intervalo"]:
        pico = max(d["gols_sofridos_por_intervalo"], key=d["gols_sofridos_por_intervalo"].get)
        out.append(f"Faixa de minutos com mais gols sofridos: {pico} "
                   f"({d['gols_sofridos_por_intervalo'][pico]} gols).")
    out.append(f"{p['geraram_finalizacao_adversaria']} perdas de bola viraram finalização adversária "
               f"(xG {p['xg_cedido_apos_perdas']:.1f}) e {p['terminaram_em_gol_sofrido']} terminaram em gol sofrido.")
    corredores = a["por_corredor_de_entrada_no_terco_final"]
    if corredores:
        melhor = max(corredores, key=lambda k: corredores[k]["% que vira finalização"])
        pior = min(corredores, key=lambda k: corredores[k]["% que vira finalização"])
        out.append(f"O corredor {melhor.lower()} é o mais eficiente: {corredores[melhor]['% que vira finalização']:.0f}% "
                   f"das posses viram finalização, contra {corredores[pior]['% que vira finalização']:.0f}% no {pior.lower()}.")
    out.append(f"{a['chances_claras_desperdicadas_xg_maior_igual_0_3']} chances claras (xG ≥ 0,3) desperdiçadas, "
               f"somando {a['xg_desperdicado_nessas_chances']:.1f} de xG.")
    return out
