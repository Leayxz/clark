# Diário do Clark

> **Posicionamento:** o Clark é uma ferramenta de automação de Bitcoin e USDC para pessoas leigas — não traders, que não querem estudar. Ativar, comprar e vender, acompanhar. Fonte única de produto e estratégia: `vision.md`.
> Ideias, prioridades e progresso. Jogue tudo no **Backlog**, promova para **Prioridades**, marque como feito quando tudo terminar.

## Como usar

- **Backlog** — despejo de ideias, sem ordem. Uma linha por ideia.
- **Prioridades** — no máximo 5. A ordem importa: o topo é o próximo.
- **Concluído** — mova para cá ao terminar. Apague quando quiser; o git guarda o histórico.

---

## 🔴 Prioridades

1. **Configurar o webhook da Deflow (secret + registro)** — adicionar `DEFLOW_WEBHOOK_SECRET` no `.env` (e `.env.docker`) e registrar o webhook no painel da Deflow: URL `https://clark.lat/api/v1/webhooks/deflow`, eventos `deposit.approved` + `deposit.refunded`.

2. **Commitar a refactor em fatias** — `websockets/` → `automation/` + `strategy/`; migração do trial untracked; README desatualizado.

## 📥 Backlog

- **Tutorial completo (escrito + vídeo)** — pré-requisito de lançamento. Escrito (passo a passo com prints) é a base; vídeos curtos para TikTok. Conteúdo: (1) caminho do dinheiro BRL → Depix → SWAP → SideShift → BloFin; (2) criar API key na exchange; (3) conectar exchange ao Clark (non-custodial); (4) ativar a automação; (5) configurar o Telegram; (6) entender o dashboard; (7) segurança e risco. Detalhes em `vision.md` §13.

- **Landing: implementar as 4 objeções** (Isso é para mim? O que é isso? O que resolve? Posso confiar?). Segurança e confiabilidade como pilares core. Detalhes em `vision.md` §8.

- **Onboarding como página de venda:** copy de conversão (problema → solução / problema → esperança / moeda fraca → lucrar em dólar), fluxo de conversão, integração com pagamento PIX. Detalhes em `vision.md` §14.

- **Métricas — requisitos de produto:** instrumentar cadastro, ativação de automação, trials de 7 dias ativos, automações com erro e métrica de erro; dashboards correspondentes. Detalhes em `vision.md` §16.

- **Legal/Compliance:** termos de uso, política de privacidade, página de excluir conta com métrica associada, checkbox não pré-selecionado no onboarding. Detalhes em `vision.md` §18.
- Onboarding fluxo B (como chegar ao Clark)
- Payout de afiliado integrado ao fluxo de payment
- Resolver convivência Django migrations + Alembic
- Notificação Telegram por usuário (hoje vai para chat fixo)
- Exibir patrimônio/resultado em R$ (primário) + BTC/USD (secundário). (`vision.md` §12)

- **UX: detectar pagamento já feito ao reabrir a página** — hoje o modal só inicia o polling depois de gerar um novo QR; se o usuário já pagou e volta à página de pagamento, o status não é detectado automaticamente. Considerar consultar `/api/v1/payment/status` ao carregar a página e abrir o modal em `pago` se já houver pagamento ativo.

- **Migração PostgreSQL: UUID nativo e fim do `.hex`** — trocar `user.id`, `invoices.user_id` e `affiliate.user` para `UUID` nativo, **remover o `.hex`** das queries do async (hoje usado para as tabelas do Django) e ajustar o model SQLAlchemy `User` (`String(36)` → `UUID`).

- **Automações Ativas (canto inferior esquerdo) via fetch** — o card `active_automations.html` hoje é estático (número fixo `34`). Deve ser um fetch que bate em um endpoint do backend a cada carregamento, refletindo o estado real (`all_activated_automation` no Redis).

- **Afiliados: exigir público real (impedir cupom próprio eterno)** — hoje qualquer pessoa pode se cadastrar como afiliado, é aprovada automaticamente e já pode pagar com o próprio cupom (R$135 eterno). Solução: adicionar campo **Canal de divulgação** com toggles (YouTube, X/Twitter, TikTok, outro) + campo livre para o nome do canal/página, e avaliar o afiliado com base nisso. Não bloquear — tornar descritivo e verificável (ex.: "pretendo divulgar no canal X, na página Y").

- **Remoção completa da integração com a LNMarkets** — motivo: KYC obrigatório anunciado em 12/11/2026, quebra a proposta de troca sem KYC do Clark. Abrange provider, processos websocket, credenciais, serializadores, DTOs e menções na UI.

- **Remoção completa da integração com a Hyperliquid** — decisão do fundador (16/11/2026): não usar até segunda ordem. Abrange provider, processos websocket, credenciais, serializadores, DTOs e menções na web/docs.

- **Integração completa com a BloFin (spot)** — substituta da LNMarkets; spot BTC/USDT, sem KYC, taxa 0,1%/lado. Estado: `BFService`/`BFRepository`/`wsblofin.py` implementados e validados na demo; corrigidos `targetCurrency`, `orderId`, `feeCurrency`, `sCode→code` e mínimo de 2 lotes. Falta: wiring, frontend e o teste de acumulação da poeira.

- **Teste (testnet): a poeira se incorpora?** — sem dinheiro real: (1) compra mínima; (2) compra até o total cruzar 1 lote; (3) venda do múltiplo; (4) confere o saldo. Confirmar que o resto não é perdido.

- **Saída em BTC** — avaliar o saque do saldo total (poeira incluída) como forma de não perder o residual.

- **Validação do KYC pós-depósito da BloFin** — há relatos (Trustpilot e fóruns) de que a BloFin **restringe a conta e exige verificação depois do depósito**, o que pode prender o dinheiro do usuário. Testar com um depósito pequeno antes do grosso: criar conta sem KYC → depositar → tentar sacar → ver se pedem verificação. Se confirmar, a BloFin quebra a proposta de “sem KYC” do Clark e o veículo muda.
- **Remoção da BloFin do fluxo atual** — motivo: limitação de ordens (máximo 10 posições por contrato na mesma direção, Multi-Position + Isolated Margin). Tornar a BloFin legada e removê-la do fluxo de automação. Provedor, websocket, credenciais, serializadores, DTOs e menções na UI entram como legados. Substituir por exchange que não imponha teto de ordens.

- **Exigir confirmação de email para evitar spam** — registro de usuário hoje não exige verificação de email, permitindo contas falsas/spam. Avaliar alternativas: (1) email de confirmação com token de ativação; (2) envio de código por email no cadastro; (3) integração com provedor de email transacional (ex.: Resend, SendGrid, AWS SES). Estudar e entender todas as alternativas antes de escolher a implementação. Detalhes em `vision.md` se houver.

- **Benefício Fundador (pricing de lançamento):** desconto fixo de R$ 59,90 para os primeiros 100 usuários pagantes. Mecânica: benefício não é permanente — se o usuário ficar 60 dias (2 meses completos) sem um pagamento confirmado, perde o benefício e a vaga passa para o próximo usuário que realizar um pagamento. Comunicar como benefício fundador ("preço de fundador travado enquanto você estiver ativo"), não como promoção. A condição de atividade deve estar nos termos de uso desde o dia um. Usuário 101 em diante paga R$ 99,90. Estimativa: 100 × R$ 59,90 = R$ 5.990 brutos; ~R$ 4.200 líquidos após desconto/afiliado. Fonte: conversa WhatsApp 16/12/2026 (Leandro R.).

## ✅ Concluído

- Trial de 7 dias (model, migração, início, expiração, sidebar)
- Exposição de `access_status` / `trial_days_left` no sidebar
- Renomeação `automation_dashboard` → `strategy_dashboard`
- Bug: `is_trial_expired` usava `str(user_id)` contra `user.id char(32)` → o trial nunca expirava no engine. Corrigido com `user_id.hex` e gate novo (`has_active_access`).
