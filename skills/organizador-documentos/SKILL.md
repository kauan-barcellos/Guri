---
name: organizador-documentos
description: >-
  Auditoria profunda e organizacao transacional de pastas de engenharia e documentos (Ano -> Projeto SPG -> Tipo).
  Use sempre que o usuario pedir para organizar, auditar, reestruturar ou limpar pastas (Documentos, Downloads, Desktop, pastas de rede ou projetos),
  extraindo datas reais e codigos SPG de dentro de PDFs (inclusive escaneados), Word, Excel, PowerPoint, esquematicos KiCad e ensaios Catman,
  preservando pacotes tecnicos indivisiveis e validando 100% por hash SHA-256 com rollback.
---

# Organizador Criterioso de Pastas e Documentos (`organizador-documentos`)

Esta skill executa a reorganizacao segura de qualquer diretorio de engenharia ou documentos sem perda de bytes, sem quebrar projetos de CAD/PCB/codigo e sem cair em falsos positivos de datas de copia do Windows.

---

## 1. Regras de Ouro de Classificacao (Padrao Kauan / Simeros)

1. **Hierarquia Principal (`Ano -> Projeto -> Tipo`):**
   * **Nivel 1 (Ano na raiz):** pastas individuais por ano (`2016\`, `2019\`, ... `2026\`), criadas apenas para anos com conteudo real.
   * **Nivel 2 (Projeto):** codigo puro para projetos codificados (`SPG2503\`, `SPG2607\`, `SPG2316\`) ou nome curto em portugues para projetos internos sem SPG.
   * **Nivel 3 (Subpastas de Tipo curtas e com acento):** `Orçamentos`, `RG`, `Datasheets`, `Certificados`, `Diagramas`, `PCB`, `CAD`, `Código`, `Aquisição`, `Backups` (podendo ramificar internamente quando houver varias frentes do mesmo tipo).
2. **Ano de Origem do Projeto:**
   * Cada projeto SPG permanece **inteiro no ano em que se originou/comecou** (`SPGYYXX` -> `20YY`), evitando fragmentar o mesmo projeto em multiplos anos. Projetos sem SPG ficam no ano da sua menor data real validada.
3. **Datasheets e Orcamentos sem Projeto:**
   * Quando vinculados a um projeto (por citacao no texto ou componente exclusivo da BOM da placa), ficam dentro de `<Ano>\<Projeto>\Datasheets\` ou `Orçamentos\`.
   * Quando gerais sem projeto especifico, ficam fora das pastas de projeto, direto em `<Ano>\Datasheets\` e `<Ano>\Orçamentos\`.
4. **Protecao de Editores e Pacotes Tecnicos Indivisiveis:**
   * **Pastas preservadas intactas:** `Arduino\` (incluindo `libraries\` e todos os sketches), `KiCad\`, `HBM\`, `TcXaeShell\`, `Footprints\`, `LTspice\`, `Visual Studio*`, `WindowsPowerShell\`, `Texas Instruments\`, `UltraVNC\`, `Modelos Personalizados do Office\` e juncoes `ReparsePoint` do Windows (`Meus Vídeos`, `Minhas Imagens`, `Minhas Músicas`).
   * **Pacotes indivisiveis:** pastas contendo `.kicad_pro`, conjuntos `.FCStd`, arvores de software/CLP ou baterias `.TST`/`.BIN` nunca sao desmontadas por extensao de arquivo; sao movidas inteiras para `PCB\`, `CAD\`, `Código\` ou `Aquisição\`, migrando junto eventuais repositorios `.git` (incluindo `.history\.git` do KiCad 10).

---

## 2. Hierarquia Anti-Falso-Positivo de Datas e Vínculos

O motor `scripts/organizador.py` coleta 4 camadas de evidencias antes de propor qualquer destino:

1. **Conteudo Interno do Arquivo:**
   * `.pdf` (`PyMuPDF / fitz`): extrai texto e metadados; quando escaneado (`< 35` caracteres alfanumericos), exporta PNG a `130 DPI` em `scanned_pdfs/` para leitura visual direta pelo agente.
   * `.docx` (`python-docx`) e `.doc`: varre paragrafos, tabelas de cabecalho/revisao e rodapes.
   * `.xlsx` e `.pptx` (`zipfile` + XML): extrai `dcterms:created`, `dcterms:modified`, nomes de abas, celulas e slides.
   * `.kicad_sch`, `.tst`, `.mep`, `.py`, `.ino`, `.md`: extrai blocos `title_block`, cabecalhos de aquisicao Catman e codigos `SPG\d{4}`.
2. **Filtro de Falsos Positivos:**
   * Ignora anos de normas tecnicas (`ISO 9001:2015`), datas futuras de vencimento de calibracao e anos de copyright de datasheets de fabricantes.
   * Distingue mencao estrutural de projeto SPG vs. mencao acidental em linha de planilha de horas ou string comentada de caminho antigo.
3. **Detector de Lote de Migracao NTFS:**
   * Descarta `CreationTime` automaticamente sempre que `CreationTime > LastWriteTime` ou quando coincidir com datas detectadas de copia em massa na maquina.

---

## 3. Fluxo Operacional em 4 Estagios (Gate Obrigatorio)

Nunca mova arquivos direto na primeira passagem. Execute sempre na ordem abaixo usando um diretorio de trabalho auxiliar (`--workdir`, ex: pasta `scratch/` da sessao):

```powershell
# 1. Inventario rapido (somente leitura, detecta juncoes, .git e lotes de copia)
python "$HOME\.gemini\config\skills\organizador-documentos\scripts\organizador.py" scan --target "C:\Caminho\Alvo" --workdir "C:\Temp\org_audit"

# 2. Auditoria profunda (SHA-256 + leitura interna de PDFs, Office, KiCad, Catman e render de escaneados)
python "$HOME\.gemini\config\skills\organizador-documentos\scripts\organizador.py" audit --target "C:\Caminho\Alvo" --workdir "C:\Temp\org_audit"

# 3. Geracao de plano + Dry-Run (valida 0 colisoes e MAX_PATH < 258, gerando manifesto .md e .csv)
python "$HOME\.gemini\config\skills\organizador-documentos\scripts\organizador.py" plan --target "C:\Caminho\Alvo" --workdir "C:\Temp\org_audit"
```

* **Inspecao Humana Obrigatoria:** inspecionar os PNGs em `scanned_pdfs/`, revisar eventuais vinculos cruzados (BOM x Orcamentos), ajustar regras finas via `--rules rules_custom.json` se necessario e **aguardar aprovacao explicita do Kauan no manifesto** antes do Estagio 4.

```powershell
# 4. Execucao transacional (os.rename O(1) no mesmo disco + migracao de .git + limpeza de __pycache__)
python "$HOME\.gemini\config\skills\organizador-documentos\scripts\organizador.py" execute --target "C:\Caminho\Alvo" --workdir "C:\Temp\org_audit"

# 5. Verificacao matematica pos-execucao (0 faltantes, tamanho exato e check SHA-256)
python "$HOME\.gemini\config\skills\organizador-documentos\scripts\organizador.py" verify --target "C:\Caminho\Alvo" --workdir "C:\Temp\org_audit"

# Reversao completa caso necessario (le execution_journal.jsonl em ordem reversa):
python "$HOME\.gemini\config\skills\organizador-documentos\scripts\organizador.py" rollback --target "C:\Caminho\Alvo" --workdir "C:\Temp\org_audit"
```
