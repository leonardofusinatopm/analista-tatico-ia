"""Visualizações em campo (mplsoccer) com paleta validada para daltonismo."""

from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap
from mplsoccer import Pitch, VerticalPitch

AZUL = "#257de0"
LARANJA = "#f47230"
VERDE_AGUA = "#00b894"
VERMELHO = "#ec4647"
TEXTO = "#191919"
TEXTO_2 = "#666666"
LINHA = "#c9c9c9"
FUNDO = "#ffffff"
AZUIS = LinearSegmentedColormap.from_list("azuis", ["#f3f7fd", "#9cc3ef", "#257de0", "#0d3f7a"])

BOLA_PARADA = {"Escanteio", "Falta", "Falta direta", "Lateral", "Pênalti"}

plt.rcParams.update({"font.family": "DejaVu Sans", "text.color": TEXTO})


def _campo(meio=False, vertical=False):
    cls = VerticalPitch if vertical else Pitch
    pitch = cls(pitch_type="statsbomb", half=meio, pitch_color=FUNDO, line_color=LINHA,
                linewidth=1.2, goal_type="box", corner_arcs=True)
    fig, ax = pitch.draw(figsize=(7, 6) if vertical else (9, 6))
    fig.set_facecolor(FUNDO)
    return pitch, fig, ax


def _legenda(ax, **kw):
    leg = ax.legend(frameon=False, fontsize=9, labelcolor=TEXTO, **kw)
    return leg


def mapa_gols_sofridos(gols: pd.DataFrame):
    """Finalizações que viraram gol contra nós. Nosso gol fica no alto do desenho."""
    pitch, fig, ax = _campo(meio=True, vertical=True)
    g = gols.dropna(subset=["x"])
    for tipo, cor in (("Bola parada", LARANJA), ("Jogada", AZUL)):
        sel = g[g.Origem.isin(BOLA_PARADA)] if tipo == "Bola parada" else g[~g.Origem.isin(BOLA_PARADA | {"Gol contra"})]
        com_assist = sel.dropna(subset=["assist_x"])
        pitch.lines(com_assist.assist_x, com_assist.assist_y, com_assist.x, com_assist.y, ax=ax,
                    color=cor, alpha=0.4, lw=1.5)
        pitch.scatter(sel.x, sel.y, s=120 + 900 * sel.xG.fillna(0.05), ax=ax, color=cor,
                      edgecolors=FUNDO, linewidth=2, zorder=3, label=f"{tipo} ({len(sel)})")
    _legenda(ax, loc="lower center", ncol=2, bbox_to_anchor=(0.5, -0.02))
    ax.set_title("Gols sofridos: de onde saiu a finalização e o passe anterior\n"
                 "tamanho do ponto = xG · traço = passe que deu origem", fontsize=11, color=TEXTO)
    return fig


def mapa_finalizacoes(chutes: pd.DataFrame, titulo: str):
    pitch, fig, ax = _campo(meio=True, vertical=True)
    nao = chutes[~chutes.gol]
    sim = chutes[chutes.gol]
    pitch.scatter(nao.x, nao.y, s=40 + 600 * nao.shot_statsbomb_xg, ax=ax, facecolor="none",
                  edgecolors=AZUL, linewidth=1.5, alpha=0.7, label=f"Sem gol ({len(nao)})")
    pitch.scatter(sim.x, sim.y, s=40 + 600 * sim.shot_statsbomb_xg, ax=ax, color=LARANJA,
                  edgecolors=FUNDO, linewidth=1.5, zorder=3, label=f"Gol ({len(sim)})")
    _legenda(ax, loc="lower center", ncol=2, bbox_to_anchor=(0.5, -0.02))
    ax.set_title(titulo + "\ntamanho do ponto = xG", fontsize=11)
    return fig


def mapa_chances_perdidas(chances: pd.DataFrame):
    pitch, fig, ax = _campo(meio=True, vertical=True)
    pitch.scatter(chances.x, chances.y, s=60 + 900 * chances.shot_statsbomb_xg, ax=ax, color=AZUL,
                  edgecolors=FUNDO, linewidth=2, alpha=0.85)
    ax.set_title(f"Chances claras desperdiçadas ({len(chances)})\ntamanho do ponto = xG", fontsize=11)
    return fig


def mapa_perdas(perdas: pd.DataFrame):
    """Perdas de bola em 9 zonas (terço x corredor) + perdas que geraram finalização adversária."""
    pitch, fig, ax = _campo()
    bins = (np.array([0, 40, 80, 120]), np.array([0, 80 / 3, 160 / 3, 80]))
    stat = pitch.bin_statistic(perdas.x, perdas.y, statistic="count", bins=bins)
    pitch.heatmap(stat, ax=ax, cmap=AZUIS, edgecolors=FUNDO, linewidth=3, alpha=0.9)
    perigosas = perdas[perdas.gerou_finalizacao]
    stat_p = pitch.bin_statistic(perigosas.x, perigosas.y, statistic="count", bins=bins)
    for i in range(3):
        for j in range(3):
            cx = stat["cx"][i, j]
            cy = stat["cy"][i, j]
            total = int(stat["statistic"][i, j])
            p = int(stat_p["statistic"][i, j])
            cor = FUNDO if total > stat["statistic"].max() * 0.55 else TEXTO
            ax.text(cx, cy - 3, f"{total}", ha="center", va="center", fontsize=16, weight="bold", color=cor)
            ax.text(cx, cy + 5, f"{p} viraram finalização", ha="center", va="center", fontsize=8.5, color=cor)
    gols = perdas[perdas.gol_seguinte]
    pitch.scatter(gols.x, gols.y, ax=ax, s=110, color=VERMELHO, edgecolors=FUNDO, linewidth=2,
                  zorder=4, label=f"Perda que terminou em gol sofrido ({len(gols)})", marker="X")
    pitch.arrows(2, 83, 30, 83, ax=ax, color=TEXTO_2, width=1.5, headwidth=5, clip_on=False)
    ax.text(32, 83.4, "nosso ataque", fontsize=8.5, color=TEXTO_2, va="center")
    _legenda(ax, loc="upper right", bbox_to_anchor=(1, 1.06))
    ax.set_title("Onde perdemos a bola", fontsize=12, loc="left")
    return fig


def mapa_corredores(por_corredor: pd.DataFrame):
    pitch, fig, ax = _campo()
    faixas = {"Esquerdo": (0, 80 / 3), "Central": (80 / 3, 160 / 3), "Direito": (160 / 3, 80)}
    maximo = max(por_corredor["xG gerado"].max(), 1e-9)
    for nome, (y0, y1) in faixas.items():
        linha = por_corredor.loc[nome]
        intensidade = linha["xG gerado"] / maximo
        ax.add_patch(plt.Rectangle((80, y0 + 0.6), 39.4, y1 - y0 - 1.2, color=AZUIS(0.2 + 0.7 * intensidade),
                                   zorder=2, lw=0))
        cor = FUNDO if intensidade > 0.6 else TEXTO
        cy = (y0 + y1) / 2
        ax.text(100, cy - 5, nome, ha="center", fontsize=10, color=cor, weight="bold", zorder=3)
        ax.text(100, cy + 0.5, f"{int(linha['Posses no terço final'])} posses · "
                f"{linha['% que vira finalização']:.0f}% finalizam", ha="center", fontsize=8.5, color=cor, zorder=3)
        ax.text(100, cy + 5.5, f"xG {linha['xG gerado']:.1f} · {int(linha['Gols'])} gols",
                ha="center", fontsize=8.5, color=cor, zorder=3)
    pitch.arrows(10, 40, 70, 40, ax=ax, color=LINHA, width=3, headwidth=4)
    ax.text(40, 36, "sentido do ataque", ha="center", fontsize=9, color=TEXTO_2)
    ax.set_title("Por qual corredor entramos no terço final, e o que isso gerou", fontsize=12, loc="left")
    return fig


def mapa_calor(eventos: pd.DataFrame, titulo: str):
    pitch, fig, ax = _campo()
    e = eventos.dropna(subset=["x"])
    if len(e) > 5:
        stat = pitch.bin_statistic(e.x, e.y, statistic="count", bins=(12, 8), normalize=True)
        pitch.heatmap(stat, ax=ax, cmap=AZUIS, edgecolors=FUNDO, linewidth=1)
    ax.set_title(titulo, fontsize=12, loc="left")
    return fig


def _medias(ev_jogo: pd.DataFrame, time: str) -> pd.DataFrame:
    e = ev_jogo[(ev_jogo.team == time) & ev_jogo.type.isin(["Pass", "Ball Receipt*", "Carry"]) & ev_jogo.x.notna()]
    subs = ev_jogo[(ev_jogo.team == time) & (ev_jogo.type == "Substitution")]
    if len(subs):
        e = e[e["index"] < subs["index"].min()]
    return e.groupby("player").agg(x=("x", "mean"), y=("y", "mean"), n=("id", "size"))


def posicoes_medias(ev_jogo: pd.DataFrame, time: str, adversario: str):
    """Posição média com bola dos dois times até a 1ª substituição de cada um.

    O adversário é espelhado para os dois times aparecerem no mesmo campo:
    nós atacamos para a direita, eles para a esquerda.
    """
    pitch, fig, ax = _campo()
    for nome_time, cor, espelhar in ((time, AZUL, False), (adversario, LARANJA, True)):
        med = _medias(ev_jogo, nome_time)
        if espelhar:
            med["x"] = 120 - med.x
            med["y"] = 80 - med.y
        pitch.scatter(med.x, med.y, s=120 + 4 * med.n, ax=ax, color=cor, edgecolors=FUNDO,
                      linewidth=2, zorder=3, label=nome_time)
        for jogador, l in med.iterrows():
            ax.text(l.x, l.y + 4, jogador.split()[-1], ha="center", fontsize=7.5, color=TEXTO, zorder=4)
    _legenda(ax, loc="upper center", ncol=2, bbox_to_anchor=(0.5, 1.07))
    ax.text(60, 83, "tamanho = participação com bola · até a 1ª substituição de cada time",
            ha="center", fontsize=8, color=TEXTO_2)
    return fig
