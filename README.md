# ⚽ Analista Tático IA
**🔗 [Abrir o app ao vivo](https://tactical-coach-ai.streamlit.app/)**: funciona direto no navegador, sem instalar nada.

> **Do dado à decisão do treinador.** Uma ferramenta que analisa uma temporada ou os últimos jogos de um time e responde, com números, às perguntas da comissão técnica: por onde sofremos gols, onde perdemos a bola, por que não convertemos posse em gol e como os jogadores se posicionam. Uma camada de IA escreve o relatório e responde a perguntas em linguagem natural, sempre citando o dado que sustenta cada afirmação.

*English summary: an AI-assisted match analysis tool for football coaching staff. It turns open event data (StatsBomb) into the answers a coach needs (goals conceded, turnovers, chance creation, positioning) and uses Claude to write a data-grounded report. Built as a product-management portfolio project: see the [PRD](docs/PRD.md).*

---

## Por que este projeto existe

Sou Product Manager e estou construindo produtos de IA de ponta a ponta. Este projeto mostra o processo completo: **problema → usuário → hipóteses → escopo → solução → métricas → roadmap**, com código funcionando.

O problema: em grande parte dos clubes, a análise pós-jogo depende de poucas pessoas e chega tarde demais ao treinador. Os detalhes estão no **[PRD completo](docs/PRD.md)**.

## O que a ferramenta faz (Fase 1)

| Pergunta do treinador | O que o app mostra |
|---|---|
| Por onde estamos tomando gol? | Mapa dos gols sofridos com o passe anterior, a origem da jogada (escanteio, falta, contra-ataque...), o tipo de assistência e se o gol nasceu de uma perda de bola nossa |
| Onde perdemos a bola? | Perdas em 9 zonas do campo, quantas viraram finalização ou gol do adversário e quem mais perde no próprio campo |
| Por que não fizemos mais gols? | Chances claras desperdiçadas e eficiência de finalização por jogador (gols − xG) |
| Por onde construímos melhor? | Entradas no terço final por corredor e quanto cada corredor converte em finalização |
| Como os times se posicionaram? | Posição média dos dois times em cada jogo e perfil de qualquer jogador, nosso ou adversário |
| "Me explica isso como se fosse a reunião de segunda" | Relatório escrito por IA e campo de perguntas livres |

### Exemplos de achados (Bayer Leverkusen, Bundesliga 2023/24)

Mesmo o campeão invicto tinha pontos a corrigir:

- **14 dos 24 gols sofridos** saíram de jogadas iniciadas em bola parada, e **8** foram de cabeça.
- **10 gols sofridos** vieram logo depois de uma perda de bola do próprio Leverkusen.
- **28 chances claras** (xG ≥ 0,3) foram desperdiçadas, somando 11,4 de xG.
- O **corredor central** foi o mais eficiente: 35% das posses que entraram no terço final por ali viraram finalização, contra cerca de 26% pelos lados.

| Gols sofridos | Onde perdemos a bola | Construção por corredor |
|---|---|---|
| ![Gols sofridos](docs/img/gols-sofridos.svg) | ![Perdas de bola](docs/img/perdas.svg) | ![Corredores](docs/img/corredores.svg) |

## Como a IA é usada (e por que assim)

```
Eventos StatsBomb ──► análises em Python ──► "pacote de fatos" (JSON) ──► Claude ──► relatório / respostas
     (brutos)          (cálculo exato)        (verificável no app)        (explica e prioriza)
```

- **O modelo não calcula nada.** Ele recebe só os números que o app já calculou. Assim, cada frase do relatório pode ser conferida nas abas do app.
- **Instruções de honestidade:** citar o número de cada afirmação, separar fato de hipótese e dizer quando os dados não respondem (por exemplo, posicionamento sem bola exige dados de rastreamento).
- **Funciona sem IA:** os destaques automáticos da Visão geral são gerados por regras, sem chave de API.
- **Transparência:** o app mostra o pacote de fatos exato que foi enviado ao modelo.

## Como rodar

```bash
git clone https://github.com/leonardofusinatopm/analista-tatico-ia.git
cd analista-tatico-ia
pip install -r requirements.txt
streamlit run app.py
```

Na primeira execução, o app baixa os dados abertos da StatsBomb (cerca de 1 minuto) e guarda um cache local.

Para o relatório com IA, informe uma chave da API da Anthropic na barra lateral ou crie `.streamlit/secrets.toml` com:

```toml
ANTHROPIC_API_KEY = "sua-chave"
```

## Estrutura

```
app.py                  Interface (Streamlit)
analista/dados.py       Download e cache dos dados abertos
analista/analises.py    Todas as análises táticas (gols sofridos, perdas, construção, jogadores)
analista/campo.py       Mapas de campo (mplsoccer), com paleta validada para daltonismo
analista/ia.py          Pacote de fatos, prompts e chamada ao Claude
docs/PRD.md             Documento de produto
```

## Roadmap

- [x] **Fase 1:** dados abertos, análises táticas e relatório com IA
- [ ] **Fase 2:** upload de clipes de vídeo do clube → detecção de jogadores → visão "de cima" do lance
- [ ] **Fase 3:** jogos completos e identificação de jogadores no vídeo
- [ ] **Produto 2:** scouting e recrutamento com base na necessidade do clube

## Dados e créditos

Dados: [Hudl StatsBomb Open Data](https://github.com/statsbomb/open-data), usados conforme os termos de uso da StatsBomb para dados abertos. Os dados não são redistribuídos neste repositório: são baixados diretamente da fonte. Mapas feitos com [mplsoccer](https://github.com/andrewRowlinson/mplsoccer).

---

Feito por **Leonardo Fusinato**, Product Manager de IA.
