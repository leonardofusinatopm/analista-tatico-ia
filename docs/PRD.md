# PRD: Analista Tático IA

**Autor:** Leonardo Fusinato · **Status:** Fase 1 em construção · **Última revisão:** dezembro de 2026

## 1. Problema

Depois de cada jogo, a comissão técnica precisa responder rápido a perguntas como:

- Por onde estamos sofrendo gols?
- Onde perdemos a bola, e quanto isso nos custa?
- Por que dominamos a posse mas não transformamos isso em gols?
- Como o nosso time e o adversário se posicionaram?

Em clubes grandes, um departamento de análise com vários profissionais responde a isso. Na maioria dos clubes (série B a D, base, futebol feminino) a resposta depende de uma ou duas pessoas montando planilhas e cortando vídeo madrugada adentro. O dado existe, mas não chega ao treinador em forma de **decisão** a tempo do próximo treino.

## 2. Usuários

| Persona | Contexto | O que precisa |
|---|---|---|
| **Treinador** (principal) | Pouco tempo, pensa em treino e escalação | Os 3 a 5 achados que mudam o treino da semana, em linguagem de futebol |
| **Analista de desempenho** | Opera a ferramenta, prepara as reuniões | Filtrar jogos, conferir números, exportar mapas para a apresentação |
| **Auxiliar técnico** | Foca em um setor (defesa, bola parada) | Detalhe de um tipo de lance ou de um jogador |

## 3. Hipóteses

1. Um relatório que **cita o número por trás de cada afirmação** gera mais confiança do que um painel com dezenas de gráficos.
2. A maior parte do valor está em poucas perguntas recorrentes (gols sofridos, perdas, construção). Começar por elas cobre a necessidade principal.
3. A IA generativa é útil para **explicar e priorizar**, não para calcular. Os cálculos ficam no código; o modelo só recebe fatos já calculados.

## 4. Escopo da Fase 1 (este repositório)

**Dentro:**
- Recorte de jogos: temporada inteira, últimos N jogos ou jogos escolhidos.
- Gols sofridos: origem da jogada, zona da finalização, tipo de assistência, corredor e se a jogada nasceu de uma perda de bola nossa.
- Chances desperdiçadas: chances claras (xG configurável) e eficiência de finalização por jogador.
- Perdas de bola: mapa em 9 zonas, quantas viraram finalização ou gol do adversário, e quem perde mais no próprio campo.
- Construção: por qual corredor entramos no terço final e quanto cada corredor converte em finalização e xG.
- Posicionamento médio dos dois times por jogo e perfil de qualquer jogador (nosso ou adversário).
- Relatório escrito por IA e perguntas em linguagem natural, sempre ancorados no "pacote de fatos".

**Fora (por ora):**
- Upload e processamento de vídeo (Fase 2).
- Identificação de jogadores no vídeo e jogos completos (Fase 3).
- Scouting e recrutamento (produto separado, no roadmap).
- Dados ao vivo e ligas sem dados abertos.

## 5. Decisões de produto

| Decisão | Alternativa descartada | Por quê |
|---|---|---|
| Começar com dados de eventos abertos (StatsBomb) | Começar pelo vídeo | Prova o valor da análise sem depender da parte mais arriscada; o vídeo entra depois alimentando o mesmo formato de dados |
| A IA recebe só fatos calculados (JSON) | Mandar os eventos brutos para o modelo | Números verificáveis, menos alucinação, custo menor e resposta mais rápida |
| Destaques automáticos por regras, sem IA | Exigir chave de API para tudo | O app é útil sem custo de API; a IA é uma camada a mais, não uma dependência |
| Paleta validada para daltonismo e legenda em todo mapa | Cores livres | Treinadores e analistas daltônicos também precisam ler o mapa |
| Leverkusen 2023/24 como base de demonstração | Escolher uma liga sem dados completos | É a única temporada aberta com todos os jogos de um mesmo time, o que permite análise de temporada e de "últimos jogos" |

## 6. Métricas de sucesso

Num piloto com uma comissão técnica real, mediríamos:

- **Tempo até o relatório pós-jogo:** de horas para menos de 15 minutos.
- **Adoção:** o relatório é usado na reunião semanal em pelo menos 3 de 4 semanas.
- **Confiança:** % de afirmações do relatório que o analista confere e concorda (meta: acima de 90%).
- **Impacto:** pelo menos 1 ajuste de treino por semana originado de um achado da ferramenta.

## 7. Riscos e limitações

- **Dados abertos são um recorte.** Cobrem competições selecionadas e temporadas passadas. Num produto real, os dados viriam de um fornecedor licenciado ou do processamento de vídeo do próprio clube.
- **Dados de eventos não mostram quem estava sem a bola.** Posicionamento sem bola, linha defensiva e compactação exigem dados de rastreamento (Fase 2).
- **Atribuição de culpa.** "Quem perdeu a bola" não conta toda a história (opções de passe, pressão). O relatório é instruído a separar fato de hipótese e a recomendar a confirmação em vídeo.
- **Definições importam.** "Perda de bola" e "corredor" seguem definições explícitas, documentadas no app e no pacote de fatos.

## 8. Roadmap

| Fase | Entrega | Pergunta que responde |
|---|---|---|
| **1. Dados abertos + IA** (atual) | Painel de análise e relatório com IA | A análise e o formato de relatório geram valor para o treinador? |
| **2. Clipes de vídeo** | Upload de um lance curto, visão "de cima" com detecção de jogadores e separação de times | Conseguimos gerar posicionamento a partir do vídeo do próprio clube? |
| **3. Jogo completo** | Processamento de jogos inteiros, identificação de jogadores e eventos | Dá para substituir o fornecedor de dados em clubes sem orçamento? |
| **Produto 2: Scouting** | Necessidade do clube → perfil de métricas → ranking de jogadores | Como contratar com base no que o time precisa? |
