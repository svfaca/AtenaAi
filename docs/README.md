# Documentação do projeto AtenaAI Suporte

Esta pasta reúne a documentação principal para facilitar a entrada e o trabalho de próximos agentes e colaboradores.

## Objetivo

Centralizar conhecimento sobre:
- contexto do projeto
- arquitetura geral
- fluxo de desenvolvimento
- comandos úteis
- problemas recorrentes e boas práticas
- modelo de dados e fluxo do chat com IA

## Estrutura

- [01-project-overview.md](01-project-overview.md) — visão geral do projeto, stack e áreas principais
- [02-architecture.md](02-architecture.md) — arquitetura frontend/backend, fluxos principais e pontos de integração
- [03-development-workflow.md](03-development-workflow.md) — setup, comandos, validação e rotina de trabalho
- [04-known-issues-and-guidelines.md](04-known-issues-and-guidelines.md) — problemas conhecidos, decisões importantes e recomendações
- [05-agent-checklist.md](05-agent-checklist.md) — checklist rápido para agentes que forem atuar no projeto
- [06-temp-perf-instrumentation.md](06-temp-perf-instrumentation.md) — instrumentação TEMPORÁRIA de CPU/RAM (Railway) — como ler os logs e como remover
- [07-data-model.md](07-data-model.md) — modelo de dados (tabelas, colunas e relacionamentos)
- [08-ai-chat-pipeline.md](08-ai-chat-pipeline.md) — fluxo do chat com IA (prompt, memória, streaming, guest limits e grupo)

## Pontos de entrada rápidos

- Frontend: [frontend](../frontend)
- Backend: [backend](../backend)
- Comandos Docker: [Makefile](../Makefile) / [docker.ps1](../docker.ps1)
- Referência de API: [API_ENDPOINTS.md](../API_ENDPOINTS.md)
- Guia para agentes de IA: [AGENTS.md](../AGENTS.md)
- README do projeto: [README.md](../README.md)

## Recomendação de leitura

1. Ler [01-project-overview.md](01-project-overview.md)
2. Consultar [02-architecture.md](02-architecture.md)
3. Verificar [03-development-workflow.md](03-development-workflow.md)
4. Revisar [04-known-issues-and-guidelines.md](04-known-issues-and-guidelines.md)
5. Consultar [07-data-model.md](07-data-model.md) e [08-ai-chat-pipeline.md](08-ai-chat-pipeline.md) antes de tocar em banco ou chat
6. Usar [05-agent-checklist.md](05-agent-checklist.md) antes de editar

