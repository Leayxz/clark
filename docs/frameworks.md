# Architecture Decisions

- Arquivo referência sobre decisões adotadas para frameworks do Clark. Por que um e não outro?

## Django Cache

- Utilizar o `Django Cache` permite abstrair muito da complexidade de configuração. Aparentemente não preciso configurar o client Redis, serialização, conexão ou pool. A decisão é priorizar o ecossistema até que se torne um gargalo real e comprovado. A desvantagem é precisar utilizar um cache síncrono, com menos recursos e menos controle. Utilizar o Redis diretamente permite async, pipelines, pub/sub, streams, locks, TTL, comandos específicos, porém com mais código, configuração e ficando acoplado ao Redis.
