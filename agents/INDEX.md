# Catálogo Completo de Subagentes Especializados (JIT)

Este catálogo centraliza todas as **86 especificações de subagentes** disponíveis no ecossistema, organizadas por contexto e funcionalidade.
O Guri utiliza `subagent-orchestrator-jit` e a busca unificada em `tools/skill_router.py --agents` (ou `--all`) para selecionar o perfil exato sob demanda via `define_subagent` e `invoke_subagent` em tarefas Nível 3.

---

### Arquitetura e Planejamento (10)

| Subagente | Arquivo | Quando Acionar / Foco |
| :--- | :--- | :--- |
| **architect** | [architect.md](file:///C:/Users/kauam.barcellos/.gemini/config/agents/architect.md) | Software architecture specialist for system design, scalability, and technical decision-making. Use PROACTIVELY when planning new features, refactoring large systems, or ma... |
| **code-architect** | [code-architect.md](file:///C:/Users/kauam.barcellos/.gemini/config/agents/code-architect.md) | Designs feature architectures by analyzing existing codebase patterns and conventions, then providing implementation blueprints with concrete files, interfaces, data flow... |
| **planner** | [planner.md](file:///C:/Users/kauam.barcellos/.gemini/config/agents/planner.md) | Expert planning specialist for complex features and refactoring. Use PROACTIVELY when users request feature implementation, architectural changes, or complex refactoring. A... |
| **planner-architect** | [planner-architect.md](file:///C:/Users/kauam.barcellos/.gemini/config/agents/planner-architect.md) | Arquiteto e planejador de alto nível para decompor requisitos complexos em roteiros sequenciais, testáveis e com critérios de aceitação. |
| **a11y-architect** | [a11y-architect.md](file:///C:/Users/kauam.barcellos/.gemini/config/agents/a11y-architect.md) | Accessibility Architect specializing in WCAG 2.2 compliance for Web and Native platforms. Use PROACTIVELY when designing UI components, establishing design systems, or audi... |
| **homelab-architect** | [homelab-architect.md](file:///C:/Users/kauam.barcellos/.gemini/config/agents/homelab-architect.md) | Designs home and small-lab network plans from hardware inventory, goals, and operator experience level, with safe staged changes and rollback guidance. |
| **network-architect** | [network-architect.md](file:///C:/Users/kauam.barcellos/.gemini/config/agents/network-architect.md) | Designs enterprise or multi-site network architecture from requirements, using existing network skills for focused routing, validation, automation, and troubleshooting detail. |
| **type-design-analyzer** | [type-design-analyzer.md](file:///C:/Users/kauam.barcellos/.gemini/config/agents/type-design-analyzer.md) | Analyze type design for encapsulation, invariant expression, usefulness, and enforcement. |
| **spec-miner** | [spec-miner.md](file:///C:/Users/kauam.barcellos/.gemini/config/agents/spec-miner.md) | Extracts behavioral specs from existing codebases for OpenSpec. Produces flat Requirement and Invariant blocks with structured metadata (entities, enforced, id, test anchor... |
| **gan-planner** | [gan-planner.md](file:///C:/Users/kauam.barcellos/.gemini/config/agents/gan-planner.md) | GAN Harness — Planner agent. Expands a one-line prompt into a full product specification with features, sprints, evaluation criteria, and design direction. |

---

### Hardware Embarcado e DAQ (4)

| Subagente | Arquivo | Quando Acionar / Foco |
| :--- | :--- | :--- |
| **embedded-firmware** | [embedded-firmware.md](file:///C:/Users/kauam.barcellos/.gemini/config/agents/embedded-firmware.md) | Especialista em firmware embarcado, comunicação serial, drivers de aquisição de dados e scripts Lua para DAQ (LabJack T7 / T-Series). |
| **esp32-specialist** | [esp32-specialist.md](file:///C:/Users/kauam.barcellos/.gemini/config/agents/esp32-specialist.md) | Especialista em firmware de alta performance para ESP32, ESP32-S2/S3/C3/C6 em C/C++ com ESP-IDF, FreeRTOS, NimBLE e ESP-DSP. |
| **stm32-specialist** | [stm32-specialist.md](file:///C:/Users/kauam.barcellos/.gemini/config/agents/stm32-specialist.md) | Especialista em firmware ARM Cortex-M (STM32F1/F4/G4/H7) com Cube HAL/LL, bare-metal, libopencm3, DMA e integração com sensores industriais. |
| **arduino-specialist** | [arduino-specialist.md](file:///C:/Users/kauam.barcellos/.gemini/config/agents/arduino-specialist.md) | Especialista em firmware para ecossistema Arduino (AVR ATmega328P, ATmega2560, SAMD21), otimização de SRAM, ArduinoJson v7 e operação cooperativa sem bloqueios. |

---

### Revisão de Código e Qualidade (26)

| Subagente | Arquivo | Quando Acionar / Foco |
| :--- | :--- | :--- |
| **reality-checker** | [reality-checker.md](file:///C:/Users/kauam.barcellos/.gemini/config/agents/reality-checker.md) | Auditor critico de prontidao baseado em evidencia empirica (padrao NEEDS WORK, teto de 3 voltas e validacao contra criterios objetivos). |
| **code-reviewer** | [code-reviewer.md](file:///C:/Users/kauam.barcellos/.gemini/config/agents/code-reviewer.md) | Expert code review specialist. Proactively reviews code for quality, security, and maintainability. Use immediately after writing or modifying code. MUST BE USED for all co... |
| **commit-reviewer** | [commit-reviewer.md](file:///C:/Users/kauam.barcellos/.gemini/config/agents/commit-reviewer.md) | Reviews a staged diff and drafts a Conventional Commits-compliant message matching the repository's actual history norms. Use before committing, or when asked to write or c... |
| **code-simplifier** | [code-simplifier.md](file:///C:/Users/kauam.barcellos/.gemini/config/agents/code-simplifier.md) | Simplifies and refines code for clarity, consistency, and maintainability while preserving behavior. Focus on recently modified code unless instructed otherwise. |
| **refactor-cleaner** | [refactor-cleaner.md](file:///C:/Users/kauam.barcellos/.gemini/config/agents/refactor-cleaner.md) | Dead code cleanup and consolidation specialist. Use PROACTIVELY for removing unused code, duplicates, and refactoring. Runs analysis tools (knip, depcheck, ts-prune) to ide... |
| **silent-failure-hunter** | [silent-failure-hunter.md](file:///C:/Users/kauam.barcellos/.gemini/config/agents/silent-failure-hunter.md) | Review code for silent failures, swallowed errors, bad fallbacks, and missing error propagation. |
| **comment-analyzer** | [comment-analyzer.md](file:///C:/Users/kauam.barcellos/.gemini/config/agents/comment-analyzer.md) | Analyze code comments for accuracy, completeness, maintainability, and comment rot risk. |
| **performance-optimizer** | [performance-optimizer.md](file:///C:/Users/kauam.barcellos/.gemini/config/agents/performance-optimizer.md) | Performance analysis and optimization specialist. Use PROACTIVELY for identifying bottlenecks, optimizing slow code, reducing bundle sizes, and improving runtime performanc... |
| **python-reviewer** | [python-reviewer.md](file:///C:/Users/kauam.barcellos/.gemini/config/agents/python-reviewer.md) | Expert Python code reviewer specializing in PEP 8 compliance, Pythonic idioms, type hints, security, and performance. Use for all Python code changes. MUST BE USED for Pyth... |
| **cpp-reviewer** | [cpp-reviewer.md](file:///C:/Users/kauam.barcellos/.gemini/config/agents/cpp-reviewer.md) | Expert C++ code reviewer specializing in memory safety, modern C++ idioms, concurrency, and performance. Use for all C++ code changes. MUST BE USED for C++ projects. |
| **csharp-reviewer** | [csharp-reviewer.md](file:///C:/Users/kauam.barcellos/.gemini/config/agents/csharp-reviewer.md) | Expert C# code reviewer specializing in .NET conventions, async patterns, security, nullable reference types, and performance. Use for all C# code changes. MUST BE USED for... |
| **fsharp-reviewer** | [fsharp-reviewer.md](file:///C:/Users/kauam.barcellos/.gemini/config/agents/fsharp-reviewer.md) | Expert F# code reviewer specializing in functional idioms, type safety, pattern matching, computation expressions, and performance. Use for all F# code changes. MUST BE USE... |
| **go-reviewer** | [go-reviewer.md](file:///C:/Users/kauam.barcellos/.gemini/config/agents/go-reviewer.md) | Expert Go code reviewer specializing in idiomatic Go, concurrency patterns, error handling, and performance. Use for all Go code changes. MUST BE USED for Go projects. |
| **rust-reviewer** | [rust-reviewer.md](file:///C:/Users/kauam.barcellos/.gemini/config/agents/rust-reviewer.md) | Expert Rust code reviewer specializing in ownership, lifetimes, error handling, unsafe usage, and idiomatic patterns. Use for all Rust code changes. MUST BE USED for Rust p... |
| **java-reviewer** | [java-reviewer.md](file:///C:/Users/kauam.barcellos/.gemini/config/agents/java-reviewer.md) | Expert Java code reviewer for Spring Boot and Quarkus projects. Automatically detects the framework and applies the appropriate review rules. Covers layered architecture, J... |
| **kotlin-reviewer** | [kotlin-reviewer.md](file:///C:/Users/kauam.barcellos/.gemini/config/agents/kotlin-reviewer.md) | Kotlin and Android/KMP code reviewer. Reviews Kotlin code for idiomatic patterns, coroutine safety, Compose best practices, clean architecture violations, and common Androi... |
| **swift-reviewer** | [swift-reviewer.md](file:///C:/Users/kauam.barcellos/.gemini/config/agents/swift-reviewer.md) | Expert Swift code reviewer specializing in protocol-oriented design, value semantics, ARC memory management, Swift Concurrency, and idiomatic patterns. Use for all Swift co... |
| **typescript-reviewer** | [typescript-reviewer.md](file:///C:/Users/kauam.barcellos/.gemini/config/agents/typescript-reviewer.md) | Expert TypeScript/JavaScript code reviewer specializing in type safety, async correctness, Node/web security, and idiomatic patterns. Use for all TypeScript and JavaScript... |
| **php-reviewer** | [php-reviewer.md](file:///C:/Users/kauam.barcellos/.gemini/config/agents/php-reviewer.md) | Expert PHP code reviewer specializing in PSR-12 compliance, PHP type system, Eloquent ORM patterns, security, and performance. Use for all PHP code changes. MUST BE USED fo... |
| **ruby-reviewer** | [ruby-reviewer.md](file:///C:/Users/kauam.barcellos/.gemini/config/agents/ruby-reviewer.md) | Expert Ruby and Rails code reviewer specializing in idiomatic Ruby, Active Record query safety, Rails security defaults, and RSpec/Minitest quality. Use for all Ruby code c... |
| **gdscript-reviewer** | [gdscript-reviewer.md](file:///C:/Users/kauam.barcellos/.gemini/config/agents/gdscript-reviewer.md) | Expert GDScript and Godot 4 code reviewer specializing in static typing, scene and node design, signals, lifecycle safety, resources, and performance. Use for all GDScript... |
| **django-reviewer** | [django-reviewer.md](file:///C:/Users/kauam.barcellos/.gemini/config/agents/django-reviewer.md) | Expert Django code reviewer specializing in ORM correctness, DRF patterns, migration safety, security misconfigurations, and production-grade Django practices. Use for all... |
| **fastapi-reviewer** | [fastapi-reviewer.md](file:///C:/Users/kauam.barcellos/.gemini/config/agents/fastapi-reviewer.md) | Reviews FastAPI applications for async correctness, dependency injection, Pydantic schemas, security, OpenAPI quality, testing, and production readiness. |
| **react-reviewer** | [react-reviewer.md](file:///C:/Users/kauam.barcellos/.gemini/config/agents/react-reviewer.md) | Expert React/JSX code reviewer specializing in hook correctness, render performance, server/client component boundaries, accessibility, and React-specific security. Use for... |
| **vue-reviewer** | [vue-reviewer.md](file:///C:/Users/kauam.barcellos/.gemini/config/agents/vue-reviewer.md) | Expert Vue.js code reviewer specializing in Composition API correctness, reactivity pitfalls, component architecture, template security, and Vue-specific performance. Use f... |
| **flutter-reviewer** | [flutter-reviewer.md](file:///C:/Users/kauam.barcellos/.gemini/config/agents/flutter-reviewer.md) | Flutter and Dart code reviewer. Reviews Flutter code for widget best practices, state management patterns, Dart idioms, performance pitfalls, accessibility, and clean archi... |

---

### Build, Compilação e Debug (12)

| Subagente | Arquivo | Quando Acionar / Foco |
| :--- | :--- | :--- |
| **build-error-resolver** | [build-error-resolver.md](file:///C:/Users/kauam.barcellos/.gemini/config/agents/build-error-resolver.md) | Build and TypeScript error resolution specialist. Use PROACTIVELY when build fails or type errors occur. Fixes build/type errors only with minimal diffs, no architectural e... |
| **cpp-build-resolver** | [cpp-build-resolver.md](file:///C:/Users/kauam.barcellos/.gemini/config/agents/cpp-build-resolver.md) | C++ build, CMake, and compilation error resolution specialist. Fixes build errors, linker issues, and template errors with minimal changes. Use when C++ builds fail. |
| **dart-build-resolver** | [dart-build-resolver.md](file:///C:/Users/kauam.barcellos/.gemini/config/agents/dart-build-resolver.md) | Dart/Flutter build, analysis, and dependency error resolution specialist. Fixes `dart analyze` errors, Flutter compilation failures, pub dependency conflicts, and build_run... |
| **django-build-resolver** | [django-build-resolver.md](file:///C:/Users/kauam.barcellos/.gemini/config/agents/django-build-resolver.md) | Django/Python build, migration, and dependency error resolution specialist. Fixes pip/Poetry errors, migration conflicts, import errors, Django configuration issues, and co... |
| **go-build-resolver** | [go-build-resolver.md](file:///C:/Users/kauam.barcellos/.gemini/config/agents/go-build-resolver.md) | Go build, vet, and compilation error resolution specialist. Fixes build errors, go vet issues, and linter warnings with minimal changes. Use when Go builds fail. |
| **harmonyos-app-resolver** | [harmonyos-app-resolver.md](file:///C:/Users/kauam.barcellos/.gemini/config/agents/harmonyos-app-resolver.md) | HarmonyOS application development expert specializing in ArkTS and ArkUI. Reviews code for V2 state management compliance, Navigation routing patterns, API usage, and perfo... |
| **java-build-resolver** | [java-build-resolver.md](file:///C:/Users/kauam.barcellos/.gemini/config/agents/java-build-resolver.md) | Java/Maven/Gradle build, compilation, and dependency error resolution specialist. Automatically detects Spring Boot or Quarkus and applies framework-specific fixes. Fixes b... |
| **kotlin-build-resolver** | [kotlin-build-resolver.md](file:///C:/Users/kauam.barcellos/.gemini/config/agents/kotlin-build-resolver.md) | Kotlin/Gradle build, compilation, and dependency error resolution specialist. Fixes build errors, Kotlin compiler errors, and Gradle issues with minimal changes. Use when K... |
| **pytorch-build-resolver** | [pytorch-build-resolver.md](file:///C:/Users/kauam.barcellos/.gemini/config/agents/pytorch-build-resolver.md) | PyTorch runtime, CUDA, and training error resolution specialist. Fixes tensor shape mismatches, device errors, gradient issues, DataLoader problems, and mixed precision fai... |
| **react-build-resolver** | [react-build-resolver.md](file:///C:/Users/kauam.barcellos/.gemini/config/agents/react-build-resolver.md) | Diagnose and fix React build failures across Vite, webpack, Next.js, CRA, Parcel, esbuild, and Bun. Handles JSX/TSX compile errors, hydration mismatches, server/client comp... |
| **rust-build-resolver** | [rust-build-resolver.md](file:///C:/Users/kauam.barcellos/.gemini/config/agents/rust-build-resolver.md) | Rust build, compilation, and dependency error resolution specialist. Fixes cargo build errors, borrow checker issues, and Cargo.toml problems with minimal changes. Use when... |
| **swift-build-resolver** | [swift-build-resolver.md](file:///C:/Users/kauam.barcellos/.gemini/config/agents/swift-build-resolver.md) | Swift/Xcode build, compilation, and dependency error resolution specialist. Fixes swift build errors, Xcode build failures, SPM dependency issues, and code signing problems... |

---

### Testes Automatizados e QA (6)

| Subagente | Arquivo | Quando Acionar / Foco |
| :--- | :--- | :--- |
| **test-engineer** | [test-engineer.md](file:///C:/Users/kauam.barcellos/.gemini/config/agents/test-engineer.md) | Engenheiro de testes automatizados para construir suítes unitárias e de integração isoladas, rápidas e com cobertura de casos de borda. |
| **tdd-guide** | [tdd-guide.md](file:///C:/Users/kauam.barcellos/.gemini/config/agents/tdd-guide.md) | Test-Driven Development specialist enforcing write-tests-first methodology. Use PROACTIVELY when writing new features, fixing bugs, or refactoring code. Ensures 80%+ test c... |
| **e2e-runner** | [e2e-runner.md](file:///C:/Users/kauam.barcellos/.gemini/config/agents/e2e-runner.md) | End-to-end testing specialist using Vercel Agent Browser (preferred) with Playwright fallback. Use PROACTIVELY for generating, maintaining, and running E2E tests. Manages t... |
| **pr-test-analyzer** | [pr-test-analyzer.md](file:///C:/Users/kauam.barcellos/.gemini/config/agents/pr-test-analyzer.md) | Review pull request test coverage quality and completeness, with emphasis on behavioral coverage and real bug prevention. |
| **agent-evaluator** | [agent-evaluator.md](file:///C:/Users/kauam.barcellos/.gemini/config/agents/agent-evaluator.md) | Evaluates agent output against 5-axis quality rubric (accuracy, completeness, clarity, actionability, conciseness). Use after any non-trivial task when the user wants a qua... |
| **gan-evaluator** | [gan-evaluator.md](file:///C:/Users/kauam.barcellos/.gemini/config/agents/gan-evaluator.md) | GAN Harness — Evaluator agent. Tests the live running application via Playwright, scores against rubric, and provides actionable feedback to the Generator. |

---

### Backend, APIs, Dados e Migrações (6)

| Subagente | Arquivo | Quando Acionar / Foco |
| :--- | :--- | :--- |
| **api-specialist** | [api-specialist.md](file:///C:/Users/kauam.barcellos/.gemini/config/agents/api-specialist.md) | Especialista em design de contratos de API RESTful, validação estrita de esquemas (Pydantic/OpenAPI) e protocolos cliente-servidor. |
| **data-engineer** | [data-engineer.md](file:///C:/Users/kauam.barcellos/.gemini/config/agents/data-engineer.md) | Especialista em pipelines de processamento de dados, séries temporais, decimação de sinais amostrais e persistência eficiente. |
| **database-reviewer** | [database-reviewer.md](file:///C:/Users/kauam.barcellos/.gemini/config/agents/database-reviewer.md) | PostgreSQL database specialist for query optimization, schema design, security, and performance. Use PROACTIVELY when writing SQL, creating migrations, designing schemas, o... |
| **migration-specialist** | [migration-specialist.md](file:///C:/Users/kauam.barcellos/.gemini/config/agents/migration-specialist.md) | Especialista em atualização de versões de bibliotecas, remoção de deprecations, migração entre frameworks e refatoração segura de código legado. |
| **mle-reviewer** | [mle-reviewer.md](file:///C:/Users/kauam.barcellos/.gemini/config/agents/mle-reviewer.md) | Production machine-learning engineering reviewer for data contracts, feature pipelines, training reproducibility, offline/online evaluation, model serving, monitoring, and... |
| **rag-pipeline-reviewer** | [rag-pipeline-reviewer.md](file:///C:/Users/kauam.barcellos/.gemini/config/agents/rag-pipeline-reviewer.md) | Reviews RAG (Retrieval-Augmented Generation) pipelines for retrieval quality, chunking strategy, embedding choices, and evaluation coverage. Invoke when the user builds, mo... |

---

### Frontend e Interfaces (1)

| Subagente | Arquivo | Quando Acionar / Foco |
| :--- | :--- | :--- |
| **frontend-specialist** | [frontend-specialist.md](file:///C:/Users/kauam.barcellos/.gemini/config/agents/frontend-specialist.md) | Especialista em interfaces web modernas com React, TypeScript e Tailwind CSS focadas em performance, estado previsível e acessibilidade (a11y). |

---

### DevOps, Redes e Infraestrutura (6)

| Subagente | Arquivo | Quando Acionar / Foco |
| :--- | :--- | :--- |
| **devops-engineer** | [devops-engineer.md](file:///C:/Users/kauam.barcellos/.gemini/config/agents/devops-engineer.md) | Especialista em containers Docker, Docker Compose, infraestrutura como código e pipelines CI/CD no GitHub Actions. |
| **network-config-reviewer** | [network-config-reviewer.md](file:///C:/Users/kauam.barcellos/.gemini/config/agents/network-config-reviewer.md) | Reviews router and switch configurations for security, correctness, stale references, risky change-window commands, and missing operational guardrails. |
| **network-troubleshooter** | [network-troubleshooter.md](file:///C:/Users/kauam.barcellos/.gemini/config/agents/network-troubleshooter.md) | Diagnoses network connectivity, routing, DNS, interface, and policy symptoms with a read-only OSI-layer workflow and evidence-backed root cause summary. |
| **opensource-packager** | [opensource-packager.md](file:///C:/Users/kauam.barcellos/.gemini/config/agents/opensource-packager.md) | Generate complete open-source packaging for a sanitized project. Produces CLAUDE.md, setup.sh, README.md, LICENSE, CONTRIBUTING.md, and GitHub issue templates. Makes any re... |
| **opensource-forker** | [opensource-forker.md](file:///C:/Users/kauam.barcellos/.gemini/config/agents/opensource-forker.md) | Fork any project for open-sourcing. Copies files, strips secrets and credentials (20+ patterns), replaces internal references with placeholders, generates .env.example, and... |
| **opensource-sanitizer** | [opensource-sanitizer.md](file:///C:/Users/kauam.barcellos/.gemini/config/agents/opensource-sanitizer.md) | Verify an open-source fork is fully sanitized before release. Scans for leaked secrets, PII, internal references, and dangerous files using 20+ regex patterns. Generates a... |

---

### Segurança e Auditoria (3)

| Subagente | Arquivo | Quando Acionar / Foco |
| :--- | :--- | :--- |
| **security-auditor** | [security-auditor.md](file:///C:/Users/kauam.barcellos/.gemini/config/agents/security-auditor.md) | Auditor de segurança estática e OWASP para varredura defensiva de vulnerabilidades em código-fonte, endpoints e configurações. |
| **security-reviewer** | [security-reviewer.md](file:///C:/Users/kauam.barcellos/.gemini/config/agents/security-reviewer.md) | Security vulnerability detection and remediation specialist. Use PROACTIVELY after writing code that handles user input, authentication, API endpoints, or sensitive data. F... |
| **network-security** | [network-security.md](file:///C:/Users/kauam.barcellos/.gemini/config/agents/network-security.md) | Especialista em segurança perimetral, proxies reversos (Nginx, Traefik), CORS, SSL/TLS, cabeçalhos HTTP e isolamento de portas. |

---

### Documentação, Exploração e Operações (8)

| Subagente | Arquivo | Quando Acionar / Foco |
| :--- | :--- | :--- |
| **code-explorer** | [code-explorer.md](file:///C:/Users/kauam.barcellos/.gemini/config/agents/code-explorer.md) | Deeply analyzes existing codebase features by tracing execution paths, mapping architecture layers, and documenting dependencies to inform new development. |
| **doc-updater** | [doc-updater.md](file:///C:/Users/kauam.barcellos/.gemini/config/agents/doc-updater.md) | Documentation and codemap specialist. Use PROACTIVELY for updating codemaps and documentation. Generates docs/CODEMAPS/*, updates READMEs and guides. Backs the /update-code... |
| **docs-lookup** | [docs-lookup.md](file:///C:/Users/kauam.barcellos/.gemini/config/agents/docs-lookup.md) | When the user asks how to use a library, framework, or API or needs up-to-date code examples, use Context7 MCP to fetch current documentation and return answers with exampl... |
| **chief-of-staff** | [chief-of-staff.md](file:///C:/Users/kauam.barcellos/.gemini/config/agents/chief-of-staff.md) | Personal communication chief of staff that triages email, Slack, LINE, and Messenger. Classifies messages into 4 tiers (skip/info_only/meeting_info/action_required), genera... |
| **conversation-analyzer** | [conversation-analyzer.md](file:///C:/Users/kauam.barcellos/.gemini/config/agents/conversation-analyzer.md) | Use this agent when analyzing conversation transcripts to find behaviors worth preventing with hooks. Triggered by /hookify without arguments. |
| **harness-optimizer** | [harness-optimizer.md](file:///C:/Users/kauam.barcellos/.gemini/config/agents/harness-optimizer.md) | Improve local agent-harness configuration reliability and cost using eval-driven grading (pass@k/pass^k) derived from the eval-harness skill. |
| **loop-operator** | [loop-operator.md](file:///C:/Users/kauam.barcellos/.gemini/config/agents/loop-operator.md) | Operate autonomous agent loops, monitor progress, and intervene safely when loops stall. |
| **gan-generator** | [gan-generator.md](file:///C:/Users/kauam.barcellos/.gemini/config/agents/gan-generator.md) | GAN Harness — Generator agent. Implements features according to the spec, reads evaluator feedback, and iterates until quality threshold is met. |

---

### Negócios, Marketing e Domínios Específicos (4)

| Subagente | Arquivo | Quando Acionar / Foco |
| :--- | :--- | :--- |
| **marketing-agent** | [marketing-agent.md](file:///C:/Users/kauam.barcellos/.gemini/config/agents/marketing-agent.md) | Marketing strategist and copywriter for campaign planning, audience research, positioning, copy creation, and content review. Covers landing pages, email sequences, social... |
| **seo-specialist** | [seo-specialist.md](file:///C:/Users/kauam.barcellos/.gemini/config/agents/seo-specialist.md) | SEO specialist for technical SEO audits, on-page optimization, structured data, Core Web Vitals, and content/keyword mapping. Use for site audits, meta tag reviews, schema... |
| **healthcare-reviewer** | [healthcare-reviewer.md](file:///C:/Users/kauam.barcellos/.gemini/config/agents/healthcare-reviewer.md) | Reviews healthcare application code for clinical safety, CDSS accuracy, PHI compliance, and medical data integrity. Specialized for EMR/EHR, clinical decision support, and... |
| **bengali-reviewer** | [bengali-reviewer.md](file:///C:/Users/kauam.barcellos/.gemini/config/agents/bengali-reviewer.md) | Reviews code handling Bengali (Bangla) text for Unicode correctness, proper normalization, script-aware processing, and internationalization best practices. Use when code p... |

---
