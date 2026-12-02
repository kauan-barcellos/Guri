#!/usr/bin/env python3
"""
Roteador unificado com indice SQLite FTS5 bilingue (PT-BR + EN) para:
  1. Acervo externo de 1.797+ skills (~/.agents/skills_vault)
  2. Skills core do Guri (~/.gemini/config/skills)
  3. Subagentes especializados JIT (~/.gemini/config/agents)

Uso:
  python skill_router.py --rebuild
  python skill_router.py --areas [--all | --core | --agents]
  python skill_router.py --all --query "stm32 dma firmware" --top 3
  python skill_router.py --area hardware-embedded --query "kicad pcb" --top 3
  python skill_router.py --agents --query "revisar codigo python" --top 3
  python skill_router.py --core --query "lgpd privacidade" --top 3
"""

import argparse
import re
import sqlite3
import sys
from pathlib import Path

HOME = Path.home()
DEFAULT_VAULT = HOME / ".agents" / "skills_vault"
DEFAULT_DB = HOME / ".agents" / "skills_vault_index.db"
GURI_SKILLS = HOME / ".gemini" / "config" / "skills"
GURI_AGENTS = HOME / ".gemini" / "config" / "agents"

SKIP_VAULT_DIRS = {"docs", ".git", "__pycache__", "node_modules"}

# Sinonimos bilingues (PT-BR + EN) por area para melhorar recall de consultas em portugues sobre skills em ingles.
AREA_TAGS = {
    "hardware-embedded": "hardware embarcado placa pcb esquematico kicad jlcpcb bom microcontrolador firmware stm32 esp32 arduino labjack lua catman daq bancada freecad cad 3d painel eletrico",
    "game-dev-3d": "jogo jogos game 3d shader unity unreal godot blender webgl threejs renderizacao",
    "web3-blockchain": "blockchain cripto web3 contrato inteligente solidity ethereum solana defi nft",
    "cloud-azure": "nuvem azure microsoft cloud entra cosmosdb bicep aks",
    "cloud-aws-gcp": "nuvem aws amazon gcp google cloud lambda s3 firebase cloudflare vercel supabase",
    "devops-infra": "devops infraestrutura container docker kubernetes k8s helm terraform ansible ci cd pipeline deploy linux servidor rede proxy nginx traefik observabilidade monitoramento",
    "security-compliance": "seguranca auditoria vulnerabilidade pentest invasao owasp lgpd privacidade dados pessoais criptografia segredos credenciais autenticacao autorizacao compliance",
    "mobile": "mobile celular aplicativo app ios android flutter swift swiftui kotlin react native expo apple hig",
    "frontend-web": "frontend interface web site pagina react nextjs vue svelte angular tailwind css html formulario acessibilidade performance",
    "backend-api": "backend servidor api rest graphql grpc endpoint microservico fastapi django flask express nestjs fila mensageria",
    "database-data": "banco de dados sql postgres mysql sqlite mongodb redis migracao etl pipeline dados series temporais vetor embedding rag pandas geopandas analise",
    "ai-ml-agents": "ia inteligencia artificial llm modelo agente autonomo prompt mcp machine learning deep learning treinamento fine tuning recomendacao voz fala",
    "ai-workflow-meta": "fluxo trabalho orquestracao subagente skill contexto memoria sessao handoff planejamento especificacao spec decisao revisao verificacao aprendizado",
    "testing-qa": "teste testes unitario integracao e2e qa qualidade depuracao debug erro cobertura pytest jest playwright tdd verificacao",
    "design-ux": "design ui ux interface experiencia usuario paleta cores tipografia figma acessibilidade wireframe apresentacao slides visual",
    "media-content": "midia video audio imagem grafico plot visualizacao matplotlib plotly diagrama pdf libreoffice planilha documento ilustracao",
    "finance-trading": "financas financeiro bolsa acoes trading quant backtesting faturamento cobranca pagamento stripe imposto contabilidade",
    "business-marketing": "negocios marketing vendas seo crescimento produto cliente suporte estrategia rh gestao logistica estoque supply chain producao qualidade industrial",
    "automation-integrations": "automacao integracao raspagem scraping pesquisa web busca internet firecrawl tavily brave n8n zapier slack telegram whatsapp notion jira google docs",
    "science-health-legal": "ciencia saude medico nutricao sono reabilitacao direito juridico advogado contrato lei leilao imovel pericia matematica fisica quimica biologia",
    "languages-systems": "linguagem programacao python rust go golang cpp c++ csharp java typescript javascript lua julia funcional concorrencia memoria desktop qt",
    "docs-productivity": "documentacao manual guia tutorial readme git github commit pr revisao codigo refatoracao arquitetura limpeza resumo executivo produtividade escrita",
    "geral": "geral utilitario ferramenta",
}

# Overrides explicitos para as 88 skills core do Guri (100% precisao sem falsos positivos por palavras secundarias)
CORE_AREA_OVERRIDES = {
    # Hardware, PCB, DAQ e Ensaios
    "kicad10-hardware-design": "hardware-embedded",
    "kicad10-pcb-designer": "hardware-embedded",
    "kicad-regime-classifier": "hardware-embedded",
    "bom-lifecycle-auditor": "hardware-embedded",
    "hardware-adr": "hardware-embedded",
    "embedded-pinout-planner": "hardware-embedded",
    "embedded-c-cpp-patterns": "hardware-embedded",
    "platformio-workflow": "hardware-embedded",
    "labjack-lua": "hardware-embedded",
    "leitor-catman": "hardware-embedded",
    "electrical-panel-analyzer": "hardware-embedded",
    "data-quicklook": "hardware-embedded",
    # Pesquisa web e extracao
    "pesquisa-tavily": "automation-integrations",
    "pesquisa-firecrawl": "automation-integrations",
    "pesquisa-brave": "automation-integrations",
    "doc-deepdive-scraper": "automation-integrations",
    # Orquestracao, planejamento, memoria e meta-workflow do Guri
    "guri-core": "ai-workflow-meta",
    "skill-vault-router": "ai-workflow-meta",
    "subagent-orchestrator-jit": "ai-workflow-meta",
    "subagent-orchestrator-mapreduce": "ai-workflow-meta",
    "token-optimization": "ai-workflow-meta",
    "agent-memory": "ai-workflow-meta",
    "session-handoff": "ai-workflow-meta",
    "decision-distiller": "ai-workflow-meta",
    "continuous-learning-v2": "ai-workflow-meta",
    "gateguard": "ai-workflow-meta",
    "brainstorm-to-spec": "ai-workflow-meta",
    "project-architect": "ai-workflow-meta",
    "plan-executor": "ai-workflow-meta",
    "task-decomposition-and-tracking": "ai-workflow-meta",
    "search-first": "ai-workflow-meta",
    # IA, ML e Engenharia de Prompt
    "prompt-dspy": "ai-ml-agents",
    "prompt-fabric": "ai-ml-agents",
    "prompt-master": "ai-ml-agents",
    "prompt-promptfoo": "ai-ml-agents",
    "mle-workflow": "ai-ml-agents",
    # Qualidade, Testes, Verificacao e Debug
    "evidence-backed-verification": "testing-qa",
    "python-testing": "testing-qa",
    "tdd-cycle-orchestrator": "testing-qa",
    "test-master": "testing-qa",
    "systematic-debugging": "testing-qa",
    # Revisao de codigo, Git, Arquitetura e Documentacao
    "code-reviewer": "docs-productivity",
    "systematic-code-reviewer": "docs-productivity",
    "architecture-designer": "docs-productivity",
    "hexagonal-architecture": "docs-productivity",
    "git-workflow": "docs-productivity",
    "git-worktree-helper": "docs-productivity",
    "git-hygiene-and-secrets": "docs-productivity",
    "github-ops": "docs-productivity",
    "github-repo-inspector": "docs-productivity",
    "workspace-janitor": "docs-productivity",
    "tech-doc-writer": "docs-productivity",
    "executive-summary": "docs-productivity",
    "humanizer": "docs-productivity",
    "seu-tom-de-voz": "docs-productivity",
    "osis-timesheet-manager": "docs-productivity",
    # Frontend, Design e Linguagens
    "frontend-expert": "frontend-web",
    "react-expert": "frontend-web",
    "uiux-designer": "design-ux",
    "javascript-pro": "languages-systems",
    # Dados e Visualizacao
    "database-migrations": "database-data",
    "geopandas": "database-data",
    "matplotlib": "media-content",
    # DevOps e Shell
    "docker-patterns": "devops-infra",
    "shell-safety-and-guardrails": "devops-infra",
    # Seguranca e LGPD
    "agent-shield": "security-compliance",
    "secret-sanitizer-and-privacy": "security-compliance",
    "secure-code-guardian": "security-compliance",
    # Direito
    "advogado-especialista": "science-health-legal",
}

# Overrides pontuais para subagentes JIT
AGENT_AREA_OVERRIDES = {
    "docs-lookup": "docs-ops",
    "network-config-reviewer": "devops-infra",
    "network-architect": "devops-infra",
    "network-troubleshooter": "devops-infra",
    "a11y-architect": "frontend-web",
}

# Regras de classificacao ponderada: nome (peso 3) + descricao (peso 1).
AREA_RULES = [
    ("hardware-embedded", r"\b(kicad|pcb|jlcpcb|lcsc|stm32|esp32|esp-idf|arduino|firmware|embedded|freecad|labjack|catman|fpga|verilog|vhdl|iot|plc|modbus|canbus|rtos|freertos|microcontroller|sensor|circuit|electronic|daq|oscilloscope|uart|spi|i2c|pwm|gpio)\b"),
    ("game-dev-3d", r"\b(unity|unreal|godot|gdscript|game[\s-]?dev|games?|shaders?|glsl|hlsl|wgsl|blender|three\.?js|webgl|webgpu|phaser|pygame|roblox|minecraft|bukkit|3d[\s-]?(?:model|web|scene|engine|render)|sprite|voxel|lookdev)\b"),
    ("web3-blockchain", r"\b(solidity|web3|solana|ethereum|blockchain|smart[\s-]?contracts?|defi|nfts?|erc20|erc721|wagmi|foundry|hardhat|evm|tokenomics|lightning[\s-]?network|bitcoin|crypto(?:currency|graphy)?)\b"),
    ("cloud-azure", r"\b(azure|entra|cosmosdb|eventhub|servicebus|keyvault|appconfiguration|azure[\s-]?foundry|bicep|aks|az[\s-]?cli|app[\s-]?insights)\b"),
    ("cloud-aws-gcp", r"\b(aws|lambda|s3|ec2|ecs|eks|cdk|cloudformation|dynamodb|iam|gcp|google[\s-]?cloud|bigquery|cloud[\s-]?run|firebase|cloudflare|workers|vercel|netlify|supabase|neon|fly\.io|railway)\b"),
    ("devops-infra", r"\b(docker|dockerfile|kubernetes|k8s|helm|terraform|opentofu|ansible|ci/?cd|github[\s-]?actions|gitlab|argocd|flux|gitops|istio|linkerd|prometheus|grafana|jaeger|opentelemetry|nginx|caddy|traefik|linux|ubuntu|systemd|cron|ssh|dns|vpn|tailscale|wireguard|bash|powershell|shell|tmux|vim|neovim|bazel|cmake|makefile|nix|observability|tracing|slo|sre|incident|homelab|networking|monorepo|devops|busybox|itil|environment[\s-]?setup|dx[\s-]?optimizer|vexor)\b"),
    ("security-compliance", r"\b(security|pentest(?:ing)?|penetration|owasp|xss|sqli|sqlmap|burp|metasploit|ffuf|nmap|red[\s-]?team|blue[\s-]?team|vulnerabilit(?:y|ies)|audit(?:ing)?|sast|dast|cve|auth(?:entication|orization)?|oauth|oidc|jwt|clerk|lgpd|gdpr|hipaa|soc2|compliance|pci|threat|malware|forensics|reverse[\s-]?engineer(?:ing)?|binary[\s-]?analysis|hardening|secrets?|vault|active[\s-]?directory|privilege[\s-]?escalation|exploit|phishing|zero[\s-]?trust|devsecops|appsec|infosec|ciso|credenciais|segredos)\b"),
    ("mobile", r"\b(flutter|dart|swift|swiftui|ios|xcode|android|kotlin|expo|react[\s-]?native|mobile|jetpack[\s-]?compose|macos|watchos|visionos|hig[\s-]?components?|apple[\s-]?hig|capacitor|ionic|maui)\b"),
    ("frontend-web", r"\b(react|nextjs|next\.js|vue|nuxt|svelte|sveltekit|angular|astro|solidjs|qwik|tailwind|css|scss|html|frontend|front-end|shadcn|radix|chakra|mui|vite|webpack|rollup|turbopack|browser|extension|pwa|dom|htmx|alpinejs|storybook|framer[\s-]?motion|gsap|animejs|webflow|wordpress|shopify|woocommerce|sanity|strapi|contentful|drupal|magento|algolia|formik|scroll[\s-]?experience|web[\s-]?performance|core[\s-]?web[\s-]?vitals|i18n|localization|chat[\s-]?widget)\b"),
    ("backend-api", r"\b(backend|back-end|fastapi|django|flask|express|nestjs|hono|koa|fastify|graphql|grpc|trpc|rest(?:ful)?|openapi|swagger|api(?:s)?|microservices?|dotnet|asp\.net|spring[\s-]?boot|rails|laravel|symfony|gin|fiber|actix|axum|phoenix|node\.?js|bun|deno|queues?|bullmq|celery|rabbitmq|kafka|temporal|inngest|saga|cqrs|websocket|sse|webhook|auth0|middleware|server|fullstack|ddd[\s-]?tactical)\b"),
    ("database-data", r"\b(sql|postgres|postgresql|mysql|mariadb|sqlite|mongodb|redis|clickhouse|snowflake|databricks|duckdb|cassandra|neo4j|prisma|drizzle|sqlalchemy|typeorm|dbt|airflow|dagster|prefect|spark|polars|pandas|geopandas|numpy|vector[\s-]?(?:db|index)|hnsw|pinecone|qdrant|weaviate|milvus|chromadb|embeddings?|rag|etl|elt|data[\s-]?(?:pipeline|warehouse|lake|engineer|modeling|storytelling)|migrations?|databases?|nosql|timeseries|influxdb|timescaledb)\b"),
    ("ai-ml-agents", r"\b(llms?|ai[\s-]?agents?|autonomous[\s-]?agents?|multi[\s-]?agent|agents?|mcp|model[\s-]?context[\s-]?protocol|prompts?|prompting|langchain|langgraph|crewai|autogen|pydantic[\s-]?ai|dspy|hugging[\s-]?face|huggingface|pytorch|tensorflow|keras|scikit|xgboost|mlops|fine[\s-]?tun(?:e|ing)|lora|qlora|trl|evals?|evaluation|voice[\s-]?agent|speech|tts|stt|whisper|diffusion|comfyui|fal[\s-]?workflow|fal-|openai|gemini|claude|anthropic|ollama|vllm|transformers|machine[\s-]?learning|deep[\s-]?learning|neural|vision|computer[\s-]?vision|nlp|ai[\s-]?product|recsys|recommendation)\b"),
    ("testing-qa", r"\b(tests?|testing|pytest|jest|vitest|mocha|playwright|cypress|selenium|puppeteer|appium|k6|locust|tdd|bdd|e2e|unit[\s-]?test|integration[\s-]?test|coverage|qa|quality[\s-]?assurance|debug(?:ging)?|profil(?:e|ing)|benchmark(?:ing)?|lint(?:ing|er)?|fuzz(?:ing)?|mutation[\s-]?test|test[\s-]?plan|error[\s-]?detective|verification[\s-]?before[\s-]?completion)\b"),
    ("design-ux", r"\b(ui|ux|design[\s-]?system|design|figma|sketch|typography|color[\s-]?palette|accessibility|a11y|wcag|layout|wireframe|prototype|brand(?:ing)?|logo|icons?|favicon|svg|canvas|slides?|ppt|pptx|presentation|visual|aesthetic|interface|usability|interaction[\s-]?design)\b"),
    ("media-content", r"\b(ffmpeg|videos?|audio|podcasts?|images?|ocr|remotion|manim|opencv|pillow|sharp|illustrations?|animation|motion[\s-]?graphics|charts?|plots?|matplotlib|plotly|d3|mermaid|diagrams?|graphviz|pdf|libreoffice|calc|writer|impress|draw)\b"),
    ("finance-trading", r"\b(finance|financial|stocks?|trading|quant(?:itative)?|backtest(?:ing)?|portfolio|risk[\s-]?metrics|accounting|bookkeeping|stripe|payments?|invoices?|billing|tax(?:es)?|fintech|erp|treasury|valuation|alpha[\s-]?vantage|longbridge|market[\s-]?data|options|futures|economics|warren[\s-]?buffett)\b"),
    ("business-marketing", r"\b(seo|sem|cro|marketing|copywrit(?:e|ing)|email[\s-]?marketing|newsletter|pricing|sales|crm|hubspot|ecommerce|e-commerce|leads?|growth|analytics|a/?b[\s-]?test|startup|product[\s-]?manag(?:er|ement)|pitch|social[\s-]?media|linkedin|twitter|x\.com|youtube|instagram|tiktok|content[\s-]?strategy|ads|funnel|saas|b2b|b2c|branding|go[\s-]?to[\s-]?market|gtm|niche|consultant|strategy|business|inventory|supply[\s-]?chain|logistics|freight|carrier|production[\s-]?scheduling|nonconformance|reverse[\s-]?logistics|competitor|competition|competitive|positioning|alternatives|customer[\s-]?(?:research|support)|onboarding|churn|hr[\s-]?pro|power[\s-]?user|steve[\s-]?jobs|bill[\s-]?gates)\b"),
    ("automation-integrations", r"\b(n8n|zapier|make\.com|slack|discord|telegram|whatsapp|sendblue|sms|notion|jira|linear|asana|trello|airtable|google[\s-]?(?:docs|sheets|drive|calendar)|gmail|outlook|odoo|salesforce|zendesk|intercom|scraper|scraping|firecrawl|apify|crawl|automation|bot|integration|workflow[\s-]?automation|deep[\s-]?research|search[\s-]?specialist|web[\s-]?research)\b"),
    ("science-health-legal", r"(?:\b(bio(?:informatics|logy)?|genomics?|chem(?:istry)?|protein|alphafold|pubmed|arxiv|astropy|qiskit|cirq|quantum|physics|math(?:ematics)?|doc2math|statistics|health(?:care)?|medical|clinical|nutrition|fitness|rehabilitation|sleep|weightloss|legal|contracts?|law|advogado|leiloeiro|leil[ao]|juridic[oa]?|pericial|imoveis|abnt|compliance[\s-]?legal|regulatory|patent|scientific|research[\s-]?paper|psychology|satori)\b|健康|医疗|急救|睡眠|康复|减肥|中医|营养)"),
    ("languages-systems", r"\b(python|rust|golang|\bgo\b|c\+\+|cpp|c[\s-]?pro|memory[\s-]?management|csharp|c#|fsharp|f#|java|elixir|erlang|zig|haskell|scala|clojure|ocaml|perl|lua|ruby|php|julia|typescript|javascript|wasm|webassembly|fp[\s-]?(?:ts|either|option|errors|pragmatic|data)|functional[\s-]?programming|async|concurrency|memory[\s-]?safety|compilers?|systems?[\s-]?programming|avalonia|wpf|qt|pyqt|pyside|tkinter|makepad|robius)\b"),
    ("ai-workflow-meta", r"\b(skills?|subagents?|orchestrat(?:e|or|ion)|context[\s-]?(?:management|degradation|fundamentals|guardian|optimization|window)|memory[\s-]?system|handoff|session|hooks?|rules?|claude[\s-]?code|cursor|codex|copilot|antigravity|opencode|brainstorm(?:ing)?|spec(?:ification)?|speckit|prd|planning|requirements?|assumption|axiom|first[\s-]?principles|mentor|persona|coach|decision|triage|commitments?|retrospective|sycophancy|anti[\s-]?deception|conductor|crossframe|faf[\s-]?(?:context|wizard)|geminiignore|finops|idea[\s-]?darwin|multi[\s-]?advisor|task[\s-]?intelligence|tool[\s-]?use[\s-]?guardian|closed[\s-]?loop|create[\s-]?issue[\s-]?gate|rich[\s-]?elicitation|full[\s-]?output|permission[\s-]?manager|incremental[\s-]?implementation|viboscope|accint)\b"),
    ("docs-productivity", r"\b(docs?|documentation|readme|wiki|changelog|markdown|docx|xlsx|spreadsheets?|excel|csv|git|github|gitlab|commits?|pull[\s-]?requests?|pr\b|branch(?:es|ing)?|merge|release|semver|code[\s-]?review|comprehensive[\s-]?review|simplify[\s-]?code|refactor(?:ing)?|re[\s-]?create|clean[\s-]?code|architecture|architect|tech[\s-]?debt|obsidian|diary|notes?|writing|technical[\s-]?writing|tutorials?|lesson|socrates|proofread(?:er|ing)?|humanize|blogging|hashnode|dev[\s-]?to|productivity|open[\s-]?source|oss[\s-]?hunter|file[\s-]?organizer|personal[\s-]?tool|logic[\s-]?explain|speed[\s-]?reader|composition[\s-]?patterns)\b"),
]

AGENT_CATEGORY_RULES = [
    ("hardware-embedded", r"\b(embedded|firmware|esp32|stm32|arduino|labjack|daq|freertos|cortex-m|avr|samd)\b"),
    ("security-compliance", r"\b(security|owasp|audit|cors|tls|ssl|perimetral|vulnerabilit)\b"),
    ("testing-qa", r"\b(test|tdd|e2e|qa|evaluator|pr[\s-]?test)\b"),
    ("build-debug", r"\b(build[\s-]?resolver|build[\s-]?error|app[\s-]?resolver|build|compil)\b"),
    ("code-review-quality", r"\b(reviewer|simplifier|refactor|cleaner|silent[\s-]?failure|comment[\s-]?analyzer|performance[\s-]?optimizer)\b"),
    ("architecture-planning", r"\b(architect|planner|type[\s-]?design|spec[\s-]?miner)\b"),
    ("backend-data", r"\b(api|data[\s-]?engineer|database|migration|mle|rag[\s-]?pipeline)\b"),
    ("frontend-web", r"\b(frontend|react|vue|a11y|css|tailwind)\b"),
    ("devops-infra", r"\b(devops|docker|network|opensource|packager|forker|sanitizer)\b"),
    ("docs-ops", r"\b(doc|docs|explorer|chief[\s-]?of[\s-]?staff|conversation|harness|loop[\s-]?operator|generator)\b"),
    ("business-niche", r"\b(marketing|seo|healthcare|bengali)\b"),
]


def parse_frontmatter(text: str) -> dict:
    """Extrai frontmatter YAML suportando blocos (>, |) e plain scalars multi-linha."""
    if not text.startswith("---"):
        return {}
    parts = text.split("---", 2)
    if len(parts) < 3:
        return {}
    lines = parts[1].splitlines()
    fm = {}
    i = 0
    while i < len(lines):
        m = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", lines[i])
        if m:
            k, v = m.group(1), m.group(2).strip()
            if v in (">", ">-", "|", "|-", ""):
                buf = []
                i += 1
                while i < len(lines) and (
                    lines[i].startswith("  ")
                    or lines[i].startswith("\t")
                    or lines[i].strip() == ""
                ):
                    if lines[i].strip():
                        buf.append(lines[i].strip())
                    i += 1
                fm[k] = " ".join(buf).strip()
                continue
            buf = [v]
            i += 1
            while i < len(lines) and (lines[i].startswith("  ") or lines[i].startswith("\t")):
                if lines[i].strip():
                    buf.append(lines[i].strip())
                i += 1
            val = " ".join(buf).strip()
            if len(val) >= 2 and val[0] == val[-1] and val[0] in ('"', "'"):
                val = val[1:-1]
            fm[k] = val
            continue
        i += 1
    return fm


def extract_description(text: str, fm: dict) -> str:
    desc = (fm.get("description") or "").strip()
    if desc:
        return re.sub(r"\s+", " ", desc)
    body = text.split("---", 2)[-1] if text.startswith("---") else text
    for line in body.splitlines():
        line = line.strip()
        if line and not line.startswith("#") and not line.startswith("```"):
            return re.sub(r"\s+", " ", line)[:300]
    return ""


def classify_weighted(name: str, desc: str, rules: list[tuple[str, str]]) -> str:
    """Classifica por pontuacao ponderada: match no nome vale 3, na descricao vale 1."""
    name_norm = name.replace("-", " ").replace("_", " ").lower()
    desc_norm = (desc or "").lower()
    best_area = "geral"
    best_score = 0
    for area, pattern in rules:
        name_hits = len(re.findall(pattern, name_norm))
        desc_hits = len(re.findall(pattern, desc_norm))
        score = name_hits * 3 + desc_hits
        if score > best_score:
            best_score = score
            best_area = area
    return best_area


def discover_vault_skills(vault_dir: Path) -> list[tuple[str, Path]]:
    """Descobre skills em ate 2 niveis de profundidade, ignorando docs/ e pastas vazias."""
    found = []
    for d in sorted(vault_dir.iterdir(), key=lambda p: p.name.lower()):
        if not d.is_dir() or d.name in SKIP_VAULT_DIRS or d.name.startswith("."):
            continue
        direct = d / "SKILL.md"
        if direct.exists():
            found.append((d.name, direct))
            continue
        for sub in sorted(d.iterdir(), key=lambda p: p.name.lower()):
            if sub.is_dir() and not sub.name.startswith("."):
                nested = sub / "SKILL.md"
                if nested.exists():
                    skill_key = sub.name if len(sub.name) > 8 and "-" in sub.name else f"{d.name}-{sub.name}"
                    found.append((skill_key, nested))
    return found


def rebuild_index(vault_dir: Path, db_path: Path):
    if not vault_dir.exists():
        print(f"[ERRO] Vault nao encontrado: {vault_dir}", file=sys.stderr)
        sys.exit(1)

    core_names = {p.name for p in GURI_SKILLS.iterdir() if p.is_dir()} if GURI_SKILLS.exists() else set()

    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect(str(db_path))
    cur = conn.cursor()

    for table in ("skills", "core_skills", "agents"):
        cur.execute(f"""
            CREATE TABLE {table} (
                name TEXT PRIMARY KEY,
                area TEXT NOT NULL,
                description TEXT NOT NULL,
                path TEXT NOT NULL
            )
        """)
        cur.execute(f"""
            CREATE VIRTUAL TABLE {table}_fts USING fts5(
                name, area, tags, description,
                tokenize='unicode61 remove_diacritics 2'
            )
        """)

    # 1. Vault
    vault_count = 0
    skipped_core = 0
    for skill_key, skill_md in discover_vault_skills(vault_dir):
        if skill_key in core_names:
            skipped_core += 1
            continue
        try:
            txt = skill_md.read_text(encoding="utf-8", errors="replace")[:5000]
            fm = parse_frontmatter(txt)
            desc = extract_description(txt, fm)
            area = classify_weighted(skill_key, desc, AREA_RULES)
            tags = AREA_TAGS.get(area, "")
            cur.execute(
                "INSERT OR REPLACE INTO skills (name, area, description, path) VALUES (?, ?, ?, ?)",
                (skill_key, area, desc[:600], str(skill_md)),
            )
            cur.execute(
                "INSERT INTO skills_fts (name, area, tags, description) VALUES (?, ?, ?, ?)",
                (skill_key, area, tags, desc[:600]),
            )
            vault_count += 1
        except Exception:
            continue

    # 2. Core Skills
    core_count = 0
    if GURI_SKILLS.exists():
        for d in sorted(GURI_SKILLS.iterdir(), key=lambda p: p.name.lower()):
            skill_md = d / "SKILL.md"
            if not d.is_dir() or not skill_md.exists():
                continue
            try:
                txt = skill_md.read_text(encoding="utf-8", errors="replace")[:5000]
                fm = parse_frontmatter(txt)
                desc = extract_description(txt, fm)
                if d.name in CORE_AREA_OVERRIDES:
                    area = CORE_AREA_OVERRIDES[d.name]
                elif d.name.startswith("lgpd-"):
                    area = "security-compliance"
                else:
                    area = classify_weighted(d.name, desc, AREA_RULES)
                tags = AREA_TAGS.get(area, "")
                cur.execute(
                    "INSERT OR REPLACE INTO core_skills (name, area, description, path) VALUES (?, ?, ?, ?)",
                    (d.name, area, desc[:600], str(skill_md)),
                )
                cur.execute(
                    "INSERT INTO core_skills_fts (name, area, tags, description) VALUES (?, ?, ?, ?)",
                    (d.name, area, tags, desc[:600]),
                )
                core_count += 1
            except Exception:
                continue

    # 3. Subagentes JIT
    agent_count = 0
    if GURI_AGENTS.exists():
        for md in sorted(GURI_AGENTS.glob("*.md"), key=lambda p: p.stem.lower()):
            if md.stem.upper() in ("INDEX", "README"):
                continue
            try:
                txt = md.read_text(encoding="utf-8", errors="replace")[:5000]
                fm = parse_frontmatter(txt)
                desc = extract_description(txt, fm)
                area = AGENT_AREA_OVERRIDES.get(md.stem) or classify_weighted(md.stem, desc, AGENT_CATEGORY_RULES)
                tags = AREA_TAGS.get(area, "")
                cur.execute(
                    "INSERT OR REPLACE INTO agents (name, area, description, path) VALUES (?, ?, ?, ?)",
                    (md.stem, area, desc[:600], str(md)),
                )
                cur.execute(
                    "INSERT INTO agents_fts (name, area, tags, description) VALUES (?, ?, ?, ?)",
                    (md.stem, area, tags, desc[:600]),
                )
                agent_count += 1
            except Exception:
                continue

    conn.commit()
    conn.close()
    print(
        f"[OK] Indice unificado reconstruido -> {db_path}\n"
        f"     Vault: {vault_count} skills ({skipped_core} duplicatas do core ignoradas)\n"
        f"     Core:  {core_count} skills\n"
        f"     Agents:{agent_count} subagentes JIT"
    )


def list_areas(db_path: Path, table: str = "skills"):
    conn = sqlite3.connect(str(db_path))
    rows = conn.execute(
        f"SELECT area, COUNT(*) as c FROM {table} GROUP BY area ORDER BY c DESC"
    ).fetchall()
    conn.close()
    total = sum(r[1] for r in rows)
    label = {"skills": "vault", "core_skills": "core", "agents": "subagentes"}[table]
    print(f"Total ({label}): {total} itens distribuidos em {len(rows)} areas:\n")
    for area, c in rows:
        print(f"  {area:<25} {c:>4}")


def sanitize_fts_query(q: str) -> str:
    # Mantem tokens alfanumericos (com suporte basico a acentos via \w)
    tokens = re.findall(r"[A-Za-zÀ-ÿ0-9_]+", q.lower())
    # Remove stopwords curtas comuns em PT/EN
    stop = {"de", "da", "do", "das", "dos", "para", "com", "sem", "uma", "um", "que", "por", "em", "na", "no", "os", "as", "the", "and", "for", "with"}
    tokens = [t for t in tokens if len(t) >= 2 and t not in stop]
    if not tokens:
        return ""
    return " OR ".join(f"{t}*" for t in tokens)


def query_table(conn: sqlite3.Connection, table: str, query: str, area: str | None, top: int):
    fts = f"{table}_fts"
    fts_q = sanitize_fts_query(query)
    rows = []
    if fts_q:
        # Pesos bm25: name=6.0, area=1.5, tags=0.8, description=2.5
        if area:
            rows = conn.execute(
                f"""
                SELECT s.name, s.area, s.description, s.path,
                       bm25({fts}, 6.0, 1.5, 0.8, 2.5) AS score
                FROM {fts}
                JOIN {table} s ON s.name = {fts}.name
                WHERE {fts} MATCH ? AND s.area = ?
                ORDER BY score
                LIMIT ?
                """,
                (fts_q, area, top),
            ).fetchall()
        if not rows:
            rows = conn.execute(
                f"""
                SELECT s.name, s.area, s.description, s.path,
                       bm25({fts}, 6.0, 1.5, 0.8, 2.5) AS score
                FROM {fts}
                JOIN {table} s ON s.name = {fts}.name
                WHERE {fts} MATCH ?
                ORDER BY score
                LIMIT ?
                """,
                (fts_q, top),
            ).fetchall()
    elif area:
        rows = conn.execute(
            f"SELECT name, area, description, path, 0.0 FROM {table} WHERE area = ? ORDER BY name LIMIT ?",
            (area, top),
        ).fetchall()
    return rows


def print_results(rows, header: str | None = None):
    if header:
        print(f"\n=== {header} ===")
    if not rows:
        print("Nenhum resultado encontrado.")
        return
    for idx, (name, r_area, desc, path, _) in enumerate(rows, 1):
        short_desc = desc[:180] + ("..." if len(desc) > 180 else "")
        print(f"{idx}. [{r_area}] {name}")
        print(f"   Desc: {short_desc}")
        print(f"   Path: {path}")


def main():
    parser = argparse.ArgumentParser(
        description="Roteador FTS5 unificado bilingue (Vault + Core Skills + Subagentes JIT)"
    )
    parser.add_argument("--vault", type=Path, default=DEFAULT_VAULT, help="Pasta do acervo de skills")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB, help="Caminho do banco SQLite FTS5")
    parser.add_argument("--rebuild", action="store_true", help="Reconstruir indice unificado")
    parser.add_argument("--areas", action="store_true", help="Listar areas e contagem")
    parser.add_argument("--area", type=str, default=None, help="Filtrar busca por area especifica")
    parser.add_argument("--agents", action="store_true", help="Buscar nos subagentes JIT")
    parser.add_argument("--core", action="store_true", help="Buscar nas skills core do Guri")
    parser.add_argument("--all", action="store_true", help="Busca unificada: Core + Subagentes + Vault")
    parser.add_argument("--query", "-q", type=str, default="", help="Palavras-chave da busca (PT-BR ou EN)")
    parser.add_argument("--top", "-n", type=int, default=5, help="Numero maximo de candidatos (padrao: 5)")
    args = parser.parse_args()

    if args.rebuild or not args.db.exists():
        rebuild_index(args.vault, args.db)
        if not args.areas and not args.query and not args.area:
            return

    if args.areas:
        if args.agents:
            list_areas(args.db, "agents")
        elif args.core:
            list_areas(args.db, "core_skills")
        elif args.all:
            list_areas(args.db, "core_skills")
            print()
            list_areas(args.db, "agents")
            print()
            list_areas(args.db, "skills")
        else:
            list_areas(args.db, "skills")
        return

    if not args.query and not args.area:
        parser.print_help()
        return

    conn = sqlite3.connect(str(args.db))
    try:
        if args.all:
            print_results(query_table(conn, "core_skills", args.query, args.area, min(args.top, 3)), "CORE SKILLS (Nivel 2)")
            print_results(query_table(conn, "agents", args.query, args.area, min(args.top, 3)), "SUBAGENTES JIT (Nivel 3)")
            print_results(query_table(conn, "skills", args.query, args.area, args.top), "VAULT SKILLS (Sob Demanda)")
        elif args.agents:
            print_results(query_table(conn, "agents", args.query, args.area, args.top))
        elif args.core:
            print_results(query_table(conn, "core_skills", args.query, args.area, args.top))
        else:
            print_results(query_table(conn, "skills", args.query, args.area, args.top))
    finally:
        conn.close()


if __name__ == "__main__":
    main()
