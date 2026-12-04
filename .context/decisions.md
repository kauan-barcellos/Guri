# Registro de Decisoes de Bancada (Decision Distiller)

### [DEC-ORG-001] Padrao Oficial de Organizacao de Pastas e Documentos (Ano -> SPG -> Tipo)
* Data: 2026-12-04
* Contexto: Reorganizacao completa da pasta Documentos (2.562 arquivos, 78,42 GB) e criacao da skill reutilizavel `organizador-documentos`.
* Decisao:
  1. Organizar na raiz por Ano (`2016\` a `2026\`), depois por Projeto (codigo puro `SPGYYXX\` ou nome curto) e por Tipo com nomes curtos e acentos (`Orçamentos`, `RG`, `Datasheets`, `Certificados`, `Diagramas`, `PCB`, `CAD`, `Código`, `Aquisição`, `Backups`).
  2. Manter cada projeto SPG inteiro no ano em que se originou/comecou (`SPGYYXX` -> `20YY`), sem fragmentar o mesmo SPG em varios anos.
  3. Guardar `Datasheets` e `Orçamentos` dentro do projeto quando vinculados; quando sem projeto, alocar fora de projetos em `<Ano>\Datasheets\` e `<Ano>\Orçamentos\`.
  4. Preservar intactas as pastas de editores e todos os sketches em `Arduino\`, alem de mover pacotes indivisiveis (`.kicad_pro`, `.FCStd`, arvores de software e lotes `.TST`/`.BIN`) inteiros junto com seus repositorios `.git`.
* Justificativa Tecnica: Impede quebra de referencias relativas em projetos KiCad/FreeCAD/TwinCAT/Arduino, evita falsos positivos de `CreationTime` em copias de maquina no Windows e mantem rastreabilidade completa do ciclo de vida de cada SPG.
* Regra Pratica: Sempre acionar a skill `organizador-documentos` (`scripts/organizador.py`) seguindo os 4 estagios (`scan` -> `audit` -> `plan`/`dry-run` com manifesto aprovado -> `execute` + `verify` SHA-256).
