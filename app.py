"""Analista Tático IA: análise de jogos e temporada para a comissão técnica.

Rodar localmente:  streamlit run app.py
"""

from __future__ import annotations

import os

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

from analista import analises as an
from analista import campo, ia
from analista.dados import carregar_eventos, carregar_partidas

st.set_page_config(page_title="Analista Tático IA", page_icon="⚽", layout="wide")

TIME_PADRAO = "Bayer Leverkusen"


@st.cache_data(show_spinner="Baixando os dados abertos da StatsBomb (só na primeira vez)...")
def dados():
    return carregar_eventos(), carregar_partidas()


def mostrar(fig):
    st.pyplot(fig, width="stretch")
    plt.close(fig)


def tabela(df: pd.DataFrame, **kw):
    st.dataframe(df, width="stretch", hide_index=True, **kw)


def chave_configurada() -> str | None:
    """Chave definida pelo dono do app (secrets do Streamlit ou variável de ambiente)."""
    try:
        if "ANTHROPIC_API_KEY" in st.secrets:
            return st.secrets["ANTHROPIC_API_KEY"]
    except Exception:  # sem arquivo de secrets
        pass
    return os.environ.get("ANTHROPIC_API_KEY")


def chave_api() -> str | None:
    return chave_configurada() or (st.session_state.get("chave_usuario") or "").strip() or None


ev_todos, partidas = dados()
times = sorted(set(partidas.home_team) | set(partidas.away_team))

# ------------------------------------------------------------------ barra lateral
with st.sidebar:
    st.header("Recorte da análise")
    time = st.selectbox("Time analisado", times, index=times.index(TIME_PADRAO),
                        help="O conjunto aberto cobre todos os jogos do Leverkusen. "
                             "Os adversários aparecem com 1 ou 2 jogos cada.")
    jogos_time = an.partidas_do_time(partidas, time)
    rotulos = {r.match_id: f"{r.match_date} · {'vs' if r.mandante else '@'} {r.adversario} ({r.gols_pro}–{r.gols_contra})"
               for _, r in jogos_time.iterrows()}

    modo = st.radio("Jogos", ["Temporada inteira", "Últimos jogos", "Escolher jogos"])
    if modo == "Últimos jogos" and len(jogos_time) > 1:
        n = st.slider("Quantos jogos", 1, len(jogos_time), min(5, len(jogos_time)))
        selecao = jogos_time.tail(n)
    elif modo == "Escolher jogos":
        escolhidos = st.multiselect("Jogos", list(rotulos), default=list(rotulos)[-3:],
                                    format_func=rotulos.get)
        selecao = jogos_time[jogos_time.match_id.isin(escolhidos)]
    else:
        selecao = jogos_time

    st.divider()
    if not chave_configurada():
        st.text_input("Chave da API da Anthropic (opcional)", type="password", key="chave_usuario",
                      help="Necessária só para o relatório escrito e as perguntas em linguagem natural. "
                           "A chave fica apenas nesta sessão.")
    st.caption("Dados: [Hudl StatsBomb Open Data](https://github.com/statsbomb/open-data) · "
               "Bundesliga 2023/24.")

if selecao.empty:
    st.warning("Escolha pelo menos um jogo na barra lateral.")
    st.stop()

ev = ev_todos[ev_todos.match_id.isin(selecao.match_id)]
resumo = an.resumo_partidas(ev, selecao, time)

# ------------------------------------------------------------------ cabeçalho
st.title("Analista Tático IA")
st.caption(f"{time} · {len(selecao)} jogo(s) · {selecao.match_date.min()} a {selecao.match_date.max()}")

c1, c2, c3, c4 = st.columns(4)
campanha = selecao.resultado.value_counts()
c1.metric("Campanha (V-E-D)", f"{campanha.get('V', 0)}-{campanha.get('E', 0)}-{campanha.get('D', 0)}")
c2.metric(f"Gols marcados (xG {resumo['xG pró'].sum():.1f})", int(selecao.gols_pro.sum()))
c3.metric(f"Gols sofridos (xG contra {resumo['xG contra'].sum():.1f})", int(selecao.gols_contra.sum()))
c4.metric("Finalizações por jogo (pró / contra)",
          f"{resumo['Finalizações pró'].mean():.1f} / {resumo['Finalizações contra'].mean():.1f}")

abas = st.tabs(["Visão geral", "Gols sofridos", "Chances perdidas", "Perdas de bola",
                "Construção de jogadas", "Jogadores e posicionamento", "Relatório e perguntas (IA)"])

fatos = ia.montar_fatos(ev, selecao, time)

# ------------------------------------------------------------------ visão geral
with abas[0]:
    st.subheader("O que os números dizem")
    for frase in ia.destaques_automaticos(fatos):
        st.markdown(f"- {frase}")

    st.subheader("Jogo a jogo")
    tabela(resumo.drop(columns="match_id"), column_config={
        "xG pró": st.column_config.NumberColumn(format="%.2f"),
        "xG contra": st.column_config.NumberColumn(format="%.2f"),
        "Posse (% passes)": st.column_config.NumberColumn(format="%.0f%%"),
    })
    col_a, col_b = st.columns(2)
    with col_a:
        st.markdown("**xG criado e cedido por jogo**")
        serie = resumo.set_index("Data")[["xG pró", "xG contra"]]
        st.line_chart(serie, color=[campo.AZUL, campo.LARANJA])
    with col_b:
        st.markdown("**Gols por faixa de minutos**")
        st.bar_chart(an.gols_por_intervalo(ev, time), color=[campo.AZUL, campo.LARANJA], stack=False)

# ------------------------------------------------------------------ gols sofridos
with abas[1]:
    gols = an.gols_sofridos(ev, time)
    if gols.empty:
        st.success("Nenhum gol sofrido neste recorte.")
    else:
        col_a, col_b = st.columns([3, 2])
        with col_a:
            mostrar(campo.mapa_gols_sofridos(gols))
        with col_b:
            st.markdown("**Como começou a jogada**")
            st.bar_chart(gols.Origem.value_counts(), color=campo.AZUL, horizontal=True)
            st.markdown("**Último passe antes do gol**")
            st.bar_chart(gols["Assistência"].value_counts(), color=campo.AZUL, horizontal=True)
        st.markdown("**Todos os gols sofridos**")
        st.caption("Origem = como começou a posse do adversário. Corredor da assistência é visto do lado "
                   "de quem atacou (o corredor esquerdo deles é o nosso lado direito).")
        tecnicas = {"match_id", "x", "y", "assist_x", "assist_y", "inicio_x", "inicio_y"}
        visiveis = [c for c in gols.columns if c not in tecnicas]
        datas = selecao.set_index("match_id").match_date
        tabela(gols.assign(Data=gols.match_id.map(datas))[["Data"] + visiveis],
               column_config={"xG": st.column_config.NumberColumn(format="%.2f")})

        sofridas = an.finalizacoes_sofridas(ev, time)
        with st.expander("Todas as finalizações sofridas"):
            mostrar(campo.mapa_finalizacoes(sofridas, f"Finalizações sofridas ({len(sofridas)})"))

# ------------------------------------------------------------------ chances perdidas
with abas[2]:
    xg_min = st.slider("O que conta como chance clara (xG mínimo)", 0.1, 0.6, 0.3, 0.05)
    chances = an.chances_perdidas(ev, time, xg_min)
    col_a, col_b = st.columns([3, 2])
    with col_a:
        if chances.empty:
            st.info("Nenhuma chance desse tamanho desperdiçada no recorte.")
        else:
            mostrar(campo.mapa_chances_perdidas(chances))
    with col_b:
        st.markdown("**Eficiência de finalização por jogador (sem pênaltis)**")
        st.caption("Gols − xG positivo: marcou mais do que a qualidade das chances indicava.")
        tabela(an.finalizacao_por_jogador(ev, time).reset_index().rename(columns={"player": "Jogador"}),
               column_config={c: st.column_config.NumberColumn(format="%.2f")
                              for c in ("xG", "Gols − xG", "xG por finalização")})
    if not chances.empty:
        st.markdown("**Chances claras desperdiçadas**")
        tabela(chances.assign(Data=chances.match_id.map(selecao.set_index("match_id").match_date))[
            ["Data", "minute", "player", "shot_statsbomb_xg", "Origem", "Zona", "Resultado"]
        ].rename(columns={"minute": "Minuto", "player": "Jogador", "shot_statsbomb_xg": "xG"}),
            column_config={"xG": st.column_config.NumberColumn(format="%.2f")})

# ------------------------------------------------------------------ perdas de bola
with abas[3]:
    perdas = an.perdas_de_bola(ev, time)
    p = fatos["perdas_de_bola"]
    c1, c2, c3 = st.columns(3)
    c1.metric("Posses perdidas por jogo", p["por_jogo"], help="Inclui passes errados, desarmes sofridos, domínios errados e dribles sem sucesso.")
    c2.metric(f"Viraram finalização adversária (xG {p['xg_cedido_apos_perdas']:.1f})", p["geraram_finalizacao_adversaria"])
    c3.metric("Terminaram em gol sofrido", p["terminaram_em_gol_sofrido"])
    mostrar(campo.mapa_perdas(perdas))
    col_a, col_b = st.columns(2)
    with col_a:
        st.markdown("**Quem mais perde a bola no nosso terço defensivo**")
        tabela(perdas[perdas.Terço == "Defensivo"].groupby("player").agg(
            Perdas=("id", "size"), **{"Viraram finalização": ("gerou_finalizacao", "sum")}
        ).sort_values("Perdas", ascending=False).reset_index().rename(columns={"player": "Jogador"}).head(10))
    with col_b:
        st.markdown("**Tipo de perda**")
        st.bar_chart(perdas.Tipo.value_counts(), color=campo.AZUL, horizontal=True)

# ------------------------------------------------------------------ construção
with abas[4]:
    cons = an.construcao(ev, time)
    mostrar(campo.mapa_corredores(cons["por_corredor"]))
    c1, c2 = st.columns(2)
    c1.metric("Posses que chegaram ao terço final", cons["posses_com_entrada"])
    taxa = 100 * cons["cruzamentos_certos"] / cons["cruzamentos"] if cons["cruzamentos"] else 0
    c2.metric("Cruzamentos certos", f"{cons['cruzamentos_certos']} de {cons['cruzamentos']} ({taxa:.0f}%)")
    st.markdown("**Quem faz a bola chegar**")
    tabela(cons["por_jogador"].reset_index().rename(columns={"player": "Jogador", "index": "Jogador"}).head(15))

# ------------------------------------------------------------------ jogadores
with abas[5]:
    st.subheader("Posicionamento médio no jogo")
    jogo = st.selectbox("Jogo", list(rotulos), index=len(rotulos) - 1, format_func=rotulos.get)
    adversario = jogos_time.set_index("match_id").adversario[jogo]
    mostrar(campo.posicoes_medias(ev_todos[ev_todos.match_id == jogo], time, adversario))

    st.subheader("Perfil de um jogador")
    opcoes = (ev[ev.player.notna()].groupby(["team", "player"]).size().reset_index()
              .sort_values(["team", 0], ascending=[True, False]))
    lista = [f"{r.player} · {r.team}" for _, r in opcoes.iterrows()]
    padrao = next((i for i, s in enumerate(lista) if s.endswith(time)), 0)
    escolha = st.selectbox("Jogador (do time ou adversário, dentro do recorte)", lista, index=padrao)
    nome = escolha.split(" · ")[0]
    perfil = an.perfil_jogador(ev, nome)
    col_a, col_b = st.columns([1, 2])
    with col_a:
        tabela(pd.DataFrame({"Indicador": list(perfil), "Valor": [str(v) for v in perfil.values()]}))
    with col_b:
        mostrar(campo.mapa_calor(an.eventos_do_jogador(ev, nome), f"{nome}: onde participa do jogo"))

# ------------------------------------------------------------------ IA
with abas[6]:
    st.subheader("Relatório para a comissão técnica")
    st.caption("A IA recebe apenas os números calculados acima (não os eventos brutos) e é instruída a citar "
               "o dado que sustenta cada afirmação e a dizer quando os dados não respondem.")
    chave = chave_api()
    if not chave:
        st.info("Informe uma chave da API da Anthropic na barra lateral para gerar o relatório e fazer perguntas. "
                "Sem a chave, os destaques automáticos da Visão geral continuam disponíveis.")
    else:
        if st.button("Gerar relatório do recorte", type="primary"):
            st.write_stream(ia.transmitir(fatos, chave=chave))

        st.divider()
        st.markdown("**Pergunte ao analista**")
        exemplos = ["Por onde estamos tomando gol nos últimos jogos?",
                    "Quem está perdendo bolas perigosas no nosso campo?",
                    "Por que criamos tanto pela esquerda e convertemos pouco pela direita?"]
        st.caption("Exemplos: " + " · ".join(exemplos))
        if pergunta := st.chat_input("Escreva sua pergunta"):
            with st.chat_message("user"):
                st.write(pergunta)
            with st.chat_message("assistant"):
                st.write_stream(ia.transmitir(fatos, pedido=pergunta, chave=chave))

    with st.expander("Ver o pacote de fatos enviado à IA"):
        st.json(fatos, expanded=False)
