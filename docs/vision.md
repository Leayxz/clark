# Clark — Vision

Fonte única de verdade de produto e estratégia. Este documento substitui os antigos docs de produto dispersos. Toda documentação relevante para o Clark está em docs/ e no readme.md na raiz do projeto.

## O que é o Clark

Clark é uma ferramenta de automação de compra e venda de Bitcoin (BTC) para quem quer proteger o dinheiro do real falido e lucrar em dólar, sem precisar ser trader. O Brasil tem uma moeda fraca que perde valor o tempo todo. Clark não vende retorno financeiro nem promete enriquecimento. Vende prosperidade e esperança: a possibilidade de sair do real, fechar posições em BTC atrelado ao dólar e acumular patrimônio em uma moeda forte.

O usuário não precisa entender de Bitcoin, não precisa ser trader, não quer ser trader e não quer estudar trading. Ele ativa a automação, o Clark compra e vende, e ele acompanha. Simplicidade é o diferencial: sem grids complicados, sem backtest, sem indicadores, sem jargão. Qualquer pessoa consegue configurar.

## Para quem é

O Clark é feito para pessoas como o irmão do fundador: homens e mulheres, maiores de 18 anos, com acesso a PIX, que não entendem de Bitcoin, não são traders e não querem ser, não querem estudar análise técnica, indicadores ou estratégias, e não sabem usar carteira, API key ou exchange. Eles entendem que o real é uma moeda fraca e falida, querem fugir dela e acumular BTC atrelado ao dólar. Simplicidade é o diferencial do Clark: sem grids complicados, sem backtest, sem indicadores, sem jargão. Qualquer pessoa consegue configurar.

## Proposta de valor

Ativar. Comprar e vender. Acompanhar. O Clark nunca tem custódia dos fundos do usuário: na BloFin, a exchange escolhida, os fundos ficam na exchange do usuário, como em qualquer corretora. O Clark não pede verificação de identidade. O pagamento da mensalidade via PIX pede CPF, mas isso é do provedor de pagamento, não do Clark. O pagamento é mensal, simples, sem cartão. Cada operação é explicada: por que comprou, por que vendeu, taxa, resultado líquido. O usuário sempre sabe o que executou, por que executou, quanto custou e quanto ganhou. O usuário controla a automação e pode pausar quando quiser.

## Por que pagar R$59,90 por mês?

O assinante paga porque a assinatura mantém o capital em BTC, atrelado ao dólar, fora de uma moeda fraca e falida como o real. O preço padrão inicial é R$59,90 por mês, mantido na beta até 100 usuários. Esse valor é o benefício fundador: preço travado enquanto o usuário estiver ativo. Se o usuário ficar 60 dias (2 meses completos) sem um pagamento confirmado, perde o benefício e a vaga passa para o próximo usuário que realizar um pagamento. Depois dos 100 usuários, o preço passa para R$99,90 por mês ou mais. Com cupom de afiliado, o desconto é de 10% sobre o preço em vigor. Há 7 dias grátis, one-shot por usuário, iniciado no enable_automation. O Clark não promete retorno nem ganho acima da inflação. Promete automatizar a estratégia com transparência, controle e visibilidade sobre o risco. Resultado passado não garante resultado futuro.

## Estratégia

O Clark compra e vende com lucro, mantendo caixa disponível para continuar operando mesmo em períodos de queda. O Clark opera em BTC, no contrato inverso (Coin-M) BTC-USD da BloFin, a 1x de alavancagem. É o mais próximo de spot com a vantagem de não ter o resíduo de lote: o PnL é contínuo e o fechamento é exato. A valorização vem da diferença entre o preço médio de compra e o preço de venda, menos taxas e funding.

A régua de operação é um grid de 0,7%. Comprar a cada 0,7% de alta sobre o maior preço de entrada das posições abertas e a cada 0,7% de queda abaixo do menor preço de entrada. As referências são rederivadas da listagem de posições a cada consulta. Vender a +0,82% do preço de entrada, correspondente a 0,7% de lucro líquido mais 0,12% de taxas. O alvo por ciclo é 0,7% líquido, com taxas e funding já descontados. O tamanho mínimo é 1 contrato, equivalente a US$1 de notional, que a 1x custa cerca de 0,000015 BTC, aproximadamente R$5, de margem. A alavancagem é 1x, com liquidação só em torno de 50% de queda do preço de abertura. O funding é cobrado a cada 8h pela exchange e é somado ao custo na hora da saída. As taxas são 0,06% taker e 0,02% maker por lado, mas o Clark opera a taker nos dois lados, totalizando 0,12% o round trip, valor já incorporado no alvo de venda. As posições são individuais: cada operação é uma posição própria, com entrada e saída independentes. O ativo é BTC, com margem e PnL em BTC. O notional é em USD, mas o resultado é em BTC.

A alavancagem é a regra de sobrevivência. O padrão é 1x, a resposta mais conservadora possível. A liquidação só ocorre com cerca de 50% de queda do preço de abertura. O limite máximo é 5x, nada além disso. O objetivo é sobrevivência: o Clark não quer que o usuário perca valor. Em 5x a liquidação ocorre com cerca de 17% de queda, ou seja, uma correção comum de BTC zera a posição. Um exemplo real, em btc_usd inverse perp, mostra 13 compras a 5x entre 81.673 e 87.263: a 5x estaria liquidada com o preço em 64.632, enquanto a 2x (liquidação em torno de 56.400) e a 3x (liquidação em torno de 63.445) sobreviveriam. 1x sempre. Alavancagem maior é uma escolha explícita do usuário, nunca o padrão do Clark.

O Clark escolhe Coin-M 1x e não spot porque no spot a taxa da compra em BTC mais o lote mínimo de 0,00001 deixam sempre um resíduo invendável, a chamada poeira. No perp inverso a 1x, o PnL é contínuo, o fechamento é exato e não sobra poeira. É o melhor dos dois mundos: comportamento de spot, com 1x de alavancagem e liquidação só em torno de 50% de queda, sem o resíduo de lote.

Na saída, com lucro líquido, o alvo é 0,7% líquido, vendendo a +0,82% do preço de entrada. As taxas de 0,12%, taker nos dois lados, já estão embutidas nesse alvo. O funding acumulado, cobrado a cada 8h, também é somado ao custo na hora da saída. O Clark mostra o resultado líquido já com tudo isso.

Decisão do fundador, em 15 de novembro de 2026: operar BTC Coin-M (BTC-USD) na BloFin, a 1x, posições individuais. Substitui o spot, que tinha o resíduo de lote. Sem USDT ou USDC na operação: margem e PnL em BTC.

Os princípios são: manter caixa disponível para continuar comprando e vendendo; dividir o capital em várias operações pequenas, pois muitas operações pequenas são preferíveis a poucas grandes; alavancagem mínima, 1x, o mais próximo de spot, com liquidação só em torno de 50% de queda; limitar a perda de cada operação, de modo que nenhuma operação comprometa o sistema; e nunca concentrar compras na mesma faixa de preço.

As regras de capital são: usd_por_operacao igual a capital_total_usd dividido pelo numero_de_operacoes_desejado; btc_por_operacao igual a usd_por_operacao dividido pelo preco_do_btc. Nunca comprometer todo o capital em uma operação, por exemplo 10 operações correspondem a cerca de 10% do capital cada. Operações próximas da máxima histórica são permitidas, desde que limitadas.

A filosofia é que o sistema não precisa acertar todas as operações. Perdas pequenas e controladas, muitas operações, caixa disponível, alavancagem mínima de 1x e diversificação de preço.

## Exchanges Mapeadas

A BloFin foi mapeada e inicialmente considerada como a exchange mais próxima do requisito ideal do Clark: fundada em setembro de 2019 por Matt, que também fundou a TokenInsight em março de 2018, e sediada em Marshall Islands e Cayman. É uma CEX, com KYC obrigatório para criação de API. O contrato é BTC-USD, Coin-M, inverso, com margem e PnL em BTC e notional em USD. O mínimo é 1 contrato, equivalente a US$1 de notional, e a 1x a margem é cerca de 0,000015 BTC, aproximadamente R$5. A alavancagem máxima é 100x, mas o Clark opera a 1x, com liquidação só em torno de 50% de queda. As taxas são 0,06% taker e 0,02% maker por lado, totalizando 0,12% o round trip. O funding é cobrado a cada 8h e entra no custo da saída. As posições são individuais, cada operação com margem própria e preço de liquidação próprio.

As demais exchanges foram mapeadas, mas não escolhidas. A LNMarkets opera BTC-USD Coin-M inverso, com margem e PnL em BTC, isolada separada, exige KYC obrigatório no onboarding, e tem taxas de 0,10% taker e 0,10% maker, ou seja, 0,20% o round trip, taxas muito altas para o modelo de grid de 0,7% do Clark. A BingX opera BTC-USD Coin-M inverso, com margem e PnL em BTC, isolada separada, exige KYC, e tem taxas de 0,05% taker e 0,02% maker, ou seja, 0,10% o round trip, as taxas mais baixas das três, mas o mínimo de margem é alto, 0,0021 BTC, inviável para o modelo de operações pequenas do Clark. A Hyperliquid é perp e spot non-custodial, com mínimo de US$10 de notional, mas não é coin-M, é USDT-margined. A GMX é perp e spot em pool com Chainlink, non-custodial, mínimo cerca de US$2, sem KYC, mas não é coin-M. A dYdX é perp non-custodial, mínimo cerca de US$8, ou 0,0001 BTC, sem KYC, mas não é coin-M. A Lighter é perp com order book ZK, non-custodial, mínimo de US$10, taxa de 0%, sem KYC, mas não é coin-M. A Phemex é coin-M, com entry sem KYC, mas houve limitações não confirmadas: não foi possível verificar isolated margin separada, entrada mínima nem taxas atualizadas, documentação inacessível no momento da investigação. A BYDFi é coin-M, sem KYC para saque até US$50k por dia, com taxas de 0,02% maker e 0,06% taker, ou seja, 0,12% o round trip, idêntico à BloFin, mas houve limitações não confirmadas: não foi possível verificar isolated margin separada nem entrada mínima, documentação inacessível no momento da investigação. A Toobit é sem KYC no Level 0, mas não é coin-M, apenas USDT-M perpetual confirmado, com BTCUSDT USDT Margined e ordem mínima de 0,0001 BTC. A Bitunix é coin-M, mas o saque exige KYC.

Foram descartadas por KYC obrigatório: Bybit, Binance, OKX, Deribit, KuCoin, HTX, Bitget, Gate.io, MEXC e WOO X. A BitMEX encerrou as operações em setembro de 2026.

A tabela comparativa resume o mapeamento: a BloFin atende coin-M, isolada separada, entrada mínima de cerca de 1 USD, taxas round trip de 0,12% e KYC obrigatório. A LNMarkets atende coin-M e isolada separada, com entrada mínima de cerca de 1 USD, mas taxas de 0,20% e KYC obrigatório, com taxas muito altas como limitação. A BingX atende coin-M e isolada separada, com entrada mínima de 0,0021 BTC, alta, taxas de 0,10% e KYC obrigatório, com entrada mínima inviável como limitação. A Hyperliquid não é coin-M, com entrada mínima de US$10, não-KYC, e não é coin-M como limitação. A GMX não é coin-M, com entrada mínima de cerca de US$2, não-KYC, e não é coin-M como limitação. A dYdX não é coin-M, com entrada mínima de cerca de US$8, não-KYC, e não é coin-M como limitação. A Lighter não é coin-M, com entrada mínima de US$10, não-KYC, e não é coin-M como limitação. A Phemex é coin-M, com não-KYC no entry, mas dados não confirmados como limitação. A BYDFi é coin-M, com não-KYC até US$50k de saque, taxas de 0,12%, mas dados não confirmados como limitação. A Toobit não é coin-M, é USDT-M, com não-KYC no Level 0, e não é coin-M como limitação. A Bitunix é coin-M, com saque que exige KYC, e KYC no saque como limitação.

A BloFin atendia aos requisitos técnicos confirmados: coin-M, inverso, com margem e PnL na moeda subjacente (BTC), evitando resíduo de lote; valor de entrada baixo, com mínimo acessível por operação, cerca de 1 USD de notional; isolada separada, de modo que cada compra cria uma posição própria, com margem própria e preço de liquidação próprio, sem cross-margin entre operações; e KYC exigido pela exchange, não pelo Clark, que nunca pede verificação de identidade ao usuário. O trade-off aceito era que todas as exchanges viáveis exigem KYC. O Clark não pede KYC ao usuário; a KYC é responsabilidade da exchange no momento da criação da conta e da API.

A conexão com a BloFin se dava por API key, com fundos na exchange, e o Clark nunca tem custódia. A KYC é exigida pela exchange no momento da criação da conta e da API, não pelo Clark.

**Decisão de abandono da BloFin - 16/12/26:** a BloFin está sendo tornada legada e removida do fluxo atual do Clark. Motivo: a exchange impõe limitação de ordens — no máximo 10 posições por contrato na mesma direção em Isolated Margin sob Multi-Position Mode (código de erro 102155) — e o Clark não quer qualquer tipo de limitação na abertura de ordens. O objetivo é poder abrir ordens indefinidamente, sem teto de quantidade de posições simultâneas por instrumento e direção. Toda configuração, provedor, processos websocket, credenciais, serializadores, DTOs e menções à BloFin na UI devem ser tratadas como legadas e removidas do fluxo ativo quando a substituição por outra exchange for implementada.

**A exchange que buscamos:** sem KYC, valor mínimo de entrada baixo, sem limite de posições (permite abrir ordens indefinidamente sem teto de quantidade simultânea por instrumento e direção), valor de taxas baixo (round trip compatível com o grid de 0,7%), coin-M, inverso, com margem e PnL na moeda subjacente (BTC) para evitar resíduo de lote, isolada separada (cada posição com margem própria e preço de liquidação próprio), suporte a alavancagem 1x com liquidação só em torno de 50% de queda, não custódia do Clark (fundos ficam na exchange do usuário), e API para automação de compra e venda 24 horas por dia, 7 dias por semana.

**KYC nas exchanges:** a maioria das exchanges agora exige KYC, e não há nada que possa ser feito além de conscientizar sobre isso. O KYC não é uma operação de reporte de dados financeiros, mas sim uma operação de identificação — serve para verificar a identidade do usuário, prevenção de fraude, AML, CTF e sanções. Não implica que a exchange reporte automaticamente dados financeiros do usuário ao Clark ou a terceiros por meio do Clark. O Clark não pede KYC ao usuário; qualquer KYC exigido é de responsabilidade da exchange, no momento da criação da conta e da API.

## Monetização e pagamentos

A assinatura mensal custa R$59,90, oferta beta, mantida até 100 usuários. Esse valor é o benefício fundador: preço travado enquanto o usuário estiver ativo. Se o usuário ficar 60 dias (2 meses completos) sem um pagamento confirmado, perde o benefício e a vaga passa para o próximo usuário que realizar um pagamento. Com cupom de afiliado, o desconto é de 10% sobre o preço em vigor. Depois dos 100 usuários, o preço passa para R$99,90 por mês ou mais.

O fluxo de caixa de lançamento considera que o cliente paga R$53,91 com o cupom de afiliado, ou seja, 10% de desconto sobre R$59,90. O Clark paga ao afiliado R$13,48, comissão Gold de 25% sobre o valor pago, em DEPIX. O Clark líquido fica com R$40,43 por usuário. Com 100 usuários, o Clark fica com R$4.043 e o afiliado Gold com R$1.348.

A comissão incide sobre o valor pago, R$53,91, não sobre o preço cheio. Bronze, 10%, rende R$5,39; Prata, 15%, rende R$8,09; Ouro, 25%, rende R$13,48, mesma base de R$53,91.

O pagamento é em PIX via DeflowExchange. O provedor do PIX pede CPF, mas isso não é KYC do Clark. A decisão de meio de pagamento é manter o fluxo somente com PIX e não usar Lightning por enquanto, porque o PIX é o principal meio de pagamento do Brasil. Não faz sentido adicionar carga cognitiva para o usuário ou poluir o checkout com métodos de pagamento que podem ser mais complicados.

O trial é de 7 dias, one-shot por usuário, iniciado no enable_automation.

Os afiliados têm comissão progressiva de 10, 15 e 25%, Bronze, Prata e Ouro, por número de usuários pagantes no canal do afiliado. Abaixo de 15 usuários, Bronze; de 15 a 24, Prata; 25 ou mais, Ouro. O pagamento é em DEPIX via Liquid Network, carteira LQ1, com liberação 7 dias após a confirmação do pagamento. Nunca descrever o repasse como BTC via Liquid Network ou Lightning: é DEPIX via Liquid Network.

## Landing e distribuição

A landing responde quatro objeções do visitante antes de pedir qualquer cadastro. Primeira: isso é para mim? Sim, se você entende que o real é uma moeda fraca e falida, quer fugir dela e quer acumular BTC atrelado ao dólar sem precisar ser trader. Segunda: o que é isso? Uma automação que compra e vende Bitcoin por você, a 1x, na BloFin, sem custódia do Clark. Terceira: o que resolve? Tira seu dinheiro do real e coloca para trabalhar em dólar, com cada operação explicada, o que foi executado, por que, quanto custou e quanto ganhou. Quarta: posso confiar? Segurança e confiabilidade são pilares core: sem custódia do Clark, os fundos ficam na exchange do usuário; sem KYC no Clark; transparência total de cada operação; e controle total para pausar quando quiser.

Os canais de distribuição são TikTok, Twitter/X e YouTube, direcionando o tráfego para o onboarding. Sem detalhamento tático, orçamentos ou critérios de corte nesta seção.

## Prova social

Decisão do fundador: usar claims de automações ativas, volume de operações e resultados acumulados como ativo de conversão, independentemente de serem verificáveis, para gerar o sentimento de usabilidade e converter vendas. Há um risco registrado: esse posicionamento pode ser questionado por usuários, plataformas e reguladores, como CVM e órgãos de defesa do consumidor. O fundador está ciente do risco e decide mantê-lo.

## Escopo

Estão dentro do escopo: automação de compra e venda por faixas de preço, 24 horas por dia, 7 dias por semana; o Clark não pede nem cobra KYC, a KYC é exigida pela BloFin, a exchange subjacente, no momento da criação da conta e da API; BTC Coin-M, perp inverso, a 1x na BloFin, sem custódia do Clark; trial, assinatura e afiliados; dashboard com transparência, resultado líquido por operação; notificações via Telegram; e tutoriais, escritos e em vídeo.

Estão fora do escopo: backtest ou simulação; indicadores técnicos; proteções complexas, como stop loss avançado e take profit avançado; pares, copy-trading ou marketplace de estratégias; e novos segmentos além do público leigo brasileiro.

## Linguagem e terminologia

O Clark é para leigos, mas a operação usa termos técnicos que não podem ser escondidos: eles precisam aparecer e ser explicados. Fee ou taxa é o custo cobrado pela exchange, 0,06% taker e 0,02% maker por lado no perp, e deve ser explicado em uma frase. Preço médio é a média ponderada das compras, e deve ser explicado em uma frase. Funding é a taxa cobrada a cada 8h enquanto a posição está aberta, entra no custo da saída, e deve ser explicado em uma frase. API key é a chave que conecta o Clark à exchange, explica o que é e que os fundos ficam na exchange do usuário. Sem custódia significa que o Clark nunca tem custódia, na BloFin os fundos ficam na exchange, e isso é crucial, é o principal argumento de confiança. A regra é que nenhum termo técnico aparece sem uma explicação curta, em linguagem de leigo, no mesmo contexto. O que não pode aparecer para o leigo sem explicação são spread, preço médio, fee e API key.

## Exibição de valores

O usuário vê o patrimônio e o resultado em reais, R$, como referência principal, porque é a moeda que ele entende. Ao lado, mostra o ativo em BTC e o valor em USD, que é o que ele está acumulando. O BTC é a unidade de operação: margem, PnL e preço médio. A mensagem é que o dinheiro está em BTC, fora do real, e o real é só a referência de quanto vale.

## Tutoriais

O público-alvo não sabe usar carteira, API key ou exchange. O tutorial é o que torna o produto possível para ele.

Os tutoriais obrigatórios, em escrito e vídeo curto, são: primeiro, o caminho do dinheiro, BRL, Depix, SWAP, SideShift, BloFin; segundo, criando a API key na exchange, o que é, permissões, o que não fazer; terceiro, conectando a exchange ao Clark, lembrando que na BloFin os fundos ficam na exchange; quarto, ativando a automação, configurar, revisar risco, ativar; quinto, configurando o Telegram; sexto, entendendo o dashboard, resultado líquido, taxas, preço médio; e sétimo, segurança e risco, como pausar, o que pode dar errado, risco de preço.

O formato é o seguinte. O escrito, passo a passo com prints, é a base, no app e no onboarding. É o ativo durável e o que o usuário consulta quando travar. O vídeo curto, com roteiro gerado por IA, é o formato de aquisição, para TikTok e YouTube, e aponta para o tutorial escrito. O tutorial escrito cobre o Fluxo B do onboarding, descrito na seção 14.

## Onboarding — página de venda

O onboarding é uma página de venda, não um manual de instruções. Seu trabalho é converter: problema leva à solução, problema leva à esperança, moeda fraca leva a lucrar em dólar. Deixar claro que é simples de configurar e que qualquer pessoa consegue. Estabelecer confiança com o visitante antes de pedir o cadastro e o pagamento. A implementação do onboarding como página de venda, com copy, fluxo de conversão e integração com pagamento, é tarefa de implementação e vai para o diary.md.

## Status e prioridades

O Clark está em desenvolvimento, beta local, sem usuários pagantes. O preço de lançamento, na beta, é R$59,90 por mês, mantido até 100 usuários. Esse valor é o benefício fundador: preço travado enquanto o usuário estiver ativo. Se o usuário ficar 60 dias (2 meses completos) sem um pagamento confirmado, perde o benefício e a vaga passa para o próximo usuário que realizar um pagamento. Depois dos 100 usuários, o preço passa para R$99,90 por mês ou mais. A versão definitiva só será decidida depois do teste. A validação é divulgar no TikTok e validar na prática, testar divulgação pré-lançamento para medir a resposta antes de investir mais.

## Métricas — requisitos de produto

Métricas são requisito de produto, não complemento. As métricas obrigatórias são: número de usuários cadastrados; usuários que ativaram a automação após o cadastro; trials de 7 dias ativos, iniciados no enable_automation e ainda dentro do período de sete dias; automações com erro, ou seja, automações que falharam na execução; e a métrica de erro, que é a taxa de erro das automações, erros divididos pelo total de execuções. A implementação da instrumentação e dos dashboards é tarefa de implementação e vai para o diary.md.

## Confiança e transparência

O usuário precisa saber, para cada operação executada pelo Clark, o que foi executado, por que foi executado, quanto custou e quanto ganhou. Cada operação é exibida com resultado líquido, taxas e preço médio. Os valores são mostrados em reais, R$, como referência principal, ao lado do ativo em BTC e do valor em USD.

## Legal e compliance

São necessários termos de uso, política de privacidade e página de excluir conta, com métrica associada, pois exclusões de conta são rastreadas como produto. O consentimento explícito no onboarding exige checkbox não pré-selecionado para termos de uso e coleta de dados.

## O não-problema do KYC

Realizar KYC é um procedimento de identificação para evitar problemas de fraude. Não está relacionado com reporte ou entrega de dados financeiros. O Clark não pede KYC. O usuário acessa o Clark sem qualquer verificação de identidade. A BloFin exige KYC. A exchange subjacente exige verificação de identidade no onboarding para criar conta e gerar API key. Esse KYC é de responsabilidade da BloFin, não do Clark. Não é reporte automático de dados financeiros. O KYC da BloFin serve para identificação e prevenção de fraude, AML, CTF e sanções. Não implica que a BloFin reporte automaticamente dados financeiros do usuário ao Clark ou a terceiros por meio do Clark. O Clark não tem custódia. Os fundos ficam na BloFin, na conta do usuário. O Clark apenas envia ordens via API key.

## Referências técnicas

Tudo o que é relevante, se tratando de documentação para o Clark, está em `source/docs/` ou em `readme.md` na raiz do projeto.
