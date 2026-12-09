# Clark — Vision

> Fonte única de verdade de produto e estratégia. Este documento substitui os antigos docs de produto dispersos (`CLARK_VISION.md`, `produto.md`, `product.md`, `estratégia.md`, `hyperliquid-decisao.md`, `features/onboarding-dois-fluxos.md`). A documentação técnica continua em `README.md`, `source/*/readme.md` e `docs/decisoes/`.

## 1. O que é o Clark

Clark é uma ferramenta de automação de compra e venda de Bitcoin (BTC) para quem quer proteger o dinheiro do real falido e lucrar em dólar, sem precisar ser trader.

O Brasil tem uma moeda fraca que perde valor o tempo todo. Clark não vende retorno financeiro nem promete enriquecimento. Vende prosperidade e esperança: a possibilidade de sair do real, fechar posições em BTC atrelado ao dólar e acumular patrimônio em uma moeda forte.

O usuário não precisa entender de Bitcoin, não precisa ser trader, não quer ser trader e não quer estudar trading. Ele ativa a automação, o Clark compra e vende, e ele acompanha.

## 2. Para quem é

Pessoas como o irmão do fundador:

- Não entendem de Bitcoin.
- Não são traders e não querem ser.
- Não querem estudar análise técnica, indicadores ou estratégias.
- Não sabem usar carteira, API key ou exchange.
- Entendem que o real é uma moeda fraca e falida, querem fugir dela e acumular BTC atrelado ao dólar.
- Homens e mulheres, +18, com acesso a PIX.

Simplicidade é o diferencial: sem grids complicados, sem backtest, sem indicadores, sem jargão. Qualquer pessoa consegue configurar.

## 3. Proposta de valor

**Ativar. Comprar e vender. Acompanhar.**
- **Sem custódia do Clark:** o Clark nunca tem custódia. Na BloFin (a escolhida) os fundos ficam na exchange, como em qualquer corretora.
- **Sem KYC:** o Clark não pede verificação de identidade. O pagamento da mensalidade via PIX pede CPF, mas isso é do provedor de pagamento, não do Clark.
- **PIX:** pagamento mensal simples, sem cartão.
- **Transparência:** cada operação é explicada (por que comprou, por que vendeu, taxa, resultado líquido). O usuário sempre sabe o que executou, por que executou, quanto custou e quanto ganhou.
- **Controle:** o usuário pausa quando quiser.

## 4. Por que pagar R$59,90 por mês?

O assinante paga porque a assinatura mantém o capital em BTC, atrelado ao dólar, fora de uma moeda fraca e falida como o real.

- Preço padrão inicial: **R$59,90/mês**, mantido na beta até 100 usuários.
- Depois do teste inicial, tentar **R$99,90/mês ou mais**. Nunca descrever R$150 ou qualquer valor acima disso como preço alvo.
- Com cupom de afiliado: **10% de desconto** sobre o preço em vigor.
- **7 dias grátis**, one-shot por usuário, iniciado no `enable_automation`.
- **O Clark não promete retorno nem ganho acima da inflação.** Promete automatizar a estratégia com transparência, controle e visibilidade sobre o risco. Resultado passado não garante resultado futuro.

## 5. Estratégia
> Comprar e vender com lucro, mantendo caixa disponível para continuar operando mesmo em períodos de queda.

**O Clark opera em BTC, no contrato inverso (Coin-M) BTC-USD da BloFin, a 1x.** É o mais próximo de spot com a vantagem de **não ter o resíduo de lote**: o PnL é contínuo e o fechamento é exato. A valorização vem da diferença entre o preço médio de compra e o preço de venda, menos taxas e funding.

**Régua de operação (grid de 0,7%):**
- **Comprar**: a cada **0,7% de alta** sobre o **maior preço de entrada** das posições abertas e a cada **0,7% de queda** abaixo do 

**menor preço de entrada**. As referências são rederivadas da listagem de posições a cada consulta.
- **Vender**: a **+0,82% do preço de entrada** — **0,7% de lucro líquido + 0,12% de taxas**.
- **Alvo por ciclo**: **0,7% líquido** (taxas e funding já descontados).
- **Tamanho mínimo**: **1 contrato = US$1 de notional**, que a 1x custa **~0,000015 BTC (~R$5)** de margem.
- **Alavancagem**: **1x** — liquidação só com **~50% de queda** do preço de abertura.
- **Funding**: cobrado a cada **8h** pela exchange; **somado ao custo na hora da saída**.
- **Taxas**: **0,06% taker / 0,02% maker por lado**, mas **operamos a taker nos dois lados = 0,12% o round trip** — valor **já incorporado no alvo de venda**.
- **Posições**: **individuais** — cada operação é uma posição própria, com entrada e saída independentes.
- **Ativo**: **BTC** — margem e PnL em BTC. O notional é em USD, mas o resultado é em BTC.

**Alavancagem (a regra de sobrevivência):**
- **O padrão é 1x — a resposta mais conservadora possível.** A liquidação só ocorre com **~50% de queda** do preço de abertura.
- **Limite máximo: 5x. Nada além disso.**
- **Por quê:** o objetivo é **sobrevivência** — não queremos que o usuário perca valor. Em 5x a liquidação ocorre com **~−17% de queda**, ou seja, uma correção comum de BTC **zera a posição**. Exemplo real (em anexo, `btc_usd` inverse perp): 13 compras a **5x** entre 81.673 e 87.263 — a **5x estaria liquidada** com o preço em 64.632; a **2x** (liq ~56.400) e a **3x** (liq ~63.445) sobreviveriam.
- **1x sempre.** Alavancagem maior é uma escolha **explícita** do usuário, nunca o padrão do Clark.

**Por que Coin-M 1x e não spot:** no spot, a taxa da compra (em BTC) + o lote mínimo (0,00001) deixam sempre um resíduo invendável (a "poeira"). No perp inverso a 1x, o PnL é **contínuo** — o fechamento é exato e **não sobra poeira**. É o "melhor dos dois mundos": comportamento de spot (1x, liquidação só com ~50% de queda) sem o resíduo de lote.

**Saída (lucro líquido):** alvo de **0,7% líquido**, vendendo a **+0,82% do preço de entrada** — as taxas de **0,12%** (taker nos dois lados) já estão embutidas nesse alvo. O **funding** acumulado (cobrado a cada 8h) também é somado ao custo na hora da saída. O Clark mostra o resultado líquido já com tudo isso.

> **Decisão do fundador (15/11/2026):** operar **BTC Coin-M (BTC-USD) na BloFin, a 1x, posições individuais**. Substitui o spot (que tinha o resíduo de lote). Sem USDT/USDC na operação — margem e PnL em BTC.

Princípios:

1. **Manter caixa disponível** para continuar comprando e vendendo.
2. **Dividir o capital em várias operações pequenas** — muitas operações pequenas são preferíveis a poucas grandes.
3. **Alavancagem mínima (1x)** — o mais próximo de spot. Liquidação só com ~50% de queda.
4. **Limitar a perda de cada operação** — nenhuma operação pode comprometer o sistema.
5. **Nunca concentrar compras na mesma faixa de preço.**

Regras de capital:

- `usd_por_operacao = capital_total_usd / numero_de_operacoes_desejado`
- `btc_por_operacao = usd_por_operacao / preco_do_btc`
- Nunca comprometer todo o capital em uma operação (ex.: 10 operações → ~10% do capital cada).
- Operações próximas da máxima histórica são permitidas, desde que limitadas.

Filosofia: o sistema não precisa acertar todas as operações. Perdas pequenas e controladas, muitas operações, caixa disponível, alavancagem mínima (1x) e diversificação de preço.

## 6. Exchanges Mapeadas

### A escolhida: BloFin

- **Fundação:** **setembro de 2019**, por **Matt** — fundador também da **TokenInsight** (março de 2018). Sediada em Marshall Islands/Cayman.
- **Tipo:** CEX, **sem KYC** para operar (com ressalvas de reputação e risco de KYC pós-depósito — ver `diary.md`).
- **Contrato:** **BTC-USD (Coin-M, inverso)** — margem e PnL em **BTC**; notional em USD.
- **Mínimo:** **1 contrato = US$1 de notional**; a 1x a margem é **~0,000015 BTC (~R$5)**.
- **Alavancagem:** máx. 100x; **operamos a 1x** — a liquidação só ocorre com **~50% de queda**.
- **Taxas:** **0,06% taker / 0,02% maker por lado**.
- **Funding:** cobrado a cada **8h**; entra no custo da saída.
- **Posições:** **individuais** (cada operação é uma posição própria).
- **Por que ela:** sem KYC, margem mínima em BTC (acessível), **PnL contínuo (sem poeira)** e 1x com liquidação distante. É o "melhor dos dois mundos".

### As demais mapeadas (não escolhidas)

- **Hyperliquid** — perp/spot **non-custodial**; mínimo de **US$10** de notional.
- **GMX** — perp/spot (pool, Chainlink) non-custodial; mínimo **~US$2**; sem KYC.
- **dYdX** — perp non-custodial; mínimo **~US$8** (0,0001 BTC); sem KYC.
- **Lighter** — perp (order book ZK) non-custodial; mínimo **US$10**; **taxa 0%**; sem KYC.
- **Phemex** — coin-M, no-KYC entry.
- **BYDFi** — coin-M, no-KYC (saque até US$50k/dia).
- **Toobit** — no-KYC (Level 0).
- **Bitunix** — coin-M; **saque exige KYC**.
- **Descartadas por KYC obrigatório:** Bybit, Binance, OKX, Deribit, KuCoin, HTX, BingX, Bitget, Gate.io, MEXC, WOO X.
- **BitMEX** encerrou as operações em set/2026.
- **LNMarkets descontinuada** em 12/11/2026 por KYC obrigatório.
- **Hyperliquid removida** em 16/11/2026 por decisão do fundador — fora do produto até segunda ordem.

### Conexão

- **BloFin:** API key (fundos na exchange — o Clark nunca tem custódia).

## 7. Monetização e pagamentos

- Assinatura mensal: **R$59,90** (oferta beta, mantida até 100 usuários). Com cupom de afiliado: **10% de desconto** sobre o preço em vigor.
- Depois do teste inicial, tentar **R$99,90/mês ou mais**.
- Fluxo de caixa de lançamento: cliente paga **R$53,91** com o cupom de afiliado (10% de desconto sobre R$59,90). O Clark paga ao afiliado **R$13,48** (comissão Gold de 25% sobre o valor pago) em DEPIX. Clark líquido: **R$40,43** por usuário. A 100 usuários: Clark R$4.043; afiliado Gold R$1.348.
- Comissão sobre o valor pago (R$53,91), não sobre o preço cheio. Bronze 10% → R$5,39; Prata 15% → R$8,09; Gold 25% → R$13,48 (mesma base de R$53,91).
- Pagamento em **PIX** via DeflowExchange. O provedor do PIX pede CPF; isso não é KYC do Clark.
- **Decisão de meio de pagamento:** manter o fluxo de pagamento **somente com PIX** e não usar Lightning por enquanto. Isso porque o PIX é o principal meio de pagamento do Brasil. Não faz sentido adicionar carga cognitiva para o usuário ou poluir o checkout com métodos de pagamento que podem ser mais complicados.
- **Trial de 7 dias**, one-shot por usuário, iniciado no `enable_automation`.
- **Afiliados:** comissão progressiva 10/15/25% (Bronze/Prata/Ouro, por número de usuários pagantes no canal do afiliado). Doses: **abaixo de 15 usuários = Bronze**; de **15 a 24 = Prata**; **25 ou mais = Ouro**. Paga em **DEPIX via Liquid Network** (carteira LQ1). Liberação 7 dias após confirmação do pagamento.
- Nunca descrever o repasse como 'BTC via Liquid Network' ou 'Lightning': é **DEPIX via Liquid Network**.

## 8. Landing e distribuição

**Landing:** responde quatro objeções do visitante antes de pedir qualquer cadastro:
1. **Isso é para mim?** Sim, se você entende que o real é uma moeda fraca e falida, quer fugir dela e quer acumular BTC atrelado ao dólar sem precisar ser trader.
2. **O que é isso?** Uma automação que compra e vende Bitcoin por você, a 1x, na BloFin, sem custódia do Clark.
3. **O que resolve?** Tira seu dinheiro do real e coloca para trabalhar em dólar, com cada operação explicada (o que foi executado, por que, quanto custou e quanto ganhou).
4. **Posso confiar?** Segurança e confiabilidade são pilares core: sem custódia do Clark (os fundos ficam na exchange do usuário), sem KYC no Clark, transparência total de cada operação e controle total para pausar quando quiser.
**Canais:** TikTok, Twitter/X e YouTube direcionam o tráfego para o onboarding. Sem detalhamento tático, orçamentos ou critérios de corte nesta seção.

## 9. Prova social

Decisão do fundador: usar claims de automações ativas, volume de operações e resultados acumulados como ativo de conversão, **independentemente de serem verificáveis**, para gerar o sentimento de usabilidade e converter vendas.

> **Risco registrado:** esse posicionamento pode ser questionado por usuários, plataformas e reguladores (CVM/consumo). O fundador está ciente do risco e decide mantê-lo.

## 10. Escopo

**Dentro:**

- Automação de compra/venda por faixas de preço, 24/7.
- Sem KYC e PIX; **BTC Coin-M (perp inverso) a 1x na BloFin**; sem custódia do Clark.
- Trial, assinatura, afiliados.
- Dashboard com transparência (resultado líquido, por operação).
- Notificações (Telegram).
- Tutoriais (escritos e vídeos).

**Fora:**

- Backtest / simulação.
- Indicadores técnicos.
- Proteções complexas (SL avançado, take profit avançado).
- Pares, copy-trading, marketplace de estratégias.
- Novos segmentos além do público leigo brasileiro.

## 11. Linguagem e terminologia

O Clark é para leigos, mas a operação usa termos técnicos que **não podem ser escondidos** — eles precisam aparecer e ser explicados.

- **Fee / taxa:** custo cobrado pela exchange (**0,06% taker / 0,02% maker por lado** no perp). Explicar em uma frase.
- **Preço médio:** a média ponderada das compras. Explicar em uma frase.
- **Funding:** taxa cobrada a cada 8h enquanto a posição está aberta; entra no custo da saída. Explicar em uma frase.
- **API key:** a chave que conecta o Clark à exchange. Explicar o que é e que os fundos ficam na exchange do usuário.
- **Sem custódia:** o Clark nunca tem custódia; na BloFin os fundos ficam na exchange. **Crucial** — é o principal argumento de confiança.
- Regra: nenhum termo técnico aparece sem uma explicação curta, em linguagem de leigo, no mesmo contexto.
- O que **não pode aparecer** para o leigo sem explicação: spread, preço médio, fee, API key.

## 12. Exibição de valores

- O usuário vê o patrimônio e o resultado **em reais (R$)** como referência principal — é a moeda que ele entende.
- Ao lado, mostra **o ativo em BTC** e o **valor em USD** — é o que ele está acumulando.
- **BTC** é a unidade de operação (margem, PnL, preço médio).
- A mensagem é: o dinheiro está em BTC, fora do real; o real é só a referência de quanto vale.

## 13. Tutoriais

O ICP não sabe usar carteira, API key ou exchange. O tutorial é o que torna o produto possível para ele.

**Tutoriais obrigatórios (escrito + vídeo curto):**

1. O caminho do dinheiro: BRL → Depix → SWAP → SideShift → BloFin.
2. Criando a API key na exchange (o que é, permissões, o que **não** fazer).
3. Conectando a exchange ao Clark (na BloFin os fundos ficam na exchange).
4. Ativando a automação (configurar, revisar risco, ativar).
5. Configurando o Telegram.
6. Entendendo o dashboard (resultado líquido, taxas, preço médio).
7. Segurança e risco (como pausar, o que pode dar errado, risco de preço).

**Formato:**

- **Escrito** (passo a passo com prints) é a base, no app e no onboarding. É o ativo durável e o que o usuário consulta quando travar.
- **Vídeo curto** (com roteiro, gerado por IA) é o formato de aquisição, para o TikTok/YouTube. Aponta para o tutorial escrito.
- O tutorial escrito cobre o Fluxo B do onboarding (§14).

## 14. Onboarding — página de venda

O onboarding é uma página de venda, não um manual de instruções. Seu trabalho é converter: problema → solução, problema → esperança, moeda fraca → lucrar em dólar. Deixar claro que é simples de configurar e que qualquer pessoa consegue. Estabelecer confiança com o visitante antes de pedir o cadastro e o pagamento. A implementação do onboarding como página de venda (copy, fluxo de conversão, integração com pagamento) é tarefa de implementação e vai para o `diary.md`.

## 15. Status e prioridades

- Em desenvolvimento, beta local, **sem usuários pagantes**.
- **Preço de lançamento (beta):** **R$59,90/mês**, mantido até 100 usuários. Versão definitiva só decide depois do teste.
- Refactor em andamento: `websockets/` → `automation/` + `strategy/`.
- **Bugs que bloqueiam receita:**
  1. Pagante é desligado quando o trial expira (`is_trial_expired` não verifica invoice paga).
  2. Confirmação de PIX não fecha o loop: sem webhook da Deflow, sem consumer de `Channel.INVOICE`, `get_payment_status` é stub.
- **Validação:** divulgar no TikTok e validar na prática; testar divulgação pré-lançamento para medir resposta antes de investir mais.

## 16. Métricas — requisitos de produto

Métricas são requisito de produto, não complemento. Métricas obrigatórias:

- **Cadastro:** número de usuários cadastrados.
- **Ativação de automação:** usuários que ativaram a automação após o cadastro.
- **Trials de 7 dias ativos:** trials iniciados no `enable_automation` e ainda dentro do período de sete dias.
- **Automações com erro:** automações que falharam na execução.
- **Métrica de erro:** taxa de erro das automações (erros divididos pelo total de execuções).

A implementação da instrumentação e dos dashboards é tarefa de implementação e vai para o `diary.md`.

## 17. Confiança e transparência

O usuário precisa saber, para cada operação executada pelo Clark: que executou, por que executou, quanto custou e quanto ganhou. Cada operação é exibida com resultado líquido, taxas e preço médio. Os valores são mostrados em reais (R$) como referência principal, ao lado do ativo em BTC e do valor em USD.

## 18. Legal e compliance

- Termos de uso.
- Política de privacidade.
- Página de excluir conta, com métrica associada (exclusões de conta rastreadas como produto).
- Consentimento explícito no onboarding: checkbox **não pré-selecionado** para termos de uso e coleta de dados.

## 19. Referências técnicas

- `README.md` — arquitetura e engenharia.
- `diary.md` — backlog e prioridades do projeto.
- `source/*/readme.md` — documentação dos módulos.
- `docs/decisoes/*.md` — ADRs de engenharia.
