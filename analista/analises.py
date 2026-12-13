"""Análises táticas sobre dados de eventos da StatsBomb.

Convenções do campo StatsBomb: 120 x 80, cada time ataca da esquerda para a
direita nos próprios eventos (x = 120 é o gol adversário). O eixo y vai de 0 a
80, e y < 26,7 é o corredor esquerdo de quem ataca.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

ORIGENS = {
    "Regular Play": "Jogada",
    "From Counter": "Contra-ataque",
    "From Corner": "Escanteio",
    "From Free Kick": "Falta",
    "From Throw In": "Lateral",
    "From Goal Kick": "Tiro de meta",
    "From Keeper": "Reposição do goleiro",
    "From Kick Off": "Saída de bola",
    "Other": "Outra",
}

TIPOS_PERDA = {
    "Pass": "Passe errado",
    "Dispossessed": "Desarmado",
    "Miscontrol": "Domínio errado",
    "Dribble": "Drible sem sucesso",
}


def corredor(y: float) -> str:
    if pd.isna(y):
        return "—"
    if y < 80 / 3:
        return "Esquerdo"
    if y > 160 / 3:
        return "Direito"
    return "Central"


def terco(x: float) -> str:
    if pd.isna(x):
        return "—"
    if x < 40:
        return "Defensivo"
    if x < 80:
        return "Meio"
    return "Ofensivo"


def zona_finalizacao(x: float, y: float) -> str:
    if pd.isna(x):
        return "—"
    if x >= 114 and 30 <= y <= 50:
        return "Pequena área"
    if x >= 102 and 18 <= y <= 62:
        return "Área (fora da pequena área)"
    return "Fora da área"


# ---------------------------------------------------------------- partidas

def partidas_do_time(partidas: pd.DataFrame, time: str) -> pd.DataFrame:
    p = partidas[(partidas.home_team == time) | (partidas.away_team == time)].copy()
    p["mandante"] = p.home_team == time
    p["adversario"] = np.where(p.mandante, p.away_team, p.home_team)
    p["gols_pro"] = np.where(p.mandante, p.home_score, p.away_score)
    p["gols_contra"] = np.where(p.mandante, p.away_score, p.home_score)
    p["resultado"] = np.select(
        [p.gols_pro > p.gols_contra, p.gols_pro < p.gols_contra], ["V", "D"], "E"
    )
    return p.sort_values("match_date").reset_index(drop=True)


def resumo_partidas(ev: pd.DataFrame, partidas_time: pd.DataFrame, time: str) -> pd.DataFrame:
    chutes = ev[ev.type == "Shot"]
    passes = ev[ev.type == "Pass"]
    linhas = []
    for _, p in partidas_time.iterrows():
        c = chutes[chutes.match_id == p.match_id]
        ps = passes[passes.match_id == p.match_id]
        linhas.append({
            "Data": p.match_date,
            "Adversário": p.adversario,
            "Mando": "Casa" if p.mandante else "Fora",
            "Placar": f"{p.gols_pro}–{p.gols_contra}",
            "Resultado": p.resultado,
            "xG pró": c[c.team == time].shot_statsbomb_xg.sum(),
            "xG contra": c[c.team != time].shot_statsbomb_xg.sum(),
            "Finalizações pró": int((c.team == time).sum()),
            "Finalizações contra": int((c.team != time).sum()),
            "Posse (% passes)": 100 * (ps.team == time).mean() if len(ps) else np.nan,
            "match_id": p.match_id,
        })
    return pd.DataFrame(linhas)


# ---------------------------------------------------------------- gols sofridos

def _origem(chute: pd.Series) -> str:
    if chute.shot_type == "Penalty":
        return "Pênalti"
    if chute.shot_type == "Free Kick":
        return "Falta direta"
    return ORIGENS.get(chute.play_pattern, "Outra")


def _tipo_passe(passe: pd.Series) -> str:
    if passe is None:
        return "Sem assistência"
    if passe.pass_cut_back:
        return "Passe para trás (cutback)"
    if passe.pass_cross:
        return "Cruzamento"
    if passe.pass_through_ball:
        return "Passe em profundidade"
    if passe.pass_height == "High Pass":
        return "Bola longa / alta"
    return "Passe rasteiro"


def gols_sofridos(ev: pd.DataFrame, time: str) -> pd.DataFrame:
    """Um registro por gol sofrido, com origem, finalização, assistência e onde a bola foi perdida."""
    gols = ev[(ev.type == "Shot") & (ev.shot_outcome == "Goal") & (ev.team != time)]
    por_id = ev.set_index("id")
    perdas = perdas_de_bola(ev, time)
    perdas = perdas[perdas.adv_na_posse_seguinte]
    perdas_idx = {(m, p): linha for m, p, (_, linha) in
                  zip(perdas.match_id, perdas.posse_seguinte, perdas.iterrows())}
    linhas = []
    for _, g in gols.iterrows():
        jogo = ev[ev.match_id == g.match_id]
        posse = jogo[jogo.possession == g.possession].sort_values("index")
        do_adv = posse[(posse.team == g.team) & posse.x.notna()]
        inicio = do_adv.iloc[0] if len(do_adv) else None

        assist = None
        if pd.notna(g.shot_key_pass_id) and g.shot_key_pass_id in por_id.index:
            assist = por_id.loc[g.shot_key_pass_id]

        perda = perdas_idx.get((g.match_id, g.possession))

        duracao = g.tempo_seg - do_adv.tempo_seg.min() if len(do_adv) else np.nan
        linhas.append({
            "match_id": g.match_id,
            "Minuto": int(g.minute),
            "Adversário": g.team,
            "Autor": g.player,
            "Origem": _origem(g),
            "xG": g.shot_statsbomb_xg,
            "Zona da finalização": zona_finalizacao(g.x, g.y),
            "Parte do corpo": {"Head": "Cabeça", "Right Foot": "Pé direito", "Left Foot": "Pé esquerdo"}.get(g.shot_body_part, "Outra"),
            "Assistência": _tipo_passe(assist),
            "Corredor da assistência (lado deles)": corredor(assist.y) if assist is not None else "—",
            "Passes na jogada": int(((posse.type == "Pass") & (posse.team == g.team)).sum()),
            "Segundos da jogada": duracao,
            "Como perdemos a bola": (
                f"{TIPOS_PERDA.get(perda.type, perda.type)} ({perda.player}, terço {terco(perda.x).lower()})"
                if perda is not None else "—"
            ),
            "x": g.x, "y": g.y,
            "assist_x": assist.x if assist is not None else np.nan,
            "assist_y": assist.y if assist is not None else np.nan,
            "inicio_x": inicio.x if inicio is not None else np.nan,
            "inicio_y": inicio.y if inicio is not None else np.nan,
        })

    contra = ev[(ev.type == "Own Goal Against") & (ev.team == time)]
    for _, g in contra.iterrows():
        linhas.append({"match_id": g.match_id, "Minuto": int(g.minute), "Adversário": "—",
                       "Autor": f"{g.player} (gol contra)", "Origem": "Gol contra", "xG": np.nan,
                       "Zona da finalização": "—", "Parte do corpo": "—", "Assistência": "—",
                       "Corredor da assistência (lado deles)": "—", "Passes na jogada": np.nan,
                       "Segundos da jogada": np.nan, "Como perdemos a bola": "—",
                       "x": np.nan, "y": np.nan, "assist_x": np.nan, "assist_y": np.nan,
                       "inicio_x": np.nan, "inicio_y": np.nan})
    df = pd.DataFrame(linhas)
    return df.sort_values(["match_id", "Minuto"]).reset_index(drop=True) if len(df) else df


def finalizacoes_sofridas(ev: pd.DataFrame, time: str) -> pd.DataFrame:
    c = ev[(ev.type == "Shot") & (ev.team != time)].copy()
    c["Origem"] = c.apply(_origem, axis=1)
    c["Zona"] = [zona_finalizacao(x, y) for x, y in zip(c.x, c.y)]
    c["gol"] = c.shot_outcome == "Goal"
    return c


def gols_por_intervalo(ev: pd.DataFrame, time: str) -> pd.DataFrame:
    gols = ev[(ev.type == "Shot") & (ev.shot_outcome == "Goal")]
    faixas = [0, 15, 30, 45, 60, 75, 90, 200]
    rotulos = ["0–15", "16–30", "31–45+", "46–60", "61–75", "76–90", "90+"]
    def contar(df):
        return pd.cut(df.minute, faixas, labels=rotulos, right=False).value_counts().reindex(rotulos, fill_value=0)
    return pd.DataFrame({"Gols marcados": contar(gols[gols.team == time]),
                         "Gols sofridos": contar(gols[gols.team != time])})


# ---------------------------------------------------------------- chances perdidas

def finalizacoes_do_time(ev: pd.DataFrame, time: str) -> pd.DataFrame:
    c = ev[(ev.type == "Shot") & (ev.team == time)].copy()
    c["Origem"] = c.apply(_origem, axis=1)
    c["Zona"] = [zona_finalizacao(x, y) for x, y in zip(c.x, c.y)]
    c["gol"] = c.shot_outcome == "Goal"
    return c


def chances_perdidas(ev: pd.DataFrame, time: str, xg_minimo: float = 0.3) -> pd.DataFrame:
    c = finalizacoes_do_time(ev, time)
    perdidas = c[(~c.gol) & (c.shot_statsbomb_xg >= xg_minimo) & (c.shot_type != "Penalty")]
    resultado = {"Off T": "Para fora", "Saved": "Defesa do goleiro", "Blocked": "Bloqueado",
                 "Post": "Na trave", "Wayward": "Muito para fora", "Saved to Post": "Defesa (trave)",
                 "Saved Off Target": "Defesa"}
    out = perdidas.assign(Resultado=perdidas.shot_outcome.map(resultado).fillna(perdidas.shot_outcome))
    return out.sort_values("shot_statsbomb_xg", ascending=False)


def finalizacao_por_jogador(ev: pd.DataFrame, time: str) -> pd.DataFrame:
    c = finalizacoes_do_time(ev, time)
    c = c[c.shot_type != "Penalty"]
    t = c.groupby("player").agg(Finalizações=("id", "size"), Gols=("gol", "sum"),
                                xG=("shot_statsbomb_xg", "sum"))
    t["Gols − xG"] = t.Gols - t.xG
    t["xG por finalização"] = t.xG / t.Finalizações
    return t.sort_values("xG", ascending=False)


# ---------------------------------------------------------------- perdas de bola

def perdas_de_bola(ev: pd.DataFrame, time: str) -> pd.DataFrame:
    """Posses do time que terminaram com perda de bola, e o que o adversário fez em seguida."""
    e = ev[ev.team == time]
    # Tiros de meta e bolas longas do goleiro não entram: são disputas planejadas, não perdas de posse.
    e = e[~((e.type == "Pass") & ((e.pass_type == "Goal Kick")
                                   | ((e.position == "Goalkeeper") & (e.pass_height == "High Pass"))))]
    eh_perda = (
        ((e.type == "Pass") & e.pass_outcome.isin(["Incomplete", "Out", "Pass Offside"]))
        | (e.type == "Dispossessed")
        | (e.type == "Miscontrol")
        | ((e.type == "Dribble") & (e.dribble_outcome == "Incomplete"))
    )
    perdas = e[eh_perda & e.x.notna()].sort_values(["match_id", "index"])
    perdas = perdas.groupby(["match_id", "possession"]).tail(1).copy()

    chutes = ev[ev.type == "Shot"]
    chutes_adv = chutes[chutes.team != time].groupby(["match_id", "possession"]).agg(
        xg_seguinte=("shot_statsbomb_xg", "sum"), gol_seguinte=("shot_outcome", lambda s: (s == "Goal").any()))
    posse_team = ev.groupby(["match_id", "possession"]).possession_team.first()

    perdas["posse_seguinte"] = perdas.possession + 1
    chave = list(zip(perdas.match_id, perdas.posse_seguinte))
    perdas["adv_na_posse_seguinte"] = [posse_team.get(k, None) not in (None, time) for k in chave]
    perdas["xg_seguinte"] = [chutes_adv.xg_seguinte.get(k, 0.0) for k in chave]
    perdas["gol_seguinte"] = [bool(chutes_adv.gol_seguinte.get(k, False)) for k in chave]
    perdas.loc[~perdas.adv_na_posse_seguinte, ["xg_seguinte", "gol_seguinte"]] = [0.0, False]
    perdas["gerou_finalizacao"] = perdas.xg_seguinte > 0
    perdas["Tipo"] = perdas.type.map(TIPOS_PERDA)
    perdas["Terço"] = perdas.x.apply(terco)
    perdas["Corredor"] = perdas.y.apply(corredor)
    perdas["sob_pressao"] = perdas.under_pressure
    return perdas


# ---------------------------------------------------------------- construção

def _entradas(e: pd.DataFrame, linha_x: float) -> pd.DataFrame:
    completo = (e.type == "Carry") | ((e.type == "Pass") & e.pass_outcome.isna())
    return e[completo & (e.x < linha_x) & (e.fim_x >= linha_x)]


def construcao(ev: pd.DataFrame, time: str) -> dict:
    e = ev[ev.team == time]
    entradas = _entradas(e, 80).copy()
    entradas["Corredor"] = entradas.fim_y.apply(corredor)
    entradas["Forma"] = np.where(entradas.type == "Pass", "Passe", "Condução")

    na_area = e[((e.type == "Carry") | ((e.type == "Pass") & e.pass_outcome.isna()))
                & ~((e.x >= 102) & e.y.between(18, 62)) & (e.fim_x >= 102) & e.fim_y.between(18, 62)].copy()
    na_area["Corredor"] = na_area.y.apply(corredor)

    # Corredor de cada posse = onde ela entrou no terço final pela primeira vez
    primeira = entradas.sort_values("index").groupby(["match_id", "possession"]).head(1)
    chutes = e[e.type == "Shot"].groupby(["match_id", "possession"]).agg(
        xg=("shot_statsbomb_xg", "sum"), gol=("shot_outcome", lambda s: (s == "Goal").any()))
    primeira = primeira.join(chutes, on=["match_id", "possession"])
    primeira["finalizou"] = primeira.xg.notna()
    por_corredor = primeira.groupby("Corredor").agg(
        **{"Posses no terço final": ("id", "size"),
           "Viraram finalização": ("finalizou", "sum"),
           "xG gerado": ("xg", "sum"),
           "Gols": ("gol", lambda s: int(s.fillna(False).astype(bool).sum()))})
    por_corredor["% que vira finalização"] = 100 * por_corredor["Viraram finalização"] / por_corredor["Posses no terço final"]
    por_corredor = por_corredor.reindex(["Esquerdo", "Central", "Direito"]).fillna(0)

    cruz = e[(e.type == "Pass") & e.pass_cross]
    por_jogador = pd.DataFrame({
        "Entradas no terço final": entradas.groupby("player").size(),
        "Entradas na área": na_area.groupby("player").size(),
        "Passes para finalização": e[(e.type == "Pass") & (e.pass_shot_assist | e.pass_goal_assist)].groupby("player").size(),
    }).fillna(0).astype(int).sort_values("Entradas no terço final", ascending=False)

    return {
        "entradas": entradas,
        "entradas_area": na_area,
        "por_corredor": por_corredor,
        "por_jogador": por_jogador,
        "cruzamentos": len(cruz),
        "cruzamentos_certos": int(cruz.pass_outcome.isna().sum()),
        "posses_com_entrada": len(primeira),
    }


# ---------------------------------------------------------------- jogadores

def eventos_do_jogador(ev: pd.DataFrame, jogador: str) -> pd.DataFrame:
    return ev[ev.player == jogador]


def perfil_jogador(ev: pd.DataFrame, jogador: str) -> dict:
    j = eventos_do_jogador(ev, jogador)
    passes = j[j.type == "Pass"]
    chutes = j[j.type == "Shot"]
    duelos = j[j.type == "Duel"]
    jogos = j.match_id.nunique()
    defesa = j[j.type.isin(["Interception", "Ball Recovery", "Block", "Clearance"])
               | ((j.type == "Duel") & (j.duel_type == "Tackle"))]
    return {
        "Time": j.team.mode().iat[0] if len(j) else "—",
        "Posição mais comum": j.position.mode().iat[0] if j.position.notna().any() else "—",
        "Jogos com ações": jogos,
        "Passes": len(passes),
        "Acerto de passe (%)": round(100 * passes.pass_outcome.isna().mean(), 1) if len(passes) else None,
        "Passes no terço final": int((passes.fim_x >= 80).sum()),
        "Passes para finalização": int((passes.pass_shot_assist | passes.pass_goal_assist).sum()),
        "Finalizações": len(chutes),
        "Gols": int((chutes.shot_outcome == "Goal").sum()),
        "xG": round(chutes.shot_statsbomb_xg.sum(), 2),
        "Ações defensivas": len(defesa),
        "Duelos ganhos (%)": round(100 * duelos.duel_outcome.isin(["Won", "Success In Play", "Success Out"]).mean(), 1) if len(duelos) else None,
        "Perdas de bola": int(j.type.isin(["Dispossessed", "Miscontrol"]).sum()
                              + ((j.type == "Pass") & j.pass_outcome.isin(["Incomplete", "Out"])).sum()),
    }
