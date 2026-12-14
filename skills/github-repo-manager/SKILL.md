---
name: github-repo-manager
description: >-
  Gestao remota de repositorios no GitHub via gh CLI (criar, clonar, forkar, Pull Requests,
  GitHub Actions/CI, secrets e releases SemVer com tags anotadas). Acionamento automatico obrigatorio
  sempre que o usuario pedir para criar/configurar repositorio no GitHub, abrir/revisar/mergear PR,
  investigar falha de CI/Actions, configurar secrets ou publicar uma release/versao.
---

# GitHub Repo Manager (Operacao Remota via `gh` CLI)

Padroniza a gestao remota de repositorios no GitHub usando `gh` CLI no Windows PowerShell, sem instalar MCPs pesados e sem expor credenciais no historico ou no chat.

---

## 1. Pre-Checagem Obrigatoria

Antes de operar no remoto, confirme autenticacao e contexto do repositorio:

```powershell
gh auth status
git remote -v
```

Se `gh` nao estiver autenticado, oriente o usuario a rodar `gh auth login` no terminal (nunca peca token colado no chat).

---

## 2. Criacao, Clone e Fork de Repositorios

- **Criar repo a partir da pasta atual (privado por padrao, salvo pedido explicito):**
  ```powershell
  gh repo create <nome> --private --source=. --remote=origin --push
  ```
- **Clonar com historico raso para inspecao:**
  ```powershell
  gh repo clone <owner>/<repo> -- --depth 1
  ```
- **Fork + configurar `upstream`:**
  ```powershell
  gh repo fork <owner>/<repo> --clone=true
  git remote add upstream https://github.com/<owner>/<repo>.git
  git fetch upstream
  ```

---

## 3. Ciclo de Pull Requests (PRs)

1. **Abrir PR:** garanta que a branch esteja atualizada e com commits semanticos (`git-workflow`).
   ```powershell
   gh pr create --title "feat(escopo): resumo direto" --body "Contexto, mudancas e como foi testado."
   ```
2. **Revisar PR existente:** inspecione metadados, checks e diff antes de aprovar ou comentar.
   ```powershell
   gh pr view <num>
   gh pr checks <num>
   gh pr diff <num>
   ```
3. **Merge seguro:** so faca merge com checks verdes e sem conflito; prefira `--squash --delete-branch` para manter `main` limpa.
   ```powershell
   gh pr merge <num> --squash --delete-branch
   ```

---

## 4. Diagnostico de GitHub Actions / CI

Quando um workflow falhar, va direto ao log de erro antes de propor correcao:

```powershell
gh run list --limit 10
gh run view <RUN_ID> --log-failed
```

Apos corrigir ou em falha transitoria de infra, reexecute apenas os jobs que falharam:

```powershell
gh run rerun <RUN_ID> --failed
```

---

## 5. Secrets e Variaveis (Sem Vazamento)

- **Nunca** imprima valores de secrets no terminal ou no chat.
- Liste apenas nomes configurados:
  ```powershell
  gh secret list
  gh variable list
  ```
- Para cadastrar secret com seguranca, peca ao usuario para ler de arquivo/variavel local ou usar entrada interativa (`gh secret set NOME`).

---

## 6. Releases Seguras (SemVer + Tags Anotadas)

Evite criar releases com tags leves soltas ou sem conferir o historico desde a ultima tag:

1. **Verifique a ultima tag e os commits pendentes:**
   ```powershell
   git fetch --tags
   git describe --tags --abbrev=0
   git log <ultima-tag>..HEAD --oneline
   ```
2. **Defina a proxima versao SemVer (`vMAJOR.MINOR.PATCH`):**
   - `PATCH`: apenas `fix` / manutencao.
   - `MINOR`: `feat` compativel.
   - `MAJOR`: `BREAKING CHANGE`.
3. **Crie tag anotada na `main` limpa e publique a release:**
   ```powershell
   git tag -a vX.Y.Z -m "Release vX.Y.Z"
   git push origin vX.Y.Z
   gh release create vX.Y.Z --title "vX.Y.Z" --generate-notes
   ```
4. Se houver artefatos de build (`dist/*`), anexe explicitamente no comando `gh release create`.

---

## 7. Criterio de Pronto
- Operacao confirmada no remoto (`gh pr view`, `gh release view` ou `git ls-remote`).
- Nenhuma credencial exposta em logs, commits ou respostas.
- Branches ja integradas removidas local e remotamente.
