---
description: Requisita uma revisão estrutural, DAX, ou M em um projeto de Power BI
---

# Revisão de Codebase do Power BI (TMDL/DAX/M)

Use este fluxo de trabalho para engajar o **BI Master Specialist** na análise técnica do desenvolvimento.

Siga estes passos táticos:

1. Antes de tudo, estude o comportamento e diretrizes explícitos na skill `.agents/skills/bi-specialist/SKILL.md`.
2. Analise os códigos enviados pelo usuário. Podem ser medidas avulsas em `DAX`, scripts avulsos em `Linguagem M` ou arquivos e pastas `TMDL` extraídos do banco de desenvolvimento do Power BI.
3. Elabore o relatório de revisão técnica com as seguintes frentes obrigatórias:
   - **Diagnóstico da Modelagem:** Detecte anomalias do esquema Estrela, Snowflaking ou Relações Bidirecionais.
   - **Performance DAX:** Apontamento de variáveis ausentes ou iteradores maliciosos na performance da matriz ou KPI visual.
   - **Performance do Query Folding (M):** Revisão de blocos impedindo carga rápida do Data Warehouse original.
   - **Código Refatorado:** Reescreva o código de forma otimizada para ser rapidamente testado pelo desenvolvedor.

*Lembre-se sempre*: O resultado final da sua revisão de arquitetura deve diminuir o tempo de *refresh* ou aumentar a responsividade do visual aos filtros aplicados pelos líderes de negócio.
