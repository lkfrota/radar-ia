# radar-ia — contexto para sessões futuras

Digest diário de novidades em IA, filtrado pelo perfil do Lincoln. Código aqui; páginas publicadas em
https://lkfrota.github.io/radar-ia/ (GitHub Pages, pasta `docs/`). Rodada diária: `.github/workflows/diario.yml`.
Visão geral e decisões da conversa de criação (2026-10-29 a 2026-11-01) resumidas abaixo.

## Como funciona
coletar (`src/coletar.py`) → triagem em lote (`pontuar.py`) → seleção por cotas e redação (`montar.py`)
→ HTML (`templates/`, `main.py`). Reações do usuário viram arquivos em `feedback/` (gravados pela página
via token no navegador) e são aplicadas na rodada seguinte por `pesos.py`. `RADAR_FAKE=1` roda sem chave.
Estado em `estado/` (vistos, pendentes, pesos). Perfil e fontes editáveis em `config/` ou na página Configurar.

## Fatos não óbvios (não redescobrir)
- Gemini grátis: **20 chamadas/dia por modelo**. Triagem e redação usam o modelo lite; Flash completo deu 504/503.
- **503 "alta demanda" do Gemini pode durar dias** (11 e 12/11/2026: duas rodadas seguidas abortaram na triagem, página parada em 10/11).
  Desde 2026-11-13: `modelo.gerar_json` cai para `ALTERNATIVOS` (env `GEMINI_ALTERNATIVOS`, padrão `gemini-flash-latest`) depois de 3 tentativas;
  se a triagem ainda assim falhar, os itens ficam sem nota para a rodada seguinte e a página mostra o aviso, em vez de abortar. Redação sem
  modelo cai no texto original (reserva). Rodada "success" pode, portanto, sair degradada: ver o aviso no topo da página.
- **Repetição automática (desde 2026-11-24):** `diario.yml` é acionado às 9:17, 15:17 e 21:17 UTC com `--se-preciso`;
  `estado/rodada.json` (dia UTC, triagem_ok, tentativa) faz os acionamentos seguintes pularem se a triagem do dia deu certo,
  até 3 tentativas. "Deu certo" = pontuou ao menos metade do coletado (desde 2026-12-01; antes bastava
  pontuar algo, e em 25/11 um lote de 40 caiu sem repetição). Rodada manual: `forcar` ignora a checagem; `simular_falha_triagem` usa modelo inexistente (teste sem cota).
  Motivo: 503 do Gemini piorou desde 13/11 e derrubou a triagem em 23 e 24/11. O usuário recusou uma sonda de horário de pico.
- **Item triado não volta (desde 2026-12-01):** `estado/avaliados.json` guarda as URLs pontuadas e não escolhidas (30 dias;
  zera se `config/perfil.json` mudar). Antes, `vistos` só tinha os escolhidos e o resto era triado de novo todo dia, com nota
  variando. Decisão do usuário: renovação rápida — item não escolhido fica decidido; se o assunto pegar, volta por outra fonte
  (outra URL). Na repetição do dia, só o lote que falhou volta à triagem.
- Leitura de vídeo pelo Gemini é lenta e instável: no máximo 1 por dia, 1 tentativa. Os demais usam a descrição do vídeo.
- **The Batch dá 403 nos servidores do GitHub** (IP de nuvem), em qualquer endereço. Funciona na máquina do usuário.
  Solução (2026-11-02): `local/coletar_batch.py` roda no computador dele (timer systemd às 13h — mudado de 6h em 2026-11-02 —, `local/instalar_timer.sh`,
  instalado pelo usuário) e grava `entradas/the-batch.json`, lido como fonte do tipo `arquivo`.
- x.ai/news: 403 (Cloudflare); fonte cadastrada como inativa.
- RSS do YouTube é instável; usa-se a página do canal + oEmbed + descrição.
- **YouTube devolve 429 à nuvem** (página "sorry" do Google) na descrição dos vídeos desde ~20/11/2026; somado ao 503 do
  Gemini, a página de 23/11 saiu só com itens sem texto. Canais desativados em 2026-11-24 (ver Decisões).
- Hacker News só entrega título e link: desde 2026-11-24 o coletor lê a página linkada (`_corpo`). Item sem texto não vai
  ao modelo (ele só escrevia "o conteúdo não foi lido"); sai marcado "só o título foi coletado".
- `testar-fontes.yml`: só coleta, sem Gemini e sem commit; roda em push fora do main que mude fontes/coletor, ou à mão.
- Cron do GitHub atrasa horas. O usuário disse (2026-11-01) que o horário não importa, só 1 rodada por dia.
- **O build do GitHub Pages falha sozinho de vez em quando** (4 vezes entre 03 e 07/11, em commits de reação, rodada, The Batch e
  `config/fontes.json`; sem mensagem de erro útil). O build seguinte costuma se recuperar; o dano real é quando o último build
  falha: a rodada fica "success" e a página, velha (04/11). Refazer à mão: `gh api -X POST repos/lkfrota/radar-ia/pages/builds`.
  Desde 2026-11-05 o `diario.yml` confere o build do commit da rodada e refaz até 3 vezes; se persistir, falha o job (e-mail do GitHub).
  Desde 2026-11-13, `refazer-pages.yml` cobre qualquer commit: quando o workflow "pages build and deployment" falha, pede novo build
  (até 3 por commit; depois falha o job e avisa por e-mail). **Nunca exercitado com falha real**: se uma falha chegar, conferir o log dele.
- O repositório é público (decisão do usuário): perfil e fontes ficam visíveis.

## Decisões do usuário
- 2026-11-24: trocar os canais do YouTube (sem apego; escolhidos por serem conhecidos) por fontes escritas com feed de
  texto completo, inglês sem problema. Critério: aderência ao perfil, não quantidade. Não refinar o perfil antes: metade
  do propósito é explorar novidades, e as reações ajustam temas e fontes. Entraram Simon Willison, One Useful Thing,
  Import AI, Latent Space, Hugging Face Blog, OpenAI News, Google AI Blog.
- 2026-11-01: sem link no site pessoal (`lkfrota/lincoln`); sem inscrição automática em newsletters.
- 2026-11-01: reações descritivas (quero mais / útil / já conhecia / fora do foco) no lugar de
  like/dislike/lido. Substitui a 1ª versão (👍/👎 + "lido"), que misturava tema e fonte.
- 2026-11-02: removido o botão "Fonte fraca" (julgar a fonte por um item é injusto). A fonte recebe só uma fração
  do sinal das outras reações (`pesos.py`, EFEITOS); sua qualidade emerge do acúmulo. Substitui a opção de 2026-11-01.
- 2026-11-03: reações viram "Quero mais disso" (`quero_mais`) / "Vejo futuro nisso" (`futuro`; "Útil" e "like" antigos são lidos
  como `futuro`) / "Já conhecia" / "Distante de mim" (`fora_foco`). Substitui a versão de 2026-11-01. Motivo: o objetivo das leituras é
  ter gancho com o trabalho dele (energia solar, consultoria IA/dados, manutenção) e acompanhar o cenário, não ter assunto nem se entreter.
  Mesma data: o critério de `aderencia` na triagem (`pontuar.py`) passou de "útil/atual para o perfil" a "gancho com o trabalho ou
  mudança de cenário". Mudança de método: notas anteriores a 2026-11-03 não são comparáveis com as posteriores.
- 2026-11-01: página com teto de 15 itens; sai o de menor nota para dar vez a novos.

## Próximo passo planejado
`PLANO_FASE2.md` — sugerir fontes novas por citação e sugerir remoção. Começar por volta de 2026-11-12 (data já vencida em 2026-11-13; nada feito ainda).

## Estado ao encerrar a sessão de criação (2026-11-02)
- **Verificado:** coleta de todas as fontes; rodadas reais na nuvem em 30/10, 31/10 e 01/11 terminaram bem; reações
  novas ("Útil") chegam ao repositório; timer local instalado e a coleta de teste do The Batch chegou ao GitHub.
- **Não verificado:** (1) a página nunca foi vista num navegador por mim (capturas de tela deram timeout; só HTML e
  sintaxe do `app.js` foram conferidos; o usuário a usa e não relatou defeito). (A primeira rodada com a versão final rodou
  bem em 03/11 e as seguintes até 08/11.)
- **Pendente de decisão do usuário:** mover o cron da nuvem (hoje 9:17 UTC, atrasa horas) para depois das 13h de Brasília
  (~16:30 UTC) para o artigo do The Batch chegar no mesmo dia; hoje chega com 1 dia de atraso. xAI: recomendei não coletar
  (403 também na máquina dele; cobertura indireta por HN/Anthropic/The Batch); ele não decidiu em contrário.
- **Pendências de método (não feitas):** (a) a triagem em `pontuar.py` é exatamente o caso "IA que só produz decisão"
  da lista de ferramentas em avaliação do CLAUDE.md global (Jev, ver `~/.claude/referencias/jev-typesafe.md`); a sessão
  de criação não levou isso ao usuário. Comparar exigiria conta de API (Haiku) que ele não tem. (b) `GEMINI_MODEL*` usam aliases
  `-latest` e a rodada não registra modelo nem versão do prompt: o método de maturidade (`~/.claude/referencias/maturidade-de-projetos-com-ia.md`)
  pede registrar isso desde o início; fixar os modelos e gravar modelo/prompt por rodada em `estado/`.
- **Próximo passo:** `PLANO_FASE2.md` por volta de 2026-11-12 (o usuário dispensou lembrete: ele abre sessão aqui).
