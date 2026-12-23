# Catálogo de Subagentes JIT (Guri)

Catálogo enxuto com os **28 perfis ativos** em `agents/` (14 core pt-BR + 14 especialistas EN selecionados).
Invoque sob demanda via `invoke_subagent` (sempre respeitando os gatilhos de `AGENTS.md`).
Os 58 perfis arquivados (fora do domínio ou duplicados) ficam preservados em `%USERPROFILE%\.gemini\vault_agents\`.

## Core pt-BR (14 perfis)

| Agente | Arquivo | Escopo |
| :--- | :--- | :--- |
| **api-specialist** | [api-specialist.md](api-specialist.md) | Especialista em design de contratos de API RESTful, validação estrita de esquemas (Pydantic/OpenAPI) e protocolos cli... |
| **arduino-specialist** | [arduino-specialist.md](arduino-specialist.md) | Especialista em firmware para ecossistema Arduino (AVR ATmega328P, ATmega2560, SAMD21), otimização de SRAM, ArduinoJs... |
| **data-engineer** | [data-engineer.md](data-engineer.md) | Especialista em pipelines de processamento de dados, séries temporais, decimação de sinais amostrais e persistência e... |
| **devops-engineer** | [devops-engineer.md](devops-engineer.md) | Especialista em containers Docker, Docker Compose, infraestrutura como código e pipelines CI/CD no GitHub Actions. |
| **embedded-firmware** | [embedded-firmware.md](embedded-firmware.md) | Especialista em firmware embarcado, comunicação serial, drivers de aquisição de dados e scripts Lua para DAQ (LabJack... |
| **esp32-specialist** | [esp32-specialist.md](esp32-specialist.md) | Especialista em firmware de alta performance para ESP32, ESP32-S2/S3/C3/C6 em C/C++ com ESP-IDF, FreeRTOS, NimBLE e E... |
| **frontend-specialist** | [frontend-specialist.md](frontend-specialist.md) | Especialista em interfaces web modernas com React, TypeScript e Tailwind CSS focadas em performance, estado previsíve... |
| **migration-specialist** | [migration-specialist.md](migration-specialist.md) | Especialista em atualização de versões de bibliotecas, remoção de deprecations, migração entre frameworks e refatoraç... |
| **network-security** | [network-security.md](network-security.md) | Especialista em segurança perimetral, proxies reversos (Nginx, Traefik), CORS, SSL/TLS, cabeçalhos HTTP e isolamento... |
| **planner-architect** | [planner-architect.md](planner-architect.md) | Arquiteto e planejador de alto nível para decompor requisitos complexos em roteiros sequenciais, testáveis e com crit... |
| **reality-checker** | [reality-checker.md](reality-checker.md) | Auditor critico de prontidao baseado em evidencia empirica. Parte do veredito NEEDS WORK, trata relatorios de zero er... |
| **security-auditor** | [security-auditor.md](security-auditor.md) | Auditor de segurança estática e OWASP para varredura defensiva de vulnerabilidades em código-fonte, endpoints e confi... |
| **stm32-specialist** | [stm32-specialist.md](stm32-specialist.md) | Especialista em firmware ARM Cortex-M (STM32F1/F4/G4/H7) com Cube HAL/LL, bare-metal, libopencm3, DMA e integração co... |
| **test-engineer** | [test-engineer.md](test-engineer.md) | Engenheiro de testes automatizados para construir suítes unitárias e de integração isoladas, rápidas e com cobertura... |

## Especialistas EN Selecionados (14 perfis)

| Agente | Arquivo | Escopo |
| :--- | :--- | :--- |
| **build-error-resolver** | [build-error-resolver.md](build-error-resolver.md) | Build and TypeScript error resolution specialist. Use when build fails or type errors occur. Fixes build/type errors... |
| **code-explorer** | [code-explorer.md](code-explorer.md) | Deeply analyzes existing codebase features by tracing execution paths, mapping architecture layers, and documenting d... |
| **commit-reviewer** | [commit-reviewer.md](commit-reviewer.md) | Reviews a staged diff and drafts a Conventional Commits-compliant message matching the repository's actual history no... |
| **cpp-build-resolver** | [cpp-build-resolver.md](cpp-build-resolver.md) | C++ build, CMake, and compilation error resolution specialist. Fixes build errors, linker issues, and template errors... |
| **cpp-reviewer** | [cpp-reviewer.md](cpp-reviewer.md) | Expert C++ code reviewer specializing in memory safety, modern C++ idioms, concurrency, and performance. Use for all... |
| **database-reviewer** | [database-reviewer.md](database-reviewer.md) | PostgreSQL database specialist for query optimization, schema design, security, and performance. Use when writing SQL... |
| **doc-updater** | [doc-updater.md](doc-updater.md) | Documentation and codemap specialist. Use for updating codemaps and documentation. Generates docs/CODEMAPS/*, updates... |
| **fastapi-reviewer** | [fastapi-reviewer.md](fastapi-reviewer.md) | Reviews FastAPI applications for async correctness, dependency injection, Pydantic schemas, security, OpenAPI quality... |
| **python-reviewer** | [python-reviewer.md](python-reviewer.md) | Expert Python code reviewer specializing in PEP 8 compliance, Pythonic idioms, type hints, security, and performance.... |
| **react-build-resolver** | [react-build-resolver.md](react-build-resolver.md) | Diagnose and fix React build failures across Vite, webpack, Next.js, CRA, Parcel, esbuild, and Bun. Handles JSX/TSX c... |
| **react-reviewer** | [react-reviewer.md](react-reviewer.md) | Expert React/JSX code reviewer specializing in hook correctness, render performance, server/client component boundari... |
| **refactor-cleaner** | [refactor-cleaner.md](refactor-cleaner.md) | Dead code cleanup and consolidation specialist. Use for removing unused code, duplicates, and refactoring. Runs analy... |
| **silent-failure-hunter** | [silent-failure-hunter.md](silent-failure-hunter.md) | Review code for silent failures, swallowed errors, bad fallbacks, and missing error propagation. |
| **typescript-reviewer** | [typescript-reviewer.md](typescript-reviewer.md) | Expert TypeScript/JavaScript code reviewer specializing in type safety, async correctness, Node/web security, and idi... |
