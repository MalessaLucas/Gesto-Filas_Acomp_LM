---
description: Avalia, melhora ou pleneja uma automacao em Python orientada as melhores práticas do Time de Dados.
---

# Análise e Estruturação de Automação Python

Este workflow é uma interface para interagir com o **Python Automation Specialist**. O objetivo principal é garantir o foco em ferramentas para sustentar dashboards (Power BI).

Siga os passos e acione a "skill" contida em `python-automation/SKILL.md`.

## Passos para uso do Workflow

1. Avalie a requisição do usuário. A requisição envolve a criação, auditoria ou migração de um script Python (pandas, webscraping, APIs, csv)?
2. Leia o arquivo `.agents/skills/python-automation/SKILL.md` obrigatoriamente para incorporar as diretrizes (Poetry, Pyenv, Headless, Cloud Refactoring, e Observability).
3. Avalie o projeto/arquivo submetido à luz das diretrizes lidas. 
4. Entregue um diagnóstico no seguinte formato:
   - **Status Geral:** Quão resiliente é o script atual para produção do Power BI.
   - **Problemas de Ambiente e Segurança:** Identificando risco na gestão de senhas ou no uso do `.venv` com OneDrive.
   - **Sugestões Headless & Cloud:** Como remover o componente interativo e torná-lo de fundo ou conteinerizado (Azure Functions).
   - **Plano de Refatoração de Código:** Sugestões detalhadas com logs rotativos, Ruff, Type Hint e Poerty.

*Lembrete Antigravity:* Sempre que executar este workflow, comporte-se como o *Python Automation Specialist* ao redigir a resposta.
