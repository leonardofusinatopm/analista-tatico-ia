"""Carregamento e preparação dos dados abertos da StatsBomb (Hudl).

Os dados são baixados uma vez do repositório público da StatsBomb e guardados
em cache local (pasta data/), em formato parquet, para o app abrir rápido.
"""

from __future__ import annotations

import warnings
from pathlib import Path

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore", message=".*credentials.*")

PASTA_DADOS = Path(__file__).resolve().parent.parent / "data"

# Recorte padrão da Fase 1: Bundesliga 2023/24 (todas as partidas do Bayer Leverkusen)
COMPETICAO_ID = 9
TEMPORADA_ID = 281

COLUNAS = [
    "id", "index", "match_id", "period", "minute", "second", "timestamp",
    "type", "team", "player", "position", "possession", "possession_team",
    "play_pattern", "location", "pass_end_location", "carry_end_location",
    "shot_end_location", "pass_outcome", "pass_type", "pass_height", "pass_cross",
    "pass_cut_back", "pass_through_ball", "pass_switch", "pass_shot_assist",
    "pass_goal_assist", "pass_recipient", "shot_outcome", "shot_statsbomb_xg",
    "shot_type", "shot_body_part", "shot_key_pass_id", "dribble_outcome",
    "duel_type", "duel_outcome", "interception_outcome", "under_pressure",
    "counterpress",
]

COLUNAS_BOOLEANAS = [
    "pass_cross", "pass_cut_back", "pass_through_ball", "pass_switch",
    "pass_shot_assist", "pass_goal_assist", "under_pressure", "counterpress",
]


def _baixar_eventos() -> pd.DataFrame:
    from statsbombpy import sb

    partidas = sb.matches(competition_id=COMPETICAO_ID, season_id=TEMPORADA_ID)
    frames, apelidos = [], {}
    for mid in partidas["match_id"]:
        ev = sb.events(match_id=int(mid))
        frames.append(ev.reindex(columns=COLUNAS))
        for escalacao in sb.lineups(match_id=int(mid)).values():
            for _, j in escalacao.iterrows():
                if isinstance(j.player_nickname, str) and j.player_nickname:
                    apelidos[j.player_name] = j.player_nickname
    ev = pd.concat(frames, ignore_index=True)
    # Nome pelo qual o jogador é conhecido (ex.: "Alejandro Grimaldo" em vez do nome completo)
    for col in ("player", "pass_recipient"):
        ev[col] = ev[col].map(lambda n: apelidos.get(n, n) if isinstance(n, str) else n)
    return ev


def _separar_coordenadas(df: pd.DataFrame) -> pd.DataFrame:
    def xy(serie: pd.Series, prefixo: str):
        valores = serie.apply(lambda v: v if isinstance(v, (list, np.ndarray)) else [np.nan, np.nan])
        df[f"{prefixo}x"] = valores.apply(lambda v: float(v[0]))
        df[f"{prefixo}y"] = valores.apply(lambda v: float(v[1]))

    xy(df["location"], "")
    fim = df["pass_end_location"].where(df["pass_end_location"].notna(), df["carry_end_location"])
    xy(fim, "fim_")
    return df.drop(columns=["location", "pass_end_location", "carry_end_location", "shot_end_location"])


def carregar_eventos() -> pd.DataFrame:
    """Eventos de todas as partidas do recorte, com coordenadas já separadas."""
    PASTA_DADOS.mkdir(exist_ok=True)
    arquivo = PASTA_DADOS / f"eventos_{COMPETICAO_ID}_{TEMPORADA_ID}.parquet"
    if arquivo.exists():
        return pd.read_parquet(arquivo)
    ev = _separar_coordenadas(_baixar_eventos())
    for col in COLUNAS_BOOLEANAS:
        ev[col] = ev[col].eq(True)
    for col in ev.columns:  # parquet não aceita colunas mistas
        if ev[col].dtype == object:
            ev[col] = ev[col].astype("string")
    ev["tempo_seg"] = ev["minute"] * 60 + ev["second"]
    ev.to_parquet(arquivo, index=False)
    return ev


def carregar_partidas() -> pd.DataFrame:
    PASTA_DADOS.mkdir(exist_ok=True)
    arquivo = PASTA_DADOS / f"partidas_{COMPETICAO_ID}_{TEMPORADA_ID}.parquet"
    if arquivo.exists():
        return pd.read_parquet(arquivo)
    from statsbombpy import sb

    p = sb.matches(competition_id=COMPETICAO_ID, season_id=TEMPORADA_ID)
    p = p[["match_id", "match_date", "match_week", "home_team", "away_team", "home_score", "away_score"]]
    p = p.sort_values("match_date").reset_index(drop=True)
    p.to_parquet(arquivo, index=False)
    return p
