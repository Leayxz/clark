# Clark

- Clark é uma ferramenta de automação de compra e venda de Bitcoin (BTC) para quem quer proteger o dinheiro do real falido e lucrar em dólar, sem precisar ser trader. O Brasil tem uma moeda fraca que perde valor o tempo todo. Clark não vende retorno financeiro nem promete enriquecimento. Vende prosperidade e esperança: a possibilidade de sair do real, fechar posições em BTC atrelado ao dólar e acumular patrimônio em uma moeda forte.

- O usuário não precisa entender de Bitcoin, não precisa ser trader, não quer ser trader e não quer estudar trading. Ele ativa a automação, o Clark compra e vende, e ele acompanha. Simplicidade é o diferencial: sem grids complicados, sem backtest, sem indicadores, sem jargão. Qualquer pessoa consegue configurar.

## Como funciona

- O usuário se cadastra com e-mail e senha, recebe um trial de 7 dias e pode pagar a mensalidade via PIX gerado pelo provedor DeflowExchange. Após o pagamento, cria uma API key na BloFin (a exchange escolhida) e conecta ao Clark. Os fundos nunca saem da exchange do usuário — o Clark não tem custódia. Com a automação ativada, o Clark opera em futuros Coin-M BTC-USD na BloFin a 1x de alavancagem, comprando e vendendo em faixas de preço com grid de 0,7%, e o usuário acompanha cada operação em tempo real pelo dashboard e pelas notificações do Telegram.

- A assinatura custa R$ 59,90 por mês na beta, mantida até 100 usuários. Esse valor é o benefício fundador: preço travado enquanto o usuário estiver ativo (não é promoção). Se o usuário ficar 60 dias (2 meses completos) sem um pagamento confirmado, perde o benefício e a vaga passa para o próximo usuário que realizar um pagamento. Depois dos 100 usuários, o preço passa para R$ 99,90 por mês ou mais. Com cupom de afiliado, o desconto é de 10% sobre o preço em vigor.

## Funcionalidades

- **Cadastro e login com JWT** — O módulo de autenticação permite que novos usuários se cadastrem com e-mail e senha, gerando tokens de acesso e renovação automática. O fluxo protege endpoints sensíveis e mantém a sessão ativa entre requisições.

- **Pagamento mensal via PIX** — O módulo de pagamento gera cobranças PIX através do provedor DeflowExchange, valida cupons de desconto de afiliados e armazena as invoices geradas. O pagamento é feito direto no app do banco, sem cobrança automática e sem dados de cartão.

- **Trial de 7 dias** — Cada usuário novo recebe um trial único de sete dias, iniciado ao ativar a automação. Durante o período, o acesso à automação é liberado mesmo antes do primeiro pagamento.

- **Configuração de automação por usuário** — O usuário define margem, alavancagem, variação de compra e porcentagem de lucro desejada. As configurações ficam armazenadas no Redis e são usadas pelo engine de trading para decidir quando comprar e vender.

- **Trading automático em futuros Coin-M BTC-USD** — O Clark opera exclusivamente na BloFin, no contrato inverso BTC-USD, a 1x de alavancagem. Cada operação é uma posição independente, com margem própria e preço de liquidação próprio. A estratégia compra a cada 0,7% de alta ou queda sobre os preços de entrada e vende a +0,82% do preço de entrada, cobrindo taxas e funding para deixar 0,7% de lucro líquido por ciclo.

- **Notificação via Telegram** — Toda compra e venda registrada dispara uma mensagem no Telegram com entrada, preço de saída, lucro líquido e número de ordens abertas, mantendo o usuário informado sem precisar abrir o dashboard.

- **Dashboard em tempo real** — Exibe o patrimônio em reais como referência principal, ao lado do valor em BTC e USD. Mostra o resultado líquido de cada operação, taxas, preço médio, ordens abertas e histórico de operações fechadas, com transparência total sobre o que foi executado, por que e quanto custou.

- **Programa de afiliados** — Usuários podem se cadastrar como afiliados com cupom próprio e endereço Liquid para recebimento de comissões. A comissão é progressiva (10%, 15% ou 25% sobre o valor pago por cada usuário indicado), paga em DEPIX via Liquid Network, liberada sete dias após a confirmação do pagamento.

- **Observabilidade fim-a-fim** — OpenTelemetry instrumenta tracing, logging e métricas da aplicação. O Collector recebe tudo e distribui para o Grafana (visualização), Prometheus (métricas), Loki (logs) e Tempo (traces), permitindo monitorar o sistema de ponta a ponta.

## Stack

- **Python 3.13, Django 5 e Django REST Framework** — A API síncrona é construída com Django e DRF, expondo endpoints REST para cadastro, autenticação, pagamento, configuração de automação e dashboard. Django cuida da camada web, ORM e administração, enquanto o DRF padroniza serialização e validação de requisições.

- **TypeScript** — O frontend interativo é construído com 12 módulos TypeScript puros, sem React ou qualquer outro framework, carregados sobre templates Django. Cada módulo define DTOs tipados e controladores próprios que consomem a API REST do Django, com tokens CSRF e credenciais de mesma origem, cobrindo login, cadastro, pagamento PIX com QR Code, calculadora de operações, dashboard de patrimônio e ordens, sidebar de status da automação, configuração de estratégia e API da BloFin, notificador e afiliados.

- **asyncio, WebSockets, SQLAlchemy e Alembic** — O motor de trading roda assíncrono com asyncio e WebSockets, consumindo o ticker de preço da BloFin em tempo real. SQLAlchemy gerencia a persistência de ordens fechadas no banco relacional, com Alembic cuidando das migrações de esquema.

- **Redis Pub/Sub** — Redis é usado como cache de dados quentes, pub/sub para comunicação entre a API síncrona e o motor assíncrono, e armazenamento de estado das automações ativadas, evitando polling a cada tick de preço.

- **PostgreSQL e Redis** — PostgreSQL armazena usuários, invoices, afiliados e ordens fechadas. Redis mantém dados em memória para baixa latência, servindo como fallback de recuperação em caso de reinício do processo.

- **PIX via DeflowExchange** — O único meio de pagamento é PIX, processado pelo provedor DeflowExchange. Não há suporte a Lightning Network nem a outros métodos de pagamento. O CPF do pagador é exigido pelo provedor, não pelo Clark.

- **BloFin Coin-M (futuros BTC-USD)** — A exchange operada é exclusivamente a BloFin, no contrato inverso BTC-USD (Coin-M), com margem e PnL em BTC e notional em USD. A operação é a 1x de alavancagem, não spot, porque o contrato inverso permite entrada mínima menor (~1 USD de notional) e elimina o resíduo de lote do spot, com liquidação só em torno de 50% de queda do preço de abertura.

- **OpenTelemetry, Grafana, Prometheus, Loki e Tempo** — A pilha de observabilidade coleta traces, logs e métricas via OpenTelemetry SDK, exportando para o Collector, que distribui para Prometheus (métricas), Loki (logs), Tempo (traces) e Grafana (dashboards unificados).

- **Docker Compose, GitHub Actions, GHCR e AWS EC2** — O ambiente sobe localmente com Docker Compose. O CI/CD roda no GitHub Actions: CI valida mudanças, CD constrói a imagem Docker, publica no GitHub Container Registry e reinicia os containers na EC2 via SSH.

- **Pytest e Pytest-Asyncio** — Testes automatizados cobrem a aplicação, com suporte a testes assíncronos do motor de trading e banco de dados descartável por fixture.

## Sobre o autor

**Leandro R. Martins** — Engenheiro de Software construindo desde maio de 2025, colocando em prática tudo que aprendo na teoria. Descobri que queria seguir carreira na área pela CS50 HarvardX e hoje sou formando em Análise e Desenvolvimento de Sistemas. Gosto de construir e oferecer valor no que construo.
