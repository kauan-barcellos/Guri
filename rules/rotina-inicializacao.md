# Rotina de Inicializacao do Guri

Esta rotina roda automaticamente no terminal sempre que o assistente e iniciado pelo comando `guri` (via `guri.bat` ou `guri.ps1`), sem depender de gatilho verbal na conversa.

---

## Ponto de Entrada
* **Script unificado:** `skills/guri-core/scripts/boot.py`
* **Launchers:** `skills/guri-core/scripts/guri.bat`, `skills/guri-core/scripts/guri.ps1` e copia ativa em `%USERPROFILE%\Guri\guri.bat`

---

## Etapas Executadas no Boot

1. **Identidade e Banner (`banner.py`):**
   * Exibe o banner do Guri com a data/hora local e frase de abertura.

2. **Sincronizacao do Cerebro (`$HOME\.gemini\config`):**
   * Executa `git fetch origin main --quiet` com timeout de 5 segundos (nao trava o boot em modo offline).
   * Compara `HEAD` com `origin/main`:
     - Se estiver atras, executa `git pull --ff-only --quiet origin main` e informa quantos commits entraram.
     - Se houver divergencia ou alteracoes locais nao commitadas, exibe aviso sem bloquear a abertura do `agy`.
     - Se estiver offline, informa modo local.

3. **Inspecao do Workspace Atual:**
   * Mostra o diretorio atual (`cwd`).
   * Quando o diretorio pertence a um repositorio Git, exibe a branch ativa e a contagem de arquivos pendentes (`git status --short`).

4. **Leitura do Session Handoff (`.context/handoff.md`):**
   * Procura `.context/handoff.md` no diretorio atual ou na raiz do repositorio Git ativo.
   * Quando encontrado, exibe data/hora do ultimo turno, eventuais bloqueios ativos e os itens de **Proximo Passo Imediato**.

5. **Abertura do Antigravity CLI (`agy`):**
   * Logo apos o card de inicializacao, o launcher repassa os argumentos para `agy`.

---

## Flags Opcionais de Depuracao

```powershell
# Rodar somente o boot sem abrir o agy
python "$HOME\.gemini\config\skills\guri-core\scripts\boot.py"

# Pular sincronizacao de rede (modo rapido offline)
python "$HOME\.gemini\config\skills\guri-core\scripts\boot.py" --no-sync

# Exibir apenas o card de status sem o banner
python "$HOME\.gemini\config\skills\guri-core\scripts\boot.py" --no-banner
```
