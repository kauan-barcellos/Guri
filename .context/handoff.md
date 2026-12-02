# Session Handoff: Ecossistema Google, CAD Paramétrico, KiCad JLCPCB e Scope Encoder (FPSO)

## 1. Metadados da Sessão
* Data/Hora: 2026-12-02 11:32
* Branch Git: main
* Responsável: Guri / Laboratório de Instrumentação
* Status: Repositório sincronizado, ferramentas Google/CAD/KiCad instaladas sem conflito e `scope_encoder.py` calibrado na bancada

## 2. O que foi Concluído na Sessão
* [x] **Correção do Git SSL para Sincronização Remota:**
  - Configurado `git config --global http.sslBackend openssl`, eliminando o erro `schannel: SEC_E_UNTRUSTED_ROOT` mantendo a validação SSL ativa.
* [x] **Base Google Docs / Google Workspace:**
  - Bibliotecas oficiais instaladas no Python 3.14 (`google-api-python-client`, `google-auth-httplib2`, `google-auth-oauthlib`).
  - Cliente CLI `gdocs.py` salvo em `tools/gdocs.py` e em `Aquisição/scripts/gdocs.py` (credenciais em `C:\Users\kauam.barcellos\.gemini\gdocs`).
  - `googleworkspace/cli` (`gws 0.22.5`) instalado globalmente via npm.
  - `taylorwilsdon/google_workspace_mcp` (`workspace-mcp 2.8.0`) instalado em venv isolado Python 3.13: `C:\Users\kauam.barcellos\.gemini\venvs\gws-mcp`.
* [x] **CAD Paramétrico e Nova Diretriz FreeCAD (`rules/diretrizes-gerais.md`):**
  - Regra de **Rastreabilidade Total** registrada: toda peça modelada no FreeCAD deve ser construída em **PartDesign** (`Body` + `Sketcher` com cotas reais + `Pad`/`Pocket`/`Revolution`/`Hole`/`Fillet`/`Chamfer`) via `execute_code` do MCP, evitando sólidos congelados `Part::Feature`.
  - `gumyr/build123d` (`0.13.0`, OCP `8.0.1`) instalado e validado em `C:\Users\kauam.barcellos\.gemini\venvs\cad-build123d`.
  - `CadQuery/cadquery` (`2.8.0`, OCP `7.9.3`) instalado e validado em `C:\Users\kauam.barcellos\.gemini\venvs\cad-cadquery`.
  - `neka-nat/freecad-mcp` mantido de fora para evitar conflito na porta `9875` com o servidor RPC FreeCAD MCP já configurado do Guri.
* [x] **Hardware (KiCad 10 + JLCPCB):**
  - `Bouni/kicad-jlcpcb-tools` instalado em `C:\Users\kauam.barcellos\Documents\KiCad\10.0\scripting\plugins\kicad-jlcpcb-tools`.
  - `INTI-CMNB/KiBot` descartado no Windows nativo por exigir `wxPython`/`pcbnew`/`Xvfb` (Linux/Docker); cobertura de fabricação mantida via MCP do KiCad + `kicad-jlcpcb-tools`.
* [x] **Análise, Correções e Calibração do `scope_encoder.py` (`Documents/2609/Servidor_REV07-FPSO/scope_encoder.py`):**
  - Configuração atômica da quadratura na LabJack T7 (`ljm.eWriteNames`) + limpeza inicial (`DIO0_EF_READ_A_AND_RESET`).
  - Race condition no Zerar corrigida (`geracao` + timestamp dentro do lock), offset inicial automático e aviso visual de perda de comunicação após `1.5 s`.
  - Calibração física confirmada: `REDUCAO = 95.2` (~190.400 passos/volta do pinhão de 190 mm / Ø 60,48 mm), `INVERTER_SENTIDO = True` (horário = Avanço +), `FPS_TELA = 30`, `JANELA_VEL_S = 0.50 s`.
  - 3 gráficos (**Passos (Encoder)**, **Revoluções (Motor)** e **Velocidade (mm/s)** sem degrau na borda esquerda) + cabeçalho completo com Motor, Pinhão, Deslocamento (mm) e Velocidade (mm/s) + encerramento limpo ao fechar a janela.

## 3. Caminhos de Referência dos Ambientes Isolados
* **Google Workspace CLI:** `gws` (global no PATH)
* **Google Workspace MCP:** `C:\Users\kauam.barcellos\.gemini\venvs\gws-mcp\Scripts\workspace-mcp.exe`
* **build123d (Python 3.13):** `C:\Users\kauam.barcellos\.gemini\venvs\cad-build123d\Scripts\python.exe`
* **CadQuery (Python 3.13):** `C:\Users\kauam.barcellos\.gemini\venvs\cad-cadquery\Scripts\python.exe`
* **KiCad 10 JLCPCB Tools:** `C:\Users\kauam.barcellos\Documents\KiCad\10.0\scripting\plugins\kicad-jlcpcb-tools`
* **Credenciais Google Docs:** `C:\Users\kauam.barcellos\.gemini\gdocs`

## 4. Próximos Passos Possíveis
* Salvar `credentials.json` (ou `service_account.json`) em `C:\Users\kauam.barcellos\.gemini\gdocs` para iniciar a edição do Google Doc.
* Testar o plugin `kicad-jlcpcb-tools` no PCB Editor do KiCad 10.
